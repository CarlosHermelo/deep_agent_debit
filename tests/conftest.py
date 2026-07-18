"""Fixtures comunes de tests F-001."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db.init_db import connect, create_app_schema
from app.db.seed import seed


@pytest.fixture
def app_db(tmp_path: Path) -> Path:
    """Crea un app.db temporal con esquema + seed cargado."""
    db = tmp_path / "app.db"
    conn = connect(db)
    try:
        create_app_schema(conn)
    finally:
        conn.close()
    seed(db)
    return db


@pytest.fixture
def conn(app_db: Path) -> sqlite3.Connection:
    c = connect(app_db)
    yield c
    c.close()
