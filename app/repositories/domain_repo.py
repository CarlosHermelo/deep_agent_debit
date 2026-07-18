"""F-002 — Repositorio de lectura del dominio (SQL parametrizado, solo lectura).

Toda salida es de datos crudos/calculados; la interpretación la hace el agente.
Saldos y banderas se derivan en tiempo de consulta (ADR-004), nunca se almacenan.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from app import config


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or config.APP_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_client(id_client: int, db_path: Path | None = None) -> dict | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT id_client, name, document, email FROM clients WHERE id_client = ?",
            (id_client,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_invoices(id_client: int, reference_date: str, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM invoices WHERE id_client = ? ORDER BY due_date",
            (id_client,),
        ).fetchall()
        result = []
        for inv in rows:
            allocated = conn.execute(
                "SELECT COALESCE(SUM(allocated_amount), 0) FROM payment_allocations "
                "WHERE id_invoice = ?",
                (inv["id_invoice"],),
            ).fetchone()[0]
            balance = float(inv["total_amount"]) - float(allocated)
            open_claim = conn.execute(
                "SELECT COUNT(*) FROM claims WHERE id_invoice = ? AND status IN ('open','in_progress')",
                (inv["id_invoice"],),
            ).fetchone()[0]
            active_plan = conn.execute(
                "SELECT p.id_plan FROM plan_invoices pi JOIN payment_plans p "
                "ON p.id_plan = pi.id_plan WHERE pi.id_invoice = ? AND p.status = 'active'",
                (inv["id_invoice"],),
            ).fetchone()
            defaulted_plan = conn.execute(
                "SELECT p.id_plan FROM plan_invoices pi JOIN payment_plans p "
                "ON p.id_plan = pi.id_plan WHERE pi.id_invoice = ? AND p.status = 'defaulted'",
                (inv["id_invoice"],),
            ).fetchone()
            result.append({
                "id_invoice": inv["id_invoice"],
                "number": inv["number"],
                "issue_date": inv["issue_date"],
                "due_date": inv["due_date"],
                "total_amount": float(inv["total_amount"]),
                "persisted_status": inv["status"],
                "allocated_amount": float(allocated),
                "balance": balance,
                "is_overdue": inv["due_date"] < reference_date and balance > 0,
                "has_open_claim": open_claim > 0,
                "active_plan_id": active_plan["id_plan"] if active_plan else None,
                "defaulted_plan_id": defaulted_plan["id_plan"] if defaulted_plan else None,
            })
        return result
    finally:
        conn.close()


def get_payments(id_client: int, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM payments WHERE id_client = ? ORDER BY payment_date",
            (id_client,),
        ).fetchall()
        result = []
        for pay in rows:
            allocs = conn.execute(
                "SELECT id_invoice, allocated_amount, allocation_date "
                "FROM payment_allocations WHERE id_payment = ?",
                (pay["id_payment"],),
            ).fetchall()
            allocated = sum(float(a["allocated_amount"]) for a in allocs)
            result.append({
                "id_payment": pay["id_payment"],
                "payment_date": pay["payment_date"],
                "amount": float(pay["amount"]),
                "method": pay["method"],
                "persisted_status": pay["status"],
                "allocated_amount": allocated,
                "unallocated_amount": float(pay["amount"]) - allocated,
                "allocations": [dict(a) for a in allocs],
            })
        return result
    finally:
        conn.close()


def get_claims(id_client: int, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT c.* FROM claims c JOIN invoices i ON i.id_invoice = c.id_invoice "
            "WHERE i.id_client = ? ORDER BY c.opened_at",
            (id_client,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_payment_plans(id_client: int, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM payment_plans WHERE id_client = ? ORDER BY start_date",
            (id_client,),
        ).fetchall()
        result = []
        for plan in rows:
            invs = conn.execute(
                "SELECT id_invoice, included_amount FROM plan_invoices WHERE id_plan = ?",
                (plan["id_plan"],),
            ).fetchall()
            result.append({
                "id_plan": plan["id_plan"],
                "start_date": plan["start_date"],
                "installment_count": plan["installment_count"],
                "installment_amount": float(plan["installment_amount"]),
                "total_amount": float(plan["total_amount"]),
                "status": plan["status"],
                "invoices": [dict(i) for i in invs],
                "included_amount_total": sum(float(i["included_amount"]) for i in invs),
            })
        return result
    finally:
        conn.close()


def get_debt_snapshot(id_client: int, reference_date: str, db_path: Path | None = None) -> dict:
    """Resumen determinista de hechos calculados. No aplica memorias ni clasifica."""
    invoices = get_invoices(id_client, reference_date, db_path)
    payments = get_payments(id_client, db_path)
    plans = get_payment_plans(id_client, db_path)

    invoice_balance = sum(i["balance"] for i in invoices)
    unallocated_payments = sum(p["unallocated_amount"] for p in payments)
    active_plan_amount = sum(
        p["included_amount_total"] for p in plans if p["status"] == "active"
    )
    defaulted_plan_amount = sum(
        p["included_amount_total"] for p in plans if p["status"] == "defaulted"
    )

    has_open_claim = any(i["has_open_claim"] for i in invoices)
    has_unallocated_payment = unallocated_payments > 0
    # Inconsistencia: factura saldada (balance 0) pero estado != 'paid'/'cancelled'.
    has_status_inconsistency = any(
        i["balance"] == 0 and i["persisted_status"] not in ("paid", "cancelled")
        for i in invoices
    )

    evidence_ids = (
        [f"invoice:{i['id_invoice']}" for i in invoices]
        + [f"payment:{p['id_payment']}" for p in payments]
    )

    return {
        "id_client": id_client,
        "reference_date": reference_date,
        "totals": {
            "invoice_balance": invoice_balance,
            "unallocated_payments": unallocated_payments,
            "active_plan_amount": active_plan_amount,
            "defaulted_plan_amount": defaulted_plan_amount,
        },
        "flags": {
            "has_open_claim": has_open_claim,
            "has_unallocated_payment": has_unallocated_payment,
            "has_status_inconsistency": has_status_inconsistency,
        },
        "evidence_ids": evidence_ids,
    }
