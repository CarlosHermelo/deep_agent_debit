---
status: Approved
doc: data-model
updated: 2026-06-29
approved: 2026-06-29
---

# Modelo de datos

Toda la persistencia funcional vive en **SQLite** (creada desde cero, cargada por un script de
**seed idempotente**, sin migración de ningún sistema existente). El estado técnico del flujo
agéntico interrumpido vive aparte, en el **checkpointer SQLite de LangGraph** (ver ADR-007).

El modelo se organiza en tres zonas:

1. **Dominio** — el negocio simulado de deuda.
2. **Memoria** — memoria selectiva del agente (HITL).
3. **Plataforma / traza** — ejecuciones, métricas y eventos.

---

## 1. Zona de dominio

### Diagrama de entidades (textual)

```
Cliente 1───N Factura 1───N Reclamo
   │             │
   │             │ N
   │             │
   │        ImputacionPago ──N─── 1 Pago
   │             │ (N)
   │             │
   │ 1           │ 1
   ├───N Pago────┘
   │
   └───N PlanDePago 1───N PlanFactura N───1 Factura
```

- Un **Cliente** tiene muchas **Facturas** y realiza muchos **Pagos**.
- Una **Factura** puede recibir varios **Pagos** y tener varios **Reclamos**.
- La relación Pago↔Factura es **N–M** y se materializa en **ImputacionPago** (ADR-005).
- Un **Cliente** puede tener varios **PlanDePago**; un plan incluye varias **Facturas** vía
  **PlanFactura** (N–M).

### Cliente
| Campo | Notas |
|-------|-------|
| `id_cliente` | PK |
| `nombre` | |
| `documento` | CUIT/DNI ficticio |
| `email` | |
| `creado_en` | |

### Factura
| Campo | Notas |
|-------|-------|
| `id_factura` | PK |
| `id_cliente` | FK → Cliente |
| `numero` | |
| `fecha_emision` | |
| `fecha_vencimiento` | |
| `importe_total` | |
| `estado` | `pendiente` · `parcialmente_pagada` · `pagada` · `anulada` |
| `creada_en` | |

> **Saldo pendiente NO se almacena**: se calcula como `importe_total − Σ importe_imputado`.
> Situaciones **derivadas** (no son columna de estado, ver ADR-004): `vencida`, `en_reclamo`,
> `en_plan_pago`.

### Pago
| Campo | Notas |
|-------|-------|
| `id_pago` | PK |
| `id_cliente` | FK → Cliente |
| `fecha_pago` | |
| `importe` | |
| `medio` | `transferencia` · `efectivo` · `tarjeta` · `otro` |
| `estado` | `no_imputado` · `parcialmente_imputado` · `imputado` · `anulado` (derivable de imputaciones) |
| `referencia` | |
| `creado_en` | |

### ImputacionPago (asociativa, ADR-005)
| Campo | Notas |
|-------|-------|
| `id_imputacion` | PK |
| `id_pago` | FK → Pago |
| `id_factura` | FK → Factura |
| `importe_imputado` | |
| `fecha_imputacion` | |
| `creada_en` | |

### Reclamo
| Campo | Notas |
|-------|-------|
| `id_reclamo` | PK |
| `id_factura` | FK → Factura |
| `motivo` | |
| `estado` | `abierto` · `en_proceso` · `resuelto` · `rechazado` |
| `fecha_apertura` | |
| `fecha_cierre` | nullable |
| `resolucion` | |
| `creado_en` | |

### PlanDePago
| Campo | Notas |
|-------|-------|
| `id_plan` | PK |
| `id_cliente` | FK → Cliente |
| `fecha_inicio` | |
| `cantidad_cuotas` | |
| `importe_cuota` | |
| `importe_total` | |
| `estado` | `vigente` · `cumplido` · `incumplido` · `cancelado` |
| `creado_en` | |

### PlanFactura (asociativa)
| Campo | Notas |
|-------|-------|
| `id_plan` | FK → PlanDePago |
| `id_factura` | FK → Factura |
| `importe_incluido` | |

### Reglas de negocio del dominio
- `Σ importe_imputado` de un **pago** ≤ `importe` del pago.
- `Σ importe_imputado` aplicado a una **factura** ≤ `importe_total` de la factura.
- **Saldo de factura** = `importe_total − Σ importe_imputado` (calculado, nunca almacenado).
- Estado de **pago** derivado de sus imputaciones.
- Situaciones de **factura** (`vencida` / `en_reclamo` / `en_plan_pago`) derivadas, no almacenadas.

---

## 2. Zona de memoria (ADR-006)

