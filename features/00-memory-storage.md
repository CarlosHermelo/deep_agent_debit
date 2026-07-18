# Corrección formal del almacenamiento de memoria

## 1. Problema corregido

La definición anterior mezclaba tres mecanismos distintos:

1. una tabla propia `memorias` en la base funcional;
2. archivos de memoria consumidos por Deep Agents;
3. checkpoints de LangGraph.

Esa mezcla generaba dos fuentes de verdad y confundía memoria de largo plazo con estado de ejecución.

## 2. Decisión definitiva

Se separan tres responsabilidades:

### 2.1 Memoria de corto plazo y reanudación

Se persiste con un checkpointer SQLite de LangGraph en:

```text
data/checkpoints.db
```

Contiene el estado técnico de cada `thread_id`, incluyendo el historial de conversación y el punto exacto de una interrupción HITL.

No se modela ni se serializa manualmente en las tablas funcionales.

### 2.2 Memoria de largo plazo aprobada

Se persiste con un Store SQLite de LangGraph en:

```text
data/memory_store.db
```

Es la fuente de verdad de las memorias activas que pueden recuperarse entre threads.

Namespaces:

```text
("deep-agent-debt-lab", "memory", "global")
("deep-agent-debt-lab", "memory", "client", "<id_cliente>")
```

Cada ítem aprobado tendrá:

```json
{
  "id": "MEM-<uuid>",
  "type": "business_rule | human_correction | operator_preference | client_context",
  "scope": "global | client",
  "client_id": null,
  "domain": "debt",
  "content": "...",
  "tags": ["reclamo", "deuda_observada"],
  "priority": 1,
  "status": "active",
  "source_execution_id": "...",
  "approved_at": "...",
  "version": 1
}
```

No se almacenan facturas, saldos, pagos o reclamos como memoria. Esos datos se consultan siempre desde las tablas de dominio.

### 2.3 Workflow y auditoría de memorias candidatas

La base funcional `data/app.db` tendrá una tabla `memory_candidates`.

Esta tabla no es la memoria activa. Es el registro de propuestas y decisiones humanas.

Campos:

```text
id_candidate TEXT PRIMARY KEY
source_execution_id TEXT NOT NULL
source_thread_id TEXT NOT NULL
candidate_type TEXT NOT NULL
scope TEXT NOT NULL
client_id INTEGER NULL
content_proposed TEXT NOT NULL
content_final TEXT NULL
tags_json TEXT NOT NULL
priority INTEGER NOT NULL DEFAULT 3
reason TEXT NOT NULL
status TEXT NOT NULL
reviewed_by TEXT NULL
reviewed_at DATETIME NULL
store_namespace TEXT NULL
store_key TEXT NULL
created_at DATETIME NOT NULL
```

Estados:

```text
pending
approved
edited_and_approved
rejected
cancelled
```

Al aprobar una candidata:

1. se reanuda el interrupt de LangGraph con el mismo `thread_id`;
2. se ejecuta la tool sensible `commit_memory`;
3. la memoria final se guarda en `memory_store.db`;
4. `memory_candidates` se actualiza con el namespace y la key del Store;
5. se registra un evento `memory_saved`.

## 3. Memoria selectiva

Las memorias aprendidas no se pasan todas mediante `memory=` porque eso las cargaría de forma permanente y frustraría la demostración de selección.

La arquitectura usa:

* `memory=` solo para una política estable y breve de uso de memoria;
* un `SelectiveMemoryMiddleware` para recuperar hasta tres memorias activas desde el Store;
* inyección dinámica de esas memorias en el contexto de la llamada actual.

## 4. Algoritmo de recuperación del MVP

No utiliza embeddings.

### Filtros obligatorios

* `status = active`;
* namespace global o namespace del cliente consultado;
* `domain = debt`.

### Puntaje

```text
+100 memoria del cliente consultado
+40  memoria global
+30  dominio debt
+20  tipo business_rule
+15  tipo human_correction
+5   tipo operator_preference
+10  por cada tag coincidente, máximo +30
+5 x priority
+5   si fue aprobada en los últimos 30 días
```

### Límites

```text
MAX_RETRIEVED_MEMORIES=3
MAX_MEMORY_CONTEXT_TOKENS=1200
```

Los tokens de memoria se estiman con una función determinista para la demo:

```text
ceil(cantidad_de_caracteres / 4)
```

Si las memorias seleccionadas exceden el presupuesto, se incorporan por orden de puntaje hasta alcanzar el límite.

## 5. Skills y memoria no son lo mismo

* `skills/debt-analysis/SKILL.md` contiene el procedimiento estable para analizar deuda.
* El Store contiene reglas o preferencias aprendidas y aprobadas.
* El checkpointer contiene el estado temporal del thread.

## 6. Resultado

La arquitectura queda con una fuente de verdad por responsabilidad:

```text
app.db           -> dominio, auditoría, métricas y decisiones humanas
checkpoints.db   -> estado técnico y reanudación de threads
memory_store.db  -> memoria de largo plazo aprobada
skills/          -> procedimientos reutilizables versionados en el repositorio
```
