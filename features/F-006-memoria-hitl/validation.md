---
status: Approved
feature: F-006
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

# F-006 — Validación

## 1. Tests

```powershell
pytest tests/unit/memory -q
pytest tests/integration/test_memory_store.py -q
pytest tests/integration/test_hitl_resume.py -q
pytest tests/scenarios/test_memory_learning_flow.py -q
```

## 2. Flujo manual completo

### Paso 1

Thread A:

```text
Analizá la deuda del cliente 1002.
```

Resultado esperado: revisión por reclamo abierto.

### Paso 2

```text
Una factura con reclamo abierto debe clasificarse como deuda observada y no como exigible.
```

Resultado esperado: candidata visible y ejecución interrumpida antes de persistir.

### Paso 3

Aprobar desde UI.

Verificar:

```sql
SELECT status, store_key
FROM memory_candidates
ORDER BY created_at DESC LIMIT 1;
```

Resultado: `approved` y key no nula.

### Paso 4

Thread B nuevo:

```text
Analizá la deuda del cliente 1006.
```

Resultado esperado:

```text
Deuda observada: 90000
Deuda exigible: 0
Memoria aplicada: MEM-...
```

## 3. Verificación de checkpoint

Antes de aprobar, reiniciar FastAPI. Luego aprobar. La ejecución debe poder reanudarse usando el estado persistido.

## 4. Scope

Crear una memoria de alcance cliente para 1002 y comprobar que no aparece en eventos de 1006.

## 5. Presupuesto

Crear cinco memorias aprobadas relevantes y verificar que en modo `selective` se cargan máximo tres.
