"""F-007 — salvaguardas: llamadas, tokens y tiempo."""
from __future__ import annotations

from app.services.limits import LimitTracker
from app.services.cost import estimate_cost, cache_hit_pct
from app import config


def test_max_model_calls():
    t = LimitTracker(max_calls=2, max_tokens=10**9, max_seconds=10**9)
    t.record_call(10)
    assert t.may_start_call() is None
    t.record_call(10)
    assert t.may_start_call() == "max_model_calls"


def test_max_total_tokens():
    t = LimitTracker(max_calls=10**9, max_tokens=100, max_seconds=10**9)
    t.record_call(60)
    assert t.exceeded() is None
    t.record_call(60)
    assert t.exceeded() == "max_total_tokens"


def test_max_execution_time():
    vals = [0, 130]  # init consume 0 (start); siguiente check devuelve 130s
    state = {"i": 0}

    def fake_clock():
        v = vals[min(state["i"], len(vals) - 1)]
        state["i"] += 1
        return v

    t = LimitTracker(max_calls=10**9, max_tokens=10**9, max_seconds=120, clock=fake_clock)
    assert t.exceeded() == "max_execution_time"


def test_cost_none_without_prices(monkeypatch):
    monkeypatch.setattr(config, "INPUT_COST_PER_1M", None)
    monkeypatch.setattr(config, "OUTPUT_COST_PER_1M", None)
    assert estimate_cost(1000, 1000) is None


def test_cost_with_prices(monkeypatch):
    monkeypatch.setattr(config, "INPUT_COST_PER_1M", 1.0)
    monkeypatch.setattr(config, "OUTPUT_COST_PER_1M", 2.0)
    monkeypatch.setattr(config, "CACHED_INPUT_COST_PER_1M", None)
    # 1M input + 1M output = 1.0 + 2.0
    assert estimate_cost(1_000_000, 1_000_000) == 3.0


def test_cache_hit_pct():
    assert cache_hit_pct(1000, 250) == 25.0
    assert cache_hit_pct(1000, None) is None
