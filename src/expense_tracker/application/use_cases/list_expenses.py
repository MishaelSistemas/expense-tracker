"""Use case to list expenses for a given month and optional category."""

from __future__ import annotations

from decimal import Decimal

from expense_tracker.application.dto import ExpenseItem, ListExpensesInput, ListExpensesOutput
from expense_tracker.application.ports import ExpenseRepository
from expense_tracker.domain import Category


class ListExpensesUseCase:
    """Retrieve expenses for a month, optionally filtered by category, ordered by date."""

    def __init__(self, repository: ExpenseRepository) -> None:
        self._repository = repository

    def execute(self, input_dto: ListExpensesInput) -> ListExpensesOutput:
        """List matching expenses sorted by date and compute their total."""
        category = (
            Category.from_text(input_dto.category) if input_dto.category is not None else None
        )
        expenses = self._repository.list_expenses(
            year=input_dto.year,
            month=input_dto.month,
            category=category,
        )
        sorted_expenses = sorted(expenses, key=lambda item: (item.date, item.id or 0))

        items = tuple(
            ExpenseItem(
                id=item.id if item.id is not None else 0,
                amount=item.amount,
                category=item.category.value,
                date=item.date,
                description=item.description,
            )
            for item in sorted_expenses
        )
        total = sum((item.amount for item in sorted_expenses), Decimal("0"))

        return ListExpensesOutput(
            year=input_dto.year,
            month=input_dto.month,
            category=category.value if category is not None else None,
            expenses=items,
            total=total,
        )
