---
status: Approved
feature: F-008
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-008 — Criterios de aceptación

## AC-001 — Instalación limpia

En Windows 11 con Python 3.11+, los comandos del README levantan la aplicación.

## AC-002 — Sin Docker

No se requiere Docker, WSL, GPU ni Ollama.

## AC-003 — Tests sin costo

`pytest -m "not live"` no realiza llamadas externas.

## AC-004 — Suite

Todos los tests no live pasan.

## AC-005 — Escenarios

Los seis escenarios E2E producen resultados esperados.

## AC-006 — Memoria entre threads

El test E2E demuestra aprobación y reutilización en un thread nuevo.

## AC-007 — HITL tras reinicio

Una ejecución interrumpida puede reanudarse después de reiniciar la app.

## AC-008 — README

Una persona puede seguirlo sin consultar documentación adicional del proyecto.

## AC-009 — Repositorio limpio

No se versionan `.env`, bases generadas, caches ni secretos.

## AC-010 — Licencia

Existe `LICENSE` MIT.
