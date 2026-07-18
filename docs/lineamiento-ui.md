---
status: Draft
doc: lineamiento-ui
updated: 2026-06-29
---

# Lineamiento UI

> Interfaz **funcional y mínima**, técnica. HTML + CSS + JS vanilla (sin React ni framework de
> frontend). Servida por FastAPI. Prioridad: claridad por sobre estética.

## Identidad visual

- **Sin logo.** Nombre visible: **Deep Agent Debt Lab**.
- Estética técnica, sobria, minimalista. **Tema claro.**
- Tipografía: **del sistema** (system font stack).
- Paleta:
  - Fondo: gris muy claro.
  - Paneles: blanco.
  - Color principal: **azul oscuro**.
  - Estados: **verde** = correcto/confirmado; **amarillo** = advertencia/pendiente; **rojo** =
    error / revisión pendiente; **gris** = propuesta provisional.
  - Bordes suaves, espaciado amplio.

## Layout

Dos columnas en desktop:

```
┌───────────────────────────────────────────────────────┐
│  Deep Agent Debt Lab                      [Historial]  │  header
├──────────────────────────────┬────────────────────────┤
│  IZQUIERDA (~65%)            │  DERECHA (~35%)         │
│  Interacción principal:      │  Panel técnico:         │
│   - campo de consulta        │   - skill cargada       │
│   - botón enviar             │   - subagentes          │
│   - conversación             │   - tools ejecutadas    │
│   - respuesta final          │   - memorias recuperadas│
│   - acciones HITL            │   - métricas (tokens,   │
│     (aprobar/corregir)       │     cache, latencia,    │
│                              │     costo)              │
│                              │   - estado revisión     │
│                              │   - ID y estado de exec │
└──────────────────────────────┴────────────────────────┘
```

- Header: nombre **Deep Agent Debt Lab** + acceso al **historial de ejecuciones**.
- Las secciones del **panel técnico son colapsables** (evitar saturación visual).

## Control humano (HITL) en la interfaz

Se opera en la misma interfaz mediante **tarjetas de revisión**.

### Memorias candidatas
Tarjeta con:
- tipo de memoria,
- texto propuesto,
- motivo por el que se propone,
- ejecución de origen,
- botones **Aprobar**, **Rechazar**, **Editar y aprobar**.

La respuesta puede mostrarse, pero la **memoria no se persiste hasta que el operador la apruebe**.
La escritura en memoria usa una **interrupción real del flujo**.

### Conclusiones ambiguas
Aviso **amarillo** con estado **"Pendiente de revisión humana"**, presentando:
- conclusión provisional,
- evidencia disponible,
- inconsistencia detectada,
- motivo de la revisión,
- botones **Confirmar conclusión**, **Corregir**, **Rechazar**.

La respuesta se visualiza como **provisional** y **no** queda marcada como conclusión válida hasta
que el operador interviene.

### Comportamiento bloqueante (respecto de la acción sensible)
- Una memoria candidata **no se guarda** hasta su aprobación.
- Una conclusión ambigua **no se confirma** como definitiva hasta su revisión.
- El **estado de la ejecución se conserva** para continuar desde el punto de interrupción tras la
  decisión humana.

### Códigos de color de estado
| Color | Significado |
|-------|-------------|
| Verde | Aprobado / confirmado |
| Amarillo | Pendiente de revisión |
| Rojo | Rechazado / error |
| Gris | Propuesta provisional |

## Responsive

- **Desktop-first** (target: la máquina del operador). No es mobile-first.
- En pantallas angostas las columnas **se apilan**: primero la conversación, luego el panel técnico.
- Alcanza con que sea **usable** en pantalla chica; no se busca una experiencia móvil pulida.

## Accesibilidad

- **Buenas prácticas básicas** (default elegido, no requisito formal WCAG): HTML semántico, labels
  en inputs, contraste suficiente para los colores de estado, foco visible por teclado.
- Sin compromiso de conformidad WCAG AA formal en el MVP.

## Mockups

- No se diseñan mockups para el MVP. (Carpeta `design/mockups/` disponible para el futuro.)

## Manejo de errores de UX relevantes

- Si la llamada al modelo es bloqueada (proxy/firewall) o falla la conectividad, la interfaz debe
  **informar claramente el error de conectividad** (ver `architecture.md`).
- Si el proveedor no informa tokens cacheados, mostrar `no_reportado` (ver `lineamiento-tokens.md`).
- Si se excede una salvaguarda de tokens/tiempo, mostrar el estado **"límite excedido"** con el motivo.

> _Decisiones tomadas por defecto ante "que sea simple": tema claro, system fonts, responsive solo
> apilable, accesibilidad básica, sin mockups. Ajustables si el usuario lo pide._
