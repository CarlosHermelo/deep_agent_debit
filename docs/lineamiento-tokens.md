---
status: Approved
doc: lineamiento-tokens
updated: 2026-06-29
approved: 2026-06-29
---

# Lineamiento LLM / Tokens

## Modelo

- **Un único modelo** para todas las tareas (ver ADR-002).
- Identificador para Deep Agents: `google_genai:gemini-3.5-flash`.
- Configurable por `.env`:
  ```env
  MODEL_PROVIDER=google_genai
  MODEL_NAME=gemini-3.5-flash
  GOOGLE_API_KEY=
  ```
- Usado por: agente principal, subagentes, síntesis final, generación de memorias candidatas,
  validación de resultados y compactación/resumen.
- Cambiable por env vars; **sin** selección dinámica ni modelos por tarea en el MVP.
- ⚠️ El ID `gemini-3.5-flash` está pendiente de validación (ver **A-001** en `assumptions.md`).

## Datos sensibles

- **No hay.** Los datos son simulados/ficticios; viajan a la API de Gemini sin restricción ni
  anonimización. Sin pauta especial de manejo de PII.

## Métricas por ejecución (se miden y se muestran)

- Tokens de **entrada**, **salida** y **total**.
- Tokens de entrada **recuperados desde cache** (cuando el proveedor los informe).
- **Cantidad total de llamadas** al modelo.
- Desglose de **tokens, latencia y llamadas por agente principal y por subagente**.
- **Por tool:** cantidad de invocaciones, latencia y errores.
- **Memorias:** cantidad recuperadas y tokens estimados incorporados como memoria.
- **Skill:** skill cargada y tamaño estimado de su contenido.
- **Latencia total** de la ejecución.
- **Costo estimado**, únicamente cuando estén configurados los precios por token.

### Atribución de tokens
- Las tools que solo consultan SQLite **no consumen tokens**: se miden por cantidad de llamadas,
  duración, resultado y errores (no se les asigna consumo de tokens).
- Los tokens se atribuyen a **cada invocación del modelo** que realice el agente principal o un subagente.

### Métricas derivadas (cuando exista información disponible)
- Porcentaje de tokens recuperados desde cache (**cache hit %**).
- Diferencia entre tokens totales y tokens procesados sin cache.
- Tamaño del contexto agregado por **skills** y **memorias**.
- Comparación entre **memoria selectiva** y **carga completa** de memoria.

## Caching

- **Solo caching del proveedor** (Gemini context caching). Sin caché propia de respuestas (ver ADR-003).
- Una consulta idéntica **vuelve a ejecutar** el agente (para no ocultar el comportamiento ni
  devolver resultados desactualizados).
- Cuando Gemini informe métricas de caching se registran y muestran: tokens de entrada, tokens
  desde cache, **% cache hit**, tokens de salida, total de tokens, costo estimado (si hay precios).
- Cuando el proveedor **no** informe tokens cacheados → valor `no_reportado`. **No** se estima ni inventa.

## Salvaguardas (configurables por env vars)

```env
MAX_MODEL_CALLS_PER_EXECUTION=15
MAX_TOTAL_TOKENS_PER_EXECUTION=50000
MAX_OUTPUT_TOKENS_PER_CALL=4000
MAX_EXECUTION_TIME_SECONDS=120
```

Al alcanzar **cualquiera** de estos límites, el agente debe:
1. Detener la ejecución de forma **controlada**.
2. **Registrar el motivo**.
3. Devolver un estado de **"límite excedido"**.

## Presupuesto monetario

- **Sin tope monetario fijo** en el MVP.
- El costo es **métrica informativa**, no criterio de bloqueo.

## Logging / persistencia de consumo

- Se persiste en **SQLite** (registro persistente principal de la demo).
- **No** se usa logging JSONL ni almacenamiento únicamente en memoria.
- Tablas (detalle de schema en `data-model.md`, Fase 1.6):
  - `ejecuciones`: consulta, respuesta, estado, fechas y revisión humana.
  - `metricas_tokens`: modelo, tokens, cache, latencia y costo.
  - `eventos_ejecucion`: skill cargada, subagentes, tools, memorias, interrupciones y errores.
- La UI muestra las métricas de la ejecución actual y permite consultar ejecuciones anteriores
  para comparar, por ejemplo:
  - ejecución sin memoria vs. con memoria;
  - carga selectiva vs. carga completa;
  - primera consulta vs. consultas posteriores con caching;
  - cantidad de llamadas y tokens por agente y subagente.

## Decisiones relacionadas

- **ADR-002** — Un único modelo LLM para todas las tareas.
- **ADR-003** — Solo caching del proveedor; sin caché propia de respuestas.
