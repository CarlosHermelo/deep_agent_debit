"""F-001 — AC-003/006/009: seed idempotente y resultados del dataset."""
from __future__ import annotations

from app.db.seed import seed


def _count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _balance(conn, id_invoice):
    row = conn.execute(
        "SELECT i.total_amount - COALESCE(SUM(pa.allocated_amount), 0) "
        "FROM invoices i LEFT JOIN payment_allocations pa "
        "ON pa.id_invoice = i.id_invoice WHERE i.id_invoice = ? "
        "GROUP BY i.id_invoice",
        (id_invoice,),
    ).fetchone()
    return row[0]


def test_six_clients(conn):
    assert _count(conn, "clients") == 6


def test_seed_idempotent(app_db, conn):
    before = _count(conn, "clients")
    seed(app_db)
    seed(app_db)
    after = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    assert before == after == 6
    dups = conn.execute(
        "SELECT document, COUNT(*) c FROM clients GROUP BY document HAVING c > 1"
    ).fetchall()
    assert dups == []


def test_client_1001_enforceable_120000(conn):
    # 11001: 100000 - 20000 = 80000 ; 11002: 50000 - 10000 = 40000
    assert _balance(conn, 11001) == 80000
    assert _balance(conn, 11002) == 40000


def test_client_1003_unallocated_60000(conn):
    row = conn.execute(
        "SELECT amount, status FROM payments WHERE id_payment = 23001"
    ).fetchone()
    assert row[0] == 60000 and row[1] == "unallocated"
    allocs = _count_where(conn, "payment_allocations", "id_payment = 23001")
    assert allocs == 0


def test_client_1004_plans(conn):
    active = conn.execute(
        "SELECT total_amount FROM payment_plans WHERE id_plan = 44001 AND status='active'"
    ).fetchone()
    defaulted = conn.execute(
        "SELECT total_amount FROM payment_plans WHERE id_plan = 44002 AND status='defaulted'"
    ).fetchone()
    assert active[0] == 120000
    assert defaulted[0] == 80000


def test_client_1005_inconsistency(conn):
    # saldo calculado 0 pero estado de factura 'pending' (inconsistencia)
    assert _balance(conn, 15001) == 0
    status = conn.execute(
        "SELECT status FROM invoices WHERE id_invoice = 15001"
    ).fetchone()[0]
    assert status == "pending"


def test_clients_1002_1006_open_claims(conn):
    open_claims = conn.execute(
        "SELECT i.id_client FROM claims c JOIN invoices i ON i.id_invoice = c.id_invoice "
        "WHERE c.status = 'open'"
    ).fetchall()
    clients = {r[0] for r in open_claims}
    assert {1002, 1006}.issubset(clients)


def _count_where(conn, table, where):
    return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]
