---
status: Approved
feature: F-001
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-001 — Criterios de aceptación

## AC-001 — Inicialización

**Given** una carpeta `data/` vacía
**When** se ejecuta `python -m app.db.init_db`
**Then** se crean `app.db`, `checkpoints.db` y `memory_store.db` sin errores.

## AC-002 — Idempotencia de esquema

**Given** las bases ya inicializadas
**When** se vuelve a ejecutar la inicialización
**Then** no se pierden datos ni aparecen errores por objetos existentes.

## AC-003 — Seed idempotente

**Given** `app.db` inicializada
**When** se ejecuta dos veces `python -m app.db.seed`
**Then** existen exactamente seis clientes y no hay duplicados.

## AC-004 — Integridad referencial

**Given** foreign keys activas
**When** se intenta insertar una factura para un cliente inexistente
**Then** SQLite rechaza la operación.

## AC-005 — Reglas de imputación

**Given** un pago de $30.000
**When** se intenta imputar $31.000 acumulados
**Then** el servicio rechaza la operación con código `allocation_exceeds_payment`.

## AC-006 — Resultados del seed

Después de cargar el seed:

* cliente 1001 tiene saldo exigible calculado de $120.000;
* cliente 1003 tiene $60.000 no imputados;
* cliente 1004 tiene $120.000 en plan activo y $80.000 en plan incumplido;
* cliente 1005 tiene saldo calculado cero y estado inconsistente;
* clientes 1002 y 1006 tienen reclamos abiertos.

## AC-007 — Checkpointer

**Given** un `thread_id`
**When** se guarda y recupera un checkpoint de prueba
**Then** el estado recuperado coincide con el estado guardado.

## AC-008 — Store

**Given** un namespace de prueba
**When** se escribe y lee un ítem en el Store
**Then** el contenido persiste después de cerrar y reabrir la conexión.

## AC-009 — Fecha determinista

**Given** `DEMO_REFERENCE_DATE=2026-06-29`
**When** se calculan vencimientos
**Then** los resultados no dependen de la fecha real de ejecución.
