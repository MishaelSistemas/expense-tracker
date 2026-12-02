"""Budget status value object and pure status evaluation function."""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum

from expense_tracker.domain.errors import InvalidBudgetError
from expense_tracker.domain.policy import ALERT_THRESHOLD_PERCENT


class BudgetStatus(StrEnum):
    """Spending status relative to a category's monthly budget."""

    OK = "OK"
    NEAR_LIMIT = "CERCA DEL LÍMITE"
    EXCEEDED = "EXCEDIDO"
    NO_BUDGET = "SIN PRESUPUESTO"


def evaluate_status(spent: Decimal, budget: Decimal | None) -> BudgetStatus:
    """Evaluate spending status against a monthly budget."""
    if budget is None:
        return BudgetStatus.NO_BUDGET
    if budget <= Decimal("0"):
        raise InvalidBudgetError("El presupuesto mensual debe ser mayor a 0 Bs.")
    if spent > budget:
        return BudgetStatus.EXCEEDED
    if spent * Decimal(100) >= budget * Decimal(ALERT_THRESHOLD_PERCENT):
        return BudgetStatus.NEAR_LIMIT
    return BudgetStatus.OK
