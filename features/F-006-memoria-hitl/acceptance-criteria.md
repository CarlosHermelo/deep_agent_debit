---
status: Approved
feature: F-006
doc: acceptance-criteria
updated: 2026-06-29
approved: 2026-06-29
---

# F-006 — Criterios de aceptación

## AC-001 — Sin aprobación no hay memoria

Una candidata `pending` no aparece en el Store ni modifica futuras respuestas.

## AC-002 — Interrupt real

Al intentar `commit_memory`, la ejecución queda `interrupted` y conserva `thread_id`.

## AC-003 — Aprobación

Al aprobar:

* Store contiene una memoria activa;
* candidata queda `approved`;
* existe revisión humana;
* el run se reanuda.

## AC-004 — Rechazo

Al rechazar, no se crea ítem de memoria.

## AC-005 — Edición

Editar y aprobar persiste exactamente el texto editado.

## AC-006 — Recuperación selectiva

En modo normal se recuperan como máximo tres memorias y no se supera el presupuesto estimado.

## AC-007 — Scope

Una memoria del cliente 1002 no se aplica al 1006. Una memoria global sí.

## AC-008 — Reutilización entre threads

Una regla aprobada en un thread se aplica en otro thread nuevo.

## AC-009 — Caso 1006

Con la regla aprobada:

* deuda observada: $90.000;
* deuda exigible: $0;
* no requiere revisión por ese reclamo;
* se informa el ID de memoria utilizada.

## AC-010 — Conclusión ambigua

Cliente 1003 o 1005 produce interrupt de revisión humana.

## AC-011 — No guardar transacciones

Una consulta normal sobre saldo no crea candidata de memoria.
