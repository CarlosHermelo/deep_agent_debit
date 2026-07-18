---
status: Approved
feature: F-008
doc: validation
updated: 2026-06-29
approved: 2026-06-29
---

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
