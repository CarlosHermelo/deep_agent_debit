# Deep Agent Debt Lab — SDD completo

---

# FILE: 00-memory-storage.md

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

---

# FILE: F-001-fundaciones-datos/requirements.md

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

---

# FILE: F-001-fundaciones-datos/acceptance-criteria.md

# F-001 — Criterios de aceptación

## AC-001 — Inicialización

**Given** una carpeta `data/` vacía
**When** se ejecuta `python -m app.db.init_db`
**Then** se crean `app.db`, `checkpoints.db` y `memory_store.db` sin errores.

## AC-002 — Idempotencia de esquema

**Given** las bases ya inicializadas
**When** se vuelve a ejecutar la inicialización
**Then** no se pierden datos ni aparecen errores por objetos existentes.

## AC-003 — Seed idempotente

**Given** `app.db` inicializada
**When** se ejecuta dos veces `python -m app.db.seed`
**Then** existen exactamente seis clientes y no hay duplicados.

## AC-004 — Integridad referencial

**Given** foreign keys activas
**When** se intenta insertar una factura para un cliente inexistente
**Then** SQLite rechaza la operación.

## AC-005 — Reglas de imputación

**Given** un pago de $30.000
**When** se intenta imputar $31.000 acumulados
**Then** el servicio rechaza la operación con código `allocation_exceeds_payment`.

## AC-006 — Resultados del seed

Después de cargar el seed:

* cliente 1001 tiene saldo exigible calculado de $120.000;
* cliente 1003 tiene $60.000 no imputados;
* cliente 1004 tiene $120.000 en plan activo y $80.000 en plan incumplido;
* cliente 1005 tiene saldo calculado cero y estado inconsistente;
* clientes 1002 y 1006 tienen reclamos abiertos.

## AC-007 — Checkpointer

**Given** un `thread_id`
**When** se guarda y recupera un checkpoint de prueba
**Then** el estado recuperado coincide con el estado guardado.

## AC-008 — Store

**Given** un namespace de prueba
**When** se escribe y lee un ítem en el Store
**Then** el contenido persiste después de cerrar y reabrir la conexión.

## AC-009 — Fecha determinista

**Given** `DEMO_REFERENCE_DATE=2026-06-29`
**When** se calculan vencimientos
**Then** los resultados no dependen de la fecha real de ejecución.

---

# FILE: F-001-fundaciones-datos/validation.md

# F-001 — Validación

## 1. Preparación

```powershell
python -m app.db.reset_db
python -m app.db.init_db
python -m app.db.seed
```

## 2. Validación automática

```powershell
pytest tests/unit/test_schema.py -q
pytest tests/unit/test_seed.py -q
pytest tests/unit/test_allocations.py -q
pytest tests/integration/test_sqlite_persistence.py -q
```

## 3. Consultas manuales

```sql
SELECT COUNT(*) FROM clients;
```

Resultado: `6`.

```sql
SELECT SUM(pa.allocated_amount)
FROM payment_allocations pa
WHERE pa.id_payment = 21001;
```

Resultado: `30000`.

```sql
SELECT i.total_amount - COALESCE(SUM(pa.allocated_amount), 0) AS balance
FROM invoices i
LEFT JOIN payment_allocations pa ON pa.id_invoice = i.id_invoice
WHERE i.id_invoice = 11001
GROUP BY i.id_invoice;
```

Resultado: `80000`.

## 4. Prueba de idempotencia

```powershell
python -m app.db.seed
python -m app.db.seed
```

Luego:

```sql
SELECT document, COUNT(*)
FROM clients
GROUP BY document
HAVING COUNT(*) > 1;
```

Resultado: cero filas.

## 5. Prueba del Store

Ejecutar el test de integración que:

1. abre `memory_store.db`;
2. guarda un ítem `TEST-MEMORY`;
3. cierra conexión;
4. reabre;
5. verifica lectura;
6. elimina el ítem de prueba.

## 6. Evidencia requerida

* salida completa de pytest;
* conteo de tablas;
* captura o registro de las tres bases creadas;
* consulta de resultados esperados del seed.

---

# FILE: F-002-tools-dominio/requirements.md

# F-002 — Tools de dominio

## 1. Propósito

Exponer al agente una capa segura y estructurada de lectura sobre SQLite. Las tools son la única vía por la que el agente consulta el dominio.

## 2. Reglas generales

* Solo lectura en el MVP.
* SQL parametrizado.
* Sin aceptar SQL libre del modelo.
* Salidas JSON serializables y validadas con Pydantic.
* Sin conclusiones narrativas.
* Cada llamada registra `tool_started` y `tool_completed` o `error`.
* Errores funcionales usan códigos estables.

