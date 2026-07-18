---
status: Draft
doc: decisions
updated: 2026-06-29
---

# Decisiones de arquitectura (ADRs)

_(Se registran a medida que se toman durante la entrevista.)_

## ADR-001 — Framework de orquestación agéntica: `deepagents` (LangChain)

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** El proyecto es una demo de referencia cuyo objetivo es mostrar el uso real de
  Deep Agents en un caso de negocio concreto (análisis de deuda).
- **Opciones evaluadas:**
  - Paquete oficial `deepagents` de LangChain (con `create_deep_agent`).
  - LangGraph directo (construyendo el grafo a mano).
  - Framework agéntico alternativo (CrewAI, AutoGen, etc.).
  - Framework propio sobre el SDK de un proveedor.
- **Decisión:** Usar **`deepagents`** en **Python**, creando el agente principal con
  `create_deep_agent` y aprovechando las capacidades incorporadas: tools, skills, memoria,
  subagentes, gestión de contexto, compactación y human-in-the-loop. `deepagents` usa LangChain
  como base y LangGraph como runtime de ejecución durable, pero **no** se usará LangGraph
  directamente ni se construirá un framework propio.
- **Consecuencias:**
  - El diseño queda acoplado a las abstracciones y convenciones de `deepagents`/LangChain/LangGraph.
  - La demo refleja el uso idiomático del framework (objetivo didáctico), a costa de menor control
    de bajo nivel sobre el grafo de ejecución.

## ADR-002 — Un único modelo LLM para todas las tareas

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** El sistema invoca el LLM en varios puntos (agente principal, subagentes, síntesis
  final, generación de memorias candidatas, validación de resultados, compactación/resumen).
- **Opciones evaluadas:**
  - Un único modelo para todas las tareas.
  - Modelos diferenciados por tarea (ej. Flash para orquestación/subagentes, Pro para razonamiento).
- **Decisión:** Usar **un único modelo** para todas las tareas en el MVP. Identificador para
  Deep Agents: `google_genai:gemini-3.5-flash` (configurado vía `.env`:
  `MODEL_PROVIDER=google_genai`, `MODEL_NAME=gemini-3.5-flash`). La arquitectura permite cambiar
  el modelo por env vars, pero **no** implementa selección dinámica ni modelos distintos por tarea.
- **Consecuencias:**
  - MVP más simple.
  - Las mediciones de tokens, caching, memoria selectiva y delegación a subagentes quedan
    comparables entre sí (mismo modelo en todos los puntos).
  - Si en el futuro se quiere diferenciar por tarea, requerirá ampliar la capa de configuración.
  - Pendiente: confirmar el ID exacto del modelo (ver A-001).

## ADR-003 — Solo caching del proveedor; sin caché propia de respuestas

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** El objetivo de la demo es observar el comportamiento real del agente (skills,
  subagentes, memoria, tools, consumo de tokens) en cada ejecución.
- **Opciones evaluadas:**
  - Solo medir/mostrar el caching que informe el proveedor (Gemini context caching).
  - Implementar además una caché propia a nivel app (memoizar respuestas completas).
- **Decisión:** Usar **únicamente el caching del proveedor**. No se implementa caché propia de
  respuestas. Una consulta idéntica vuelve a ejecutar el agente.
- **Consecuencias:**
  - El comportamiento del agente queda siempre visible y los resultados nunca quedan
    desactualizados respecto de datos/memoria.
  - Cuando Gemini no informe tokens cacheados, el valor se muestra como `no_reportado` y **no**
    se estima ni inventa.

## ADR-004 — Estados almacenados vs. situaciones derivadas (Factura)

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** Una factura puede estar simultáneamente vencida, parcialmente pagada y en reclamo.
  Forzar un único estado principal genera contradicciones.
- **Decisión:** Almacenar solo estados **mutuamente excluyentes** y **calcular** el resto en tiempo
  de análisis.
  - Factura — estados **almacenados**: `pendiente`, `parcialmente_pagada`, `pagada`, `anulada`.
  - Factura — situaciones **derivadas** (no almacenadas como estado principal):
    - `vencida`: fecha de vencimiento pasada **y** saldo pendiente > 0.
    - `en_reclamo`: existe un reclamo `abierto` o `en_proceso`.
    - `en_plan_pago`: relación `PlanFactura` con un plan `vigente`.
- **Consecuencias:**
  - Sin estados incompatibles; el análisis del agente combina estado + derivaciones.
  - La lógica de derivación vive en el código/tools, no en la columna de estado.

## ADR-005 — Imputación de pagos N–M vía `ImputacionPago`

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** Un pago puede distribuirse entre varias facturas y una factura puede recibir
  varios pagos. Se requiere demostrar pagos no imputados, parciales y distribuidos.
- **Opciones evaluadas:** FK simple Pago→Factura (un pago a una sola factura) vs. tabla asociativa N–M.
- **Decisión:** Tabla asociativa **`ImputacionPago`** (`id_imputacion`, `id_pago`, `id_factura`,
  `importe_imputado`, `fecha_imputacion`).
- **Consecuencias / reglas:**
  - Un pago tiene 0..N imputaciones; una factura tiene 0..N imputaciones.
  - La suma de imputaciones de un pago **no puede superar** el importe del pago.
  - La suma aplicada a una factura **no puede superar** su importe total.
  - El estado del pago (`no_imputado` / `parcialmente_imputado` / `imputado`) se deriva de sus imputaciones.

