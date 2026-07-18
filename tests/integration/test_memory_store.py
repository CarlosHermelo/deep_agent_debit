"""F-006 — Store de memoria: guardar y recuperar entre conexiones (selectiva)."""
from __future__ import annotations

import pytest

from app.services import memory_service as ms


def test_save_and_retrieve_selective(tmp_path):
    pytest.importorskip("langgraph.store.sqlite")
    from langgraph.store.sqlite import SqliteStore

    db = str(tmp_path / "memory_store.db")
    # Guardar una regla global aprobada y recuperarla en otra conexión.
    with SqliteStore.from_conn_string(db) as store:
        store.setup()
        ns, key = ms.save_memory(
            store, content="Una factura con reclamo abierto es deuda observada.",
            mem_type="business_rule", scope="global", client_id=None,
            tags=["reclamo", "deuda_observada"], priority=1,
            source_execution_id="exec-test", approved_at="2026-06-20",
        )
        assert key.startswith("MEM-")

    with SqliteStore.from_conn_string(db) as store2:
        selected = ms.retrieve_selective(store2, 1006, max_n=3, max_tokens=1200)
        assert len(selected) == 1
        assert selected[0]["type"] == "business_rule"
        assert selected[0]["scope"] == "global"


def test_client_scope_not_applied_to_other_client(tmp_path):
    pytest.importorskip("langgraph.store.sqlite")
    from langgraph.store.sqlite import SqliteStore

    db = str(tmp_path / "memory_store.db")
    with SqliteStore.from_conn_string(db) as store:
        store.setup()
        ms.save_memory(store, content="Excepción del cliente 1002.",
                       mem_type="client_context", scope="client", client_id=1002,
                       tags=[], priority=2, source_execution_id="e")
        # Para el cliente 1006 NO debe aparecer la memoria de 1002.
        assert ms.retrieve_selective(store, 1006) == []
        # Para el 1002 sí.
        assert len(ms.retrieve_selective(store, 1002)) == 1