## 3. Tool `get_client`

Firma:

```python
get_client(id_client: int) -> ClientResult
```

Salida:

```json
{
  "found": true,
  "client": {
    "id_client": 1001,
    "name": "...",
    "document": "...",
    "email": "..."
  }
}
```

Si no existe:

```json
{
  "found": false,
  "error_code": "client_not_found"
}
```

## 4. Tool `get_invoices`

Firma:

```python
get_invoices(id_client: int, reference_date: str) -> InvoiceListResult
```

Cada factura devuelve:

```text
id_invoice
number
issue_date
due_date
total_amount
persisted_status
allocated_amount
balance
is_overdue
has_open_claim
active_plan_id
defaulted_plan_id
```

Cálculos:

```text
allocated_amount = SUM(payment_allocations.allocated_amount)
balance = total_amount - allocated_amount
is_overdue = due_date < reference_date AND balance > 0
has_open_claim = claim.status IN ('open','in_progress')
```

## 5. Tool `get_payments`

Firma:

```python
get_payments(id_client: int) -> PaymentListResult
```

Cada pago devuelve:

```text
id_payment
payment_date
amount
method
persisted_status
allocated_amount
unallocated_amount
allocations[]
```

## 6. Tool `get_claims`

Firma:

```python
get_claims(id_client: int) -> ClaimListResult
```

La consulta debe resolver reclamos a través de las facturas del cliente.

## 7. Tool `get_payment_plans`

Firma:

```python
get_payment_plans(id_client: int) -> PaymentPlanListResult
```

Cada plan devuelve:

```text
id_plan
start_date
installment_count
installment_amount
total_amount
status
invoices[]
included_amount_total
```

## 8. Tool `get_debt_snapshot`

Firma:

```python
get_debt_snapshot(id_client: int, reference_date: str) -> DebtSnapshot
```

Es una tool compuesta determinista usada principalmente por el validador y tests.

Debe devolver:

```json
{
  "id_client": 1001,
  "reference_date": "2026-06-29",
  "totals": {
    "invoice_balance": 120000,
    "unallocated_payments": 0,
    "active_plan_amount": 0,
    "defaulted_plan_amount": 0
  },
  "flags": {
    "has_open_claim": false,
    "has_unallocated_payment": false,
    "has_status_inconsistency": false
  },
  "evidence_ids": []
}
```

No debe aplicar memorias ni decidir deuda observada. Solo resume hechos calculados.

## 9. Códigos de error

```text
client_not_found
invalid_client_id
invalid_reference_date
database_unavailable
data_integrity_error
```

## 10. Estructura sugerida

```text
app/tools/client_tools.py
app/tools/invoice_tools.py
app/tools/payment_tools.py
app/tools/claim_tools.py
app/tools/plan_tools.py
app/tools/snapshot_tools.py
app/repositories/
app/models/tool_schemas.py
```

---

# FILE: F-002-tools-dominio/acceptance-criteria.md

# F-002 — Criterios de aceptación

## AC-001 — Cliente existente

**Given** cliente 1001
**When** se ejecuta `get_client(1001)`
**Then** `found=true` y devuelve sus datos.

## AC-002 — Cliente inexistente

**When** se ejecuta `get_client(9999)`
**Then** devuelve `client_not_found` sin excepción no controlada.

## AC-003 — Facturas derivadas

Para cliente 1001:

* 11001 tiene `allocated_amount=20000` y `balance=80000`;
* 11002 tiene `allocated_amount=10000` y `balance=40000`;
* ambas están vencidas en la fecha de referencia.

## AC-004 — Pago distribuido

Para pago 21001:

* `allocated_amount=30000`;
* `unallocated_amount=0`;
* existen dos asignaciones.

## AC-005 — Pago no imputado

Para cliente 1003:

* pago 23001 tiene `unallocated_amount=60000`;
* no tiene asignaciones.

## AC-006 — Planes

Para cliente 1004:

* plan 44001 es `active` por $120.000;
* plan 44002 es `defaulted` por $80.000.

## AC-007 — Reclamos

Para clientes 1002 y 1006 se devuelve al menos un reclamo `open`.

## AC-008 — Snapshot

`get_debt_snapshot(1005)` marca `has_status_inconsistency=true`.

## AC-009 — Seguridad

Ninguna tool acepta texto SQL ni concatena parámetros en sentencias.

## AC-010 — Trazabilidad

Cada invocación crea eventos de inicio y fin con nombre de tool, argumentos saneados, duración y estado.

---

