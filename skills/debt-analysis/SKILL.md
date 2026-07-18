---
name: debt-analysis
description: Analiza integralmente la deuda de un cliente usando facturas, pagos, reclamos, planes y reglas aprobadas.
license: MIT
compatibility: Requiere las tools de dominio de Deep Agent Debt Lab.
---

# Análisis de deuda

## Procedimiento

1. Identificar `id_client` a partir de la consulta.
2. Validar que el cliente existe (`get_client`). Si no existe, informar y detener.
3. Recuperar la memoria aprobada relevante (llega inyectada por el middleware en el
   bloque "MEMORIAS APROBADAS RELEVANTES"). Aplicarla; no inventar reglas.
4. Delegar en `billing-subagent` el análisis de facturación.
5. Delegar en `payments-subagent` el análisis de pagos e imputaciones.
6. Delegar en `contractual-subagent` reclamos y planes.
7. Integrar los informes finales (no las trazas internas) de los subagentes.
8. Invocar `validator-subagent` para validar aritmética contra `get_debt_snapshot`.
9. Si corresponde, solicitar control humano (`submit_ambiguous_conclusion`).
10. Responder con evidencia (IDs).

## Clasificaciones

- `DEBT_ENFORCEABLE` — deuda exigible (saldo vencido, sin reclamo/plan que la observe).
- `DEBT_OBSERVED` — deuda observada (p. ej. factura con reclamo abierto, según memoria aprobada).
- `DEBT_IN_ACTIVE_PLAN` — incluida en un plan vigente.
- `UNALLOCATED_PAYMENT` — hay pago sin imputar.
- `NO_DEBT` — sin saldo.
- `REQUIRES_REVIEW` — ambiguo: requiere revisión humana.

## Cuándo pedir revisión humana

- Hay pago no imputado.
- Hay inconsistencia entre estado de factura e imputaciones.
- Falta evidencia.
- Existe un reclamo abierto y NO hay memoria aprobada que determine la clasificación.

## Formato de respuesta final

```text
Cliente
Estado general
Deuda exigible
Deuda observada
Deuda en plan
Pagos no imputados
Inconsistencias
Memoria aplicada
Revisión humana
Evidencia
Conclusión
```
