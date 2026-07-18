"""F-003/F-006/F-007 — Orquestación de una consulta de chat.

Crea la ejecución, fija el contexto, invoca al agente, maneja interrupts HITL y
límites, y persiste el resultado. El detalle del runtime LLM es best-effort: la
app y los tests no-live no dependen de una API key.
"""
from __future__ import annotations

import re
import uuid

from app import config
from app.agent import context as ctxmod
from app.agent import runtime
from app.agent.context import ExecutionContext
from app.agent.middleware.instrumentation import LimitExceeded
from app.repositories import audit_repo
from app.services.limits import LimitTracker


def _guess_client_id(message: str) -> int | None:
    m = re.search(r"\b(1\d{3})\b", message or "")
    return int(m.group(1)) if m else None


def _content_text(content) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return " ".join(
            (p.get("text", "") if isinstance(p, dict) else str(p)) for p in content
        ).strip()
    return str(content or "").strip()


def _last_text(result) -> str:
    """Devuelve el último texto no vacío de un AIMessage (escanea hacia atrás)."""
    msgs = result.get("messages") if isinstance(result, dict) else None
    if not msgs:
        return ""
    for msg in reversed(msgs):
        if type(msg).__name__ != "AIMessage":
            continue
        text = _content_text(getattr(msg, "content", ""))
        if text:
            return text
    return ""


def _has_interrupt(result) -> bool:
    return isinstance(result, dict) and bool(result.get("__interrupt__"))


def _extract_interrupt(result) -> dict:
    """Saca name/args del primer action_request del interrupt (provisional + motivo)."""
    try:
        itr = result.get("__interrupt__")
        first = itr[0] if isinstance(itr, (list, tuple)) else itr
        value = getattr(first, "value", first)
        reqs = value.get("action_requests") if isinstance(value, dict) else None
        if reqs:
            req = reqs[0]
            return {"tool": req.get("name"), "args": req.get("args", {})}
    except Exception:
        pass
    return {"tool": None, "args": {}}


def run_chat(message: str, thread_id: str | None = None,
             memory_mode: str = "selective") -> dict:
    thread_id = thread_id or str(uuid.uuid4())
    id_client = _guess_client_id(message)
    id_execution = audit_repo.create_execution(
        thread_id=thread_id, query=message, id_client=id_client, memory_mode=memory_mode
    )

    agent = runtime.get_agent()
    if agent is None:
        audit_repo.finish_execution(
            id_execution, "error", error_code="model_not_configured",
            error_message="GOOGLE_API_KEY no configurada.",
        )
        return {"execution_id": id_execution, "thread_id": thread_id,
                "status": "error", "error_code": "model_not_configured",
                "answer": "El modelo no está configurado (falta GOOGLE_API_KEY).",
                "requires_human_review": False}

    ctx = ExecutionContext(
        id_execution=id_execution, thread_id=thread_id, id_client=id_client,
        store=runtime.get_store(), app_db=config.APP_DB, limits=LimitTracker(),
    )
    ctx.memory_mode = memory_mode  # type: ignore[attr-defined]
    token = ctxmod.set_context(ctx)
    cfg = {"configurable": {"thread_id": thread_id}, "recursion_limit": 150}
    audit_repo.add_event(id_execution, "skill_loaded", component="debt-analysis",
                         db_path=config.APP_DB)
    try:
        result = agent.invoke({"messages": [{"role": "user", "content": message}]}, cfg)
        if _has_interrupt(result):
            info = _extract_interrupt(result)
            args = info.get("args", {})
            audit_repo.add_event(id_execution, "interrupt", component=info.get("tool"),
                                 db_path=config.APP_DB)
            audit_repo.finish_execution(
                id_execution, "pending_review", requires_human_review=True,
                interrupt_reason=info.get("tool") or "hitl",
            )
            provisional = (args.get("provisional_conclusion") or args.get("content")
                           or _last_text(result) or "El agente solicita una decisión humana.")
            return {"execution_id": id_execution, "thread_id": thread_id,
                    "status": "pending_review", "answer": provisional,
                    "interrupt_tool": info.get("tool"),
                    "review_reason": args.get("reason"),
                    "evidence": args.get("evidence"),
                    "requires_human_review": True}
        answer = _last_text(result)
        audit_repo.finish_execution(id_execution, "completed", response=answer)
        audit_repo.add_event(id_execution, "execution_completed", db_path=config.APP_DB)
        return {"execution_id": id_execution, "thread_id": thread_id,
                "status": "completed", "answer": answer, "requires_human_review": False}
    except LimitExceeded as exc:
        audit_repo.add_event(id_execution, "limit_exceeded",
                             payload={"reason": exc.reason}, db_path=config.APP_DB)
        audit_repo.finish_execution(id_execution, "limit_exceeded",
                                    error_code=exc.reason)
        return {"execution_id": id_execution, "thread_id": thread_id,
                "status": "limit_exceeded", "reason": exc.reason,
                "partial_result_available": True, "requires_human_review": False,
                "answer": ""}
    except Exception as exc:  # pragma: no cover - depende del proveedor
        audit_repo.add_event(id_execution, "error", db_path=config.APP_DB)
        audit_repo.finish_execution(id_execution, "error", error_code="provider_error",
                                    error_message=str(exc)[:500])
        return {"execution_id": id_execution, "thread_id": thread_id,
                "status": "error", "error_code": "provider_error",
                "answer": "Error al ejecutar el agente. Revisá conectividad/clave del modelo.",
                "requires_human_review": False}
    finally:
        ctxmod.reset_context(token)


def resume(id_execution: str, decision: str, edited_payload=None) -> dict:
    execution = audit_repo.get_execution(id_execution)
    if execution is None:
        return {"error": "execution_not_found"}
    thread_id = execution["thread_id"]
    agent = runtime.get_agent()
    if agent is None:
        return {"error": "model_not_configured"}

    ctx = ExecutionContext(
        id_execution=id_execution, thread_id=thread_id, id_client=execution["id_client"],
        store=runtime.get_store(), app_db=config.APP_DB, limits=LimitTracker(),
    )
    token = ctxmod.set_context(ctx)
    cfg = {"configurable": {"thread_id": thread_id}}
    audit_repo.add_event(id_execution, "resume", payload={"decision": decision},
                         db_path=config.APP_DB)
    try:
        from langgraph.types import Command

        result = agent.invoke(Command(resume={"decision": decision, "edited": edited_payload}), cfg)
        answer = _last_text(result)
        audit_repo.finish_execution(id_execution, "completed", response=answer)
        return {"execution_id": id_execution, "status": "completed", "answer": answer}
    except Exception as exc:  # pragma: no cover
        audit_repo.finish_execution(id_execution, "error", error_code="resume_error",
                                    error_message=str(exc)[:500])
        return {"execution_id": id_execution, "status": "error", "error": str(exc)[:200]}
    finally:
        ctxmod.reset_context(token)
