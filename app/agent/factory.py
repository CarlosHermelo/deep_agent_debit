"""F-003/F-005/F-006 — Construcción del supervisor Deep Agents.

Lazy y guarded: el agente solo se arma cuando hay modelo configurado. La app
puede levantar (health) sin API key.
"""
from __future__ import annotations

from app import config

SKILLS_DIR = config.PROJECT_ROOT / "skills"
SKILL_FILE = SKILLS_DIR / "debt-analysis" / "SKILL.md"
MEMORY_FILE = config.PROJECT_ROOT / "memory" / "AGENTS.md"


def _strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return text.strip()


def build_system_prompt() -> str:
    """Prompt del supervisor + política de memoria + procedimiento de la skill.

    Se inyecta el contenido de SKILL.md y memory/AGENTS.md al construir el agente
    (lectura confiable desde disco), en vez de depender de que el agente navegue el
    filesystem en tiempo de ejecución (poco confiable en Windows).
    """
    from app.agent.prompts import SUPERVISOR_PROMPT

    parts = [SUPERVISOR_PROMPT]
    if MEMORY_FILE.exists():
        parts.append("\n\n## POLÍTICA DE MEMORIA\n" + _strip_frontmatter(
            MEMORY_FILE.read_text(encoding="utf-8")))
    if SKILL_FILE.exists():
        parts.append("\n\n## SKILL: debt-analysis (procedimiento)\n" + _strip_frontmatter(
            SKILL_FILE.read_text(encoding="utf-8")))
    return "".join(parts)


def get_model():
    """Construye el chat model desde la config (requiere GOOGLE_API_KEY)."""
    from langchain.chat_models import init_chat_model

    return init_chat_model(
        config.MODEL_ID,
        max_tokens=config.MAX_OUTPUT_TOKENS_PER_CALL,
    )


def build_agent(checkpointer=None, store=None):
    """Arma el supervisor con tools, subagentes, skill, memoria, HITL y middleware."""
    from deepagents import create_deep_agent

    from app.agent.middleware.instrumentation import ModelMetricsMiddleware, ToolTraceMiddleware
    from app.agent.middleware.selective_memory import SelectiveMemoryMiddleware
    from app.agent.memory_tools import MEMORY_TOOLS, SENSITIVE_TOOLS
    from app.agent.subagents import ALL_SUBAGENTS
    from app.tools.domain_tools import ALL_TOOLS

    interrupt_on = {name: True for name in SENSITIVE_TOOLS}

    return create_deep_agent(
        model=get_model(),
        tools=[*ALL_TOOLS, *MEMORY_TOOLS],
        system_prompt=build_system_prompt(),
        subagents=ALL_SUBAGENTS,
        interrupt_on=interrupt_on,
        middleware=[
            SelectiveMemoryMiddleware(),
            ModelMetricsMiddleware(),
            ToolTraceMiddleware(),
        ],
        checkpointer=checkpointer,
        store=store,
    )
