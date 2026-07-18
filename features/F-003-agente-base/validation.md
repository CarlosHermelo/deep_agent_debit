---
status: Approved
feature: F-003
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

# F-003 — Validación

## 1. Ejecución

```powershell
uvicorn app.main:app --reload
```

## 2. Health

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

## 3. Chat

```powershell
$body = @{
  message = "Analizá la deuda del cliente 1001"
  thread_id = $null
  memory_mode = "selective"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/chat `
  -ContentType "application/json" `
  -Body $body
```

Verificar:

* `execution_id` presente;
* `thread_id` presente;
* `status=completed`;
* respuesta no vacía;
* IDs 11001 y 11002 como evidencia o referencia.

## 4. Tests

```powershell
pytest tests/integration/test_api_chat_base.py -q
pytest tests/integration/test_thread_persistence.py -q
```

## 5. Validación de ausencia de subagentes

```sql
SELECT COUNT(*) FROM execution_events
WHERE event_type = 'subagent_started';
```

Resultado esperado en esta fase: `0`.
