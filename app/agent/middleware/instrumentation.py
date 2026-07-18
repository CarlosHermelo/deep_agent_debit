"""F-004/F-007 — Middleware de instrumentación.

- ModelMetricsMiddleware: una fila en model_calls por llamada al modelo; aplica
  límites (F-007) antes de cada llamada; no inventa tokens ausentes.
- ToolTraceMiddleware: eventos tool_started/tool_completed con args saneados.

Implementación defensiva: si la metadata de uso no viene en el formato esperado,
los tokens quedan en NULL (no se inventan).
"""
from __future__ import annotations

import time

from langchain.agents.middleware import AgentMiddleware

from app import config
from app.agent.context import get_context
from app.repositories import audit_repo
from app.services import cost as cost_svc


class LimitExceeded(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _extract_usage(response):
    """Intenta extraer usage_metadata de la respuesta del modelo (defensivo)."""
    msg = None
    for attr in ("result", "messages"):
        seq = getattr(response, attr, None)
        if seq:
            msg = seq[-1]
            break
    if msg is None:
        msg = getattr(response, "message", response)
    usage = getattr(msg, "usage_metadata", None) or {}
    input_tokens = usage.get("input_tokens")
    output_tokens = usage.get("output_tokens")
    total = usage.get("total_tokens")
    details = usage.get("input_token_details") or {}
    cached = details.get("cache_read") if isinstance(details, dict) else None
    return input_tokens, output_tokens, total, cached


class ModelMetricsMiddleware(AgentMiddleware):
    name = "ModelMetricsMiddleware"

    def wrap_model_call(self, request, handler):
        ctx = get_context()
        if ctx is not None:
            reason = ctx.limits.may_start_call()
            if reason is not None:
                raise LimitExceeded(reason)

        start = time.monotonic()
        response = handler(request)
        latency_ms = int((time.monotonic() - start) * 1000)

        if ctx is not None:
            inp, out, total, cached = _extract_usage(response)
            ctx.call_number += 1
            ctx.limits.record_call(total or 0)
            audit_repo.add_model_call(
                ctx.id_execution, ctx.call_number, _component_type(ctx.component),
                ctx.component, config.MODEL_ID,
                input_tokens=inp, output_tokens=out, total_tokens=total,
                cached_input_tokens=cached,
                cache_hit_pct=cost_svc.cache_hit_pct(inp, cached),
                latency_ms=latency_ms,
                estimated_cost=cost_svc.estimate_cost(inp, out, cached),
                db_path=ctx.app_db,
            )
        return response


class ToolTraceMiddleware(AgentMiddleware):
    name = "ToolTraceMiddleware"

    def wrap_tool_call(self, request, handler):
        ctx = get_context()
        tool_name = getattr(getattr(request, "tool_call", None), "get", lambda *_: None)("name") \
            if isinstance(getattr(request, "tool_call", None), dict) else \
            getattr(request, "tool_name", None) or "unknown_tool"
        if ctx is not None:
            audit_repo.add_event(ctx.id_execution, "tool_started", component=tool_name,
                                 db_path=ctx.app_db)
        start = time.monotonic()
        try:
            result = handler(request)
            status = "ok"
        except Exception:
            status = "error"
            if ctx is not None:
                audit_repo.add_event(ctx.id_execution, "error", component=tool_name,
                                     db_path=ctx.app_db)
            raise
        finally:
            if ctx is not None and status == "ok":
                latency_ms = int((time.monotonic() - start) * 1000)
                audit_repo.add_event(ctx.id_execution, "tool_completed", component=tool_name,
                                     payload={"latency_ms": latency_ms}, db_path=ctx.app_db)
        return result


def _component_type(component: str) -> str:
    if component == "supervisor":
        return "supervisor"
    if component == "validator-subagent":
        return "validator"
    if component.endswith("-subagent"):
        return "subagent"
    if component == "memory-generator":
        return "memory"
    return "unknown"
