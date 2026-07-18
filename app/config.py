"""Configuración del proyecto (F-001/F-003).

Carga el `.env` si existe (sin depender de python-dotenv) y expone rutas con
`pathlib` para mantener portabilidad básica (objetivo Windows 11, sin rutas
absolutas ni dependencias del SO).
"""
from __future__ import annotations

import os
from pathlib import Path

# Raíz del proyecto = carpeta que contiene `app/`.
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _load_dotenv(path: Path) -> None:
    """Parser mínimo de `.env` (KEY=VALUE). No pisa variables ya definidas."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(PROJECT_ROOT / ".env")


def _path_env(name: str, default: Path) -> Path:
    """Resuelve una ruta desde env var; relativa se ancla a PROJECT_ROOT."""
    value = os.environ.get(name)
    if not value:
        return default
    p = Path(value)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


# --- Rutas de datos -------------------------------------------------------
DATA_DIR: Path = PROJECT_ROOT / "data"
APP_DB: Path = _path_env("APP_DB_PATH", DATA_DIR / "app.db")
CHECKPOINT_DB: Path = _path_env("CHECKPOINT_DB_PATH", DATA_DIR / "checkpoints.db")
MEMORY_STORE_DB: Path = _path_env("MEMORY_STORE_DB_PATH", DATA_DIR / "memory_store.db")

# --- Modelo / LLM ---------------------------------------------------------
MODEL_PROVIDER: str = os.environ.get("MODEL_PROVIDER", "google_genai")
MODEL_NAME: str = os.environ.get("MODEL_NAME", "gemini-3.5-flash")
GOOGLE_API_KEY: str = os.environ.get("GOOGLE_API_KEY", "")
MODEL_ID: str = f"{MODEL_PROVIDER}:{MODEL_NAME}"

# --- Demo -----------------------------------------------------------------
DEMO_REFERENCE_DATE: str = os.environ.get("DEMO_REFERENCE_DATE", "2026-06-29")


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _float_env(name: str):
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


# --- Salvaguardas (F-007) -------------------------------------------------
MAX_MODEL_CALLS_PER_EXECUTION: int = _int_env("MAX_MODEL_CALLS_PER_EXECUTION", 15)
MAX_TOTAL_TOKENS_PER_EXECUTION: int = _int_env("MAX_TOTAL_TOKENS_PER_EXECUTION", 50000)
MAX_OUTPUT_TOKENS_PER_CALL: int = _int_env("MAX_OUTPUT_TOKENS_PER_CALL", 4000)
MAX_EXECUTION_TIME_SECONDS: int = _int_env("MAX_EXECUTION_TIME_SECONDS", 120)
MAX_RETRIEVED_MEMORIES: int = _int_env("MAX_RETRIEVED_MEMORIES", 3)
MAX_MEMORY_CONTEXT_TOKENS: int = _int_env("MAX_MEMORY_CONTEXT_TOKENS", 1200)

# --- Precios opcionales (F-004) -------------------------------------------
INPUT_COST_PER_1M = _float_env("INPUT_COST_PER_1M")
CACHED_INPUT_COST_PER_1M = _float_env("CACHED_INPUT_COST_PER_1M")
OUTPUT_COST_PER_1M = _float_env("OUTPUT_COST_PER_1M")

STORE_ROOT_NAMESPACE = ("deep-agent-debt-lab", "memory")


def model_configured() -> bool:
    return bool(GOOGLE_API_KEY)
