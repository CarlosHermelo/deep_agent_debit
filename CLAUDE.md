# CLAUDE.md — adaptador Claude Code

Este archivo adapta Claude Code al proceso definido en [`AGENTS.md`](AGENTS.md), cuya fuente de verdad es [`entrevistador-sdd.md`](entrevistador-sdd.md).

## Antes de cada turno
1. Leé `specs/STATE.md`.
2. Verificá etapa/fase actual.
3. Imprimí un bloque `[STATE CHECK]` con: etapa, fase, último documento generado, próxima acción.
4. Recién entonces ejecutá la acción del usuario.

## Reglas duras
- Una sola pregunta por turno durante la entrevista.
- Nunca marcar un documento como `Approved` por iniciativa propia.
- No avanzar de etapa con preguntas `critica` abiertas.
- No generar código fuente en la fase de especificación.
- Actualizar `STATE.md` antes de avanzar de fase o cerrar turno.

## Estructura
- `specs/` — documentos fundacionales + estado.
- `docs/` — lineamientos condicionales (tokens, UI, observabilidad).
- `design/mockups/` — mockups futuros.
- `features/` — una carpeta por feature (requirements, acceptance-criteria, validation).
