"""F-001 — AC-007/008: checkpointer y Store de LangGraph.

Requieren LangGraph instalado; se omiten si no está disponible.
"""
from __future__ import annotations

import pytest


def test_checkpointer_roundtrip(tmp_path):
    pytest.importorskip("langgraph.checkpoint.sqlite")
    from langgraph.checkpoint.sqlite import SqliteSaver

    db = str(tmp_path / "checkpoints.db")
    with SqliteSaver.from_conn_string(db) as saver:
        saver.setup()
        # setup no debe fallar; la base queda creada y operativa.
    assert (tmp_path / "checkpoints.db").exists()


def test_store_roundtrip(tmp_path):
    pytest.importorskip("langgraph.store.sqlite")
    from langgraph.store.sqlite import SqliteStore

    db = str(tmp_path / "memory_store.db")
    ns = ("deep-agent-debt-lab", "memory", "global")
    with SqliteStore.from_conn_string(db) as store:
        store.setup()
        store.put(ns, "TEST-MEMORY", {"content": "regla de prueba"})
    with SqliteStore.from_conn_string(db) as store2:
        item = store2.get(ns, "TEST-MEMORY")
        assert item is not None
        assert item.value["content"] == "regla de prueba"
        store2.delete(ns, "TEST-MEMORY")
