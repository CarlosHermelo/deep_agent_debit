---
status: Approved
doc: roadmap
updated: 2026-06-29
approved: 2026-06-29
---

# Roadmap

Orden definido por **dependencias**: primero datos y tools, luego un flujo end-to-end mínimo,
después las capacidades transversales, las capacidades agénticas avanzadas y finalmente la
validación y documentación del repositorio.

## MVP — features priorizadas

### F-001 — Fundaciones de datos
- Esquema SQLite del dominio.
- Tablas de memoria, ejecuciones, eventos, métricas y revisiones.
- Script de creación.
- Seed idempotente con los escenarios de demostración.
- **Depende de:** —

### F-002 — Tools de dominio
- Consulta de clientes, facturas, pagos e imputaciones, reclamos, planes de pago.
- Resultados estructurados y consultas parametrizadas.
- Fuente de verdad funcional del agente.
- **Depende de:** F-001

### F-003 — Agente base y primer flujo end-to-end
- Configuración del modelo desde `.env`.
- Creación del supervisor con `create_deep_agent`.
- Configuración del estado, `thread_id` y checkpointer SQLite de LangGraph.
- Endpoint FastAPI.
- Interfaz mínima de consulta y respuesta.
- Primera consulta funcional **sin** skills, subagentes ni memoria selectiva.
- _Objetivo: disponer tempranamente de un flujo completo y ejecutable._
- **Depende de:** F-001, F-002

### F-004 — Middleware, métricas y trazabilidad
- Middleware transversal de instrumentación.
- Registro de ejecuciones y eventos.
- Métricas por llamada al modelo; llamadas y latencia de tools.
- Tokens, cache, costo y duración.
- Panel técnico en la interfaz.
- _El middleware queda preparado para extenderse con memoria selectiva y políticas de validación._
- **Depende de:** F-003

### F-005 — Skill y subagentes
- Skill `debt-analysis`; carga progresiva de la skill.
- Subagentes de facturación, pagos, situación contractual y validación.
- Delegación y aislamiento de contexto.
- Visualización de skills y subagentes en el panel técnico.
- **Depende de:** F-003, F-004

### F-006 — Memoria selectiva y control humano
- Memorias globales y por cliente.
- Generación de memorias candidatas.
- Selección de hasta tres memorias aprobadas.
- Aprobación, rechazo y edición.
- Interrupciones reales mediante LangGraph; reanudación desde el checkpoint.
- Revisión humana de conclusiones ambiguas.
- **Depende de:** F-004, F-005

### F-007 — Salvaguardas y comparación de eficiencia
- Límites de llamadas, tokens y duración; detención controlada; estado `limite_excedido`.
- Comparación entre memoria selectiva y carga completa.
- Comparación entre ejecuciones.
- Medición de contexto, caching y consumo.
- **Depende de:** F-004, F-006

### F-008 — Pruebas, documentación y repositorio
- Pruebas unitarias, de integración y escenarios end-to-end.
- Validación del ciclo de memoria entre threads.
- `.env.example`, `.gitignore`, licencia MIT.
- README con arquitectura, instalación, ejecución y casos de prueba.
- **Depende de:** F-001 … F-007 (transversal de cierre)

## Grafo de dependencias (MVP)

```
F-001 → F-002 → F-003 → F-004 → F-005 → F-006 → F-007 → F-008
                  ▲        │        ▲        ▲
                  └────────┘        │        │
        (F-004 prepara middleware para F-006/F-007)
```

Secuencia recomendada de construcción: **F-001 → F-002 → F-003 → F-004 → F-005 → F-006 → F-007 → F-008**.

---

## Post-MVP — Fase 2 (evolución futura)

> Registradas como evolución posible. **No** forman parte de los criterios de aceptación ni de la
> implementación del MVP.

### P-001 — Memoria semántica
- Generación de embeddings; búsqueda semántica de memorias.
- Almacenamiento con `sqlite-vec` o base vectorial.
- Combinación de filtros estructurados + similitud semántica.
- _(Hoy: filtrado simple sin embeddings — ADR-006.)_

### P-002 — Estrategia multimodelo
- Selección de modelos según la tarea (rápido/económico para clasificación; mayor capacidad para
  validación y razonamiento complejo).
- Comparación de calidad, costo y latencia.
- _(Hoy: modelo único — ADR-002.)_

### P-003 — Nuevos casos de uso
- Extender la plataforma con nuevas skills, tools y subagentes, manteniendo el análisis de deuda
  como primer caso de referencia.

### P-004 — Integración con sistemas externos
- Conexión con ERP o CRM; reemplazo progresivo de tools SQLite por APIs reales; integración MCP
  cuando convenga.

### P-005 — Autenticación y roles
- Login; roles analista de cobranzas / supervisor; permisos para aprobar memorias y conclusiones;
  auditoría de decisiones humanas.

### P-006 — Acciones con efectos reales
- Envío de comunicaciones; registro de gestiones; generación de propuestas de planes de pago.
- Aprobación humana obligatoria antes de ejecutar acciones sensibles.

### P-007 — Infraestructura y distribución
- Docker; integración continua; ejecución automatizada de pruebas; despliegue remoto;
  configuración por ambientes.
