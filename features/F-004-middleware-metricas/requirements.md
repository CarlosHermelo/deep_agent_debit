---
status: Approved
feature: F-004
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

# F-004 — Middleware, métricas y trazabilidad

## 1. Propósito

Instrumentar cada ejecución sin mezclar observabilidad con la lógica de deuda.

## 2. Componentes

### 2.1 `ExecutionLifecycleMiddleware`

Responsabilidades:

* crear fila `executions` al comenzar;
* guardar estado `running`;
* finalizar como `completed`, `interrupted`, `limit_exceeded` o `error`;
* capturar duración total.

### 2.2 `ModelMetricsMiddleware`

Alrededor de cada llamada al modelo:

* medir latencia;
* extraer metadata de uso;
* registrar una fila en `model_calls`;
* identificar componente;
* no inventar tokens ausentes.

### 2.3 `ToolTraceMiddleware`

Alrededor de cada tool:

* registrar inicio y fin;
* guardar nombre, argumentos saneados, duración y estado;
* no guardar secretos;
* no asignar tokens a tools SQLite.

## 3. Identificación de componente

Valores:

```text
supervisor
billing-subagent
payments-subagent
contractual-subagent
validator-subagent
memory-generator
compaction
unknown
```

Si la integración no informa el componente, usar `unknown`, nunca inferir un valor falso.

## 4. Cache

Registrar `cached_input_tokens` solo si aparece en metadata del proveedor.

Si no aparece:

```text
cached_input_tokens = NULL
cache_hit_pct = NULL
```

No implementar caché de respuesta de aplicación.

## 5. Costo

Variables opcionales:

```env
INPUT_COST_PER_1M=
CACHED_INPUT_COST_PER_1M=
OUTPUT_COST_PER_1M=
```

Si faltan, `estimated_cost=NULL`.

## 6. API

### `GET /api/executions`

Lista paginada con:

* id;
* fecha;
* cliente;
* estado;
* tokens totales;
* latencia total.

### `GET /api/executions/{id_execution}`

Devuelve:

* ejecución;
* eventos;
* llamadas al modelo;
* tools;
* totales agregados.

## 7. UI técnica

Columna derecha con secciones colapsables:

* ejecución;
* tools;
* modelo/tokens;
* eventos;
* cache;
* latencia;
* costo.

## 8. Saneamiento

No persistir:

* API keys;
* prompts completos del sistema;
* contenido de `.env`;
* datos sensibles innecesarios.
