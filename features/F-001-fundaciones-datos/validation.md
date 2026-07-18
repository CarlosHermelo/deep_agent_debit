---
status: Approved
feature: F-001
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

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