# FILE: F-002-tools-dominio/validation.md

# F-002 — Validación

## 1. Tests

```powershell
pytest tests/unit/tools -q
pytest tests/integration/test_domain_tools.py -q
```

## 2. Casos mínimos

```python
assert get_client(1001).found is True
assert get_client(9999).error_code == "client_not_found"
```

```python
invoices = get_invoices(1001, "2026-06-29")
assert sum(x.balance for x in invoices.items) == 120000
```

```python
payments = get_payments(1003)
assert payments.items[0].unallocated_amount == 60000
```

```python
snapshot = get_debt_snapshot(1005, "2026-06-29")
assert snapshot.flags.has_status_inconsistency is True
```

## 3. Revisión de SQL

Buscar patrones prohibidos:

```powershell
rg "execute\(f|execute\(.*\+|SELECT.*\{" app/repositories app/tools
```

Resultado esperado: sin SQL construido con interpolación de entrada.

## 4. Trazabilidad

Ejecutar una tool con un `id_execution` de prueba y verificar:

```sql
SELECT event_type, component
FROM execution_events
WHERE id_execution = '<test-id>'
ORDER BY id_event;
```

Debe incluir `tool_started` y `tool_completed`.

---

# FILE: F-003-agente-base/requirements.md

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

---

# FILE: F-003-agente-base/acceptance-criteria.md

# F-003 — Criterios de aceptación

## AC-001 — Arranque

**When** se ejecuta `uvicorn app.main:app --reload`
**Then** la aplicación queda disponible en `http://127.0.0.1:8000`.

## AC-002 — Health

`GET /api/health` devuelve 200 cuando bases y configuración están disponibles.

## AC-003 — Consulta end-to-end

**Given** datos cargados y API key válida
**When** se consulta cliente 1001
**Then** el agente usa al menos una tool y devuelve una respuesta con evidencia.

## AC-004 — Thread

Dos mensajes con el mismo `thread_id` conservan el contexto de conversación.

## AC-005 — Nuevo thread

Dos requests sin `thread_id` generan IDs distintos.

## AC-006 — Sin subagentes

Durante F-003 no aparece la tool `task` ni se registra ningún evento `subagent_started`.

## AC-007 — UI

La consulta puede realizarse íntegramente desde el navegador.

## AC-008 — Error de modelo

Sin API key, la interfaz muestra un error comprensible y no una traza técnica.

---

# FILE: F-003-agente-base/validation.md

# F-003 — Validación

## 1. Ejecución

```powershell
uvicorn app.main:app --reload
```

## 2. Health

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

## 3. Chat

```powershell
$body = @{
  message = "Analizá la deuda del cliente 1001"
  thread_id = $null
  memory_mode = "selective"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/chat `
  -ContentType "application/json" `
  -Body $body
```

Verificar:

* `execution_id` presente;
* `thread_id` presente;
* `status=completed`;
* respuesta no vacía;
* IDs 11001 y 11002 como evidencia o referencia.

## 4. Tests

```powershell
pytest tests/integration/test_api_chat_base.py -q
pytest tests/integration/test_thread_persistence.py -q
```

## 5. Validación de ausencia de subagentes

```sql
SELECT COUNT(*) FROM execution_events
WHERE event_type = 'subagent_started';
```

Resultado esperado en esta fase: `0`.

---

# FILE: F-004-middleware-metricas/requirements.md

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

---

# FILE: F-004-middleware-metricas/acceptance-criteria.md

# F-004 — Criterios de aceptación

## AC-001 — Una fila por llamada

Cada llamada al modelo crea exactamente una fila en `model_calls`.

## AC-002 — Agregación

La suma de tokens de las filas coincide con el total mostrado en la UI.

## AC-003 — Tools

Cada tool genera eventos de inicio y fin con duración.

## AC-004 — Valores no informados

Si Gemini no informa cache, la UI muestra `No reportado` y la base contiene NULL.

## AC-005 — Costo opcional

Sin precios configurados, la aplicación no falla y muestra `No configurado`.

## AC-006 — Errores

Una excepción del proveedor deja:

* `executions.status=error`;
* evento `error`;
* error legible en la UI.

## AC-007 — Historial

La UI permite abrir una ejecución anterior y ver sus métricas.

## AC-008 — Secretos

Ningún evento o payload contiene `GOOGLE_API_KEY`.

---

# FILE: F-004-middleware-metricas/validation.md

# F-004 — Validación

## 1. Tests

```powershell
pytest tests/unit/middleware -q
pytest tests/integration/test_metrics_persistence.py -q
pytest tests/integration/test_execution_history_api.py -q
```

