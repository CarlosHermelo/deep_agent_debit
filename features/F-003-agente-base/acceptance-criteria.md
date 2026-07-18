---
status: Approved
feature: F-003
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-003 — Criterios de aceptación

## AC-001 — Arranque

**When** se ejecuta `uvicorn app.main:app --reload`
**Then** la aplicación queda disponible en `http://127.0.0.1:8000`.

## AC-002 — Health

`GET /api/health` devuelve 200 cuando bases y configuración están disponibles.

## AC-003 — Consulta end-to-end

**Given** datos cargados y API key válida
**When** se consulta cliente 1001
**Then** el agente usa al menos una tool y devuelve una respuesta con evidencia.

## AC-004 — Thread

Dos mensajes con el mismo `thread_id` conservan el contexto de conversación.

## AC-005 — Nuevo thread

Dos requests sin `thread_id` generan IDs distintos.

## AC-006 — Sin subagentes

Durante F-003 no aparece la tool `task` ni se registra ningún evento `subagent_started`.

## AC-007 — UI

La consulta puede realizarse íntegramente desde el navegador.

## AC-008 — Error de modelo

Sin API key, la interfaz muestra un error comprensible y no una traza técnica.
