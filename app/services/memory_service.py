"""F-006 — Memoria de largo plazo (LangGraph Store) + recuperación selectiva.

Sin embeddings: filtrado + puntaje formal (ver features/00-memory-storage.md §4).
La función `score_memory` es pura y testeable con dicts.
"""
from __future__ import annotations

import math
import uuid
from datetime import date, timedelta

from app import config

GLOBAL_NS = (*config.STORE_ROOT_NAMESPACE, "global")


def client_ns(id_client: int) -> tuple:
    return (*config.STORE_ROOT_NAMESPACE, "client", str(id_client))


def estimate_tokens(text: str) -> int:
    """Estimación determinista para la demo: ceil(caracteres / 4)."""
    return math.ceil(len(text or "") / 4)


_TYPE_BONUS = {
    "business_rule": 20,
    "human_correction": 15,
    "operator_preference": 5,
    "client_context": 0,
}


def score_memory(item: dict, queried_client_id: int | None, query_tags: set[str] | None = None,
                 reference_date: str | None = None) -> int:
    """Puntaje formal de relevancia (ver 00-memory-storage.md §4)."""
    query_tags = query_tags or set()
    reference_date = reference_date or config.DEMO_REFERENCE_DATE
    score = 0

    scope = item.get("scope")
    if scope == "client" and item.get("client_id") == queried_client_id:
        score += 100
    elif scope == "global":
        score += 40

    if item.get("domain") == "debt":
        score += 30

    score += _TYPE_BONUS.get(item.get("type"), 0)

    item_tags = set(item.get("tags", []))
    score += min(len(item_tags & query_tags) * 10, 30)

    score += 5 * int(item.get("priority", 0) or 0)

    approved_at = item.get("approved_at")
    if approved_at:
        try:
            approved_day = date.fromisoformat(str(approved_at)[:10])
            ref_day = date.fromisoformat(reference_date[:10])
            if ref_day - approved_day <= timedelta(days=30):
                score += 5
        except ValueError:
            pass

    return score


def _gather(store, queried_client_id: int | None) -> list[dict]:
    """Lee ítems activos del namespace global y del cliente consultado."""
    namespaces = [GLOBAL_NS]
    if queried_client_id is not None:
        namespaces.append(client_ns(queried_client_id))
    items: list[dict] = []
    for ns in namespaces:
        for it in store.search(ns):
            value = dict(it.value)
            value.setdefault("_key", it.key)
            value.setdefault("_namespace", list(ns))
            items.append(value)
    # filtros obligatorios
    return [v for v in items if v.get("status") == "active" and v.get("domain") == "debt"]


def retrieve_selective(store, queried_client_id: int | None, *, query_tags=None,
                       max_n: int | None = None, max_tokens: int | None = None,
                       reference_date: str | None = None) -> list[dict]:
    max_n = max_n if max_n is not None else config.MAX_RETRIEVED_MEMORIES
    max_tokens = max_tokens if max_tokens is not None else config.MAX_MEMORY_CONTEXT_TOKENS
    candidates = _gather(store, queried_client_id)
    scored = sorted(
        candidates,
        key=lambda v: score_memory(v, queried_client_id, query_tags, reference_date),
        reverse=True,
    )
    selected: list[dict] = []
    used = 0
    for item in scored:
        if len(selected) >= max_n:
            break
        cost = estimate_tokens(item.get("content", ""))
        if used + cost > max_tokens:
            continue
        selected.append(item)
        used += cost
    return selected


def retrieve_full(store, queried_client_id: int | None) -> list[dict]:
    """Modo experimental: todas las memorias activas aplicables (F-007)."""
    return _gather(store, queried_client_id)


def save_memory(store, *, content: str, mem_type: str, scope: str, client_id: int | None,
                tags: list[str], priority: int, source_execution_id: str,
                approved_at: str | None = None) -> tuple[list, str]:
    """Persiste una memoria aprobada en el Store. Devuelve (namespace, key)."""
    key = f"MEM-{uuid.uuid4()}"
    ns = GLOBAL_NS if scope == "global" else client_ns(client_id)
    value = {
        "id": key,
        "type": mem_type,
        "scope": scope,
        "client_id": client_id,
        "domain": "debt",
        "content": content,
        "tags": tags,
        "priority": priority,
        "status": "active",
        "source_execution_id": source_execution_id,
        "approved_at": approved_at or config.DEMO_REFERENCE_DATE,
        "version": 1,
    }
    store.put(tuple(ns), key, value)
    return list(ns), key
