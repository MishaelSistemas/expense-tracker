"""Composition root for the expense-tracker CLI application."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from expense_tracker.adapters.cli import UseCases, extract_format_option, run
from expense_tracker.adapters.presenters import JsonPresenter, Presenter, TextPresenter
from expense_tracker.adapters.repositories import (
    InMemoryExpenseRepository,
    SqliteExpenseRepository,
)
from expense_tracker.application.ports import ExpenseRepository
from expense_tracker.application.use_cases import (
    ListExpensesUseCase,
    MonthlySummaryUseCase,
    RegisterExpenseUseCase,
    SetBudgetUseCase,
)
from expense_tracker.infrastructure.clock import SystemClock
from expense_tracker.infrastructure.config import load_config


def main(argv: Sequence[str] | None = None) -> None:
    """Wire dependencies from configuration and invoke the CLI controller."""
    args = list(sys.argv[1:] if argv is None else argv)

    try:
        config = load_config()
    except ValueError as exc:
        print(f"Error de configuración: {exc}", file=sys.stderr)
        sys.exit(1)

    selected_format = extract_format_option(args, config.output_format).strip().lower()

    repository: ExpenseRepository = (
        SqliteExpenseRepository(config.db_path)
        if config.repository == "sqlite"
        else InMemoryExpenseRepository()
    )
    clock = SystemClock()
    use_cases = UseCases(
        set_budget=SetBudgetUseCase(repository),
        register_expense=RegisterExpenseUseCase(repository, clock),
        list_expenses=ListExpensesUseCase(repository),
        monthly_summary=MonthlySummaryUseCase(repository),
        clock=clock,
    )
    presenter: Presenter = (
        JsonPresenter(owner_name=config.owner_name)
        if selected_format == "json"
        else TextPresenter()
    )

    exit_code = run(args, use_cases, presenter, config.owner_name)
    sys.exit(exit_code)
