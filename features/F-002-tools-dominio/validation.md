---
status: Approved
feature: F-002
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

# F-002 — Validación

## 1. Tests

```powershell
pytest tests/unit/tools -q
pytest tests/integration/test_domain_tools.py -q
```

## 2. Casos mínimos

```python
assert get_client(1001).found is True
assert get_client(9999).error_code == "client_not_found"
```

```python
invoices = get_invoices(1001, "2026-06-29")
assert sum(x.balance for x in invoices.items) == 120000
```

```python
payments = get_payments(1003)
assert payments.items[0].unallocated_amount == 60000
```

```python
snapshot = get_debt_snapshot(1005, "2026-06-29")
assert snapshot.flags.has_status_inconsistency is True
```

## 3. Revisión de SQL

Buscar patrones prohibidos:

```powershell
rg "execute\(f|execute\(.*\+|SELECT.*\{" app/repositories app/tools
```

Resultado esperado: sin SQL construido con interpolación de entrada.

## 4. Trazabilidad

Ejecutar una tool con un `id_execution` de prueba y verificar:

```sql
SELECT event_type, component
FROM execution_events
WHERE id_execution = '<test-id>'
ORDER BY id_event;
```

Debe incluir `tool_started` y `tool_completed`.
