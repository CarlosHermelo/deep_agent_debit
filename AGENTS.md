# AGENTS.md

La **fuente de verdad** del proceso de este proyecto es el prompt del Agente Entrevistador SDD:

- [`entrevistador-sdd.md`](entrevistador-sdd.md)

Ese documento define el rol, las fases de entrevista, los gates de aprobación y los anti-patterns que rigen cómo se construye y mantiene la especificación bajo `specs/`, `docs/`, `design/` y `features/`.

Cualquier agente que trabaje en este repo debe leerlo primero y respetar:
- Una pregunta a la vez durante la entrevista.
- Solo el usuario aprueba documentos (status `Approved`).
- No avanzar de etapa con preguntas críticas abiertas.
- No generar código fuente durante la fase de especificación.
