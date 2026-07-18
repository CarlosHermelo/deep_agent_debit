"""F-006 — SelectiveMemoryMiddleware: inyecta hasta 3 memorias aprobadas relevantes
en el system prompt del supervisor antes de la llamada al modelo.
"""
from __future__ import annotations

from langchain.agents.middleware import AgentMiddleware

from app import config
from app.agent.context import get_context
from app.repositories import audit_repo
from app.services import memory_service


def _format_block(memories: list[dict]) -> str:
    if not memories:
        return ""
    lines = ["\n\nMEMORIAS APROBADAS RELEVANTES:"]
    for m in memories:
        lines.append(f"- [{m.get('id')}] ({m.get('type')}/{m.get('scope')}) {m.get('content')}")
    return "\n".join(lines)


class SelectiveMemoryMiddleware(AgentMiddleware):
    name = "SelectiveMemoryMiddleware"

    def wrap_model_call(self, request, handler):
        ctx = get_context()
        # Solo se inyecta memoria en el supervisor.
        if ctx is None or ctx.store is None or ctx.component != "supervisor":
            return handler(request)

        if getattr(ctx, "_memory_injected", False):
            return handler(request)

        mode = getattr(ctx, "memory_mode", "selective")
        if mode == "full":
            memories = memory_service.retrieve_full(ctx.store, ctx.id_client)
        else:
            memories = memory_service.retrieve_selective(
                ctx.store, ctx.id_client,
                max_n=config.MAX_RETRIEVED_MEMORIES,
                max_tokens=config.MAX_MEMORY_CONTEXT_TOKENS,
            )

        for m in memories:
            audit_repo.add_event(ctx.id_execution, "memory_retrieved", component="memory",
                                 payload={"id": m.get("id"), "scope": m.get("scope")},
                                 db_path=ctx.app_db)

        block = _format_block(memories)
        if block:
            try:
                request.system_prompt = (request.system_prompt or "") + block
            except Exception:
                pass
        ctx._memory_injected = True  # type: ignore[attr-defined]
        ctx.retrieved_memories = memories  # type: ignore[attr-defined]
        return handler(request)
