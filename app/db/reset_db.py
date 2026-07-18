"""F-001 — Elimina las tres bases para reconstruir desde cero."""
from __future__ import annotations

from pathlib import Path

from app import config


def reset(data_dir: Path | None = None) -> list[str]:
    data_dir = data_dir or config.DATA_DIR
    removed: list[str] = []
    for name in ("app.db", "checkpoints.db", "memory_store.db"):
        p = data_dir / name
        if p.exists():
            p.unlink()
            removed.append(name)
    return removed


def main() -> None:
    removed = reset()
    if removed:
        print("Eliminadas:", ", ".join(removed))
    else:
        print("No había bases que eliminar.")


if __name__ == "__main__":
    main()
