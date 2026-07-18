---
status: Approved
feature: F-001
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

# F-001 — Fundaciones de datos

## 1. Propósito

Crear la persistencia local completa del MVP: dominio simulado, auditoría de ejecuciones, workflow de memoria, métricas, revisiones humanas, checkpoints y Store de memoria.

## 2. Dependencias

Ninguna feature funcional previa.

## 3. Archivos SQLite

```text
data/app.db
```

Dominio, ejecuciones, eventos, métricas, candidatas y revisiones.

```text
data/checkpoints.db
```

Checkpointer SQLite de LangGraph. Su esquema lo administra LangGraph y no debe modificarse manualmente.

```text
data/memory_store.db
```

Store SQLite de LangGraph para memoria de largo plazo. Su esquema lo administra LangGraph y no debe modificarse manualmente.

## 4. Tablas de dominio en `app.db`

### 4.1 `clients`

```sql
id_client INTEGER PRIMARY KEY
name TEXT NOT NULL
document TEXT NOT NULL UNIQUE
email TEXT NULL
created_at DATETIME NOT NULL
```

### 4.2 `invoices`

```sql
id_invoice INTEGER PRIMARY KEY
id_client INTEGER NOT NULL
number TEXT NOT NULL UNIQUE
issue_date DATE NOT NULL
due_date DATE NOT NULL
total_amount NUMERIC NOT NULL CHECK(total_amount > 0)
status TEXT NOT NULL CHECK(status IN ('pending','partially_paid','paid','cancelled'))
created_at DATETIME NOT NULL
FOREIGN KEY(id_client) REFERENCES clients(id_client)
```

`overdue`, `in_claim` e `in_payment_plan` son situaciones derivadas y no estados persistidos.

### 4.3 `payments`

```sql
id_payment INTEGER PRIMARY KEY
id_client INTEGER NOT NULL
payment_date DATE NOT NULL
amount NUMERIC NOT NULL CHECK(amount > 0)
method TEXT NOT NULL CHECK(method IN ('bank_transfer','cash','card','other'))
status TEXT NOT NULL CHECK(status IN ('unallocated','partially_allocated','allocated','cancelled'))
reference TEXT NULL
created_at DATETIME NOT NULL
FOREIGN KEY(id_client) REFERENCES clients(id_client)
```

### 4.4 `payment_allocations`

```sql
id_allocation INTEGER PRIMARY KEY
id_payment INTEGER NOT NULL
id_invoice INTEGER NOT NULL
allocated_amount NUMERIC NOT NULL CHECK(allocated_amount > 0)
allocation_date DATE NOT NULL
created_at DATETIME NOT NULL
UNIQUE(id_payment, id_invoice)
FOREIGN KEY(id_payment) REFERENCES payments(id_payment)
FOREIGN KEY(id_invoice) REFERENCES invoices(id_invoice)
```

Reglas validadas por servicio y tests:

* la suma imputada a un pago no puede superar el importe del pago;
* la suma imputada a una factura no puede superar el importe total;
* pago y factura deben pertenecer al mismo cliente.

### 4.5 `claims`

```sql
id_claim INTEGER PRIMARY KEY
id_invoice INTEGER NOT NULL
reason TEXT NOT NULL
status TEXT NOT NULL CHECK(status IN ('open','in_progress','resolved','rejected'))
opened_at DATE NOT NULL
closed_at DATE NULL
resolution TEXT NULL
created_at DATETIME NOT NULL
FOREIGN KEY(id_invoice) REFERENCES invoices(id_invoice)
```

### 4.6 `payment_plans`

```sql
id_plan INTEGER PRIMARY KEY
id_client INTEGER NOT NULL
start_date DATE NOT NULL
installment_count INTEGER NOT NULL CHECK(installment_count > 0)
installment_amount NUMERIC NOT NULL CHECK(installment_amount > 0)
total_amount NUMERIC NOT NULL CHECK(total_amount > 0)
status TEXT NOT NULL CHECK(status IN ('active','completed','defaulted','cancelled'))
created_at DATETIME NOT NULL
FOREIGN KEY(id_client) REFERENCES clients(id_client)
```

