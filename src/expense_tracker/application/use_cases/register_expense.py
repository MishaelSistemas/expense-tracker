"""Use case to register a personal expense and evaluate budget alerts."""

from __future__ import annotations

from decimal import Decimal

from expense_tracker.application.dto import RegisterExpenseInput, RegisterExpenseOutput
from expense_tracker.application.ports import Clock, ExpenseRepository
from expense_tracker.domain import BudgetStatus, Expense, evaluate_status


class RegisterExpenseUseCase:
    """Validate, store, and evaluate budget alerts for a new expense."""

    def __init__(self, repository: ExpenseRepository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    def execute(self, input_dto: RegisterExpenseInput) -> RegisterExpenseOutput:
        """Register an expense and compute the updated monthly total and alert."""
        today = self._clock.today()
        expense_date = input_dto.date if input_dto.date is not None else today

        expense = Expense.create(
            amount=input_dto.amount,
            category=input_dto.category,
            date=expense_date,
            description=input_dto.description,
            today=today,
        )
        saved = self._repository.save_expense(expense)
        if saved.id is None:
            raise RuntimeError("Repository must assign an id to saved expenses.")

        month_expenses = self._repository.list_expenses(
            year=saved.date.year,
            month=saved.date.month,
            category=saved.category,
        )
        month_total = sum((item.amount for item in month_expenses), Decimal("0"))

        budget = self._repository.get_budget(saved.category)
        budget_amount = budget.monthly_amount if budget is not None else None
        status = evaluate_status(month_total, budget_amount)
        alert = status.value if status in (BudgetStatus.NEAR_LIMIT, BudgetStatus.EXCEEDED) else None

        return RegisterExpenseOutput(
            id=saved.id,
            amount=saved.amount,
            category=saved.category.value,
            date=saved.date,
            description=saved.description,
            month_total=month_total,
            budget=budget_amount,
            alert=alert,
        )
