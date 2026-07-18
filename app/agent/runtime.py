"""Runtime de la app: checkpointer + Store + agente como singletons.

Se inicializa al arrancar FastAPI. Si no hay modelo configurado, el agente queda
en None y los endpoints de chat responden 503 (model_not_configured).
"""
from __future__ import annotations

from app import config

_saver = None
_saver_cm = None
_store = None
_store_cm = None
_agent = None
_status = {"checkpointer": "down", "memory_store": "down", "agent": "down"}


def init_runtime() -> dict:
    global _saver, _saver_cm, _store, _store_cm, _agent
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        from langgraph.checkpoint.sqlite import SqliteSaver

        _saver_cm = SqliteSaver.from_conn_string(str(config.CHECKPOINT_DB))
        _saver = _saver_cm.__enter__()
        _saver.setup()
        _status["checkpointer"] = "ok"
    except Exception as exc:  # pragma: no cover
        _status["checkpointer"] = f"error: {exc}"

    try:
        from langgraph.store.sqlite import SqliteStore

        _store_cm = SqliteStore.from_conn_string(str(config.MEMORY_STORE_DB))
        _store = _store_cm.__enter__()
        _store.setup()
        _status["memory_store"] = "ok"
    except Exception as exc:  # pragma: no cover
        _status["memory_store"] = f"error: {exc}"

    if config.model_configured():
        try:
            from app.agent.factory import build_agent

            _agent = build_agent(checkpointer=_saver, store=_store)
            _status["agent"] = "ok"
        except Exception as exc:  # pragma: no cover
            _status["agent"] = f"error: {exc}"
    else:
        _status["agent"] = "model_not_configured"

    return dict(_status)


def shutdown_runtime() -> None:  # pragma: no cover
    global _saver_cm, _store_cm
    for cm in (_saver_cm, _store_cm):
        try:
            if cm is not None:
                cm.__exit__(None, None, None)
        except Exception:
            pass
    _saver_cm = _store_cm = None


def get_agent():
    return _agent


def get_store():
    return _store


def get_saver():
    return _saver


def status() -> dict:
    return dict(_status)
