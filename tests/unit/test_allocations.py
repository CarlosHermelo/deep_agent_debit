"""F-001 — AC-005: reglas de imputación."""
from __future__ import annotations

import pytest

from app.db.allocations import AllocationError, check_allocation


def test_allocation_exceeds_payment(conn):
    # pago 21001 = 30000, ya tiene 30000 imputados (20000 + 10000).
    with pytest.raises(AllocationError) as exc:
        check_allocation(conn, id_payment=21001, id_invoice=11001, amount=1000)
    assert exc.value.code == "allocation_exceeds_payment"


def test_allocation_exceeds_payment_from_scratch(conn):
    # pago 23001 = 60000 sin imputar; intentar 60001 supera el pago.
    with pytest.raises(AllocationError) as exc:
        check_allocation(conn, id_payment=23001, id_invoice=13001, amount=60001)
    assert exc.value.code == "allocation_exceeds_payment"


def test_valid_allocation_ok(conn):
    # pago 23001 = 60000 sin imputar; 60000 a la factura 13001 (total 60000) es válido.
    check_allocation(conn, id_payment=23001, id_invoice=13001, amount=60000)


def test_client_mismatch(conn):
    # pago 23001 es del cliente 1003; factura 11001 es del cliente 1001.
    with pytest.raises(AllocationError) as exc:
        check_allocation(conn, id_payment=23001, id_invoice=11001, amount=100)
    assert exc.value.code == "client_mismatch"
