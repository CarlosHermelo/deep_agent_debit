"""F-002 — AC-001..008: tools de dominio sobre el seed."""
from __future__ import annotations

import json

import pytest

from app import config
from app.repositories import domain_repo
from app.tools import domain_tools as dt

REF = config.DEMO_REFERENCE_DATE


@pytest.fixture(autouse=True)
def _point_config_to_test_db(app_db, monkeypatch):
    """Hace que el repositorio use la app.db temporal del fixture."""
    monkeypatch.setattr(config, "APP_DB", app_db)
    yield


def test_client_found():
    assert dt.get_client_impl(1001)["found"] is True


def test_client_not_found():
    out = dt.get_client_impl(9999)
    assert out["found"] is False and out["error_code"] == "client_not_found"


def test_invoices_derived_balances():
    items = {i["id_invoice"]: i for i in dt.get_invoices_impl(1001, REF)["items"]}
    assert items[11001]["allocated_amount"] == 20000 and items[11001]["balance"] == 80000
    assert items[11002]["allocated_amount"] == 10000 and items[11002]["balance"] == 40000
    assert items[11001]["is_overdue"] and items[11002]["is_overdue"]


def test_invoices_total_enforceable_120000():
    items = dt.get_invoices_impl(1001, REF)["items"]
    assert sum(i["balance"] for i in items) == 120000


def test_payment_distributed():
    pays = {p["id_payment"]: p for p in dt.get_payments_impl(1001)["items"]}
    assert pays[21001]["allocated_amount"] == 30000
    assert pays[21001]["unallocated_amount"] == 0
    assert len(pays[21001]["allocations"]) == 2


def test_payment_unallocated():
    pays = dt.get_payments_impl(1003)["items"]
    assert pays[0]["unallocated_amount"] == 60000
    assert pays[0]["allocations"] == []


def test_plans():
    plans = {p["id_plan"]: p for p in dt.get_payment_plans_impl(1004)["items"]}
    assert plans[44001]["status"] == "active" and plans[44001]["included_amount_total"] == 120000
    assert plans[44002]["status"] == "defaulted" and plans[44002]["included_amount_total"] == 80000


def test_open_claims_1002_1006():
    assert any(c["status"] == "open" for c in dt.get_claims_impl(1002)["items"])
    assert any(c["status"] == "open" for c in dt.get_claims_impl(1006)["items"])


def test_snapshot_inconsistency_1005():
    snap = dt.get_debt_snapshot_impl(1005, REF)
    assert snap["flags"]["has_status_inconsistency"] is True


def test_output_is_json_serializable():
    out = dt.get_invoices_impl(1001, REF)
    json.dumps(out)  # no debe lanzar


def test_parametrized_safe_against_injection():
    # un id no entero no debe ejecutar SQL ni romper la base
    out = dt.get_client_impl("1001; DROP TABLE clients")  # type: ignore[arg-type]
    assert out["found"] is False
    # la tabla sigue existiendo
    assert domain_repo.get_client(1001) is not None
