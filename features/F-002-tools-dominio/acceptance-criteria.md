---
status: Approved
feature: F-002
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-002 — Criterios de aceptación

## AC-001 — Cliente existente

**Given** cliente 1001
**When** se ejecuta `get_client(1001)`
**Then** `found=true` y devuelve sus datos.

## AC-002 — Cliente inexistente

**When** se ejecuta `get_client(9999)`
**Then** devuelve `client_not_found` sin excepción no controlada.

## AC-003 — Facturas derivadas

Para cliente 1001:

* 11001 tiene `allocated_amount=20000` y `balance=80000`;
* 11002 tiene `allocated_amount=10000` y `balance=40000`;
* ambas están vencidas en la fecha de referencia.

## AC-004 — Pago distribuido

Para pago 21001:

* `allocated_amount=30000`;
* `unallocated_amount=0`;
* existen dos asignaciones.

## AC-005 — Pago no imputado

Para cliente 1003:

* pago 23001 tiene `unallocated_amount=60000`;
* no tiene asignaciones.

## AC-006 — Planes

Para cliente 1004:

* plan 44001 es `active` por $120.000;
* plan 44002 es `defaulted` por $80.000.

## AC-007 — Reclamos

Para clientes 1002 y 1006 se devuelve al menos un reclamo `open`.

## AC-008 — Snapshot

`get_debt_snapshot(1005)` marca `has_status_inconsistency=true`.

## AC-009 — Seguridad

Ninguna tool acepta texto SQL ni concatena parámetros en sentencias.

## AC-010 — Trazabilidad

Cada invocación crea eventos de inicio y fin con nombre de tool, argumentos saneados, duración y estado.
