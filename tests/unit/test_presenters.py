"""Unit tests for text and JSON presenters."""

import json
from datetime import date
from decimal import Decimal

from expense_tracker.adapters.presenters import JsonPresenter, TextPresenter
from expense_tracker.application.dto import (
    ExpenseItem,
    ListExpensesOutput,
    MonthlySummaryOutput,
    RegisterExpenseOutput,
    SummaryRow,
)
from expense_tracker.domain import BudgetStatus, Category

OWNER = "Mishael Manrrique Taboada"


class TestJsonPresenter:
    def test_expense_registered_produces_valid_json_with_owner_and_fields(self) -> None:
        presenter = JsonPresenter(owner_name=OWNER)
        output = RegisterExpenseOutput(
            id=1,
            amount=Decimal("85.5"),
            category=Category.FOOD.value,
            date=date(2026, 12, 15),
            description="Almuerzo",
            month_total=Decimal("230"),
            budget=Decimal("300"),
            alert=BudgetStatus.NEAR_LIMIT.value,
        )

        raw = presenter.expense_registered(output)
        parsed = json.loads(raw)

        assert parsed["owner"] == OWNER
        assert parsed["id"] == 1
        assert parsed["amount"] == "85.50"
        assert parsed["category"] == "Alimentación"
        assert parsed["date"] == "2026-12-15"
        assert parsed["month_total"] == "230.00"
        assert parsed["budget"] == "300.00"
        assert parsed["alert"] == "CERCA DEL LÍMITE"

    def test_error_and_expense_list_produce_valid_json_with_owner(self) -> None:
        presenter = JsonPresenter(owner_name=OWNER)

        error_data = json.loads(presenter.error("Categoría inválida"))
        assert error_data == {"owner": OWNER, "error": "Categoría inválida"}

        list_output = ListExpensesOutput(
            year=2026,
            month=12,
            category=None,
            expenses=(
                ExpenseItem(
                    id=2,
                    amount=Decimal("12.50"),
                    category=Category.TRANSPORT.value,
                    date=date(2026, 12, 10),
                    description="Bus",
                ),
            ),
            total=Decimal("12.50"),
        )
        list_data = json.loads(presenter.expense_list(list_output))
        assert list_data["owner"] == OWNER
        assert list_data["total"] == "12.50"
        assert list_data["expenses"][0]["date"] == "2026-12-10"


class TestTextPresenter:
    def test_header_contains_owner_and_expense_registered_shows_alert(self) -> None:
        presenter = TextPresenter()

        header = presenter.header(OWNER)
        assert f"Control de gastos personales — {OWNER}" in header

        output = RegisterExpenseOutput(
            id=3,
            amount=Decimal("50"),
            category=Category.LEISURE.value,
            date=date(2026, 12, 15),
            description="Concierto",
            month_total=Decimal("350"),
            budget=Decimal("300"),
            alert=BudgetStatus.EXCEEDED.value,
        )
        rendered = presenter.expense_registered(output)
        assert "⚠ ALERTA: EXCEDIDO" in rendered
        assert "50.00 Bs" in rendered
        assert presenter.error("Monto inválido") == "Error: Monto inválido"

    def test_monthly_summary_displays_all_five_categories(self) -> None:
        presenter = TextPresenter()
        rows = tuple(
            SummaryRow(
                category=category.value,
                spent=Decimal("100") if category is Category.FOOD else Decimal("0"),
                budget=Decimal("300") if category is Category.FOOD else None,
                remaining=Decimal("200") if category is Category.FOOD else None,
                status=BudgetStatus.OK.value
                if category is Category.FOOD
                else BudgetStatus.NO_BUDGET.value,
            )
            for category in Category
        )
        summary = MonthlySummaryOutput(year=2026, month=12, rows=rows)

        rendered = presenter.monthly_summary(summary)
        for category in Category:
            assert category.value in rendered
        assert "100.00 Bs" in rendered
        assert "—" in rendered
        assert "SIN PRESUPUESTO" in rendered
