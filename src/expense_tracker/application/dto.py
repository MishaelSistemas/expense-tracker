"""Immutable input and output DTOs for application use cases."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class SetBudgetInput:
    """Input data to configure or update a category's monthly budget."""

    category: str
    amount: Decimal


@dataclass(frozen=True)
class SetBudgetOutput:
    """Output data confirming the configured monthly budget."""

    category: str
    amount: Decimal


@dataclass(frozen=True)
class RegisterExpenseInput:
    """Input data to register a new personal expense."""

    amount: Decimal
    category: str
    date: datetime.date | None = None
    description: str = ""


@dataclass(frozen=True)
class RegisterExpenseOutput:
    """Output data for a newly registered expense and its budget status."""

    id: int
    amount: Decimal
    category: str
    date: datetime.date
    description: str
    month_total: Decimal
    budget: Decimal | None
    alert: str | None


@dataclass(frozen=True)
class ExpenseItem:
    """Serializable view of a single expense in listings."""

    id: int
    amount: Decimal
    category: str
    date: datetime.date
    description: str


@dataclass(frozen=True)
class ListExpensesInput:
    """Input data to query expenses for a given month and optional category."""

    year: int
    month: int
    category: str | None = None


@dataclass(frozen=True)
class ListExpensesOutput:
    """Output data containing listed expenses and their total."""

    year: int
    month: int
    category: str | None
    expenses: tuple[ExpenseItem, ...]
    total: Decimal


@dataclass(frozen=True)
class SummaryRow:
    """Per-category row in a monthly budget summary."""

    category: str
    spent: Decimal
    budget: Decimal | None
    remaining: Decimal | None
    status: str


@dataclass(frozen=True)
class MonthlySummaryInput:
    """Input data to generate a monthly summary across all categories."""

    year: int
    month: int


@dataclass(frozen=True)
class MonthlySummaryOutput:
    """Output data containing the monthly summary for every category."""

    year: int
    month: int
    rows: tuple[SummaryRow, ...]
