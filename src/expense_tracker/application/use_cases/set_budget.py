"""Use case to configure or update a category's monthly budget."""

from __future__ import annotations

from expense_tracker.application.dto import SetBudgetInput, SetBudgetOutput
from expense_tracker.application.ports import ExpenseRepository
from expense_tracker.domain import Budget, Category


class SetBudgetUseCase:
    """Configure or update the monthly budget for an expense category."""

    def __init__(self, repository: ExpenseRepository) -> None:
        self._repository = repository

    def execute(self, input_dto: SetBudgetInput) -> SetBudgetOutput:
        """Validate and persist a monthly budget."""
        category = Category.from_text(input_dto.category)
        budget = Budget(category=category, monthly_amount=input_dto.amount)
        self._repository.save_budget(budget)
        return SetBudgetOutput(category=budget.category.value, amount=budget.monthly_amount)
