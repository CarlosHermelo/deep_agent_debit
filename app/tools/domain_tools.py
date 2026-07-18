"""F-002 — Tools de dominio expuestas al agente.

Solo lectura, SQL parametrizado (en el repositorio), salida estructurada y sin
conclusiones narrativas. Cada función `*_impl` es testeable directamente; la
versión decorada con @tool es la que consume el agente.
"""
from __future__ import annotations

from langchain_core.tools import tool

from app import config
from app.repositories import domain_repo


def get_client_impl(id_client: int) -> dict:
    if not isinstance(id_client, int) or id_client <= 0:
        return {"found": False, "error_code": "invalid_client_id"}
    client = domain_repo.get_client(id_client)
    if client is None:
        return {"found": False, "error_code": "client_not_found"}
    return {"found": True, "client": client}


def get_invoices_impl(id_client: int, reference_date: str | None = None) -> dict:
    reference_date = reference_date or config.DEMO_REFERENCE_DATE
    if domain_repo.get_client(id_client) is None:
        return {"found": False, "error_code": "client_not_found", "items": []}
    return {"found": True, "items": domain_repo.get_invoices(id_client, reference_date)}


def get_payments_impl(id_client: int) -> dict:
    if domain_repo.get_client(id_client) is None:
        return {"found": False, "error_code": "client_not_found", "items": []}
    return {"found": True, "items": domain_repo.get_payments(id_client)}


def get_claims_impl(id_client: int) -> dict:
    if domain_repo.get_client(id_client) is None:
        return {"found": False, "error_code": "client_not_found", "items": []}
    return {"found": True, "items": domain_repo.get_claims(id_client)}


def get_payment_plans_impl(id_client: int) -> dict:
    if domain_repo.get_client(id_client) is None:
        return {"found": False, "error_code": "client_not_found", "items": []}
    return {"found": True, "items": domain_repo.get_payment_plans(id_client)}


def get_debt_snapshot_impl(id_client: int, reference_date: str | None = None) -> dict:
    reference_date = reference_date or config.DEMO_REFERENCE_DATE
    if domain_repo.get_client(id_client) is None:
        return {"found": False, "error_code": "client_not_found"}
    return {"found": True, **domain_repo.get_debt_snapshot(id_client, reference_date)}


# --- Tools para el agente --------------------------------------------------

@tool
def get_client(id_client: int) -> dict:
    """Devuelve los datos de un cliente por su id. found=false si no existe."""
    return get_client_impl(id_client)


@tool
def get_invoices(id_client: int, reference_date: str | None = None) -> dict:
    """Lista las facturas del cliente con saldo derivado y banderas (vencida, en reclamo, en plan)."""
    return get_invoices_impl(id_client, reference_date)


@tool
def get_payments(id_client: int) -> dict:
    """Lista los pagos del cliente con montos imputados/sin imputar e imputaciones."""
    return get_payments_impl(id_client)


@tool
def get_claims(id_client: int) -> dict:
    """Lista los reclamos del cliente (resueltos a través de sus facturas)."""
    return get_claims_impl(id_client)


@tool
def get_payment_plans(id_client: int) -> dict:
    """Lista los planes de pago del cliente con sus facturas incluidas."""
    return get_payment_plans_impl(id_client)


@tool
def get_debt_snapshot(id_client: int, reference_date: str | None = None) -> dict:
    """Resumen determinista de hechos de deuda (totales y banderas). No clasifica ni aplica memoria."""
    return get_debt_snapshot_impl(id_client, reference_date)


ALL_TOOLS = [get_client, get_invoices, get_payments, get_claims, get_payment_plans, get_debt_snapshot]
