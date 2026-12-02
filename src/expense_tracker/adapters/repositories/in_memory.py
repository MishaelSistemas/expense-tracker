"""In-memory implementation of ExpenseRepository."""

from __future__ import annotations

from dataclasses import replace

from expense_tracker.domain import Budget, Category, Expense


class InMemoryExpenseRepository:
    """Simple in-memory repository storing expenses and budgets in memory."""

    def __init__(self) -> None:
        self._expenses: list[Expense] = []
        self._budgets: dict[Category, Budget] = {}
        self._next_id: int = 1

    def save_expense(self, expense: Expense) -> Expense:
        """Store an expense, assigning the next incremental id."""
        assigned_id = self._next_id
        self._next_id += 1
        saved = replace(expense, id=assigned_id)
        self._expenses.append(saved)
        return saved

    def list_expenses(
        self,
        year: int,
        month: int,
        category: Category | None = None,
    ) -> list[Expense]:
        """Return stored expenses matching year, month, and optional category."""
        return [
            expense
            for expense in self._expenses
            if expense.date.year == year
            and expense.date.month == month
            and (category is None or expense.category is category)
        ]

    def save_budget(self, budget: Budget) -> None:
        """Insert or replace the monthly budget for a category."""
        self._budgets[budget.category] = budget

    def get_budget(self, category: Category) -> Budget | None:
        """Return the stored budget for a category, or None if absent."""
        return self._budgets.get(category)

    def list_budgets(self) -> list[Budget]:
        """Return all stored monthly budgets."""
        return list(self._budgets.values())
