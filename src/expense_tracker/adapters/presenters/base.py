"""Presenter port definition for formatting application outputs."""

from __future__ import annotations

from typing import Protocol

from expense_tracker.application.dto import (
    ListExpensesOutput,
    MonthlySummaryOutput,
    RegisterExpenseOutput,
    SetBudgetOutput,
)


class Presenter(Protocol):
    """Contract for presenting use case DTOs as formatted strings."""

    def header(self, owner_name: str) -> str:
        """Render the application banner/header for the given owner name."""
        ...

    def budget_set(self, output: SetBudgetOutput) -> str:
        """Format the result of setting a monthly budget."""
        ...

    def expense_registered(self, output: RegisterExpenseOutput) -> str:
        """Format the result of registering a new expense."""
        ...

    def expense_list(self, output: ListExpensesOutput) -> str:
        """Format a list of expenses for a month."""
        ...

    def monthly_summary(self, output: MonthlySummaryOutput) -> str:
        """Format the monthly budget summary across categories."""
        ...

    def error(self, message: str) -> str:
        """Format an error message for the user."""
        ...
