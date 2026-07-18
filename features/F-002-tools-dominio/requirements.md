---
status: Approved
feature: F-002
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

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
