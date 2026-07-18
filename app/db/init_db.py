"""F-001 — Inicialización de las tres bases SQLite.

- `app.db`            : dominio + plataforma/auditoría (esquema en schema.sql).
- `checkpoints.db`    : checkpointer de LangGraph (estado/reanudación de threads).
- `memory_store.db`   : Store de LangGraph (memoria de largo plazo aprobada).

El esquema de `app.db` es idempotente (CREATE ... IF NOT EXISTS). Los esquemas
de checkpoints/store los administra LangGraph: se inicializan si la librería
está instalada; si no, se crean los archivos vacíos para que existan y el resto
de la demo pueda avanzar (los tests de checkpointer/Store requieren LangGraph).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from app import config

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def connect(db_path: Path) -> sqlite3.Connection:
    """Conexión con foreign_keys activadas."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_app_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()


def _init_checkpointer(path: Path) -> str:
    try:
        from langgraph.checkpoint.sqlite import SqliteSaver  # type: ignore

        with SqliteSaver.from_conn_string(str(path)) as saver:
            saver.setup()
        return "ok"
    except Exception:  # langgraph no instalado u otra causa
        sqlite3.connect(path).close()  # garantiza que el archivo exista
        return "placeholder (LangGraph no disponible)"


def _init_store(path: Path) -> str:
    try:
        from langgraph.store.sqlite import SqliteStore  # type: ignore

        with SqliteStore.from_conn_string(str(path)) as store:
            store.setup()
        return "ok"
    except Exception:
        sqlite3.connect(path).close()
        return "placeholder (LangGraph no disponible)"


def init_databases(data_dir: Path | None = None) -> dict[str, str]:
    """Crea las tres bases. Devuelve un resumen por base."""
    data_dir = data_dir or config.DATA_DIR
    data_dir.mkdir(parents=True, exist_ok=True)

    app_db = data_dir / config.APP_DB.name
    checkpoint_db = data_dir / config.CHECKPOINT_DB.name
    store_db = data_dir / config.MEMORY_STORE_DB.name

    conn = connect(app_db)
    try:
        create_app_schema(conn)
    finally:
        conn.close()

    return {
        "app.db": "ok",
        "checkpoints.db": _init_checkpointer(checkpoint_db),
        "memory_store.db": _init_store(store_db),
    }


def main() -> None:
    result = init_databases()
    print("Bases inicializadas en:", config.DATA_DIR)
    for name, status in result.items():
        print(f"  - {name}: {status}")


if __name__ == "__main__":
    main()
