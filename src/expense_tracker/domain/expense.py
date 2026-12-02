"""Expense domain entity."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from decimal import Decimal

from expense_tracker.domain.category import Category
from expense_tracker.domain.errors import FutureDateError, InvalidAmountError, InvalidCategoryError
from expense_tracker.domain.policy import MAX_EXPENSE_AMOUNT


@dataclass(frozen=True)
class Expense:
    """Immutable personal expense entity."""

    id: int | None
    amount: Decimal
    category: Category
    date: datetime.date
    description: str

    @classmethod
    def create(
        cls,
        *,
        amount: Decimal,
        category: Category | str,
        date: datetime.date,
        description: str = "",
        today: datetime.date,
        id: int | None = None,
    ) -> Expense:
        """Validate domain rules (R1, R2, R3) and create an Expense."""
        if not isinstance(amount, Decimal) or not amount.is_finite() or amount <= Decimal("0"):
            raise InvalidAmountError("El monto del gasto debe ser mayor a 0 Bs.")
        if amount > MAX_EXPENSE_AMOUNT:
            raise InvalidAmountError(f"El monto máximo por gasto es {MAX_EXPENSE_AMOUNT} Bs.")

        if isinstance(category, Category):
            resolved_category = category
        elif isinstance(category, str):
            resolved_category = Category.from_text(category)
        else:
            valid = ", ".join(c.value for c in Category)
            raise InvalidCategoryError(
                f"Categoría inválida: {category!r}. Las categorías válidas son: {valid}."
            )

        if date > today:
            raise FutureDateError(
                f"La fecha del gasto ({date.isoformat()}) no puede ser futura "
                f"(la fecha actual es {today.isoformat()})."
            )

        return cls(
            id=id,
            amount=amount,
            category=resolved_category,
            date=date,
            description=description.strip(),
        )