### 4.7 `plan_invoices`

```sql
id_plan INTEGER NOT NULL
id_invoice INTEGER NOT NULL
included_amount NUMERIC NOT NULL CHECK(included_amount > 0)
PRIMARY KEY(id_plan, id_invoice)
FOREIGN KEY(id_plan) REFERENCES payment_plans(id_plan)
FOREIGN KEY(id_invoice) REFERENCES invoices(id_invoice)
```

Plan y factura deben corresponder al mismo cliente.

## 5. Tablas de plataforma en `app.db`

### 5.1 `executions`

```sql
id_execution TEXT PRIMARY KEY
thread_id TEXT NOT NULL
id_client INTEGER NULL
query TEXT NOT NULL
response TEXT NULL
status TEXT NOT NULL CHECK(status IN (
  'running','interrupted','pending_review','completed',
  'limit_exceeded','error','cancelled'
))
requires_human_review INTEGER NOT NULL DEFAULT 0
interrupt_reason TEXT NULL
error_code TEXT NULL
error_message TEXT NULL
memory_mode TEXT NOT NULL DEFAULT 'selective' CHECK(memory_mode IN ('selective','full'))
created_at DATETIME NOT NULL
finished_at DATETIME NULL
FOREIGN KEY(id_client) REFERENCES clients(id_client)
```

### 5.2 `model_calls`

Una fila por llamada al modelo.

```sql
id_model_call INTEGER PRIMARY KEY AUTOINCREMENT
id_execution TEXT NOT NULL
call_number INTEGER NOT NULL
component_type TEXT NOT NULL CHECK(component_type IN (
  'supervisor','subagent','validator','memory','compaction','unknown'
))
component_name TEXT NOT NULL
model TEXT NOT NULL
input_tokens INTEGER NULL
output_tokens INTEGER NULL
total_tokens INTEGER NULL
cached_input_tokens INTEGER NULL
cache_hit_pct NUMERIC NULL
latency_ms INTEGER NOT NULL
estimated_cost NUMERIC NULL
created_at DATETIME NOT NULL
FOREIGN KEY(id_execution) REFERENCES executions(id_execution)
```

### 5.3 `execution_events`

```sql
id_event INTEGER PRIMARY KEY AUTOINCREMENT
id_execution TEXT NOT NULL
event_type TEXT NOT NULL
component TEXT NULL
payload_json TEXT NOT NULL DEFAULT '{}'
created_at DATETIME NOT NULL
FOREIGN KEY(id_execution) REFERENCES executions(id_execution)
```

Tipos permitidos por la aplicación:

```text
execution_started
execution_completed
skill_discovered
skill_loaded
subagent_started
subagent_completed
tool_started
tool_completed
memory_retrieved
memory_candidate
memory_saved
interrupt
resume
human_review
limit_exceeded
error
```

### 5.4 `memory_candidates`

```sql
id_candidate TEXT PRIMARY KEY
source_execution_id TEXT NOT NULL
source_thread_id TEXT NOT NULL
candidate_type TEXT NOT NULL CHECK(candidate_type IN (
  'business_rule','human_correction','operator_preference','client_context'
))
scope TEXT NOT NULL CHECK(scope IN ('global','client'))
client_id INTEGER NULL
content_proposed TEXT NOT NULL
content_final TEXT NULL
tags_json TEXT NOT NULL
priority INTEGER NOT NULL DEFAULT 3 CHECK(priority BETWEEN 1 AND 5)
reason TEXT NOT NULL
status TEXT NOT NULL CHECK(status IN (
  'pending','approved','edited_and_approved','rejected','cancelled'
))
reviewed_by TEXT NULL
reviewed_at DATETIME NULL
store_namespace TEXT NULL
store_key TEXT NULL
created_at DATETIME NOT NULL
FOREIGN KEY(source_execution_id) REFERENCES executions(id_execution)
FOREIGN KEY(client_id) REFERENCES clients(id_client)
```

