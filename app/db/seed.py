"""F-001 — Seed idempotente con el dataset de demostración (clientes 1001–1006).

Usa IDs estables y upsert (INSERT ... ON CONFLICT DO UPDATE) para que ejecutarlo
varias veces no duplique filas ni altere resultados. Fechas deterministas
ancladas a DEMO_REFERENCE_DATE = 2026-06-29.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from app import config
from app.db.init_db import connect

CREATED_AT = f"{config.DEMO_REFERENCE_DATE}T00:00:00"

# --- Datos -----------------------------------------------------------------

CLIENTS = [
    # id, name, document, email
    (1001, "Acme S.A.", "30-71000001-1", "pagos@acme.example"),
    (1002, "Belmar SRL", "30-71000002-2", "admin@belmar.example"),
    (1003, "Civex SA", "30-71000003-3", "cuentas@civex.example"),
    (1004, "Delsur SRL", "30-71000004-4", "finanzas@delsur.example"),
    (1005, "Equinor SA", "30-71000005-5", "tesoreria@equinor.example"),
    (1006, "Fortis SRL", "30-71000006-6", "admin@fortis.example"),
]

INVOICES = [
    # id, id_client, number, issue_date, due_date, total_amount, status
    (11001, 1001, "INV-11001", "2026-01-01", "2026-01-31", 100000, "partially_paid"),
    (11002, 1001, "INV-11002", "2026-02-01", "2026-02-28", 50000, "partially_paid"),
    (12001, 1002, "INV-12001", "2026-03-01", "2026-03-31", 80000, "pending"),
    (13001, 1003, "INV-13001", "2026-02-01", "2026-02-15", 60000, "pending"),
    (14001, 1004, "INV-14001", "2026-01-10", "2026-07-31", 120000, "pending"),
    (14002, 1004, "INV-14002", "2026-01-10", "2026-03-31", 80000, "pending"),
    (15001, 1005, "INV-15001", "2026-01-05", "2026-02-05", 50000, "pending"),
    (16001, 1006, "INV-16001", "2026-01-01", "2026-01-15", 90000, "pending"),
]

PAYMENTS = [
    # id, id_client, payment_date, amount, method, status, reference
    (21001, 1001, "2026-03-01", 30000, "bank_transfer", "allocated", "TR-21001"),
    (23001, 1003, "2026-03-01", 60000, "bank_transfer", "unallocated", "TR-23001"),
    (25001, 1005, "2026-02-10", 50000, "bank_transfer", "allocated", "TR-25001"),
]

ALLOCATIONS = [
    # id, id_payment, id_invoice, allocated_amount, allocation_date
    (31001, 21001, 11001, 20000, "2026-03-01"),
    (31002, 21001, 11002, 10000, "2026-03-01"),
    (31003, 25001, 15001, 50000, "2026-02-10"),
]

CLAIMS = [
    # id, id_invoice, reason, status, opened_at, closed_at, resolution
    (32001, 12001, "Factura observada por el cliente", "open", "2026-04-01", None, None),
    (36001, 16001, "Reclamo por servicio", "open", "2026-02-01", None, None),
]

PLANS = [
    # id, id_client, start_date, installment_count, installment_amount, total_amount, status
    (44001, 1004, "2026-06-01", 3, 40000, 120000, "active"),
    (44002, 1004, "2026-02-01", 2, 40000, 80000, "defaulted"),
]

PLAN_INVOICES = [
    # id_plan, id_invoice, included_amount
    (44001, 14001, 120000),
    (44002, 14002, 80000),
]


# --- Upsert helper ---------------------------------------------------------

def _upsert(conn, table, columns, rows, conflict, created_at_col="created_at"):
    cols = list(columns)
    if created_at_col:
        cols = cols + [created_at_col]
    placeholders = ", ".join("?" for _ in cols)
    updates = ", ".join(
        f"{c}=excluded.{c}" for c in cols if c not in conflict
    )
    sql = (
        f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders}) "
        f"ON CONFLICT({', '.join(conflict)}) DO UPDATE SET {updates}"
    )
    for row in rows:
        values = list(row)
        if created_at_col:
            values = values + [CREATED_AT]
        conn.execute(sql, values)


def seed(app_db_path: Path | None = None) -> None:
    path = app_db_path or config.APP_DB
    conn = connect(path)
    try:
        _upsert(conn, "clients",
                ["id_client", "name", "document", "email"],
                CLIENTS, ["id_client"])
        _upsert(conn, "invoices",
                ["id_invoice", "id_client", "number", "issue_date", "due_date",
                 "total_amount", "status"],
                INVOICES, ["id_invoice"])
        _upsert(conn, "payments",
                ["id_payment", "id_client", "payment_date", "amount", "method",
                 "status", "reference"],
                PAYMENTS, ["id_payment"])
        _upsert(conn, "payment_allocations",
                ["id_allocation", "id_payment", "id_invoice", "allocated_amount",
                 "allocation_date"],
                ALLOCATIONS, ["id_allocation"])
        _upsert(conn, "claims",
                ["id_claim", "id_invoice", "reason", "status", "opened_at",
                 "closed_at", "resolution"],
                CLAIMS, ["id_claim"])
        _upsert(conn, "payment_plans",
                ["id_plan", "id_client", "start_date", "installment_count",
                 "installment_amount", "total_amount", "status"],
                PLANS, ["id_plan"])
        _upsert(conn, "plan_invoices",
                ["id_plan", "id_invoice", "included_amount"],
                PLAN_INVOICES, ["id_plan", "id_invoice"], created_at_col=None)
        conn.commit()
    finally:
        conn.close()


def main() -> None:
    seed()
    print(f"Seed cargado en {config.APP_DB} (clientes 1001–1006).")


if __name__ == "__main__":
    main()