## 2. Ejecución manual

Realizar una consulta y luego:

```sql
SELECT * FROM executions ORDER BY created_at DESC LIMIT 1;
SELECT * FROM model_calls WHERE id_execution = '<id>';
SELECT * FROM execution_events WHERE id_execution = '<id>' ORDER BY id_event;
```

## 3. Agregación

```sql
SELECT
  SUM(input_tokens),
  SUM(output_tokens),
  SUM(total_tokens),
  SUM(cached_input_tokens)
FROM model_calls
WHERE id_execution = '<id>';
```

Comparar con la UI.

## 4. Cache ausente

Mockear una respuesta sin usage metadata y verificar que no se complete con cero artificial.

## 5. Seguridad

```powershell
rg "AIza|GOOGLE_API_KEY|api_key" data logs
```

Resultado: sin secretos persistidos.

---

# FILE: F-005-skill-subagentes/requirements.md

# F-005 — Skill y subagentes

## 1. Propósito

Demostrar procedimiento reutilizable, delegación especializada y aislamiento de contexto.

## 2. Skill

Ruta:

```text
skills/debt-analysis/SKILL.md
```

Frontmatter:

```yaml
---
name: debt-analysis
description: Analiza integralmente la deuda de un cliente usando facturas, pagos, reclamos, planes y reglas aprobadas.
license: MIT
compatibility: Requiere las tools de dominio de Deep Agent Debt Lab.
---
```

## 3. Contenido obligatorio de `SKILL.md`

### Procedimiento

1. Identificar `id_client`.
2. Validar cliente.
3. Recuperar memoria relevante.
4. Delegar facturación.
5. Delegar pagos.
6. Delegar situación contractual.
7. Integrar resultados.
8. Invocar validador.
9. Solicitar HITL si corresponde.
10. Responder con evidencia.

### Clasificaciones

```text
DEBT_ENFORCEABLE
DEBT_OBSERVED
DEBT_IN_ACTIVE_PLAN
UNALLOCATED_PAYMENT
NO_DEBT
REQUIRES_REVIEW
```

### Formato final

```text
Cliente
Estado general
Deuda exigible
Deuda observada
Deuda en plan
Pagos no imputados
Inconsistencias
Memoria aplicada
Revisión humana
Evidencia
Conclusión
```

## 4. Carga progresiva

* Al inicio solo nombre y descripción.
* El contenido completo se lee cuando la consulta trata sobre deuda.
* Registrar `skill_discovered` y `skill_loaded`.

## 5. Subagentes síncronos

Desactivar el subagente general por defecto y registrar cuatro subagentes personalizados.

### 5.1 `billing-subagent`

Tools:

```text
get_client
get_invoices
```

Responsabilidad:

* saldos por factura;
* vencimientos;
* inconsistencias de estado;
* evidencia de facturas.

### 5.2 `payments-subagent`

Tools:

```text
get_payments
```

Responsabilidad:

* pagos asignados;
* pagos no asignados;
* imputaciones parciales;
* evidencia de pagos.

### 5.3 `contractual-subagent`

Tools:

```text
get_claims
get_payment_plans
```

Responsabilidad:

* reclamos abiertos;
* planes activos;
* planes incumplidos;
* efectos contractuales observables.

### 5.4 `validator-subagent`

Sin acceso directo a todas las tools salvo `get_debt_snapshot`.

Responsabilidad:

* validar aritmética;
* comparar resúmenes con snapshot;
* detectar contradicciones;
* decidir si requiere revisión.

## 6. Salida estructurada

Cada subagente debe producir:

```json
{
  "status": "ok | warning | error",
  "summary": "...",
  "amounts": {},
  "evidence": ["invoice:11001"],
  "warnings": [],
  "requires_human_review": false
}
```

Validar con Pydantic antes de entregar al supervisor.

## 7. Prompt de supervisor

Debe ordenar:

* delegar solo tareas relevantes;
* no repetir consultas ya resueltas;
* no incorporar trazas internas completas;
* usar el informe final de cada subagente;
* llamar al validador al final.

## 8. Métricas

Registrar por subagente:

* inicio/fin;
* latencia;
* llamadas al modelo;
* tokens;
* resultado resumido.

---

# FILE: F-005-skill-subagentes/acceptance-criteria.md

# F-005 — Criterios de aceptación

## AC-001 — Descubrimiento

Al iniciar el agente, se registra la metadata de `debt-analysis` sin cargar todo el archivo.

## AC-002 — Activación

Una consulta de deuda carga la skill y registra `skill_loaded`.

## AC-003 — No activación

