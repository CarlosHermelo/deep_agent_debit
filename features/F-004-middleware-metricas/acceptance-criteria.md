---
status: Approved
feature: F-004
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-004 — Criterios de aceptación

## AC-001 — Una fila por llamada

Cada llamada al modelo crea exactamente una fila en `model_calls`.

## AC-002 — Agregación

La suma de tokens de las filas coincide con el total mostrado en la UI.

## AC-003 — Tools

Cada tool genera eventos de inicio y fin con duración.

## AC-004 — Valores no informados

Si Gemini no informa cache, la UI muestra `No reportado` y la base contiene NULL.

## AC-005 — Costo opcional

Sin precios configurados, la aplicación no falla y muestra `No configurado`.

## AC-006 — Errores

Una excepción del proveedor deja:

* `executions.status=error`;
* evento `error`;
* error legible en la UI.

## AC-007 — Historial

La UI permite abrir una ejecución anterior y ver sus métricas.

## AC-008 — Secretos

Ningún evento o payload contiene `GOOGLE_API_KEY`.
