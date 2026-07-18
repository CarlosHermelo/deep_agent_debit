---
status: Approved
feature: F-005
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

# F-005 — Skill y subagentes

## 1. Propósito

Demostrar procedimiento reutilizable, delegación especializada y aislamiento de contexto.

## 2. Skill

Ruta:

```text
skills/debt-analysis/SKILL.md
```

Frontmatter:

```yaml
---
name: debt-analysis
description: Analiza integralmente la deuda de un cliente usando facturas, pagos, reclamos, planes y reglas aprobadas.
license: MIT
compatibility: Requiere las tools de dominio de Deep Agent Debt Lab.
---
```

## 3. Contenido obligatorio de `SKILL.md`

### Procedimiento

1. Identificar `id_client`.
2. Validar cliente.
3. Recuperar memoria relevante.
4. Delegar facturación.
5. Delegar pagos.
6. Delegar situación contractual.
7. Integrar resultados.
8. Invocar validador.
9. Solicitar HITL si corresponde.
10. Responder con evidencia.

### Clasificaciones

```text
DEBT_ENFORCEABLE
DEBT_OBSERVED
DEBT_IN_ACTIVE_PLAN
UNALLOCATED_PAYMENT
NO_DEBT
REQUIRES_REVIEW
```

### Formato final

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

## 4. Carga progresiva

* Al inicio solo nombre y descripción.
* El contenido completo se lee cuando la consulta trata sobre deuda.
* Registrar `skill_discovered` y `skill_loaded`.

## 5. Subagentes síncronos

Desactivar el subagente general por defecto y registrar cuatro subagentes personalizados.

### 5.1 `billing-subagent`

Tools:

```text
get_client
get_invoices
```

Responsabilidad:

* saldos por factura;
* vencimientos;
* inconsistencias de estado;
* evidencia de facturas.

### 5.2 `payments-subagent`

Tools:

```text
get_payments
```

Responsabilidad:

* pagos asignados;
* pagos no asignados;
* imputaciones parciales;
* evidencia de pagos.

### 5.3 `contractual-subagent`

Tools:

```text
get_claims
get_payment_plans
```

Responsabilidad:

* reclamos abiertos;
* planes activos;
* planes incumplidos;
* efectos contractuales observables.

### 5.4 `validator-subagent`

Sin acceso directo a todas las tools salvo `get_debt_snapshot`.

Responsabilidad:

* validar aritmética;
* comparar resúmenes con snapshot;
* detectar contradicciones;
* decidir si requiere revisión.

## 6. Salida estructurada

Cada subagente debe producir:

```json
{
  "status": "ok | warning | error",
  "summary": "...",
  "amounts": {},
  "evidence": ["invoice:11001"],
  "warnings": [],
  "requires_human_review": false
}
```

Validar con Pydantic antes de entregar al supervisor.

## 7. Prompt de supervisor

Debe ordenar:

* delegar solo tareas relevantes;
* no repetir consultas ya resueltas;
* no incorporar trazas internas completas;
* usar el informe final de cada subagente;
* llamar al validador al final.

## 8. Métricas

Registrar por subagente:

* inicio/fin;
* latencia;
* llamadas al modelo;
* tokens;
* resultado resumido.
