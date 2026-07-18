---
status: Draft
doc: state
updated: 2026-06-29
---

# STATE — Estado global de la sesión

- **etapa:** 3 — Construcción
- **fase:** F-001 CONSTRUIDA y verificada (18/18 tests OK). Próxima: F-002.
- **último documento generado:** código F-001 (app/db/, app/config.py, tests/) + soporte de repo
- **próxima acción:** construir F-002 (tools de dominio) o instalar deps y probar F-003.
  Pendiente menor: reconciliar data-model.md §2 con ADR-008 si se desea consistencia formal.

## Etapa 3 — Construcción: COMPLETA ✅ (F-001..F-008) — 2026-06-29
- **50/50 tests OK** (`pytest -m "not live"`). App levanta con `uvicorn app.main:app`.
- **F-001 Datos:** app/db/{schema.sql,init_db,seed,reset_db,allocations}; 3 bases; seed idempotente.
- **F-002 Tools:** app/repositories/domain_repo, app/tools/domain_tools (6 tools, saldos derivados).
- **F-003 Agente+API+UI:** app/agent/factory (create_deep_agent), app/main (FastAPI), app/static
  (UI 2 columnas). /api/health verificado; chat sin key → 503; UI servida.
- **F-004 Middleware/métricas:** instrumentation (ModelMetrics/ToolTrace), audit_repo, cost,
  endpoints /api/executions. Una fila por llamada; totales por agregación; sin secretos.
- **F-005 Skill+subagentes:** skills/debt-analysis/SKILL.md, app/agent/subagents (4 subagentes).
- **F-006 Memoria+HITL:** memory_service (scoring sin embeddings), SelectiveMemoryMiddleware,
  memory_tools (propose/commit/ambiguous con interrupt), resume endpoint, memory/AGENTS.md, UI cards.
- **F-007 Salvaguardas:** services/limits (calls/tokens/tiempo) + LimitExceeded en orquestación.
- **F-008 Tests/docs:** README.md raíz, LICENSE MIT, .env.example, .gitignore; suites unit/integration.
- ✅ **PATH LLM REAL VERIFICADO** (2026-06-29) con GOOGLE_API_KEY del usuario:
  - Modelo: `gemini-2.5-flash` (A-001 RESUELTO: `gemini-3.5-flash` NO existía; se usa 2.5-flash).
  - Cliente 1001 → `completed`: "Deuda exigible 120000 (11001:80000 + 11002:40000)",
    clasificación DEBT_ENFORCEABLE, evidencia invoice:11001/11002 + payment:21001. ✔ esperado.
  - Cliente 1002 → `pending_review` con evento `interrupt` (HITL bloqueante). ✔ esperado.
  - Eventos confirman: skill cargada del disco (ls+read_file vía FilesystemBackend),
    subagentes delegados (task ×3), tools de dominio, validador, métricas por llamada.
  - Fix aplicado: `FilesystemBackend(root_dir=PROJECT_ROOT)` + skills=["skills"], memory=["memory/AGENTS.md"].
  - Calibración: límites de tokens subidos en .env (50k→400k) porque deepagents inyecta mucho
    contexto; con 50k cortaba por max_total_tokens (la salvaguarda funciona, estaba apretada).

## Etapa 2 — Features APROBADAS (desde especificaciones_todas.md)
| Feature | requirements | acceptance | validation |
|---------|:---:|:---:|:---:|
| F-001 fundaciones-datos | ✅ | ✅ | ✅ |
| F-002 tools-dominio | ✅ | ✅ | ✅ |
| F-003 agente-base | ✅ | ✅ | ✅ |
| F-004 middleware-metricas | ✅ | ✅ | ✅ |
| F-005 skill-subagentes | ✅ | ✅ | ✅ |
| F-006 memoria-hitl | ✅ | ✅ | ✅ |
| F-007 salvaguardas-eficiencia | ✅ | ✅ | ✅ |
| F-008 pruebas-documentacion | ✅ | ✅ | ✅ |
- `features/00-memory-storage.md` (corrección de memoria → ADR-008). README del paquete incluido.
- ⚠️ ADR-008 supersede parte de ADR-006 / data-model.md §2 (tabla `memorias` → memory_candidates +
  LangGraph Store). data-model.md sigue Approved con el diseño viejo: PENDIENTE reconciliar (opcional).

