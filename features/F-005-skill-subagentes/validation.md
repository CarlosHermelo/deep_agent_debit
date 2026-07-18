---
status: Approved
feature: F-005
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

# F-005 — Validación

## 1. Tests

```powershell
pytest tests/unit/test_skill_metadata.py -q
pytest tests/unit/test_subagent_schemas.py -q
pytest tests/integration/test_skill_activation.py -q
pytest tests/integration/test_subagent_delegation.py -q
```

## 2. Consulta de deuda

Enviar:

```text
Analizá la deuda del cliente 1001.
```

Verificar eventos:

```sql
SELECT event_type, component
FROM execution_events
WHERE id_execution = '<id>'
ORDER BY id_event;
```

Debe contener `skill_loaded` y los cuatro subagentes.

## 3. Consulta no relacionada

Enviar:

```text
¿La aplicación está funcionando?
```

No debe aparecer `skill_loaded` para `debt-analysis`.

## 4. Resultado

Verificar que la respuesta incluya:

```text
Deuda exigible: 120000
Evidencia: 11001, 11002, 21001
```

## 5. Contexto

Inspeccionar el payload del supervisor y confirmar que no contiene todos los outputs crudos de tools de cada subagente.
