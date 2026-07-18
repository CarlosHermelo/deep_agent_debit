"""F-001 — AC-001/002/004: esquema, idempotencia e integridad referencial."""
from __future__ import annotations

import sqlite3

import pytest

from app.db.init_db import connect, create_app_schema

EXPECTED_TABLES = {
    "clients", "invoices", "payments", "payment_allocations", "claims",
    "payment_plans", "plan_invoices", "executions", "model_calls",
    "execution_events", "memory_candidates", "human_reviews",
}


def _tables(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    return {r[0] for r in rows}


def test_all_tables_created(tmp_path):
    conn = connect(tmp_path / "app.db")
    create_app_schema(conn)
    assert EXPECTED_TABLES.issubset(_tables(conn))


def test_schema_is_idempotent(tmp_path):
    db = tmp_path / "app.db"
    conn = connect(db)
    create_app_schema(conn)
    create_app_schema(conn)  # no debe fallar
    assert EXPECTED_TABLES.issubset(_tables(conn))


def test_foreign_keys_enforced(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO invoices (id_invoice, id_client, number, issue_date, "
            "due_date, total_amount, status, created_at) VALUES "
            "(99999, 999999, 'INV-X', '2026-01-01', '2026-02-01', 100, 'pending', '2026-06-29')"
        )
        conn.commit()


def test_invalid_status_rejected(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO invoices (id_invoice, id_client, number, issue_date, "
            "due_date, total_amount, status, created_at) VALUES "
            "(99998, 1001, 'INV-Y', '2026-01-01', '2026-02-01', 100, 'inventado', '2026-06-29')"
        )
        conn.commit()


def test_invoice_has_no_stored_balance_or_derived_status(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(invoices)").fetchall()}
    assert "balance" not in cols
    assert "overdue" not in cols
    assert "in_claim" not in cols
    assert "in_payment_plan" not in cols