## Notas de entrevista — Fase 1.6 (modelo de datos)
### Zona de dominio
- Entidades: Cliente, Factura, Pago, Reclamo, PlanDePago + asociativa técnica **PlanFactura**
  (facturas incluidas en cada plan). Sin notas comerciales ni otras entidades en MVP.
- Relaciones: Cliente 1—N Factura; Cliente 1—N Pago; Factura 1—N Pago (una factura puede recibir
  varios pagos); Factura 1—N Reclamo; Cliente 1—N PlanDePago; PlanDePago N—M Factura (vía PlanFactura).
### Zona plataforma (anticipado en tokens)
- ejecuciones, metricas_tokens, eventos_ejecucion + tablas de memoria (a definir).
### Estados (ADR-004)
- Factura almacenados: pendiente, parcialmente_pagada, pagada, anulada. Derivados (no
  almacenados): vencida, en_reclamo, en_plan_pago.
- Pago: no_imputado, parcialmente_imputado, imputado, anulado.
- Reclamo: abierto, en_proceso, resuelto, rechazado.
- PlanDePago: vigente, cumplido, incumplido, cancelado.
### Imputación (ADR-005)
- ImputacionPago(id_imputacion, id_pago, id_factura, importe_imputado, fecha_imputacion).
  Reglas: suma imputaciones ≤ importe del pago; suma aplicada a factura ≤ importe de la factura.
### Memoria (ADR-006)
- Tabla `memorias`: id_memoria, tipo, alcance(global|cliente), id_cliente(nullable; obligatorio si
  alcance=cliente), contenido, estado(candidata|aprobada|rechazada|inactiva), ejecucion_origen,
  motivo, tags, prioridad, creada_en, revisada_en, revisada_por.
- Tipos: regla_procedural, preferencia_operador, correccion_humana, contexto_cliente.
- Sin embeddings/vectorial. Recuperación: alcance+tipo+tags+estado aprobada+prioridad+keywords+recencia.
  Middleware = relevancia simple, máx 3 memorias dentro del presupuesto de tokens.
- Memoria ≠ datos de dominio (saldos/facturas/pagos/reclamos = SQLite fuente de verdad).
- Modo experimental: carga completa de memorias aprobadas para comparar (no es el normal).
### Tablas plataforma/traza (ADR-007)
- `ejecuciones`: id_ejecucion, thread_id, id_cliente, consulta, respuesta, estado,
  requiere_revision_humana, creada_en, finalizada_en, error, motivo_interrupcion.
  Estados: en_ejecucion, interrumpida, pendiente_revision, completada, limite_excedido, error, cancelada.
- `metricas_tokens` (1 fila por llamada): id_metrica, id_ejecucion, numero_llamada, componente_tipo
  (supervisor|subagente|memoria|validador|compactacion), componente_nombre, modelo, tokens_entrada,
  tokens_salida, tokens_totales, tokens_cache, cache_hit_pct, latencia_ms, costo_estimado, creada_en.
  Totales por agregación.
- `eventos_ejecucion`: id_evento, id_ejecucion, tipo_evento, componente, payload_json, creada_en.
  Tipos: skill_cargada, subagente_iniciado/finalizado, tool_iniciada/finalizada, memoria_recuperada,
  memoria_candidata, interrupcion, reanudacion, revision_humana, limite_excedido, error.
- Reanudación: checkpointer SQLite de LangGraph (no serialización manual). FastAPI usa thread_id
  para enviar la decisión al interrupt y continuar.

## Notas de entrevista — Fase 1.4 (UI)
- **Identidad:** sin logo. Nombre visible: **Deep Agent Debt Lab**. Estética técnica, sobria,
  minimalista, tema claro. Tipografía del sistema; fondo gris muy claro; paneles blancos; azul
  oscuro = principal; verde = OK; amarillo = advertencia; rojo = error / revisión pendiente;
  bordes suaves, espaciado amplio. Prioridad: claridad para identificar consulta, respuesta,
  memorias, subagentes, tools y métricas.
