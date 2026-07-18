"""F-004 — Costo estimado (solo si hay precios configurados; si no, None)."""
from __future__ import annotations

from app import config


def estimate_cost(input_tokens, output_tokens, cached_input_tokens=None):
    if config.INPUT_COST_PER_1M is None or config.OUTPUT_COST_PER_1M is None:
        return None
    inp = int(input_tokens or 0)
    out = int(output_tokens or 0)
    cached = int(cached_input_tokens or 0)
    non_cached = max(inp - cached, 0)
    cached_rate = (
        config.CACHED_INPUT_COST_PER_1M
        if config.CACHED_INPUT_COST_PER_1M is not None
        else config.INPUT_COST_PER_1M
    )
    cost = (
        non_cached / 1_000_000 * config.INPUT_COST_PER_1M
        + cached / 1_000_000 * cached_rate
        + out / 1_000_000 * config.OUTPUT_COST_PER_1M
    )
    return round(cost, 6)


def cache_hit_pct(input_tokens, cached_input_tokens):
    if cached_input_tokens is None or not input_tokens:
        return None
    return round(int(cached_input_tokens) / int(input_tokens) * 100, 2)
