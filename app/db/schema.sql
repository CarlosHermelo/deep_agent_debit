-- F-001 — Esquema de `app.db` (dominio + plataforma/auditoría).
-- Idempotente: CREATE ... IF NOT EXISTS.
-- checkpoints.db y memory_store.db los administra LangGraph (no se definen acá).

-- ============================ DOMINIO ============================

CREATE TABLE IF NOT EXISTS clients (
  id_client   INTEGER PRIMARY KEY,
  name        TEXT NOT NULL,
  document    TEXT NOT NULL UNIQUE,
  email       TEXT NULL,
  created_at  DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS invoices (
  id_invoice    INTEGER PRIMARY KEY,
  id_client     INTEGER NOT NULL,
  number        TEXT NOT NULL UNIQUE,
  issue_date    DATE NOT NULL,
  due_date      DATE NOT NULL,
  total_amount  NUMERIC NOT NULL CHECK(total_amount > 0),
  status        TEXT NOT NULL CHECK(status IN ('pending','partially_paid','paid','cancelled')),
  created_at    DATETIME NOT NULL,
  FOREIGN KEY(id_client) REFERENCES clients(id_client)
);

CREATE TABLE IF NOT EXISTS payments (
  id_payment    INTEGER PRIMARY KEY,
  id_client     INTEGER NOT NULL,
  payment_date  DATE NOT NULL,
  amount        NUMERIC NOT NULL CHECK(amount > 0),
  method        TEXT NOT NULL CHECK(method IN ('bank_transfer','cash','card','other')),
  status        TEXT NOT NULL CHECK(status IN ('unallocated','partially_allocated','allocated','cancelled')),
  reference     TEXT NULL,
  created_at    DATETIME NOT NULL,
  FOREIGN KEY(id_client) REFERENCES clients(id_client)
);

CREATE TABLE IF NOT EXISTS payment_allocations (
  id_allocation     INTEGER PRIMARY KEY,
  id_payment        INTEGER NOT NULL,
  id_invoice        INTEGER NOT NULL,
  allocated_amount  NUMERIC NOT NULL CHECK(allocated_amount > 0),
  allocation_date   DATE NOT NULL,
  created_at        DATETIME NOT NULL,
  UNIQUE(id_payment, id_invoice),
  FOREIGN KEY(id_payment) REFERENCES payments(id_payment),
  FOREIGN KEY(id_invoice) REFERENCES invoices(id_invoice)
);

CREATE TABLE IF NOT EXISTS claims (
  id_claim    INTEGER PRIMARY KEY,
  id_invoice  INTEGER NOT NULL,
  reason      TEXT NOT NULL,
  status      TEXT NOT NULL CHECK(status IN ('open','in_progress','resolved','rejected')),
  opened_at   DATE NOT NULL,
  closed_at   DATE NULL,
  resolution  TEXT NULL,
  created_at  DATETIME NOT NULL,
  FOREIGN KEY(id_invoice) REFERENCES invoices(id_invoice)
);

CREATE TABLE IF NOT EXISTS payment_plans (
  id_plan             INTEGER PRIMARY KEY,
  id_client           INTEGER NOT NULL,
  start_date          DATE NOT NULL,
  installment_count   INTEGER NOT NULL CHECK(installment_count > 0),
  installment_amount  NUMERIC NOT NULL CHECK(installment_amount > 0),
  total_amount        NUMERIC NOT NULL CHECK(total_amount > 0),
  status              TEXT NOT NULL CHECK(status IN ('active','completed','defaulted','cancelled')),
  created_at          DATETIME NOT NULL,
  FOREIGN KEY(id_client) REFERENCES clients(id_client)
);

CREATE TABLE IF NOT EXISTS plan_invoices (
  id_plan          INTEGER NOT NULL,
  id_invoice       INTEGER NOT NULL,
  included_amount  NUMERIC NOT NULL CHECK(included_amount > 0),
  PRIMARY KEY(id_plan, id_invoice),
  FOREIGN KEY(id_plan) REFERENCES payment_plans(id_plan),
  FOREIGN KEY(id_invoice) REFERENCES invoices(id_invoice)
);

-- ========================== PLATAFORMA ==========================

CREATE TABLE IF NOT EXISTS executions (
  id_execution           TEXT PRIMARY KEY,
  thread_id              TEXT NOT NULL,
  id_client              INTEGER NULL,
  query                  TEXT NOT NULL,
  response               TEXT NULL,
  status                 TEXT NOT NULL CHECK(status IN (
                           'running','interrupted','pending_review','completed',
                           'limit_exceeded','error','cancelled'
                         )),
  requires_human_review  INTEGER NOT NULL DEFAULT 0,
  interrupt_reason       TEXT NULL,
  error_code             TEXT NULL,
  error_message          TEXT NULL,
  memory_mode            TEXT NOT NULL DEFAULT 'selective' CHECK(memory_mode IN ('selective','full')),
  created_at             DATETIME NOT NULL,
  finished_at            DATETIME NULL,
  FOREIGN KEY(id_client) REFERENCES clients(id_client)
);

CREATE TABLE IF NOT EXISTS model_calls (
  id_model_call       INTEGER PRIMARY KEY AUTOINCREMENT,
  id_execution        TEXT NOT NULL,
  call_number         INTEGER NOT NULL,
  component_type      TEXT NOT NULL CHECK(component_type IN (
                        'supervisor','subagent','validator','memory','compaction','unknown'
                      )),
  component_name      TEXT NOT NULL,
  model               TEXT NOT NULL,
  input_tokens        INTEGER NULL,
  output_tokens       INTEGER NULL,
  total_tokens        INTEGER NULL,
  cached_input_tokens INTEGER NULL,
  cache_hit_pct       NUMERIC NULL,
  latency_ms          INTEGER NOT NULL,
  estimated_cost      NUMERIC NULL,
  created_at          DATETIME NOT NULL,
  FOREIGN KEY(id_execution) REFERENCES executions(id_execution)
);

CREATE TABLE IF NOT EXISTS execution_events (
  id_event      INTEGER PRIMARY KEY AUTOINCREMENT,
  id_execution  TEXT NOT NULL,
  event_type    TEXT NOT NULL,
  component     TEXT NULL,
  payload_json  TEXT NOT NULL DEFAULT '{}',
  created_at    DATETIME NOT NULL,
  FOREIGN KEY(id_execution) REFERENCES executions(id_execution)
);

CREATE TABLE IF NOT EXISTS memory_candidates (
  id_candidate         TEXT PRIMARY KEY,
  source_execution_id  TEXT NOT NULL,
  source_thread_id     TEXT NOT NULL,
  candidate_type       TEXT NOT NULL CHECK(candidate_type IN (
                         'business_rule','human_correction','operator_preference','client_context'
                       )),
  scope                TEXT NOT NULL CHECK(scope IN ('global','client')),
  client_id            INTEGER NULL,
  content_proposed     TEXT NOT NULL,
  content_final        TEXT NULL,
  tags_json            TEXT NOT NULL,
  priority             INTEGER NOT NULL DEFAULT 3 CHECK(priority BETWEEN 1 AND 5),
  reason               TEXT NOT NULL,
  status               TEXT NOT NULL CHECK(status IN (
                         'pending','approved','edited_and_approved','rejected','cancelled'
                       )),
  reviewed_by          TEXT NULL,
  reviewed_at          DATETIME NULL,
  store_namespace      TEXT NULL,
  store_key            TEXT NULL,
  created_at           DATETIME NOT NULL,
  CHECK((scope = 'global' AND client_id IS NULL) OR (scope = 'client' AND client_id IS NOT NULL)),
  FOREIGN KEY(source_execution_id) REFERENCES executions(id_execution),
  FOREIGN KEY(client_id) REFERENCES clients(id_client)
);

CREATE TABLE IF NOT EXISTS human_reviews (
  id_review              INTEGER PRIMARY KEY AUTOINCREMENT,
  id_execution           TEXT NOT NULL,
  review_type            TEXT NOT NULL CHECK(review_type IN ('memory','conclusion')),
  decision               TEXT NOT NULL CHECK(decision IN ('approved','rejected','edited_and_approved')),
  original_payload_json  TEXT NOT NULL,
  final_payload_json     TEXT NULL,
  reviewed_by            TEXT NOT NULL DEFAULT 'local_operator',
  created_at             DATETIME NOT NULL,
  FOREIGN KEY(id_execution) REFERENCES executions(id_execution)
);

-- ============================ ÍNDICES ============================

CREATE INDEX IF NOT EXISTS idx_invoices_client_due       ON invoices(id_client, due_date);
CREATE INDEX IF NOT EXISTS idx_payments_client_date      ON payments(id_client, payment_date);
CREATE INDEX IF NOT EXISTS idx_claims_invoice_status     ON claims(id_invoice, status);
CREATE INDEX IF NOT EXISTS idx_plans_client_status       ON payment_plans(id_client, status);
CREATE INDEX IF NOT EXISTS idx_executions_thread_created ON executions(thread_id, created_at);
CREATE INDEX IF NOT EXISTS idx_events_exec_created       ON execution_events(id_execution, created_at);
CREATE INDEX IF NOT EXISTS idx_modelcalls_exec_call      ON model_calls(id_execution, call_number);
CREATE INDEX IF NOT EXISTS idx_memcand_status_created    ON memory_candidates(status, created_at);