La consulta `¿Cuál es el estado del servicio?` no carga `debt-analysis`.

## AC-004 — Delegación

La consulta de cliente 1001 invoca al menos:

* billing-subagent;
* payments-subagent;
* contractual-subagent;
* validator-subagent.

## AC-005 — Tools mínimas

Cada subagente solo dispone de las tools definidas para su dominio.

## AC-006 — Salida válida

Todas las respuestas de subagentes validan contra el schema.

## AC-007 — Aislamiento

El supervisor recibe informes finales, no la secuencia completa de tool calls de cada subagente.

## AC-008 — Resultado funcional

Para cliente 1001 la conclusión final informa $120.000 exigibles.

## AC-009 — Panel

La UI muestra skill y subagentes usados con estado y duración.

---

# FILE: F-005-skill-subagentes/validation.md

# F-005 — Validación

## 1. Tests

```powershell
pytest tests/unit/test_skill_metadata.py -q
pytest tests/unit/test_subagent_schemas.py -q
pytest tests/integration/test_skill_activation.py -q
pytest tests/integration/test_subagent_delegation.py -q
```

## 2. Consulta de deuda

Enviar:

```text
Analizá la deuda del cliente 1001.
```

Verificar eventos:

```sql
SELECT event_type, component
FROM execution_events
WHERE id_execution = '<id>'
ORDER BY id_event;
```

Debe contener `skill_loaded` y los cuatro subagentes.

## 3. Consulta no relacionada

Enviar:

```text
¿La aplicación está funcionando?
```

No debe aparecer `skill_loaded` para `debt-analysis`.

## 4. Resultado

Verificar que la respuesta incluya:

```text
Deuda exigible: 120000
Evidencia: 11001, 11002, 21001
```

## 5. Contexto

Inspeccionar el payload del supervisor y confirmar que no contiene todos los outputs crudos de tools de cada subagente.

---

# FILE: F-006-memoria-hitl/requirements.md

# F-006 — Memoria selectiva y control humano

## 1. Propósito

Demostrar aprendizaje aprobado por una persona y reutilización entre threads sin cargar toda la memoria.

## 2. Persistencia

Aplicar exactamente `00-memory-storage.md`.

* candidatas y auditoría: `app.db`;
* memoria aprobada: LangGraph Store en `memory_store.db`;
* estado de interrupción: checkpointer en `checkpoints.db`.

## 3. Política estable de memoria

Crear:

```text
memory/AGENTS.md
```

Contenido breve:

* no inventar memoria;
* solo proponer memoria ante corrección explícita o preferencia estable;
* no guardar datos transaccionales del cliente;
* toda memoria compartida requiere aprobación humana;
* informar qué memoria fue aplicada.

Esta política puede pasarse por `memory=` porque es estable y pequeña.

## 4. `SelectiveMemoryMiddleware`

Antes de cada llamada relevante del supervisor:

1. determinar dominio y cliente;
2. leer Store global y del cliente;
3. filtrar `status=active`;
4. calcular puntaje formal;
5. aplicar máximo 3 y 1200 tokens estimados;
6. inyectar bloque `MEMORIAS APROBADAS RELEVANTES`;
7. registrar evento `memory_retrieved` por memoria.

No inyectar memoria en subagentes que no la necesitan. El supervisor debe transferir al subagente solo la regla relevante.

## 5. Modo completo

Cuando request indique `memory_mode=full`, cargar todas las memorias activas aplicables, únicamente para comparación de F-007.

## 6. Generación de candidata

El agente solo propone memoria cuando:

* el operador corrige explícitamente una regla;
* el operador expresa una preferencia estable;
* el operador usa frases como `recordá`, `a partir de ahora`, `esto debe clasificarse`.

No propone memoria por:

* una consulta normal;
* un saldo particular;
* una respuesta del agente no confirmada.

Tool propuesta:

```python
propose_memory(
  type: str,
  scope: str,
  client_id: int | None,
  content: str,
  tags: list[str],
  priority: int,
  reason: str
) -> MemoryCandidate
```

Esta tool registra la candidata pero no activa memoria.

## 7. Tool sensible `commit_memory`

```python
commit_memory(candidate_id: str, final_content: str) -> MemoryCommitResult
```

Debe estar configurada con interrupt HITL.

Decisiones permitidas:

```text
approve
edit
reject
```

Aprobación:

* guardar ítem en Store;
* actualizar candidata;
* registrar revisión;
* registrar `memory_saved`.

Rechazo:

* no escribir Store;
* estado `rejected`;
* registrar revisión.

Edición:

* persistir texto editado;
* estado `edited_and_approved`.

