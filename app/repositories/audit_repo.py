"""F-004/F-006 — Escritura de plataforma: ejecuciones, métricas, eventos,
candidatas de memoria y revisiones humanas. Saneamiento: nunca persiste secretos.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app import config

_SECRET_KEYS = {"google_api_key", "api_key", "authorization", "token"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or config.APP_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def sanitize(payload: dict) -> dict:
    """Quita claves sensibles antes de persistir un payload."""
    return {
        k: ("***" if k.lower() in _SECRET_KEYS else v)
        for k, v in payload.items()
    }


# --- Ejecuciones -----------------------------------------------------------

def create_execution(thread_id: str, query: str, id_client: int | None = None,
                     memory_mode: str = "selective", db_path: Path | None = None) -> str:
    id_execution = str(uuid.uuid4())
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO executions (id_execution, thread_id, id_client, query, "
            "status, memory_mode, created_at) VALUES (?,?,?,?,?,?,?)",
            (id_execution, thread_id, id_client, query, "running", memory_mode, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    add_event(id_execution, "execution_started", db_path=db_path)
    return id_execution


def finish_execution(id_execution: str, status: str, response: str | None = None,
                     requires_human_review: bool = False, interrupt_reason: str | None = None,
                     error_code: str | None = None, error_message: str | None = None,
                     db_path: Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "UPDATE executions SET status=?, response=?, requires_human_review=?, "
            "interrupt_reason=?, error_code=?, error_message=?, finished_at=? "
            "WHERE id_execution=?",
            (status, response, int(requires_human_review), interrupt_reason,
             error_code, error_message, _now(), id_execution),
        )
        conn.commit()
    finally:
        conn.close()


def get_execution(id_execution: str, db_path: Path | None = None) -> dict | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM executions WHERE id_execution = ?", (id_execution,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_executions(limit: int = 50, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT e.id_execution, e.created_at, e.id_client, e.status, e.memory_mode, "
            "COALESCE(SUM(m.total_tokens),0) AS total_tokens, "
            "COALESCE(SUM(m.latency_ms),0) AS total_latency_ms "
            "FROM executions e LEFT JOIN model_calls m ON m.id_execution = e.id_execution "
            "GROUP BY e.id_execution ORDER BY e.created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --- Métricas por llamada al modelo ---------------------------------------

def add_model_call(id_execution: str, call_number: int, component_type: str,
                   component_name: str, model: str, *, input_tokens=None, output_tokens=None,
                   total_tokens=None, cached_input_tokens=None, cache_hit_pct=None,
                   latency_ms: int = 0, estimated_cost=None, db_path: Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO model_calls (id_execution, call_number, component_type, "
            "component_name, model, input_tokens, output_tokens, total_tokens, "
            "cached_input_tokens, cache_hit_pct, latency_ms, estimated_cost, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (id_execution, call_number, component_type, component_name, model,
             input_tokens, output_tokens, total_tokens, cached_input_tokens,
             cache_hit_pct, latency_ms, estimated_cost, _now()),
        )
        conn.commit()
    finally:
        conn.close()


def model_calls(id_execution: str, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM model_calls WHERE id_execution=? ORDER BY call_number", (id_execution,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def token_totals(id_execution: str, db_path: Path | None = None) -> dict:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(input_tokens),0) i, COALESCE(SUM(output_tokens),0) o, "
            "COALESCE(SUM(total_tokens),0) t, SUM(cached_input_tokens) c, "
            "COUNT(*) n, COALESCE(SUM(latency_ms),0) lat FROM model_calls WHERE id_execution=?",
            (id_execution,),
        ).fetchone()
        return {
            "input_tokens": row["i"], "output_tokens": row["o"], "total_tokens": row["t"],
            "cached_input_tokens": row["c"], "model_calls": row["n"], "total_latency_ms": row["lat"],
        }
    finally:
        conn.close()


# --- Eventos ---------------------------------------------------------------

def add_event(id_execution: str, event_type: str, component: str | None = None,
              payload: dict | None = None, db_path: Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO execution_events (id_execution, event_type, component, "
            "payload_json, created_at) VALUES (?,?,?,?,?)",
            (id_execution, event_type, component,
             json.dumps(sanitize(payload or {})), _now()),
        )
        conn.commit()
    finally:
        conn.close()


def events(id_execution: str, db_path: Path | None = None) -> list[dict]:
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM execution_events WHERE id_execution=? ORDER BY id_event",
            (id_execution,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --- Candidatas de memoria y revisiones (F-006) ---------------------------

def create_candidate(*, source_execution_id: str, source_thread_id: str, candidate_type: str,
                     scope: str, client_id: int | None, content_proposed: str, tags: list[str],
                     priority: int, reason: str, db_path: Path | None = None) -> str:
    id_candidate = f"CAND-{uuid.uuid4()}"
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO memory_candidates (id_candidate, source_execution_id, "
            "source_thread_id, candidate_type, scope, client_id, content_proposed, "
            "tags_json, priority, reason, status, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (id_candidate, source_execution_id, source_thread_id, candidate_type, scope,
             client_id, content_proposed, json.dumps(tags), priority, reason, "pending", _now()),
        )
        conn.commit()
    finally:
        conn.close()
    add_event(source_execution_id, "memory_candidate", component="memory-generator",
              payload={"id_candidate": id_candidate, "scope": scope}, db_path=db_path)
    return id_candidate


def get_candidate(id_candidate: str, db_path: Path | None = None) -> dict | None:
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM memory_candidates WHERE id_candidate=?", (id_candidate,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def resolve_candidate(id_candidate: str, status: str, *, content_final: str | None = None,
                      store_namespace: str | None = None, store_key: str | None = None,
                      reviewed_by: str = "local_operator", db_path: Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "UPDATE memory_candidates SET status=?, content_final=?, store_namespace=?, "
            "store_key=?, reviewed_by=?, reviewed_at=? WHERE id_candidate=?",
            (status, content_final, store_namespace, store_key, reviewed_by, _now(), id_candidate),
        )
        conn.commit()
    finally:
        conn.close()


def add_human_review(id_execution: str, review_type: str, decision: str,
                     original_payload: dict, final_payload: dict | None = None,
                     db_path: Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO human_reviews (id_execution, review_type, decision, "
            "original_payload_json, final_payload_json, created_at) VALUES (?,?,?,?,?,?)",
            (id_execution, review_type, decision, json.dumps(original_payload),
             json.dumps(final_payload) if final_payload else None, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    add_event(id_execution, "human_review", payload={"decision": decision}, db_path=db_path)