## ADR-006 — Memoria selectiva sin embeddings (filtrado simple)

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** El ciclo a demostrar es: corrección → memoria candidata → aprobación humana →
  persistencia → recuperación selectiva → aplicación futura. No se requiere búsqueda semántica
  para demostrarlo.
- **Opciones evaluadas:** embeddings + base/índice vectorial (sqlite-vec u otra) vs. filtrado
  simple sin vectores.
- **Decisión:** **Sin embeddings ni base vectorial** en el MVP. La recuperación selectiva usa
  filtrado: alcance (global/cliente), tipo, tags, estado `aprobada`, prioridad, coincidencia de
  palabras clave y recencia. Un middleware calcula una **relevancia simple** y carga **máximo 3
  memorias** dentro del presupuesto de tokens configurado.
- **Reglas y alcance:**
  - Memorias **globales** (reglas aplicables a todos los clientes; caso demostrativo principal) y
    memorias de **cliente** (excepción/contexto válido para un cliente puntual).
  - **No** se guardan como memoria saldos/facturas/pagos/reclamos: esos datos son de dominio y se
    consultan siempre desde SQLite como **fuente de verdad**.
  - Modo **experimental** opcional: cargar todas las memorias aprobadas (carga completa) para
    comparar eficiencia vs. selectiva. NO es el comportamiento normal del agente.
- **Consecuencias:** menos infraestructura; recuperación explicable y medible; si en el futuro se
  quiere semántica, habrá que incorporar embeddings + índice.

## ADR-007 — Reanudación HITL vía checkpointer SQLite de LangGraph

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Contexto:** El HITL es bloqueante y la ejecución debe reanudarse desde el punto exacto de
  interrupción tras la decisión humana.
- **Opciones evaluadas:** checkpointer SQLite de LangGraph vs. serialización manual del estado del
  grafo en una columna de `ejecuciones`.
- **Decisión:** Usar el **checkpointer SQLite de LangGraph** para el estado interno del agente.
  `ejecuciones` guarda solo: `thread_id`, estado funcional, motivo de interrupción, referencia de
  negocio y resultado final. No se serializa el grafo a mano.
- **Flujo de reanudación:** (1) FastAPI localiza la ejecución y su `thread_id`; (2) envía la
  decisión al interrupt pendiente; (3) LangGraph recupera el checkpoint; (4) la ejecución continúa
  desde donde se pausó; (5) se registra un evento `reanudacion`.
- **Separación de responsabilidades:**
  - **SQLite funcional:** dominio, métricas, eventos y revisiones.
  - **Checkpointer de LangGraph:** estado técnico del flujo agéntico interrumpido.
- **Decisión asociada — granularidad de métricas:** `metricas_tokens` tiene **una fila por llamada
  al modelo** (no por ejecución). Los totales se obtienen por agregación.

## ADR-008 — Corrección del almacenamiento de memoria (supersede parte de ADR-006 y data-model §2)

- **Fecha:** 2026-06-29
- **Estado:** Aceptada
- **Origen:** Documento `especificaciones_todas.md` → `00-memory-storage.md` (provisto por el usuario
  como fuente de verdad de la Etapa 2). Materializado en `features/00-memory-storage.md`.
- **Contexto:** El diseño anterior (una sola tabla `memorias` en SQLite) mezclaba memoria de largo
  plazo, estado de ejecución y archivos de Deep Agents, generando dos fuentes de verdad.
- **Decisión:** Separar tres responsabilidades en tres bases SQLite:
  - `data/app.db` — dominio, auditoría, métricas, decisiones humanas y **`memory_candidates`**
    (workflow/auditoría de propuestas; NO es memoria activa).
  - `data/checkpoints.db` — checkpointer SQLite de LangGraph (estado técnico / reanudación HITL).
  - `data/memory_store.db` — **Store SQLite de LangGraph** = fuente de verdad de la memoria de
    largo plazo **aprobada**, recuperable entre threads (namespaces global / por cliente).
  - Recuperación selectiva sin embeddings, vía `SelectiveMemoryMiddleware` (máx 3, máx 1200 tokens
    estimados con `ceil(chars/4)`), con un puntaje formal definido en el documento.
- **Qué supersede:**
  - **ADR-006** y **`data-model.md` §2**: la tabla única `memorias` queda reemplazada por
    `memory_candidates` (app.db) + Store de LangGraph (memory_store.db). El principio de
    "memoria selectiva sin embeddings / máx 3 / memoria ≠ datos de dominio" se mantiene.
  - Nomenclatura de tablas de dominio/plataforma ahora en **inglés** (`clients`, `invoices`,
    `payments`, `payment_allocations`, `claims`, `payment_plans`, `plan_invoices`, `executions`,
    `model_calls`, `execution_events`, `human_reviews`).
- **Pendiente de reconciliación:** `data-model.md` (Approved) debería actualizarse para reflejar
  esta corrección, o anexar un puntero a ADR-008 / `features/00-memory-storage.md`. Requiere
  aprobación del usuario por tratarse de un documento fundacional aprobado.
- **Consecuencias:** una fuente de verdad por responsabilidad; el código usa primitivas nativas de
  LangGraph (Store + checkpointer) en vez de tablas propias para memoria/estado.
