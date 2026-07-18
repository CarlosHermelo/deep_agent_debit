---
status: Approved
feature: F-007
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

# F-007 — Validación

## 1. Tests

```powershell
pytest tests/unit/test_limits.py -q
pytest tests/integration/test_controlled_termination.py -q
pytest tests/scenarios/test_memory_efficiency_comparison.py -q
```

## 2. Límite de llamadas

Configurar temporalmente:

```env
MAX_MODEL_CALLS_PER_EXECUTION=2
```

Ejecutar un caso que requiera más llamadas. Verificar:

```sql
SELECT status, error_code
FROM executions
ORDER BY created_at DESC LIMIT 1;
```

Resultado:

```text
limit_exceeded | max_model_calls
```

## 3. Comparación

Después de crear al menos cinco memorias relevantes:

1. ejecutar cliente 1006 en `selective`;
2. ejecutar cliente 1006 en `full`;
3. abrir comparador.

Validar:

* `selective.memory_count <= 3`;
* `selective.memory_tokens < full.memory_tokens`;
* ambos resultados funcionales equivalentes.

## 4. Cache

Si la API informa cache, verificar cálculo:

```text
cache_hit_pct = cached_input_tokens / input_tokens * 100
```

Si no informa, ambos campos deben ser NULL.

## 5. Sin memoización

Ejecutar dos veces la misma consulta y confirmar dos `id_execution` y nuevas filas en `model_calls`.
