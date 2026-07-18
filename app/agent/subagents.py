"""F-005 — Cuatro subagentes especializados con tools acotadas por dominio."""
from __future__ import annotations

from app.tools.domain_tools import (
    get_claims, get_client, get_debt_snapshot, get_invoices, get_payment_plans, get_payments,
)

BILLING = {
    "name": "billing-subagent",
    "description": "Analiza facturas: saldos por factura, vencimientos e inconsistencias de estado.",
    "system_prompt": (
        "Sos el subagente de facturación. Usá get_client y get_invoices. Reportá saldos por "
        "factura, vencimientos, inconsistencias de estado y evidencia (IDs de factura). "
        "Devolvé un informe estructurado, sin conclusiones de deuda final."
    ),
    "tools": [get_client, get_invoices],
}

PAYMENTS = {
    "name": "payments-subagent",
    "description": "Analiza pagos: imputados, no imputados e imputaciones parciales.",
    "system_prompt": (
        "Sos el subagente de pagos. Usá get_payments. Reportá pagos asignados, no asignados, "
        "imputaciones parciales y evidencia (IDs de pago). Informe estructurado, sin conclusiones finales."
    ),
    "tools": [get_payments],
}

CONTRACTUAL = {
    "name": "contractual-subagent",
    "description": "Analiza reclamos y planes de pago (activos e incumplidos).",
    "system_prompt": (
        "Sos el subagente de situación contractual. Usá get_claims y get_payment_plans. Reportá "
        "reclamos abiertos, planes activos e incumplidos y sus efectos observables. Informe estructurado."
    ),
    "tools": [get_claims, get_payment_plans],
}

VALIDATOR = {
    "name": "validator-subagent",
    "description": "Valida aritmética y consistencia comparando contra get_debt_snapshot.",
    "system_prompt": (
        "Sos el subagente validador. Usá get_debt_snapshot para validar la aritmética y comparar "
        "los resúmenes recibidos contra los hechos calculados. Detectá contradicciones y decidí si "
        "se requiere revisión humana. No accedés a otras tools de dominio."
    ),
    "tools": [get_debt_snapshot],
}

ALL_SUBAGENTS = [BILLING, PAYMENTS, CONTRACTUAL, VALIDATOR]
