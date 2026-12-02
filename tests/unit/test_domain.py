"""Unit tests for the domain layer."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from expense_tracker.domain.budget import Budget
from expense_tracker.domain.budget_status import BudgetStatus, evaluate_status
from expense_tracker.domain.category import Category
from expense_tracker.domain.errors import (
    DomainError,
    FutureDateError,
    InvalidAmountError,
    InvalidBudgetError,
    InvalidCategoryError,
)
from expense_tracker.domain.expense import Expense
from expense_tracker.domain.policy import ALERT_THRESHOLD_PERCENT, MAX_EXPENSE_AMOUNT

TODAY = date(2026, 6, 15)


class TestCategory:
    def test_has_exactly_five_categories(self) -> None:
        assert len(Category) == 5

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Alimentación", Category.FOOD),
            ("alimentacion", Category.FOOD),
            ("  ALIMENTACIÓN  ", Category.FOOD),
            ("transporte", Category.TRANSPORT),
            ("ESTUDIOS", Category.STUDIES),
            ("ocio", Category.LEISURE),
            ("Servicios", Category.UTILITIES),
        ],
    )
    def test_from_text_ignores_case_and_accents(self, raw: str, expected: Category) -> None:
        assert Category.from_text(raw) is expected

    def test_from_text_rejects_invalid_category_and_lists_valid_ones(self) -> None:
        with pytest.raises(InvalidCategoryError) as exc_info:
            Category.from_text("Mascotas")

        message = str(exc_info.value)
        assert isinstance(exc_info.value, DomainError)
        for category in Category:
            assert category.value in message


class TestExpense:
    def test_rejects_zero_amount(self) -> None:
        with pytest.raises(InvalidAmountError):
            Expense.create(
                amount=Decimal("0"),
                category=Category.FOOD,
                date=TODAY,
                description="Almuerzo",
                today=TODAY,
            )

    def test_rejects_negative_amount(self) -> None:
        with pytest.raises(InvalidAmountError):
            Expense.create(
                amount=Decimal("-10.50"),
                category=Category.FOOD,
                date=TODAY,
                description="Almuerzo",
                today=TODAY,
            )

    def test_accepts_amount_equal_to_maximum(self) -> None:
        expense = Expense.create(
            amount=MAX_EXPENSE_AMOUNT,
            category=Category.STUDIES,
            date=TODAY,
            description="Libro técnico",
            today=TODAY,
        )

        assert expense.amount == MAX_EXPENSE_AMOUNT
        assert expense.category is Category.STUDIES
        assert expense.date == TODAY

    def test_rejects_amount_above_maximum_by_one_cent(self) -> None:
        above_max = MAX_EXPENSE_AMOUNT + Decimal("0.01")
        with pytest.raises(InvalidAmountError) as exc_info:
            Expense.create(
                amount=above_max,
                category=Category.LEISURE,
                date=TODAY,
                description="Concierto",
                today=TODAY,
            )

        assert str(MAX_EXPENSE_AMOUNT) in str(exc_info.value)

    def test_rejects_invalid_category(self) -> None:
        with pytest.raises(InvalidCategoryError):
            Expense.create(
                amount=Decimal("25"),
                category="Inexistente",
                date=TODAY,
                description="Otro",
                today=TODAY,
            )

    def test_rejects_future_date(self) -> None:
        tomorrow = TODAY + timedelta(days=1)
        with pytest.raises(FutureDateError):
            Expense.create(
                amount=Decimal("20"),
                category=Category.TRANSPORT,
                date=tomorrow,
                description="Pasaje",
                today=TODAY,
            )

    def test_accepts_today_date(self) -> None:
        expense = Expense.create(
            amount=Decimal("15.50"),
            category="alimentacion",
            date=TODAY,
            description="  Café  ",
            today=TODAY,
        )

        assert expense.date == TODAY
        assert expense.category is Category.FOOD
        assert expense.description == "Café"


class TestBudget:
    @pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-1"), Decimal("-100.50")])
    def test_rejects_non_positive_budget(self, amount: Decimal) -> None:
        with pytest.raises(InvalidBudgetError):
            Budget(category=Category.UTILITIES, monthly_amount=amount)

    def test_accepts_positive_budget(self) -> None:
        budget = Budget(category=Category.UTILITIES, monthly_amount=Decimal("500"))
        assert budget.category is Category.UTILITIES
        assert budget.monthly_amount == Decimal("500")


class TestEvaluateStatus:
    def test_below_threshold_is_ok(self) -> None:
        budget = Decimal("100")
        spent = Decimal(ALERT_THRESHOLD_PERCENT) - Decimal("0.01")
        assert evaluate_status(spent, budget) is BudgetStatus.OK

    def test_exactly_at_threshold_is_near_limit(self) -> None:
        budget = Decimal("100")
        spent = Decimal(ALERT_THRESHOLD_PERCENT)
        assert evaluate_status(spent, budget) is BudgetStatus.NEAR_LIMIT

    def test_exactly_one_hundred_percent_is_near_limit(self) -> None:
        budget = Decimal("200")
        assert evaluate_status(budget, budget) is BudgetStatus.NEAR_LIMIT

    def test_above_one_hundred_percent_is_exceeded(self) -> None:
        budget = Decimal("200")
        spent = budget + Decimal("0.01")
        assert evaluate_status(spent, budget) is BudgetStatus.EXCEEDED

    def test_without_budget_is_no_budget(self) -> None:
        assert evaluate_status(Decimal("50"), None) is BudgetStatus.NO_BUDGET
