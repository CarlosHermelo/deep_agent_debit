"""F-007 — Contabilidad de salvaguardas por ejecución.

Cuenta llamadas al modelo, tokens acumulados y tiempo transcurrido. No cuenta
las tools SQLite. Devuelve el motivo de corte (`max_model_calls`,
`max_total_tokens`, `max_execution_time`) o None si aún hay margen.
"""
from __future__ import annotations

import time

from app import config


class LimitTracker:
    def __init__(self, *, max_calls=None, max_tokens=None, max_seconds=None,
                 clock=time.monotonic):
        self.max_calls = max_calls if max_calls is not None else config.MAX_MODEL_CALLS_PER_EXECUTION
        self.max_tokens = max_tokens if max_tokens is not None else config.MAX_TOTAL_TOKENS_PER_EXECUTION
        self.max_seconds = max_seconds if max_seconds is not None else config.MAX_EXECUTION_TIME_SECONDS
        self._clock = clock
        self.start = clock()
        self.calls = 0
        self.tokens = 0

    def record_call(self, total_tokens: int | None = 0) -> None:
        self.calls += 1
        self.tokens += int(total_tokens or 0)

    def elapsed(self) -> float:
        return self._clock() - self.start

    def exceeded(self) -> str | None:
        """Motivo si se superó algún límite; None en caso contrario."""
        if self.calls >= self.max_calls:
            return "max_model_calls"
        if self.tokens >= self.max_tokens:
            return "max_total_tokens"
        if self.elapsed() >= self.max_seconds:
            return "max_execution_time"
        return None

    def may_start_call(self) -> str | None:
        """Chequeo previo a iniciar una nueva llamada al modelo."""
        if self.calls >= self.max_calls:
            return "max_model_calls"
        if self.tokens >= self.max_tokens:
            return "max_total_tokens"
        if self.elapsed() >= self.max_seconds:
            return "max_execution_time"
        return None
