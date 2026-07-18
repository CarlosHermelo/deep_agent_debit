---
status: Approved
feature: F-006
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

# F-006 — Memoria selectiva y control humano

## 1. Propósito

Demostrar aprendizaje aprobado por una persona y reutilización entre threads sin cargar toda la memoria.

## 2. Persistencia

Aplicar exactamente `00-memory-storage.md`.

* candidatas y auditoría: `app.db`;
* memoria aprobada: LangGraph Store en `memory_store.db`;
* estado de interrupción: checkpointer en `checkpoints.db`.

## 3. Política estable de memoria

Crear:

```text
memory/AGENTS.md
```

Contenido breve:

* no inventar memoria;
* solo proponer memoria ante corrección explícita o preferencia estable;
* no guardar datos transaccionales del cliente;
* toda memoria compartida requiere aprobación humana;
* informar qué memoria fue aplicada.

Esta política puede pasarse por `memory=` porque es estable y pequeña.

## 4. `SelectiveMemoryMiddleware`

Antes de cada llamada relevante del supervisor:

1. determinar dominio y cliente;
2. leer Store global y del cliente;
3. filtrar `status=active`;
4. calcular puntaje formal;
5. aplicar máximo 3 y 1200 tokens estimados;
6. inyectar bloque `MEMORIAS APROBADAS RELEVANTES`;
7. registrar evento `memory_retrieved` por memoria.

No inyectar memoria en subagentes que no la necesitan. El supervisor debe transferir al subagente solo la regla relevante.

## 5. Modo completo

Cuando request indique `memory_mode=full`, cargar todas las memorias activas aplicables, únicamente para comparación de F-007.

## 6. Generación de candidata

El agente solo propone memoria cuando:

* el operador corrige explícitamente una regla;
* el operador expresa una preferencia estable;
* el operador usa frases como `recordá`, `a partir de ahora`, `esto debe clasificarse`.

No propone memoria por:

* una consulta normal;
* un saldo particular;
* una respuesta del agente no confirmada.

Tool propuesta:

```python
propose_memory(
  type: str,
  scope: str,
  client_id: int | None,
  content: str,
  tags: list[str],
  priority: int,
  reason: str
) -> MemoryCandidate
```

Esta tool registra la candidata pero no activa memoria.

## 7. Tool sensible `commit_memory`

```python
commit_memory(candidate_id: str, final_content: str) -> MemoryCommitResult
```

Debe estar configurada con interrupt HITL.

Decisiones permitidas:

```text
approve
edit
reject
```

Aprobación:

* guardar ítem en Store;
* actualizar candidata;
* registrar revisión;
* registrar `memory_saved`.

Rechazo:

* no escribir Store;
* estado `rejected`;
* registrar revisión.

Edición:

* persistir texto editado;
* estado `edited_and_approved`.

## 8. Conclusiones ambiguas

Tool sensible:

```python
submit_ambiguous_conclusion(
  id_client: int,
  provisional_conclusion: str,
  evidence: list[str],
  reason: str
) -> ReviewResult
```

Configurar con interrupt.

Se utiliza cuando:

* hay pago no imputado;
* hay inconsistencia de estado;
* falta evidencia;
* existe reclamo abierto y no hay memoria aprobada que determine clasificación.

## 9. Reanudación

Endpoint:

```text
POST /api/executions/{id_execution}/resume
```

Entrada:

```json
{
  "decision": "approve | reject | edit",
  "edited_payload": null
}
```

Debe usar el mismo `thread_id` y reanudar el checkpoint, no iniciar un nuevo run desde cero.

## 10. UI

Tarjeta de memoria candidata:

* tipo;
* alcance;
* contenido;
* motivo;
* tags;
* botones Aprobar, Rechazar, Editar y aprobar.

Tarjeta de conclusión:

* banner amarillo;
* conclusión provisional;
* evidencia;
* motivo;
* Confirmar, Corregir, Rechazar.

## 11. Escenario de aprendizaje

1. Consultar cliente 1002 sin memoria.
2. Recibir revisión por reclamo abierto.
3. Operador indica: `Una factura con reclamo abierto debe clasificarse como deuda observada y no como exigible.`
4. Agente propone memoria global.
5. Operador aprueba.
6. Abrir thread nuevo.
7. Consultar cliente 1006.
8. La memoria se recupera y se aplica.
