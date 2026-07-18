"""F-006 — Tools de memoria y control humano.

- propose_memory: registra una candidata (no activa memoria).
- commit_memory: tool sensible (interrupt HITL); al aprobarse persiste en el Store.
- submit_ambiguous_conclusion: tool sensible (interrupt HITL) para conclusiones ambiguas.
"""
from __future__ import annotations

from langchain_core.tools import tool

from app.agent.context import get_context
from app.repositories import audit_repo
from app.services import memory_service


@tool
def propose_memory(type: str, scope: str, content: str, reason: str,
                   tags: list[str] | None = None, priority: int = 3,
                   client_id: int | None = None) -> dict:
    """Propone una memoria candidata (regla/preferencia/corrección). No la activa
    hasta aprobación humana. Usar solo ante corrección explícita o preferencia estable."""
    ctx = get_context()
    if ctx is None:
        return {"ok": False, "error": "no_execution_context"}
    if scope == "client" and client_id is None:
        client_id = ctx.id_client
    id_candidate = audit_repo.create_candidate(
        source_execution_id=ctx.id_execution, source_thread_id=ctx.thread_id,
        candidate_type=type, scope=scope, client_id=(client_id if scope == "client" else None),
        content_proposed=content, tags=tags or [], priority=priority, reason=reason,
        db_path=ctx.app_db,
    )
    return {"ok": True, "id_candidate": id_candidate, "status": "pending"}


@tool
def commit_memory(candidate_id: str, final_content: str) -> dict:
    """[Sensible / HITL] Persiste una memoria candidata aprobada en el Store de largo plazo.
    Requiere aprobación humana (interrupt). Al ejecutarse, la memoria queda activa."""
    ctx = get_context()
    if ctx is None:
        return {"ok": False, "error": "no_execution_context"}
    cand = audit_repo.get_candidate(candidate_id, db_path=ctx.app_db)
    if cand is None:
        return {"ok": False, "error": "candidate_not_found"}

    ns, key = memory_service.save_memory(
        ctx.store, content=final_content, mem_type=cand["candidate_type"],
        scope=cand["scope"], client_id=cand["client_id"], tags=__import__("json").loads(cand["tags_json"]),
        priority=cand["priority"], source_execution_id=ctx.id_execution,
    )
    status = "edited_and_approved" if final_content != cand["content_proposed"] else "approved"
    audit_repo.resolve_candidate(candidate_id, status, content_final=final_content,
                                 store_namespace=":".join(ns), store_key=key, db_path=ctx.app_db)
    audit_repo.add_human_review(ctx.id_execution, "memory", status,
                                original_payload={"content": cand["content_proposed"]},
                                final_payload={"content": final_content}, db_path=ctx.app_db)
    audit_repo.add_event(ctx.id_execution, "memory_saved", component="memory-generator",
                         payload={"store_key": key}, db_path=ctx.app_db)
    return {"ok": True, "store_key": key, "status": status}


@tool
def submit_ambiguous_conclusion(id_client: int, provisional_conclusion: str,
                                evidence: list[str], reason: str) -> dict:
    """[Sensible / HITL] Marca una conclusión como provisional y solicita revisión humana.
    Usar ante pago no imputado, inconsistencia, falta de evidencia o reclamo abierto sin memoria."""
    ctx = get_context()
    if ctx is None:
        return {"ok": False, "error": "no_execution_context"}
    audit_repo.add_event(ctx.id_execution, "human_review", component="validator-subagent",
                         payload={"reason": reason, "evidence": evidence}, db_path=ctx.app_db)
    return {"ok": True, "status": "pending_review", "provisional_conclusion": provisional_conclusion}


SENSITIVE_TOOLS = ["commit_memory", "submit_ambiguous_conclusion"]
MEMORY_TOOLS = [propose_memory, commit_memory, submit_ambiguous_conclusion]
