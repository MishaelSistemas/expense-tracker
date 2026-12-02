"""Monthly budget domain entity."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from expense_tracker.domain.category import Category
from expense_tracker.domain.errors import InvalidBudgetError, InvalidCategoryError


@dataclass(frozen=True)
class Budget:
    """Immutable monthly budget for a specific category."""

    category: Category
    monthly_amount: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.category, Category):
            valid = ", ".join(c.value for c in Category)
            raise InvalidCategoryError(
                f"Categoría inválida: {self.category!r}. Las categorías válidas son: {valid}."
            )
        if (
            not isinstance(self.monthly_amount, Decimal)
            or not self.monthly_amount.is_finite()
            or self.monthly_amount <= Decimal("0")
        ):
            raise InvalidBudgetError("El presupuesto mensual debe ser mayor a 0 Bs.")
