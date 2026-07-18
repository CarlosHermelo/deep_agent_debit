---
status: Approved
feature: F-003
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

# F-003 — Agente base y flujo end-to-end

## 1. Propósito

Crear el primer flujo funcional completo desde navegador hasta respuesta del modelo, todavía sin skill, subagentes especializados ni memoria selectiva.

## 2. Configuración

`.env` mínimo:

```env
APP_ENV=development
MODEL_PROVIDER=google_genai
MODEL_NAME=gemini-3.5-flash
GOOGLE_API_KEY=
DATABASE_URL=sqlite:///./data/app.db
CHECKPOINT_DB_PATH=./data/checkpoints.db
MEMORY_STORE_DB_PATH=./data/memory_store.db
DEMO_REFERENCE_DATE=2026-06-29
```

El identificador del modelo se construye como:

```python
f"{MODEL_PROVIDER}:{MODEL_NAME}"
```

## 3. Agente

* Crear con `create_deep_agent`.
* Desactivar el subagente general automático en esta feature.
* Registrar las tools de F-002.
* Usar checkpointer SQLite.
* Aceptar `thread_id` por request; generar UUID si falta.
* Un mismo `thread_id` mantiene continuidad conversacional.

## 4. Prompt base

Debe indicar:

* responder en español;
* consultar tools y no inventar datos;
* citar IDs de evidencia;
* distinguir hechos de inferencias;
* no ejecutar acciones externas;
* no persistir memoria todavía;
* usar la fecha de referencia configurada.

## 5. FastAPI

### `POST /api/chat`

Entrada:

```json
{
  "thread_id": null,
  "message": "Analizá la deuda del cliente 1001",
  "memory_mode": "selective"
}
```

Salida mínima:

```json
{
  "execution_id": "uuid",
  "thread_id": "uuid",
  "status": "completed",
  "answer": "...",
  "requires_human_review": false
}
```

### `GET /api/health`

Debe informar:

```json
{
  "status": "ok",
  "database": "ok",
  "checkpointer": "ok",
  "memory_store": "ok",
  "model_configured": true
}
```

## 6. UI mínima

* Nombre: Deep Agent Debt Lab.
* Textarea de consulta.
* Botón Enviar.
* Área de respuesta.
* Indicador de carga.
* Mensajes de error claros.

Todavía no requiere panel técnico completo.

## 7. Errores

* API key ausente: aplicación inicia, health indica `model_configured=false`, chat devuelve 503 con código `model_not_configured`.
* Cliente inexistente: respuesta funcional, no HTTP 500.
* Timeout de proveedor: 504 o respuesta controlada con `provider_timeout`.
