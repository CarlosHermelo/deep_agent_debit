"""F-001 — Reglas de imputación de pagos (validación a nivel servicio).

SQLite no puede expresar con un CHECK las reglas de suma cruzada, así que se
validan acá (y en los tests). Códigos de error estables (ver acceptance F-001):

- allocation_exceeds_payment : la suma imputada supera el importe del pago.
- allocation_exceeds_invoice : la suma aplicada supera el importe de la factura.
- client_mismatch            : pago y factura no pertenecen al mismo cliente.
"""
from __future__ import annotations

import sqlite3


class AllocationError(ValueError):
    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code


def _scalar(conn: sqlite3.Connection, sql: str, params: tuple) -> float:
    row = conn.execute(sql, params).fetchone()
    return float(row[0]) if row and row[0] is not None else 0.0


def check_allocation(
    conn: sqlite3.Connection,
    id_payment: int,
    id_invoice: int,
    amount: float,
) -> None:
    """Valida una imputación nueva. Lanza AllocationError si viola una regla."""
    if amount <= 0:
        raise AllocationError("invalid_amount", "El importe debe ser > 0")

    payment = conn.execute(
        "SELECT amount, id_client FROM payments WHERE id_payment = ?",
        (id_payment,),
    ).fetchone()
    if payment is None:
        raise AllocationError("payment_not_found")

    invoice = conn.execute(
        "SELECT total_amount, id_client FROM invoices WHERE id_invoice = ?",
        (id_invoice,),
    ).fetchone()
    if invoice is None:
        raise AllocationError("invoice_not_found")

    payment_amount, payment_client = float(payment[0]), payment[1]
    invoice_total, invoice_client = float(invoice[0]), invoice[1]

    if payment_client != invoice_client:
        raise AllocationError(
            "client_mismatch", "Pago y factura deben ser del mismo cliente"
        )

    already_on_payment = _scalar(
        conn,
        "SELECT COALESCE(SUM(allocated_amount), 0) FROM payment_allocations WHERE id_payment = ?",
        (id_payment,),
    )
    if already_on_payment + amount > payment_amount:
        raise AllocationError(
            "allocation_exceeds_payment",
            "La suma imputada supera el importe del pago",
        )

    already_on_invoice = _scalar(
        conn,
        "SELECT COALESCE(SUM(allocated_amount), 0) FROM payment_allocations WHERE id_invoice = ?",
        (id_invoice,),
    )
    if already_on_invoice + amount > invoice_total:
        raise AllocationError(
            "allocation_exceeds_invoice",
            "La suma aplicada supera el importe de la factura",
        )