## 8. Conclusiones ambiguas

Tool sensible:

```python
submit_ambiguous_conclusion(
  id_client: int,
  provisional_conclusion: str,
  evidence: list[str],
  reason: str
) -> ReviewResult
```

Configurar con interrupt.

Se utiliza cuando:

* hay pago no imputado;
* hay inconsistencia de estado;
* falta evidencia;
* existe reclamo abierto y no hay memoria aprobada que determine clasificación.

## 9. Reanudación

Endpoint:

```text
POST /api/executions/{id_execution}/resume
```

Entrada:

```json
{
  "decision": "approve | reject | edit",
  "edited_payload": null
}
```

Debe usar el mismo `thread_id` y reanudar el checkpoint, no iniciar un nuevo run desde cero.

## 10. UI

Tarjeta de memoria candidata:

* tipo;
* alcance;
* contenido;
* motivo;
* tags;
* botones Aprobar, Rechazar, Editar y aprobar.

Tarjeta de conclusión:

* banner amarillo;
* conclusión provisional;
* evidencia;
* motivo;
* Confirmar, Corregir, Rechazar.

## 11. Escenario de aprendizaje

1. Consultar cliente 1002 sin memoria.
2. Recibir revisión por reclamo abierto.
3. Operador indica: `Una factura con reclamo abierto debe clasificarse como deuda observada y no como exigible.`
4. Agente propone memoria global.
5. Operador aprueba.
6. Abrir thread nuevo.
7. Consultar cliente 1006.
8. La memoria se recupera y se aplica.

---

# FILE: F-006-memoria-hitl/acceptance-criteria.md

# F-006 — Criterios de aceptación

## AC-001 — Sin aprobación no hay memoria

Una candidata `pending` no aparece en el Store ni modifica futuras respuestas.

## AC-002 — Interrupt real

Al intentar `commit_memory`, la ejecución queda `interrupted` y conserva `thread_id`.

## AC-003 — Aprobación

Al aprobar:

* Store contiene una memoria activa;
* candidata queda `approved`;
* existe revisión humana;
* el run se reanuda.

## AC-004 — Rechazo

Al rechazar, no se crea ítem de memoria.

## AC-005 — Edición

Editar y aprobar persiste exactamente el texto editado.

## AC-006 — Recuperación selectiva

En modo normal se recuperan como máximo tres memorias y no se supera el presupuesto estimado.

## AC-007 — Scope

Una memoria del cliente 1002 no se aplica al 1006. Una memoria global sí.

## AC-008 — Reutilización entre threads

Una regla aprobada en un thread se aplica en otro thread nuevo.

## AC-009 — Caso 1006

Con la regla aprobada:

* deuda observada: $90.000;
* deuda exigible: $0;
* no requiere revisión por ese reclamo;
* se informa el ID de memoria utilizada.

## AC-010 — Conclusión ambigua

Cliente 1003 o 1005 produce interrupt de revisión humana.

## AC-011 — No guardar transacciones

Una consulta normal sobre saldo no crea candidata de memoria.

---

# FILE: F-006-memoria-hitl/validation.md

# F-006 — Validación

## 1. Tests

```powershell
pytest tests/unit/memory -q
pytest tests/integration/test_memory_store.py -q
pytest tests/integration/test_hitl_resume.py -q
pytest tests/scenarios/test_memory_learning_flow.py -q
```

## 2. Flujo manual completo

### Paso 1

Thread A:

```text
Analizá la deuda del cliente 1002.
```

Resultado esperado: revisión por reclamo abierto.

### Paso 2

```text
Una factura con reclamo abierto debe clasificarse como deuda observada y no como exigible.
```

Resultado esperado: candidata visible y ejecución interrumpida antes de persistir.

### Paso 3

Aprobar desde UI.

Verificar:

```sql
SELECT status, store_key
FROM memory_candidates
ORDER BY created_at DESC LIMIT 1;
```

Resultado: `approved` y key no nula.

### Paso 4

Thread B nuevo:

```text
Analizá la deuda del cliente 1006.
```

Resultado esperado:

```text
Deuda observada: 90000
Deuda exigible: 0
Memoria aplicada: MEM-...
```

## 3. Verificación de checkpoint

Antes de aprobar, reiniciar FastAPI. Luego aprobar. La ejecución debe poder reanudarse usando el estado persistido.

## 4. Scope

Crear una memoria de alcance cliente para 1002 y comprobar que no aparece en eventos de 1006.

## 5. Presupuesto

Crear cinco memorias aprobadas relevantes y verificar que en modo `selective` se cargan máximo tres.

---

