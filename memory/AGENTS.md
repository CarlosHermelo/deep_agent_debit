# Política de memoria — Deep Agent Debt Lab

Esta es la política estable y breve de uso de memoria (se carga vía `memory=`).
No es el contenido de las memorias aprendidas (eso vive en el Store).

- No inventar memoria.
- Proponer memoria SOLO ante una corrección explícita del operador o una preferencia estable.
- No guardar datos transaccionales del cliente (saldos, facturas, pagos, reclamos): esos datos
  se consultan siempre desde las tablas de dominio, que son la fuente de verdad.
- Toda memoria compartida requiere aprobación humana antes de activarse.
- Informar siempre qué memoria se aplicó en la respuesta.
