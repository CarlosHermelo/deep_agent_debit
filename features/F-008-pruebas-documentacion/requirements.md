---
status: Approved
feature: F-008
doc: requirements
updated: 2026-06-29
approved: 2026-06-29
---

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
