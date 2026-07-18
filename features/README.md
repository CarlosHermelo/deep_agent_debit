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