Reglas:

* `client_id` debe ser nulo cuando `scope=global`;
* `client_id` es obligatorio cuando `scope=client`;
* una candidata no es memoria activa;
* solo una candidata aprobada se escribe en el Store.

### 5.5 `human_reviews`

```sql
id_review INTEGER PRIMARY KEY AUTOINCREMENT
id_execution TEXT NOT NULL
review_type TEXT NOT NULL CHECK(review_type IN ('memory','conclusion'))
decision TEXT NOT NULL CHECK(decision IN ('approved','rejected','edited_and_approved'))
original_payload_json TEXT NOT NULL
final_payload_json TEXT NULL
reviewed_by TEXT NOT NULL DEFAULT 'local_operator'
created_at DATETIME NOT NULL
FOREIGN KEY(id_execution) REFERENCES executions(id_execution)
```

## 6. Índices

Crear como mínimo:

```text
invoices(id_client, due_date)
payments(id_client, payment_date)
claims(id_invoice, status)
payment_plans(id_client, status)
executions(thread_id, created_at)
execution_events(id_execution, created_at)
model_calls(id_execution, call_number)
memory_candidates(status, created_at)
```

## 7. Scripts

```text
app/db/schema.sql
app/db/init_db.py
app/db/seed.py
app/db/reset_db.py
```

`init_db.py` debe:

1. crear `data/` si no existe;
2. activar `PRAGMA foreign_keys = ON`;
3. crear tablas e índices;
4. inicializar el checkpointer;
5. inicializar el Store;
6. ser idempotente.

## 8. Fecha de referencia

Para resultados reproducibles:

```env
DEMO_REFERENCE_DATE=2026-06-29
```

No usar la fecha del sistema para decidir vencimientos en tests.

## 9. Dataset exacto

### Cliente 1001 — deuda simple y pago multi-factura

Facturas:

* 11001: $100.000, vencimiento 2026-01-31, estado `partially_paid`.
* 11002: $50.000, vencimiento 2026-02-28, estado `partially_paid`.

Pago:

* 21001: $30.000, estado `allocated`.
* Imputaciones: $20.000 a 11001 y $10.000 a 11002.

Resultado derivado:

* deuda exigible: $120.000.

### Cliente 1002 — reclamo abierto para generar aprendizaje

* factura 12001: $80.000, vencida, estado `pending`;
* reclamo 32001: estado `open`.

Sin memoria aprendida:

* clasificación ambigua;
* requiere revisión humana.

### Cliente 1003 — pago no imputado

* factura 13001: $60.000 vencida;
* pago 23001: $60.000, estado `unallocated`;
* sin imputaciones.

Resultado:

* deuda contable: $60.000;
* pago no imputado: $60.000;
* requiere revisión humana.

### Cliente 1004 — plan activo y plan incumplido

* factura 14001: $120.000, incluida en plan 44001 `active`;
* factura 14002: $80.000, incluida en plan 44002 `defaulted`.

Resultado:

* deuda en plan: $120.000;
* deuda exigible: $80.000.

### Cliente 1005 — inconsistencia

* factura 15001: $50.000, estado `pending`;
* pago 25001: $50.000, estado `allocated`;
* imputación total de $50.000 a 15001.

Resultado:

* saldo calculado: $0;
* inconsistencia entre estado de factura y asignaciones;
* requiere revisión humana.

### Cliente 1006 — reutilización de memoria

* factura 16001: $90.000 vencida;
* reclamo 36001: estado `open`.

Antes de aprobar memoria:

* requiere revisión humana.

Después de aprobar la regla originada con 1002:

* deuda observada: $90.000;
* deuda exigible: $0.

## 10. Idempotencia del seed

El seed debe usar IDs estables y `INSERT ... ON CONFLICT DO UPDATE` o estrategia equivalente.

Ejecutarlo dos veces no debe:

* duplicar filas;
* alterar resultados esperados;
* borrar ejecuciones o memorias existentes.
