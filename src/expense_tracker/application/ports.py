"""Application layer port definitions (interfaces)."""

from __future__ import annotations

import datetime
from typing import Protocol

from expense_tracker.domain import Budget, Category, Expense


class ExpenseRepository(Protocol):
    """Persistence port for expenses and monthly budgets."""

    def save_expense(self, expense: Expense) -> Expense:
        """Persist an expense and return it with its assigned identifier."""
        ...

    def list_expenses(
        self,
        year: int,
        month: int,
        category: Category | None = None,
    ) -> list[Expense]:
        """Return expenses for the given year and month, optionally filtered by category."""
        ...

    def save_budget(self, budget: Budget) -> None:
        """Create or update (upsert) the monthly budget for a category."""
        ...

    def get_budget(self, category: Category) -> Budget | None:
        """Return the monthly budget for a category, or None if not configured."""
        ...

    def list_budgets(self) -> list[Budget]:
        """Return all configured monthly budgets."""
        ...


class Clock(Protocol):
    """Port providing the current calendar date."""

    def today(self) -> datetime.date:
        """Return the current date."""
        ...
