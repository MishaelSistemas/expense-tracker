"""End-to-end CLI tests using InMemoryExpenseRepository and FixedClock."""

import json
from datetime import date

import pytest

from expense_tracker.adapters.cli import UseCases, run
from expense_tracker.adapters.presenters import JsonPresenter, TextPresenter
from expense_tracker.adapters.repositories import InMemoryExpenseRepository
from expense_tracker.application.use_cases import (
    ListExpensesUseCase,
    MonthlySummaryUseCase,
    RegisterExpenseUseCase,
    SetBudgetUseCase,
)
from expense_tracker.domain import MAX_EXPENSE_AMOUNT, BudgetStatus
from expense_tracker.infrastructure.config import OWNER_NAME
from tests.fakes import FixedClock

FIXED_TODAY = date(2026, 12, 15)


def _make_use_cases() -> UseCases:
    repo = InMemoryExpenseRepository()
    clock = FixedClock(FIXED_TODAY)
    return UseCases(
        set_budget=SetBudgetUseCase(repo),
        register_expense=RegisterExpenseUseCase(repo, clock),
        list_expenses=ListExpensesUseCase(repo),
        monthly_summary=MonthlySummaryUseCase(repo),
        clock=clock,
    )


class TestCli:
    def test_register_expense_and_monthly_summary_in_json(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        use_cases = _make_use_cases()
        presenter = JsonPresenter(owner_name=OWNER_NAME)

        assert (
            run(
                ["budget", "set", "--category", "Alimentación", "--amount", "300"],
                use_cases,
                presenter,
                OWNER_NAME,
            )
            == 0
        )
        capsys.readouterr()

        assert (
            run(
                [
                    "expense",
                    "add",
                    "--amount",
                    "85.50",
                    "--category",
                    "alimentacion",
                    "--description",
                    "Almuerzo",
                ],
                use_cases,
                presenter,
                OWNER_NAME,
            )
            == 0
        )
        add_output = json.loads(capsys.readouterr().out)
        assert add_output["owner"] == OWNER_NAME
        assert add_output["date"] == "2026-12-15"
        assert add_output["amount"] == "85.50"

        assert (
            run(
                ["summary", "--month", "2026-12"],
                use_cases,
                presenter,
                OWNER_NAME,
            )
            == 0
        )
        summary_data = json.loads(capsys.readouterr().out)
        assert summary_data["owner"] == OWNER_NAME
        assert len(summary_data["rows"]) == 5

        food_row = next(row for row in summary_data["rows"] if row["category"] == "Alimentación")
        assert food_row["spent"] == "85.50"
        assert food_row["budget"] == "300.00"
        assert food_row["remaining"] == "214.50"
        assert food_row["status"] == BudgetStatus.OK.value

    def test_domain_error_returns_exit_code_one_with_clear_message(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        use_cases = _make_use_cases()
        presenter = TextPresenter()
        excessive = str(MAX_EXPENSE_AMOUNT + 1)

        exit_code = run(
            ["expense", "add", "--amount", excessive, "--category", "Ocio"],
            use_cases,
            presenter,
            OWNER_NAME,
        )

        captured = capsys.readouterr().out
        assert exit_code == 1
        assert OWNER_NAME in captured
        assert "Error:" in captured
        assert str(MAX_EXPENSE_AMOUNT) in captured

    def test_seed_loads_sample_data_without_triggering_alerts(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        use_cases = _make_use_cases()
        presenter = JsonPresenter(owner_name=OWNER_NAME)

        exit_code = run(["seed"], use_cases, presenter, OWNER_NAME)
        assert exit_code == 0

        summary_data = json.loads(capsys.readouterr().out)
        assert summary_data["owner"] == OWNER_NAME
        statuses = {row["status"] for row in summary_data["rows"]}
        assert BudgetStatus.NEAR_LIMIT.value not in statuses
        assert BudgetStatus.EXCEEDED.value not in statuses
        assert BudgetStatus.NO_BUDGET.value in statuses
