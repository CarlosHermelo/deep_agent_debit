"""Contexto de ejecución compartido entre la orquestación y las tools/middleware.

Usa un ContextVar para que las tools sensibles (memoria, HITL) y los middleware
sepan a qué ejecución pertenecen sin acoplarse al grafo.
"""
from __future__ import annotations

import contextvars
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.limits import LimitTracker


@dataclass
class ExecutionContext:
    id_execution: str
    thread_id: str
    id_client: int | None
    store: Any = None
    app_db: Path | None = None
    limits: LimitTracker = field(default_factory=LimitTracker)
    call_number: int = 0
    component: str = "supervisor"


_current: contextvars.ContextVar[ExecutionContext | None] = contextvars.ContextVar(
    "execution_context", default=None
)


def set_context(ctx: ExecutionContext):
    return _current.set(ctx)


def get_context() -> ExecutionContext | None:
    return _current.get()


def reset_context(token) -> None:
    _current.reset(token)
