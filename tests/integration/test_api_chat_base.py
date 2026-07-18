"""F-003/F-004 — API: health, executions y persistencia de auditoría (sin LLM)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import config
from app.repositories import audit_repo


@pytest.fixture
def client(app_db, monkeypatch):
    monkeypatch.setattr(config, "APP_DB", app_db)
    # Import tardío para que tome la app.db del fixture.
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["model"] == config.MODEL_ID
    # sin API key en el entorno de test
    assert body["model_configured"] in (True, False)


def test_chat_without_key_returns_503(client, monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_API_KEY", "")
    r = client.post("/api/chat", json={"message": "Analizá la deuda del cliente 1001"})
    assert r.status_code == 503
    assert r.json()["error_code"] == "model_not_configured"


def test_executions_list_and_detail(client, app_db):
    # Creamos una ejecución y métricas a mano (sin LLM) y verificamos la API.
    ex = audit_repo.create_execution("thread-x", "consulta de prueba", id_client=1001, db_path=app_db)
    audit_repo.add_model_call(ex, 1, "supervisor", "supervisor", "google_genai:gemini-3.5-flash",
                              input_tokens=100, output_tokens=50, total_tokens=150,
                              latency_ms=200, db_path=app_db)
    audit_repo.finish_execution(ex, "completed", response="ok", db_path=app_db)

    r = client.get("/api/executions")
    assert r.status_code == 200
    ids = [x["id_execution"] for x in r.json()["items"]]
    assert ex in ids

    d = client.get(f"/api/executions/{ex}").json()
    assert d["totals"]["total_tokens"] == 150
    assert d["totals"]["model_calls"] == 1
    assert len(d["model_calls"]) == 1


def test_model_call_aggregation(app_db):
    ex = audit_repo.create_execution("t2", "q", db_path=app_db)
    for i in range(3):
        audit_repo.add_model_call(ex, i + 1, "subagent", "billing-subagent", "m",
                                  input_tokens=10, output_tokens=5, total_tokens=15,
                                  latency_ms=10, db_path=app_db)
    totals = audit_repo.token_totals(ex, db_path=app_db)
    assert totals["model_calls"] == 3
    assert totals["total_tokens"] == 45


def test_no_secrets_in_events(app_db):
    ex = audit_repo.create_execution("t3", "q", db_path=app_db)
    audit_repo.add_event(ex, "tool_started", component="x",
                         payload={"google_api_key": "AIzaSECRET"}, db_path=app_db)
    evs = audit_repo.events(ex, db_path=app_db)
    assert all("AIzaSECRET" not in e["payload_json"] for e in evs)
