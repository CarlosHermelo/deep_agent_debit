"""F-006 — scoring y recuperación selectiva de memoria."""
from __future__ import annotations

import pytest

from app.services import memory_service as ms


def _mem(**kw):
    base = dict(scope="global", client_id=None, domain="debt", type="business_rule",
                tags=[], priority=3, status="active", content="x" * 40,
                approved_at="2026-06-20")
    base.update(kw)
    return base


def test_estimate_tokens():
    assert ms.estimate_tokens("abcd") == 1
    assert ms.estimate_tokens("a" * 10) == 3  # ceil(10/4)


def test_client_memory_outranks_global():
    client = _mem(scope="client", client_id=1002)
    glob = _mem(scope="global")
    assert ms.score_memory(client, 1002) > ms.score_memory(glob, 1002)


def test_type_bonus():
    rule = _mem(type="business_rule")
    pref = _mem(type="operator_preference")
    assert ms.score_memory(rule, None) > ms.score_memory(pref, None)


def test_tag_bonus_capped():
    m = _mem(tags=["a", "b", "c", "d", "e"])
    s = ms.score_memory(m, None, query_tags={"a", "b", "c", "d", "e"})
    base = ms.score_memory(_mem(tags=[]), None)
    assert s - base == 30  # tope +30


def test_recency_bonus():
    recent = _mem(approved_at="2026-06-20")
    old = _mem(approved_at="2026-01-01")
    assert ms.score_memory(recent, None) - ms.score_memory(old, None) == 5


class _FakeItem:
    def __init__(self, key, value):
        self.key = key
        self.value = value


class _FakeStore:
    def __init__(self, by_ns):
        self._by_ns = by_ns

    def search(self, ns):
        return [_FakeItem(v["id"], v) for v in self._by_ns.get(tuple(ns), [])]


def test_retrieve_selective_max_3():
    items = [_mem(id=f"M{i}", content="regla " * 5) for i in range(6)]
    store = _FakeStore({ms.GLOBAL_NS: items})
    out = ms.retrieve_selective(store, 1006, max_n=3, max_tokens=10_000)
    assert len(out) == 3


def test_retrieve_selective_token_budget():
    big = [_mem(id=f"M{i}", content="x" * 4000) for i in range(5)]  # ~1000 tokens c/u
    store = _FakeStore({ms.GLOBAL_NS: big})
    out = ms.retrieve_selective(store, 1006, max_n=3, max_tokens=1200)
    assert len(out) == 1  # solo entra una dentro del presupuesto


def test_filters_status_and_domain():
    items = [
        _mem(id="A", status="active", domain="debt"),
        _mem(id="B", status="rejected", domain="debt"),
        _mem(id="C", status="active", domain="other"),
    ]
    store = _FakeStore({ms.GLOBAL_NS: items})
    out = ms.retrieve_selective(store, None, max_n=10, max_tokens=10**9)
    assert {m["id"] for m in out} == {"A"}
