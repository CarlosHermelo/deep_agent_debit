---
status: Approved
feature: F-005
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-005 — Criterios de aceptación

## AC-001 — Descubrimiento

Al iniciar el agente, se registra la metadata de `debt-analysis` sin cargar todo el archivo.

## AC-002 — Activación

Una consulta de deuda carga la skill y registra `skill_loaded`.

## AC-003 — No activación

La consulta `¿Cuál es el estado del servicio?` no carga `debt-analysis`.

## AC-004 — Delegación

La consulta de cliente 1001 invoca al menos:

* billing-subagent;
* payments-subagent;
* contractual-subagent;
* validator-subagent.

## AC-005 — Tools mínimas

Cada subagente solo dispone de las tools definidas para su dominio.

## AC-006 — Salida válida

Todas las respuestas de subagentes validan contra el schema.

## AC-007 — Aislamiento

El supervisor recibe informes finales, no la secuencia completa de tool calls de cada subagente.

## AC-008 — Resultado funcional

Para cliente 1001 la conclusión final informa $120.000 exigibles.

## AC-009 — Panel

La UI muestra skill y subagentes usados con estado y duración.