### memorias
| Campo | Notas |
|-------|-------|
| `id_memoria` | PK |
| `tipo` | `regla_procedural` · `preferencia_operador` · `correccion_humana` · `contexto_cliente` |
| `alcance` | `global` · `cliente` |
| `id_cliente` | nullable; **obligatorio solo si** `alcance = cliente` |
| `contenido` | texto de la memoria |
| `estado` | `candidata` · `aprobada` · `rechazada` · `inactiva` |
| `ejecucion_origen` | FK → ejecuciones |
| `motivo` | por qué se propuso |
| `tags` | palabras clave para recuperación |
| `prioridad` | nivel de relevancia |
| `creada_en` | |
| `revisada_en` | fecha de aprobación/rechazo |
| `revisada_por` | operador que decidió |

- **Memoria ≠ datos de dominio:** no se guardan saldos/facturas/pagos/reclamos como memoria;
  esos datos se consultan siempre desde la zona de dominio (**fuente de verdad**).
- **Recuperación selectiva (sin embeddings):** filtrado por alcance, tipo, tags, `estado=aprobada`,
  prioridad, coincidencia de palabras clave y recencia. Un middleware calcula una **relevancia
  simple** y carga **máximo 3 memorias** dentro del presupuesto de tokens.
- **Modo experimental** (no normal): cargar todas las memorias aprobadas para comparar eficiencia
  selectiva vs. carga completa.

---

## 3. Zona de plataforma / traza (ADR-007)

### ejecuciones
| Campo | Notas |
|-------|-------|
| `id_ejecucion` | PK |
| `thread_id` | referencia al estado persistido por LangGraph |
| `id_cliente` | cliente consultado (FK → Cliente, nullable) |
| `consulta` | |
| `respuesta` | |
| `estado` | `en_ejecucion` · `interrumpida` · `pendiente_revision` · `completada` · `limite_excedido` · `error` · `cancelada` |
| `requiere_revision_humana` | |
| `creada_en` | |
| `finalizada_en` | |
| `error` | |
| `motivo_interrupcion` | |

### metricas_tokens — **una fila por llamada al modelo**
| Campo | Notas |
|-------|-------|
| `id_metrica` | PK |
| `id_ejecucion` | FK → ejecuciones |
| `numero_llamada` | orden de la llamada dentro de la ejecución |
| `componente_tipo` | `supervisor` · `subagente` · `memoria` · `validador` · `compactacion` |
| `componente_nombre` | nombre concreto del componente |
| `modelo` | |
| `tokens_entrada` | |
| `tokens_salida` | |
| `tokens_totales` | |
| `tokens_cache` | `no_reportado` si el proveedor no lo informa |
| `cache_hit_pct` | |
| `latencia_ms` | |
| `costo_estimado` | solo si hay precios configurados |
| `creada_en` | |

> Los **totales por ejecución** se obtienen por **agregación** de estas filas (sin duplicar info).

### eventos_ejecucion
| Campo | Notas |
|-------|-------|
| `id_evento` | PK |
| `id_ejecucion` | FK → ejecuciones |
| `tipo_evento` | ver lista |
| `componente` | |
| `payload_json` | detalle en JSON |
| `creada_en` | |

Tipos de evento: `skill_cargada`, `subagente_iniciado`, `subagente_finalizado`, `tool_iniciada`,
`tool_finalizada`, `memoria_recuperada`, `memoria_candidata`, `interrupcion`, `reanudacion`,
`revision_humana`, `limite_excedido`, `error`.

### Persistencia y reanudación (HITL bloqueante)
- Estado interno del agente → **checkpointer SQLite de LangGraph** (no se serializa a mano).
- `ejecuciones` guarda solo: `thread_id`, estado funcional, motivo de interrupción, referencia de
  negocio y resultado final.
- Flujo al aprobar/rechazar/corregir: FastAPI localiza `thread_id` → envía la decisión al interrupt
  pendiente → LangGraph recupera el checkpoint → la ejecución continúa desde el punto de pausa →
  se registra evento `reanudacion`.
- Separación: **SQLite funcional** (dominio, memoria, métricas, eventos, revisiones) vs.
  **checkpointer LangGraph** (estado técnico del flujo interrumpido).

---

## 4. Seed / dataset de demostración

- **Sin migración.** Base creada desde cero por un **script de seed repetible e idempotente**
  (puede re-ejecutarse sin duplicar datos).
- Diseñado deliberadamente para **activar los comportamientos a demostrar**:
  - cliente con **deuda vencida simple**;
  - factura con **reclamo abierto**;
  - **pago sin imputar**;
  - **pago parcialmente imputado**;
  - **pago distribuido entre dos facturas**;
  - **factura parcialmente pagada**;
  - **plan de pago vigente**;
  - **plan incumplido**;
  - **datos contradictorios** que requieran **control humano**;
  - **dos clientes con situaciones similares** para probar que una memoria global aprendida con uno
    se reutiliza con el otro.

---

## Decisiones relacionadas
- **ADR-004** — Estados almacenados vs. situaciones derivadas (Factura).
- **ADR-005** — Imputación de pagos N–M vía `ImputacionPago`.
- **ADR-006** — Memoria selectiva sin embeddings (filtrado simple).
- **ADR-007** — Reanudación HITL vía checkpointer SQLite de LangGraph.