- **Layout:** dos columnas. Izquierda ~65% (interacción: consulta, botón enviar, conversación,
  respuesta final, acciones de aprobación/corrección HITL). Derecha ~35% (panel técnico: skill
  cargada, subagentes, tools, memorias, métricas tokens/cache/latencia/costo, estado de revisión
  humana, ID y estado de ejecución). Header: nombre + acceso al historial de ejecuciones.
  Secciones del panel técnico **colapsables**. Responsive: en pantallas angostas las columnas se
  apilan (primero conversación, luego panel técnico).
- **HITL en UI:** tarjetas de revisión en la misma interfaz.
  - Memorias candidatas: tarjeta con tipo de memoria, texto propuesto, motivo, ejecución de
    origen, botones Aprobar / Rechazar / Editar y aprobar. La respuesta puede mostrarse, pero la
    memoria NO se persiste hasta aprobación. Escritura en memoria = **interrupción real** del flujo.
  - Conclusiones ambiguas: aviso amarillo "Pendiente de revisión humana" con conclusión
    provisional, evidencia disponible, inconsistencia detectada, motivo; botones Confirmar
    conclusión / Corregir / Rechazar. Respuesta visible como provisional; no válida hasta intervención.
  - Comportamiento **bloqueante** respecto de la acción sensible (memoria no se guarda; conclusión
    no se confirma hasta revisión). Estado de ejecución se conserva para continuar desde el punto
    de interrupción tras la decisión humana.
  - Códigos de color de estado: verde=aprobado/confirmado, amarillo=pendiente de revisión,
    rojo=rechazado/error, gris=propuesta provisional.

## Pendiente para Fase 1.6 (data-model) — tablas ya anticipadas en tokens
- `ejecuciones`, `metricas_tokens`, `eventos_ejecucion` (logging/persistencia de consumo).

## Notas de entrevista — Fase 1.3 (tokens/LLM)

- **Modelos:** un único modelo para todo → `google_genai:gemini-3.5-flash` (ADR-002). Usado por
  agente principal, subagentes, síntesis final, generación de memorias candidatas, validación de
  resultados y compactación/resumen. Cambiable por env vars; sin selección dinámica ni por tarea.
- **Datos sensibles:** no hay. Datos simulados/ficticios; viajan a Gemini sin restricción ni
  anonimización. Sin pauta especial de PII.
- **Modelo local (Ollama):** NO. Resuelto en Arquitectura — se usa API externa (Gemini).
- **Métricas por ejecución:** tokens in/out/total; tokens de entrada desde cache (si el proveedor
  los informa); total de llamadas al modelo; desglose de tokens/latencia/llamadas por agente
  principal y por subagente; invocaciones/latencia/errores por tool; nº de memorias recuperadas y
  tokens estimados incorporados como memoria; skill cargada y tamaño estimado de su contenido;
  latencia total; costo estimado solo si hay precios por token configurados.
- **Atribución de tokens:** tools que solo consultan SQLite NO consumen tokens → se les mide
  llamadas, duración, resultado y errores (no tokens). Los tokens se atribuyen a cada invocación
  del modelo (agente principal o subagente).
- **Métricas derivadas (cuando haya info):** % tokens desde cache; diferencia tokens totales vs.
  procesados sin cache; tamaño de contexto agregado por skills y memorias; comparación memoria
  selectiva vs. carga completa de memoria.
- **Salvaguardas (env vars):** MAX_MODEL_CALLS_PER_EXECUTION=15, MAX_TOTAL_TOKENS_PER_EXECUTION=50000,
  MAX_OUTPUT_TOKENS_PER_CALL=4000, MAX_EXECUTION_TIME_SECONDS=120. Al alcanzar un límite: detener
  de forma controlada, registrar el motivo y devolver estado "límite excedido".
- **Presupuesto monetario:** sin tope fijo en MVP. Costo = métrica informativa, no criterio de bloqueo.

## Notas de entrevista — Fase 1.2 (Arquitectura)

- **Backend/orquestación:** Python + paquete oficial `deepagents` (LangChain), agente principal
  vía `create_deep_agent`. LangChain como base, LangGraph como runtime durable (NO LangGraph
  directo, NO framework propio). → ADR-001.
