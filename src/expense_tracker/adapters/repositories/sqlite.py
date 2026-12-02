"""SQLite implementation of ExpenseRepository."""

from __future__ import annotations

import datetime
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from expense_tracker.domain import Budget, Category, Expense


def _row_to_expense(row: sqlite3.Row) -> Expense:
    """Map a SQLite row to an Expense domain entity."""
    return Expense(
        id=int(row["id"]),
        amount=Decimal(row["amount"]),
        category=Category[row["category"]],
        date=datetime.date.fromisoformat(row["date"]),
        description=str(row["description"]),
    )


def _row_to_budget(row: sqlite3.Row) -> Budget:
    """Map a SQLite row to a Budget domain entity."""
    return Budget(
        category=Category[row["category"]],
        monthly_amount=Decimal(row["monthly_amount"]),
    )


class SqliteExpenseRepository:
    """SQLite-backed repository for expenses and monthly budgets."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        if self._db_path.parent:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a transactional SQLite connection and always close it on exit."""
        with closing(sqlite3.connect(self._db_path)) as conn:
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn

    def _init_schema(self) -> None:
        """Create required tables if they do not already exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount TEXT NOT NULL,
                    category TEXT NOT NULL,
                    date TEXT NOT NULL,
                    description TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS budgets (
                    category TEXT PRIMARY KEY,
                    monthly_amount TEXT NOT NULL
                )
                """
            )

    def save_expense(self, expense: Expense) -> Expense:
        """Persist an expense and return it with its generated id."""
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO expenses (amount, category, date, description)
                VALUES (?, ?, ?, ?)
                """,
                (
                    str(expense.amount),
                    expense.category.name,
                    expense.date.isoformat(),
                    expense.description,
                ),
            )
            assigned_id = cursor.lastrowid
        if assigned_id is None:
            raise RuntimeError("SQLite did not return a row id for inserted expense.")
        return replace(expense, id=int(assigned_id))

    def list_expenses(
        self,
        year: int,
        month: int,
        category: Category | None = None,
    ) -> list[Expense]:
        """Return expenses matching year, month, and optional category."""
        year_month = f"{year:04d}-{month:02d}"
        with self._connect() as conn:
            if category is None:
                rows = conn.execute(
                    """
                    SELECT id, amount, category, date, description
                    FROM expenses
                    WHERE substr(date, 1, 7) = ?
                    """,
                    (year_month,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, amount, category, date, description
                    FROM expenses
                    WHERE substr(date, 1, 7) = ? AND category = ?
                    """,
                    (year_month, category.name),
                ).fetchall()
        return [_row_to_expense(row) for row in rows]

    def save_budget(self, budget: Budget) -> None:
        """Create or update (upsert) the monthly budget for a category."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO budgets (category, monthly_amount)
                VALUES (?, ?)
                ON CONFLICT(category) DO UPDATE SET monthly_amount = excluded.monthly_amount
                """,
                (budget.category.name, str(budget.monthly_amount)),
            )

    def get_budget(self, category: Category) -> Budget | None:
        """Return the monthly budget for a category, or None if absent."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT category, monthly_amount
                FROM budgets
                WHERE category = ?
                """,
                (category.name,),
            ).fetchone()
        return _row_to_budget(row) if row is not None else None

    def list_budgets(self) -> list[Budget]:
        """Return all stored monthly budgets."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT category, monthly_amount
                FROM budgets
                """
            ).fetchall()
        return [_row_to_budget(row) for row in rows]
