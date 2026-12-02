"""JSON presenter for machine-readable output."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from expense_tracker.application.dto import (
    ListExpensesOutput,
    MonthlySummaryOutput,
    RegisterExpenseOutput,
    SetBudgetOutput,
)

DEFAULT_OWNER_NAME = "Mishael Manrrique Taboada"


def _format_decimal(value: Decimal | None) -> str | None:
    """Format a Decimal as a 2-decimal string, or return None."""
    return f"{value:.2f}" if value is not None else None


class JsonPresenter:
    """Presenter serializing application DTOs to formatted JSON strings."""

    def __init__(self, owner_name: str = DEFAULT_OWNER_NAME) -> None:
        self._owner_name = owner_name

    def _dumps(self, payload: dict[str, Any]) -> str:
        """Serialize a payload dictionary using standard UTF-8 pretty JSON."""
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def header(self, owner_name: str) -> str:
        """Record owner name; returns empty string so output remains a single JSON document."""
        self._owner_name = owner_name
        return ""

    def budget_set(self, output: SetBudgetOutput) -> str:
        """Serialize SetBudgetOutput as JSON."""
        return self._dumps(
            {
                "owner": self._owner_name,
                "category": output.category,
                "amount": _format_decimal(output.amount),
            }
        )

    def expense_registered(self, output: RegisterExpenseOutput) -> str:
        """Serialize RegisterExpenseOutput as JSON."""
        return self._dumps(
            {
                "owner": self._owner_name,
                "id": output.id,
                "amount": _format_decimal(output.amount),
                "category": output.category,
                "date": output.date.isoformat(),
                "description": output.description,
                "month_total": _format_decimal(output.month_total),
                "budget": _format_decimal(output.budget),
                "alert": output.alert,
            }
        )

    def expense_list(self, output: ListExpensesOutput) -> str:
        """Serialize ListExpensesOutput as JSON."""
        return self._dumps(
            {
                "owner": self._owner_name,
                "year": output.year,
                "month": output.month,
                "category": output.category,
                "expenses": [
                    {
                        "id": item.id,
                        "amount": _format_decimal(item.amount),
                        "category": item.category,
                        "date": item.date.isoformat(),
                        "description": item.description,
                    }
                    for item in output.expenses
                ],
                "total": _format_decimal(output.total),
            }
        )

    def monthly_summary(self, output: MonthlySummaryOutput) -> str:
        """Serialize MonthlySummaryOutput as JSON."""
        return self._dumps(
            {
                "owner": self._owner_name,
                "year": output.year,
                "month": output.month,
                "rows": [
                    {
                        "category": row.category,
                        "spent": _format_decimal(row.spent),
                        "budget": _format_decimal(row.budget),
                        "remaining": _format_decimal(row.remaining),
                        "status": row.status,
                    }
                    for row in output.rows
                ],
            }
        )

    def error(self, message: str) -> str:
        """Serialize an error message as JSON."""
        return self._dumps({"owner": self._owner_name, "error": message})
