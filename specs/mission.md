---
status: Approved
doc: mission
updated: 2026-06-29
approved: 2026-06-29
---

# Misión

## Qué se construye y para quién

Un **prototipo demostrativo** de una aplicación agéntica basada en **Deep Agents**, capaz de
analizar el **estado de deuda de un cliente** integrando *tools*, *skills*, *subagentes*,
*memoria selectiva* y *control humano* (human-in-the-loop).

Dirigido a **desarrolladores, arquitectos y profesionales de IA** que quieran comprender y
probar cómo aplicar estas capacidades en un caso empresarial simple pero completo.

## Qué problema resuelve

El valor principal es **didáctico y de referencia**: mostrar, mediante un caso empresarial
concreto y ejecutable, cómo se construye una arquitectura con Deep Agents que integre tools,
skills, subagentes, memoria selectiva, control humano, **trazabilidad** y **eficiencia de tokens**.

El análisis de deuda aporta un **valor de negocio realista** —obliga a combinar facturas, pagos,
reclamos y planes de pago— pero en esta primera versión funciona como **caso demostrativo**, no
como sistema productivo de cobranzas.

## Usuarios y roles

### Operador real (1)
El desarrollador/arquitecto que ejecuta la demo. Esa misma persona asume el rol de **control
humano**: aprueba o rechaza memorias candidatas y revisa conclusiones ambiguas.

### Roles lógicos del dominio simulado
- **Analista de cobranzas:** consulta el estado de deuda de los clientes y recibe el análisis del agente.
- **Supervisor de cobranzas:** interviene cuando el agente detecta inconsistencias, pagos no
  imputados, reclamos abiertos o decisiones que requieren aprobación.

En la v1 ambos roles pueden ser representados por la **misma persona** en la interfaz, pero se
mantienen **separados conceptualmente** para demostrar el flujo de human-in-the-loop.

## Fuera del MVP (alcance explícitamente excluido)

- Autenticación y gestión real de usuarios, roles y permisos.
- Integración con ERP, CRM o sistemas productivos de cobranzas.
- Ejecución de acciones reales sobre clientes (enviar comunicaciones, registrar pagos, generar
  planes vinculantes).
- Concurrencia elevada, escalabilidad, alta disponibilidad y arquitectura multi-tenant.
- Persistencia productiva, backups, auditoría formal y cumplimiento normativo.
- Entrenamiento, fine-tuning o alojamiento de modelos propios.
- Despliegue productivo en infraestructura cloud.
- Interfaz avanzada o aplicación móvil.
- Integración mediante MCP o servicios externos adicionales.
- Soporte para múltiples casos de uso de negocio: el MVP implementa **únicamente** el análisis de deuda.
- Automatización de decisiones críticas sin aprobación humana.

## Restricciones que enmarcan el MVP

- Datos **simulados** en **SQLite**.
- **Un único operador** de demo.
- Modelo **LLM configurable por variables de entorno**.
- Finalidad: **demostrar** el funcionamiento de Deep Agents, no operar un proceso real de cobranzas.

> _Nota: las restricciones de stack se detallan y formalizan en `architecture.md` (Fase 1.2)._
