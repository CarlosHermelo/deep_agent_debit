---
status: Approved
feature: F-007
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-007 — Criterios de aceptación

## AC-001 — Límite de llamadas

Con límite de prueba `2`, la tercera llamada no se ejecuta y el estado es `limit_exceeded`.

## AC-002 — Tokens

Con límite de prueba bajo, la ejecución se detiene después de superar el umbral y registra motivo correcto.

## AC-003 — Timeout

Una tool simulada lenta produce `max_execution_time` sin dejar ejecución abierta.

## AC-004 — Resultado parcial

Si existe resultado parcial, se conserva y se informa como provisional.

## AC-005 — Modos

La misma consulta puede ejecutarse en `selective` y `full`.

## AC-006 — Menor contexto

Con más de tres memorias relevantes, `selective` incorpora menos tokens de memoria que `full`.

## AC-007 — Equivalencia funcional

Si las tres memorias relevantes contienen todas las reglas necesarias, ambos modos producen la misma clasificación final.

## AC-008 — Cache honesto

Cache ausente se muestra como no reportado, no como cero ahorro.

## AC-009 — Sin cache propia

Dos consultas idénticas generan dos ejecuciones y llamadas reales al modelo.