# FILE: F-007-salvaguardas-eficiencia/requirements.md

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

---

# FILE: F-007-salvaguardas-eficiencia/acceptance-criteria.md

# F-007 — Criterios de aceptación

## AC-001 — Límite de llamadas

Con límite de prueba `2`, la tercera llamada no se ejecuta y el estado es `limit_exceeded`.

## AC-002 — Tokens

Con límite de prueba bajo, la ejecución se detiene después de superar el umbral y registra motivo correcto.

## AC-003 — Timeout

Una tool simulada lenta produce `max_execution_time` sin dejar ejecución abierta.

## AC-004 — Resultado parcial

Si existe resultado parcial, se conserva y se informa como provisional.

## AC-005 — Modos

La misma consulta puede ejecutarse en `selective` y `full`.

## AC-006 — Menor contexto

Con más de tres memorias relevantes, `selective` incorpora menos tokens de memoria que `full`.

## AC-007 — Equivalencia funcional

Si las tres memorias relevantes contienen todas las reglas necesarias, ambos modos producen la misma clasificación final.

## AC-008 — Cache honesto

Cache ausente se muestra como no reportado, no como cero ahorro.

## AC-009 — Sin cache propia

Dos consultas idénticas generan dos ejecuciones y llamadas reales al modelo.

---

# FILE: F-007-salvaguardas-eficiencia/validation.md

# F-007 — Validación

## 1. Tests

```powershell
pytest tests/unit/test_limits.py -q
pytest tests/integration/test_controlled_termination.py -q
pytest tests/scenarios/test_memory_efficiency_comparison.py -q
```

## 2. Límite de llamadas

Configurar temporalmente:

```env
MAX_MODEL_CALLS_PER_EXECUTION=2
```

Ejecutar un caso que requiera más llamadas. Verificar:

```sql
SELECT status, error_code
FROM executions
ORDER BY created_at DESC LIMIT 1;
```

Resultado:

```text
limit_exceeded | max_model_calls
```

## 3. Comparación

Después de crear al menos cinco memorias relevantes:

1. ejecutar cliente 1006 en `selective`;
2. ejecutar cliente 1006 en `full`;
3. abrir comparador.

Validar:

* `selective.memory_count <= 3`;
* `selective.memory_tokens < full.memory_tokens`;
* ambos resultados funcionales equivalentes.

## 4. Cache

Si la API informa cache, verificar cálculo:

```text
cache_hit_pct = cached_input_tokens / input_tokens * 100
```

Si no informa, ambos campos deben ser NULL.

## 5. Sin memoización

Ejecutar dos veces la misma consulta y confirmar dos `id_execution` y nuevas filas en `model_calls`.

---

# FILE: F-008-pruebas-documentacion/requirements.md

# F-008 — Pruebas, documentación y repositorio

## 1. Propósito

Entregar un proyecto local verificable, documentado y apto para publicarse en GitHub.

## 2. Estructura final

```text
deep-agent-debt-lab/
├── README.md
├── LICENSE
├── .env.example
├── .gitignore
├── requirements.txt o pyproject.toml
├── AGENTS.md
├── app/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   ├── agent/
│   │   ├── factory.py
│   │   ├── prompts.py
│   │   ├── middleware/
│   │   └── subagents/
│   ├── db/
│   ├── models/
│   ├── repositories/
│   ├── services/
│   ├── tools/
│   └── static/
├── skills/debt-analysis/SKILL.md
├── memory/AGENTS.md
├── data/
├── specs/
└── tests/
```

## 3. `.env.example`

Debe incluir todas las variables sin secretos.

## 4. `.gitignore`

Debe excluir:

```text
.venv/
__pycache__/
.pytest_cache/
.env
data/*.db
logs/
coverage.xml
htmlcov/
```

Mantener `data/.gitkeep`.

## 5. Licencia

MIT.

## 6. Tests

### Unitarios

* repositorios;
* cálculos;
* tools;
* scoring de memoria;
* límites;
* schemas.

### Integración

* SQLite;
* Store;
* checkpointer;
* API;
* middleware;
* HITL.

### Escenarios E2E

* cliente 1001: $120.000 exigibles;
* cliente 1002: revisión y memoria candidata;
* cliente 1003: pago no imputado;
* cliente 1004: plan activo e incumplido;
* cliente 1005: inconsistencia;
* cliente 1006: reutilización de memoria.

## 7. LLM en tests

* Tests unitarios e integración usan modelos fake/stub.
* Tests reales con Gemini se marcan `@pytest.mark.live`.
* Por defecto `pytest` no debe consumir API.

## 8. README

Secciones obligatorias:

