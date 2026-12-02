"""Integration tests for SqliteExpenseRepository."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from expense_tracker.adapters.repositories.sqlite import SqliteExpenseRepository
from expense_tracker.domain import Budget, Category, Expense

TODAY = date(2026, 12, 15)


class TestSqliteExpenseRepository:
    def test_persists_expenses_and_budgets_across_instances(self, tmp_path: Path) -> None:
        db_file = tmp_path / "nested" / "expenses.db"
        repo = SqliteExpenseRepository(db_file)

        expense = Expense.create(
            amount=Decimal("42.75"),
            category=Category.FOOD,
            date=date(2026, 12, 10),
            description="Mercado",
            today=TODAY,
        )
        saved = repo.save_expense(expense)
        assert saved.id is not None

        budget = Budget(category=Category.FOOD, monthly_amount=Decimal("250.00"))
        repo.save_budget(budget)

        # Create a brand new repository instance pointing to the same SQLite file
        reloaded_repo = SqliteExpenseRepository(db_file)

        loaded_expenses = reloaded_repo.list_expenses(year=2026, month=12)
        assert len(loaded_expenses) == 1
        assert loaded_expenses[0] == saved

        loaded_budget = reloaded_repo.get_budget(Category.FOOD)
        assert loaded_budget == budget
        assert reloaded_repo.list_budgets() == [budget]

    def test_list_expenses_filters_by_month_and_category(self, tmp_path: Path) -> None:
        repo = SqliteExpenseRepository(tmp_path / "filter.db")

        repo.save_expense(
            Expense.create(
                amount=Decimal("30"),
                category=Category.FOOD,
                date=date(2026, 12, 5),
                description="Almuerzo",
                today=TODAY,
            )
        )
        repo.save_expense(
            Expense.create(
                amount=Decimal("15"),
                category=Category.TRANSPORT,
                date=date(2026, 12, 8),
                description="Taxi",
                today=TODAY,
            )
        )
        repo.save_expense(
            Expense.create(
                amount=Decimal("60"),
                category=Category.FOOD,
                date=date(2026, 11, 20),
                description="Noviembre",
                today=TODAY,
            )
        )

        december_all = repo.list_expenses(year=2026, month=12)
        assert len(december_all) == 2

        december_food = repo.list_expenses(year=2026, month=12, category=Category.FOOD)
        assert len(december_food) == 1
        assert december_food[0].description == "Almuerzo"

        november_food = repo.list_expenses(year=2026, month=11, category=Category.FOOD)
        assert len(november_food) == 1
        assert november_food[0].description == "Noviembre"

    def test_save_budget_upserts_existing_category(self, tmp_path: Path) -> None:
        repo = SqliteExpenseRepository(tmp_path / "upsert.db")

        repo.save_budget(Budget(category=Category.STUDIES, monthly_amount=Decimal("180")))
        repo.save_budget(Budget(category=Category.STUDIES, monthly_amount=Decimal("240.50")))

        loaded = repo.get_budget(Category.STUDIES)
        assert loaded is not None
        assert loaded.monthly_amount == Decimal("240.50")
        assert len(repo.list_budgets()) == 1

    def test_amounts_are_returned_as_exact_decimals(self, tmp_path: Path) -> None:
        repo = SqliteExpenseRepository(tmp_path / "decimals.db")

        expected_expense = Decimal("85.50")
        expected_budget = Decimal("299.95")

        repo.save_expense(
            Expense.create(
                amount=expected_expense,
                category=Category.LEISURE,
                date=date(2026, 12, 12),
                description="Cine",
                today=TODAY,
            )
        )
        repo.save_budget(Budget(category=Category.LEISURE, monthly_amount=expected_budget))

        loaded_expenses = repo.list_expenses(year=2026, month=12, category=Category.LEISURE)
        assert isinstance(loaded_expenses[0].amount, Decimal)
        assert loaded_expenses[0].amount == expected_expense
        assert str(loaded_expenses[0].amount) == "85.50"

        loaded_budget = repo.get_budget(Category.LEISURE)
        assert loaded_budget is not None
        assert isinstance(loaded_budget.monthly_amount, Decimal)
        assert loaded_budget.monthly_amount == expected_budget
        assert str(loaded_budget.monthly_amount) == "299.95"
