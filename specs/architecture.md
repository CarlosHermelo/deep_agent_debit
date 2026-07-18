---
status: Approved
doc: architecture
updated: 2026-06-29
approved: 2026-06-29
---

# Arquitectura e infraestructura

## Resumen

Demo local de una aplicación agéntica con **Deep Agents**, ejecutada con la **menor
infraestructura posible**: una app web simple (FastAPI + frontend vanilla) que corre en la
máquina del operador, con datos simulados en SQLite y consumo de un LLM vía API externa.

## Stack tecnológico

| Capa | Tecnología |
|------|------------|
| Lenguaje | Python 3.11+ |
| Orquestación agéntica | Paquete oficial `deepagents` (LangChain), agente principal vía `create_deep_agent` |
| Runtime agéntico (interno) | LangChain (base) + LangGraph (ejecución durable). No se usa LangGraph directo. |
| Backend web | FastAPI, servido con Uvicorn |
| Frontend | HTML + CSS + JavaScript vanilla (sin React ni framework de frontend) |
| Datos | SQLite (datos simulados) |
| Memoria | Archivos de memoria dentro de la carpeta del proyecto |
| Modelo LLM | API externa configurable por `.env` |

> Detalle de capacidades de `deepagents` aprovechadas: tools, skills, memoria, subagentes,
> gestión de contexto, compactación y human-in-the-loop. → ver **ADR-001**.

## Topología

- **Monolito local** de un solo proceso: FastAPI sirve tanto la API como los archivos estáticos
  del frontend. No hay microservicios ni servicios externos adicionales (sin MCP en el MVP).

## Interfaz / interacción

App web de **una pantalla**, funcional y mínima (no diseño avanzado). Permite:

1. Escribir una consulta.
2. Ver la respuesta del agente.
3. Consultar la información técnica de la ejecución:
   - skill utilizada,
   - subagentes invocados,
   - tools ejecutadas,
   - memorias recuperadas,
   - tokens y métricas disponibles,
   - estado de revisión humana.

Desde esa misma interfaz el operador **aprueba, rechaza o corrige** memorias candidatas y
conclusiones ambiguas (human-in-the-loop). El lineamiento de UI se detalla en
`docs/lineamiento-ui.md` (Fase 1.4).

## Ejecución y dependencias

Ejecución **local**, directa con Python (sin Docker / Docker Compose / Ollama):

```bash
python -m venv .venv
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Entorno virtual con `venv`, dependencias vía `pip` (`requirements.txt`).
- SQLite y archivos de memoria **dentro de la carpeta del proyecto**.

## Configuración del modelo (`.env`)

```env
MODEL_PROVIDER=google_genai
MODEL_NAME=gemini-3.5-flash
GOOGLE_API_KEY=
```

> El ID exacto del modelo está pendiente de validación (ver **A-001** en `assumptions.md`); se
> confirma en la Fase 1.3 (lineamiento de tokens). El modelo es **configurable por env vars**,
> por lo que cambiar de proveedor/ID no debería requerir tocar código.

## CI/CD

**Ninguno.** Se corre y prueba a mano. Sin GitHub Actions ni pipelines en el MVP.

## Restricciones de entorno

- **SO objetivo:** Windows 11 (desarrollo y ejecución).
- **Python:** 3.11 o superior.
- **Portabilidad básica:** rutas gestionadas con `pathlib`; evitar rutas absolutas y dependencias
  innecesarias del SO. El MVP está orientado a Windows pero el código no debe atarse a él.
- **Conectividad:** se requiere internet para consumir la API de Gemini. La clave va en `.env`.
- **Proxy/firewall corporativo:** no se contempla inicialmente. Si la llamada externa es
  bloqueada, la aplicación **debe informar claramente el error de conectividad** (requisito de UX).
- **No se requiere:** Docker, WSL, Linux, GPU ni modelo instalado localmente.

## Decisiones relacionadas

- **ADR-001** — Framework de orquestación agéntica: `deepagents` (LangChain).
