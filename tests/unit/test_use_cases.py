"""Unit tests for application use cases using InMemoryExpenseRepository and FixedClock."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from expense_tracker.adapters.repositories.in_memory import InMemoryExpenseRepository
from expense_tracker.application.dto import (
    ListExpensesInput,
    MonthlySummaryInput,
    RegisterExpenseInput,
    SetBudgetInput,
)
from expense_tracker.application.use_cases import (
    ListExpensesUseCase,
    MonthlySummaryUseCase,
    RegisterExpenseUseCase,
    SetBudgetUseCase,
)
from expense_tracker.domain import (
    ALERT_THRESHOLD_PERCENT,
    MAX_EXPENSE_AMOUNT,
    BudgetStatus,
    Category,
    FutureDateError,
)
from tests.fakes import FixedClock

FIXED_TODAY = date(2026, 12, 15)


def _threshold_amount(budget: Decimal) -> Decimal:
    """Compute the exact amount corresponding to ALERT_THRESHOLD_PERCENT of budget."""
    return (budget * Decimal(ALERT_THRESHOLD_PERCENT)) / Decimal(100)


@pytest.fixture
def repo() -> InMemoryExpenseRepository:
    return InMemoryExpenseRepository()


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(FIXED_TODAY)


class TestRegisterExpenseUseCase:
    def test_below_threshold_returns_no_alert(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        budget = MAX_EXPENSE_AMOUNT
        SetBudgetUseCase(repo).execute(SetBudgetInput(category="Alimentación", amount=budget))
        use_case = RegisterExpenseUseCase(repo, clock)

        amount = _threshold_amount(budget) - Decimal("0.01")
        result = use_case.execute(
            RegisterExpenseInput(
                amount=amount,
                category="alimentacion",
                date=FIXED_TODAY,
                description="Supermercado",
            )
        )

        assert result.id == 1
        assert result.month_total == amount
        assert result.budget == budget
        assert result.alert is None

    def test_reaching_threshold_triggers_near_limit_alert(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        budget = MAX_EXPENSE_AMOUNT
        SetBudgetUseCase(repo).execute(SetBudgetInput(category="Transporte", amount=budget))
        use_case = RegisterExpenseUseCase(repo, clock)

        amount = _threshold_amount(budget)
        result = use_case.execute(
            RegisterExpenseInput(
                amount=amount,
                category="Transporte",
                date=FIXED_TODAY,
                description="Abono mensual",
            )
        )

        assert result.month_total == amount
        assert result.alert == BudgetStatus.NEAR_LIMIT.value

    def test_reaching_exact_one_hundred_percent_triggers_near_limit_alert(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        budget = MAX_EXPENSE_AMOUNT
        SetBudgetUseCase(repo).execute(SetBudgetInput(category="Estudios", amount=budget))
        use_case = RegisterExpenseUseCase(repo, clock)

        first = budget / Decimal(2)
        second = budget - first
        use_case.execute(RegisterExpenseInput(amount=first, category="Estudios", date=FIXED_TODAY))
        result = use_case.execute(
            RegisterExpenseInput(amount=second, category="Estudios", date=FIXED_TODAY)
        )

        assert result.month_total == budget
        assert result.alert == BudgetStatus.NEAR_LIMIT.value

    def test_exceeding_one_hundred_percent_triggers_exceeded_and_saves_expense(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        budget = MAX_EXPENSE_AMOUNT
        SetBudgetUseCase(repo).execute(SetBudgetInput(category="Ocio", amount=budget))
        use_case = RegisterExpenseUseCase(repo, clock)

        use_case.execute(
            RegisterExpenseInput(amount=MAX_EXPENSE_AMOUNT, category="Ocio", date=FIXED_TODAY)
        )
        extra = Decimal("10")
        result = use_case.execute(
            RegisterExpenseInput(amount=extra, category="Ocio", date=FIXED_TODAY)
        )

        assert result.alert == BudgetStatus.EXCEEDED.value
        assert result.month_total == MAX_EXPENSE_AMOUNT + extra

        listed = ListExpensesUseCase(repo).execute(
            ListExpensesInput(year=FIXED_TODAY.year, month=FIXED_TODAY.month, category="Ocio")
        )
        assert len(listed.expenses) == 2
        assert listed.total == MAX_EXPENSE_AMOUNT + extra

    def test_category_without_budget_returns_no_alert(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        use_case = RegisterExpenseUseCase(repo, clock)
        result = use_case.execute(
            RegisterExpenseInput(
                amount=Decimal("50"),
                category="Servicios",
                date=FIXED_TODAY,
                description="Internet",
            )
        )

        assert result.budget is None
        assert result.alert is None

    def test_expenses_from_other_months_do_not_count_toward_current_month(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        budget = MAX_EXPENSE_AMOUNT
        SetBudgetUseCase(repo).execute(SetBudgetInput(category="Alimentación", amount=budget))
        use_case = RegisterExpenseUseCase(repo, clock)

        use_case.execute(
            RegisterExpenseInput(
                amount=MAX_EXPENSE_AMOUNT,
                category="Alimentación",
                date=date(2026, 11, 20),
                description="Noviembre",
            )
        )

        december_amount = Decimal("20")
        result = use_case.execute(
            RegisterExpenseInput(
                amount=december_amount,
                category="Alimentación",
                date=FIXED_TODAY,
                description="Diciembre",
            )
        )

        assert result.month_total == december_amount
        assert result.alert is None

    def test_expense_dated_in_past_month_evaluates_against_that_month(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        budget = MAX_EXPENSE_AMOUNT
        SetBudgetUseCase(repo).execute(SetBudgetInput(category="Transporte", amount=budget))
        use_case = RegisterExpenseUseCase(repo, clock)

        # Register a large expense in November, then a small one in December
        use_case.execute(
            RegisterExpenseInput(
                amount=MAX_EXPENSE_AMOUNT,
                category="Transporte",
                date=date(2026, 11, 5),
                description="Noviembre 1",
            )
        )
        use_case.execute(
            RegisterExpenseInput(
                amount=Decimal("10"),
                category="Transporte",
                date=FIXED_TODAY,
                description="Diciembre",
            )
        )

        # Registering another expense in November must compare against November's total
        november_extra = Decimal("5")
        result = use_case.execute(
            RegisterExpenseInput(
                amount=november_extra,
                category="Transporte",
                date=date(2026, 11, 28),
                description="Noviembre 2",
            )
        )

        assert result.month_total == MAX_EXPENSE_AMOUNT + november_extra
        assert result.alert == BudgetStatus.EXCEEDED.value

    def test_future_date_relative_to_clock_raises_future_date_error(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        use_case = RegisterExpenseUseCase(repo, clock)
        tomorrow = FIXED_TODAY + timedelta(days=1)

        with pytest.raises(FutureDateError):
            use_case.execute(
                RegisterExpenseInput(
                    amount=Decimal("15"),
                    category="Ocio",
                    date=tomorrow,
                )
            )

    def test_omitted_date_defaults_to_clock_today(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        use_case = RegisterExpenseUseCase(repo, clock)
        result = use_case.execute(
            RegisterExpenseInput(
                amount=Decimal("25"),
                category="Estudios",
                date=None,
                description="Fotocopias",
            )
        )

        assert result.date == FIXED_TODAY


class TestSetBudgetUseCase:
    def test_updates_existing_budget_with_upsert(self, repo: InMemoryExpenseRepository) -> None:
        use_case = SetBudgetUseCase(repo)
        first = use_case.execute(SetBudgetInput(category="Servicios", amount=Decimal("150")))
        updated = use_case.execute(SetBudgetInput(category="servicios", amount=Decimal("250")))

        assert first.amount == Decimal("150")
        assert updated.category == Category.UTILITIES.value
        assert updated.amount == Decimal("250")

        stored = repo.get_budget(Category.UTILITIES)
        assert stored is not None
        assert stored.monthly_amount == Decimal("250")
        assert len(repo.list_budgets()) == 1


class TestListExpensesUseCase:
    def test_filters_by_month_and_category_and_orders_by_date(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        register = RegisterExpenseUseCase(repo, clock)
        register.execute(
            RegisterExpenseInput(
                amount=Decimal("40"), category="Alimentación", date=date(2026, 12, 10)
            )
        )
        register.execute(
            RegisterExpenseInput(
                amount=Decimal("20"), category="Alimentación", date=date(2026, 12, 2)
            )
        )
        register.execute(
            RegisterExpenseInput(
                amount=Decimal("30"), category="Transporte", date=date(2026, 12, 5)
            )
        )
        register.execute(
            RegisterExpenseInput(
                amount=Decimal("50"), category="Alimentación", date=date(2026, 11, 15)
            )
        )

        list_uc = ListExpensesUseCase(repo)

        december_all = list_uc.execute(ListExpensesInput(year=2026, month=12))
        assert december_all.category is None
        assert [e.date for e in december_all.expenses] == [
            date(2026, 12, 2),
            date(2026, 12, 5),
            date(2026, 12, 10),
        ]
        assert december_all.total == Decimal("90")

        december_food = list_uc.execute(
            ListExpensesInput(year=2026, month=12, category="alimentacion")
        )
        assert december_food.category == Category.FOOD.value
        assert len(december_food.expenses) == 2
        assert december_food.total == Decimal("60")


class TestMonthlySummaryUseCase:
    def test_returns_all_five_categories_with_statuses_and_negative_remaining(
        self, repo: InMemoryExpenseRepository, clock: FixedClock
    ) -> None:
        set_budget = SetBudgetUseCase(repo)
        register = RegisterExpenseUseCase(repo, clock)
        budget = MAX_EXPENSE_AMOUNT

        # FOOD -> OK (spent = 0)
        set_budget.execute(SetBudgetInput(category="Alimentación", amount=budget))

        # TRANSPORT -> NEAR_LIMIT (spent = threshold)
        set_budget.execute(SetBudgetInput(category="Transporte", amount=budget))
        transport_spent = _threshold_amount(budget)
        register.execute(
            RegisterExpenseInput(amount=transport_spent, category="Transporte", date=FIXED_TODAY)
        )

        # STUDIES -> EXCEEDED (two expenses summing above budget -> negative remaining)
        set_budget.execute(SetBudgetInput(category="Estudios", amount=budget))
        register.execute(
            RegisterExpenseInput(amount=MAX_EXPENSE_AMOUNT, category="Estudios", date=FIXED_TODAY)
        )
        studies_over = Decimal("25")
        register.execute(
            RegisterExpenseInput(amount=studies_over, category="Estudios", date=FIXED_TODAY)
        )

        # LEISURE -> NO_BUDGET (with some spending)
        register.execute(
            RegisterExpenseInput(amount=Decimal("30"), category="Ocio", date=FIXED_TODAY)
        )

        # UTILITIES -> NO_BUDGET (with 0 spending)

        summary = MonthlySummaryUseCase(repo).execute(MonthlySummaryInput(year=2026, month=12))

        assert [row.category for row in summary.rows] == [c.value for c in Category]
        rows_by_cat = {row.category: row for row in summary.rows}

        food_row = rows_by_cat[Category.FOOD.value]
        assert food_row.spent == Decimal("0")
        assert food_row.budget == budget
        assert food_row.remaining == budget
        assert food_row.status == BudgetStatus.OK.value

        transport_row = rows_by_cat[Category.TRANSPORT.value]
        assert transport_row.spent == transport_spent
        assert transport_row.remaining == budget - transport_spent
        assert transport_row.status == BudgetStatus.NEAR_LIMIT.value

        studies_row = rows_by_cat[Category.STUDIES.value]
        assert studies_row.spent == MAX_EXPENSE_AMOUNT + studies_over
        assert studies_row.remaining == -studies_over
        assert studies_row.status == BudgetStatus.EXCEEDED.value

        leisure_row = rows_by_cat[Category.LEISURE.value]
        assert leisure_row.spent == Decimal("30")
        assert leisure_row.budget is None
        assert leisure_row.remaining is None
        assert leisure_row.status == BudgetStatus.NO_BUDGET.value

        utilities_row = rows_by_cat[Category.UTILITIES.value]
        assert utilities_row.spent == Decimal("0")
        assert utilities_row.budget is None
        assert utilities_row.remaining is None
        assert utilities_row.status == BudgetStatus.NO_BUDGET.value