- **Datos:** SQLite (desde Misión). LLM configurable por env vars (desde Misión).
- **Interfaz:** App web simple. Backend FastAPI; frontend HTML/CSS/JS vanilla (sin React ni
  framework de frontend). Una pantalla: escribir consulta, ver respuesta del agente y la
  info técnica de la ejecución (skill usada, subagentes invocados, tools ejecutadas, memorias
  recuperadas, tokens/métricas, estado de revisión humana). Desde esa misma UI el operador
  aprueba/rechaza/corrige memorias candidatas y conclusiones ambiguas.
- **UI:** Fase 1.4 SÍ aplica. Interfaz funcional y mínima, no diseño avanzado.
- **Dónde corre:** local en la máquina del operador, directo con Python. venv + pip
  (requirements.txt), FastAPI con Uvicorn (`uvicorn app.main:app --reload`). SQLite y archivos
  de memoria dentro de la carpeta del proyecto. SIN Docker / Docker Compose / Ollama en MVP.
- **LLM:** API externa configurada en `.env`:
  `MODEL_PROVIDER=google_genai`, `MODEL_NAME=gemini-3.5-flash`, `GOOGLE_API_KEY=`.
  (Ver A-001: confirmar ID exacto del modelo en Fase 1.3.)
- **CI/CD:** ninguno. Se corre y prueba a mano. Sin GitHub Actions ni pipelines en el MVP.
- **Entorno:** Windows 11, Python 3.11+, venv. Rutas con pathlib (portabilidad básica, sin atarse
  al SO). SQLite + memoria en carpeta del proyecto. Internet requerido para Gemini; sin
  proxy/firewall contemplado, pero si la llamada se bloquea la app debe informar el error de
  conectividad claramente. Sin Docker/WSL/Linux/GPU/modelo local.

## Notas de entrevista — Fase 1.1

- **Qué/para quién:** Prototipo demostrativo de una app agéntica con Deep Agents que analiza
  el estado de deuda de un cliente usando tools, skills, subagentes, memoria selectiva y
  control humano (human-in-the-loop). Dirigido a desarrolladores, arquitectos y profesionales
  de IA que quieran entender y probar estas capacidades en un caso empresarial simple pero completo.
- **Problema que resuelve:** Principalmente didáctico/de referencia: mostrar con un caso
  empresarial concreto y ejecutable cómo se construye una arquitectura Deep Agents que integre
  tools, skills, subagentes, memoria selectiva, control humano, trazabilidad y eficiencia de tokens.
  El análisis de deuda aporta valor de negocio realista (combina facturas, pagos, reclamos y
  planes de pago) pero en esta v1 es caso demostrativo, NO sistema productivo de cobranzas.
- **Usuarios / roles:**
  - Operador real (1 solo): el desarrollador/arquitecto que ejecuta la demo; encarna también
    el control humano (aprueba/rechaza memorias candidatas, revisa conclusiones ambiguas).
  - Roles lógicos del dominio simulado:
    - **Analista de cobranzas:** consulta el estado de deuda de clientes y recibe el análisis del agente.
    - **Supervisor de cobranzas:** interviene ante inconsistencias, pagos no imputados, reclamos
      abiertos o decisiones que requieren aprobación.
  - En v1 ambos roles pueden ser la misma persona en la UI, pero se mantienen separados
    conceptualmente para demostrar el flujo human-in-the-loop.

## Estado de documentos fundacionales

| Documento | Status |
|-----------|--------|
| mission.md | Approved ✅ |
| architecture.md | Approved ✅ |
| data-model.md | Approved ✅ |
| roadmap.md | Approved ✅ |

## Lineamientos (condicionales)

| Lineamiento | Aplica | Status |
|-------------|--------|--------|
| lineamiento-tokens.md | Sí — generado | Approved ✅ |
| lineamiento-ui.md | Sí — generado | Draft (defaults; el usuario pidió simple) |
| lineamiento-observabilidad.md | NO (salteado por decisión del usuario) | — |

## Gate Etapa 1 — ✅ CERRADO (2026-06-29)

- [x] mission.md → Approved
- [x] architecture.md → Approved
- [x] data-model.md → Approved
- [x] roadmap.md → Approved
- [x] Lineamientos aplicables → tokens Approved; UI en Draft (permitido); observabilidad salteada
- [x] open-questions.md → sin preguntas `critica`
- [x] assumptions.md → sin supuestos `critica` sin validar (A-001 diferida)
