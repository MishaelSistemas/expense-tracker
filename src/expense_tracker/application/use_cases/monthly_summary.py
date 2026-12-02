"""Use case to build a monthly budget summary across all categories."""

from __future__ import annotations

from decimal import Decimal

from expense_tracker.application.dto import (
    MonthlySummaryInput,
    MonthlySummaryOutput,
    SummaryRow,
)
from expense_tracker.application.ports import ExpenseRepository
from expense_tracker.domain import Category, evaluate_status


class MonthlySummaryUseCase:
    """Compute monthly spending, remaining budget, and status for all categories."""

    def __init__(self, repository: ExpenseRepository) -> None:
        self._repository = repository

    def execute(self, input_dto: MonthlySummaryInput) -> MonthlySummaryOutput:
        """Return a summary row for every domain category in enum order."""
        expenses = self._repository.list_expenses(year=input_dto.year, month=input_dto.month)
        budgets_by_category = {
            budget.category: budget.monthly_amount for budget in self._repository.list_budgets()
        }

        spent_by_category: dict[Category, Decimal] = {
            category: Decimal("0") for category in Category
        }
        for expense in expenses:
            spent_by_category[expense.category] += expense.amount

        rows: list[SummaryRow] = []
        for category in Category:
            spent = spent_by_category[category]
            budget_amount = budgets_by_category.get(category)
            remaining = (budget_amount - spent) if budget_amount is not None else None
            status = evaluate_status(spent, budget_amount)
            rows.append(
                SummaryRow(
                    category=category.value,
                    spent=spent,
                    budget=budget_amount,
                    remaining=remaining,
                    status=status.value,
                )
            )

        return MonthlySummaryOutput(
            year=input_dto.year,
            month=input_dto.month,
            rows=tuple(rows),
        )
