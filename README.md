# Deep Agent Debt Lab

Prototipo demostrativo de una aplicación agéntica con **Deep Agents** que analiza el estado de
deuda de un cliente integrando **tools, skills, subagentes, memoria selectiva, control humano
(HITL), trazabilidad y eficiencia de tokens**. Caso de referencia didáctico, no un sistema
productivo de cobranzas.

## 1. Qué demuestra
- Orquestación con `deepagents` (`create_deep_agent`) sobre LangChain + LangGraph.
- Tools de dominio de solo lectura como fuente de verdad (SQLite).
- Skill `debt-analysis` de carga progresiva y 4 subagentes especializados.
- Memoria de largo plazo aprobada por una persona, recuperada selectivamente (máx 3, sin embeddings).
- Control humano bloqueante con interrupciones reales de LangGraph y reanudación desde checkpoint.
- Métricas por llamada al modelo (tokens, cache, latencia, costo) y comparación de ejecuciones.
- Salvaguardas configurables (llamadas, tokens, tiempo).

## 2. Arquitectura
- **Backend:** Python 3.11+, FastAPI + Uvicorn.
- **Frontend:** HTML/CSS/JS vanilla (sin framework), dos columnas + panel técnico.
- **Agente:** `deepagents` (LangChain base, LangGraph runtime).
- **Persistencia (3 bases, una responsabilidad cada una):**
  - `data/app.db` — dominio, auditoría, métricas y decisiones humanas.
  - `data/checkpoints.db` — checkpointer de LangGraph (estado/reanudación).
  - `data/memory_store.db` — Store de LangGraph (memoria de largo plazo aprobada).

## 3. Memoria selectiva y HITL
La memoria aprendida se guarda solo tras aprobación humana (`commit_memory`, con interrupt). La
recuperación es por filtrado + puntaje formal (sin embeddings), máximo 3 memorias y 1200 tokens.
Ver `features/00-memory-storage.md`.

## 4. Tokens, caching y métricas
Una fila por llamada al modelo en `model_calls`; los totales se agregan. Solo se usa el caching
del proveedor; si no lo informa, se muestra `no_reportado` (nunca se inventa). Costo estimado solo
si hay precios configurados.

## 5. Modelo de datos
Ver `specs/data-model.md` y `features/F-001-fundaciones-datos/`.

## 6. Instalación (Windows 11, Python 3.11+)
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env   # completar GOOGLE_API_KEY
```

## 7. Configuración (`.env`)
```env
MODEL_PROVIDER=google_genai
MODEL_NAME=gemini-3.5-flash
GOOGLE_API_KEY=
DEMO_REFERENCE_DATE=2026-06-29
```
> El identificador `gemini-3.5-flash` está pendiente de validación (ver `specs/assumptions.md`,
> A-001). El modelo es configurable por env vars.

## 8. Inicialización y seed
```powershell
python -m app.db.reset_db   # opcional: borra las bases
python -m app.db.init_db    # crea las 3 bases
python -m app.db.seed       # carga el dataset 1001–1006 (idempotente)
```

## 9. Ejecución
```powershell
uvicorn app.main:app --reload
```
Abrir http://127.0.0.1:8000 — escribir, p. ej., *“Analizá la deuda del cliente 1001”*.
Sin `GOOGLE_API_KEY` la app levanta y el panel funciona, pero el chat responde 503
(`model_not_configured`).

## 10. Casos de prueba (seed)
| Cliente | Escenario | Resultado esperado |
|--------|-----------|--------------------|
| 1001 | deuda simple + pago multi-factura | $120.000 exigible |
| 1002 | reclamo abierto | requiere revisión / genera memoria |
| 1003 | pago no imputado | $60.000 sin imputar |
| 1004 | plan activo + incumplido | $120.000 en plan / $80.000 exigible |
| 1005 | inconsistencia | saldo $0 con estado `pending` |
| 1006 | reutilización de memoria | deuda observada $90.000 tras aprobar la regla |

## 11. Tests
```powershell
pytest -m "not live"   # no consume API
pytest -m live         # tests reales contra Gemini (requiere API key)
```

## 12. Estructura
```
app/        config, db, repositories, tools, services, agent, api, static
skills/     debt-analysis/SKILL.md
memory/     AGENTS.md (política estable de memoria)
specs/      documentos fundacionales (SDD) + ADRs
features/   especificación por feature (F-001..F-008)
tests/      unit, integration, scenarios
data/       bases SQLite (generadas; ignoradas por git)
```

## 13. Limitaciones (MVP)
Sin autenticación real, ERP/CRM, acciones reales, Docker, embeddings, multi-tenant ni deploy
cloud. Un solo operador local. Ver `specs/mission.md`.

## 14. Roadmap post-MVP
Memoria semántica, estrategia multimodelo, nuevos casos, integración externa/MCP, auth+roles,
acciones reales, infraestructura/CI. Ver `specs/roadmap.md`.

## Licencia
MIT — ver `LICENSE`.
