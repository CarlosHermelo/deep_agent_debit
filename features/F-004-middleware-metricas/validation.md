---
status: Approved
feature: F-004
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

# F-004 — Validación

## 1. Tests

```powershell
pytest tests/unit/middleware -q
pytest tests/integration/test_metrics_persistence.py -q
pytest tests/integration/test_execution_history_api.py -q
```

## 2. Ejecución manual

Realizar una consulta y luego:

```sql
SELECT * FROM executions ORDER BY created_at DESC LIMIT 1;
SELECT * FROM model_calls WHERE id_execution = '<id>';
SELECT * FROM execution_events WHERE id_execution = '<id>' ORDER BY id_event;
```

## 3. Agregación

```sql
SELECT
  SUM(input_tokens),
  SUM(output_tokens),
  SUM(total_tokens),
  SUM(cached_input_tokens)
FROM model_calls
WHERE id_execution = '<id>';
```

Comparar con la UI.

## 4. Cache ausente

Mockear una respuesta sin usage metadata y verificar que no se complete con cero artificial.

## 5. Seguridad

```powershell
rg "AIza|GOOGLE_API_KEY|api_key" data logs
```

Resultado: sin secretos persistidos.