1. Qué demuestra.
2. Arquitectura.
3. Deep Agents, skills y subagentes.
4. Memoria selectiva y HITL.
5. Tokens, caching y métricas.
6. Modelo de datos.
7. Instalación Windows 11.
8. Configuración `.env`.
9. Inicialización y seed.
10. Ejecución.
11. Casos de prueba.
12. Ejecución de tests.
13. Estructura del repo.
14. Limitaciones.
15. Roadmap post-MVP.

## 9. Comandos documentados

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.db.init_db
python -m app.db.seed
uvicorn app.main:app --reload
```

Tests:

```powershell
pytest -m "not live" -q
pytest -m live -q
```

## 10. Calidad

* Type hints en código público.
* Errores controlados.
* Sin secretos.
* Formato consistente.
* Cobertura mínima objetivo: 80% en tools, services y middleware.

---

# FILE: F-008-pruebas-documentacion/acceptance-criteria.md

# F-008 — Criterios de aceptación

## AC-001 — Instalación limpia

En Windows 11 con Python 3.11+, los comandos del README levantan la aplicación.

## AC-002 — Sin Docker

No se requiere Docker, WSL, GPU ni Ollama.

## AC-003 — Tests sin costo

`pytest -m "not live"` no realiza llamadas externas.

## AC-004 — Suite

Todos los tests no live pasan.

## AC-005 — Escenarios

Los seis escenarios E2E producen resultados esperados.

## AC-006 — Memoria entre threads

El test E2E demuestra aprobación y reutilización en un thread nuevo.

## AC-007 — HITL tras reinicio

Una ejecución interrumpida puede reanudarse después de reiniciar la app.

## AC-008 — README

Una persona puede seguirlo sin consultar documentación adicional del proyecto.

## AC-009 — Repositorio limpio

No se versionan `.env`, bases generadas, caches ni secretos.

## AC-010 — Licencia

Existe `LICENSE` MIT.

---

# FILE: F-008-pruebas-documentacion/validation.md

# F-008 — Validación

## 1. Prueba desde cero

En una carpeta limpia:

```powershell
git clone <repo>
cd deep-agent-debt-lab
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.db.init_db
python -m app.db.seed
pytest -m "not live" -q
uvicorn app.main:app --reload
```

## 2. Verificación manual UI

* cargar página;
* consultar 1001;
* abrir panel técnico;
* consultar 1002;
* crear y aprobar memoria;
* abrir thread nuevo;
* consultar 1006;
* comparar memoria selectiva y completa.

## 3. Seguridad del repo

```powershell
git status --ignored
rg "AIza|GOOGLE_API_KEY=" . --glob '!*.example'
```

No deben aparecer secretos.

## 4. Calidad

```powershell
pytest --cov=app --cov-report=term-missing -m "not live"
```

Cobertura objetivo en módulos críticos: 80%.

## 5. Checklist final

* [ ] App inicia localmente.
* [ ] Seed determinista.
* [ ] Tools reales.
* [ ] Skill activada.
* [ ] Cuatro subagentes.
* [ ] Métricas persistidas.
* [ ] HITL bloqueante.
* [ ] Memoria aprobada entre threads.
* [ ] Límites controlados.
* [ ] UI funcional.
* [ ] README completo.
* [ ] LICENSE MIT.

---

# FILE: README.md

# Deep Agent Debt Lab — Especificaciones SDD

Este paquete contiene la definición completa del MVP en formato SDD.

## Orden de lectura

1. `00-memory-storage.md`
2. `F-001-fundaciones-datos/`
3. `F-002-tools-dominio/`
4. `F-003-agente-base/`
5. `F-004-middleware-metricas/`
6. `F-005-skill-subagentes/`
7. `F-006-memoria-hitl/`
8. `F-007-salvaguardas-eficiencia/`
9. `F-008-pruebas-documentacion/`

Cada feature contiene:

* `requirements.md`: definición funcional y técnica completa.
* `acceptance-criteria.md`: criterios observables y escenarios Given/When/Then.
* `validation.md`: procedimiento manual y automático de validación.

## Decisiones globales

* Python 3.11+.
* Ejecución local en Windows 11 con `venv`.
* FastAPI + Uvicorn.
* HTML, CSS y JavaScript sin framework.
* Deep Agents mediante `create_deep_agent`.
* LLM configurable por `.env`; valor inicial `google_genai:gemini-3.5-flash`.
* SQLite para dominio, auditoría, métricas, checkpoints y Store de memoria, en archivos separados.
* Sin Docker, autenticación, ERP/CRM, MCP, embeddings ni acciones reales en el MVP.
