---
status: Approved
feature: F-007
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

# F-007 — Salvaguardas y comparación de eficiencia

## 1. Propósito

Evitar ejecuciones descontroladas y demostrar el efecto de memoria selectiva, aislamiento y caching reportado.

## 2. Variables

```env
MAX_MODEL_CALLS_PER_EXECUTION=15
MAX_TOTAL_TOKENS_PER_EXECUTION=50000
MAX_OUTPUT_TOKENS_PER_CALL=4000
MAX_EXECUTION_TIME_SECONDS=120
MAX_RETRIEVED_MEMORIES=3
MAX_MEMORY_CONTEXT_TOKENS=1200
```

## 3. Límite de llamadas

Usar middleware preconstruido de límite de llamadas cuando sea compatible con Deep Agents o un middleware equivalente con el mismo comportamiento.

Cuenta:

* supervisor;
* subagentes;
* validador;
* generador de memoria;
* compactación.

No cuenta tools SQLite.

Al alcanzar 15:

* no iniciar nueva llamada;
* finalizar de forma controlada;
* estado `limit_exceeded`;
* motivo `max_model_calls`.

## 4. Límite de tokens

Acumular tokens informados después de cada llamada.

Si el total alcanza 50.000:

* impedir nuevas llamadas;
* preservar resultados parciales;
* registrar `max_total_tokens`.

Como el límite se conoce después de la respuesta, puede superarse ligeramente en la última llamada. Esto debe quedar documentado.

## 5. Salida máxima

Configurar `MAX_OUTPUT_TOKENS_PER_CALL=4000` en el modelo.

## 6. Timeout

Medir 120 segundos desde inicio.

Al expirar:

* cancelar continuidad del flujo;
* no iniciar nuevas operaciones;
* guardar métricas existentes;
* estado `limit_exceeded`;
* motivo `max_execution_time`.

## 7. Detención controlada

Respuesta:

```json
{
  "status": "limit_exceeded",
  "reason": "max_model_calls | max_total_tokens | max_execution_time",
  "message": "...",
  "partial_result_available": true,
  "execution_id": "..."
}
```

Debe guardar eventos y no dejar `status=running`.

## 8. Comparación de memoria

El endpoint `/api/chat` acepta:

```text
memory_mode=selective | full
```

### `selective`

* máximo 3;
* máximo 1200 tokens estimados.

### `full`

* todas las memorias activas globales y del cliente;
* solo para experimentación.

## 9. Métricas comparativas

Por ejecución:

* memorias cargadas;
* tokens estimados de memoria;
* input/output/total;
* cache reportado;
* llamadas;
* latencia;
* costo estimado;
* clasificación funcional final.

## 10. Caching

* Solo cache del proveedor.
* No cachear respuestas completas.
* Mantener estable el prefijo del prompt.
* Si no se informa cache, mostrar `No reportado`.

## 11. UI comparativa

Permitir seleccionar modo y comparar dos ejecuciones por ID en una tabla lado a lado.
