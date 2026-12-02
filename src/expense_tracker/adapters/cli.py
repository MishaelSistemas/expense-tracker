"""Command-line interface controller adapter using argparse."""

from __future__ import annotations

import argparse
import datetime
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from expense_tracker.adapters.presenters.base import Presenter
from expense_tracker.application.dto import (
    ListExpensesInput,
    MonthlySummaryInput,
    RegisterExpenseInput,
    SetBudgetInput,
)
from expense_tracker.application.ports import Clock
from expense_tracker.application.use_cases import (
    ListExpensesUseCase,
    MonthlySummaryUseCase,
    RegisterExpenseUseCase,
    SetBudgetUseCase,
)
from expense_tracker.domain import DomainError


@dataclass(frozen=True)
class UseCases:
    """Bundle of application use cases and clock injected into the CLI."""

    set_budget: SetBudgetUseCase
    register_expense: RegisterExpenseUseCase
    list_expenses: ListExpensesUseCase
    monthly_summary: MonthlySummaryUseCase
    clock: Clock


def _parse_decimal(raw: str) -> Decimal:
    """Convert a CLI string into a Decimal, raising ValueError on bad format."""
    try:
        return Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(
            f"Monto inválido: '{raw}'. Ingrese un número válido (por ejemplo 85.50)."
        ) from exc


def _parse_date(raw: str | None) -> datetime.date | None:
    """Convert an optional ISO date string into datetime.date."""
    if raw is None:
        return None
    try:
        return datetime.date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(
            f"Fecha inválida: '{raw}'. Use el formato YYYY-MM-DD (por ejemplo 2026-12-01)."
        ) from exc


def _parse_month(raw: str) -> tuple[int, int]:
    """Convert a YYYY-MM string into (year, month)."""
    parts = raw.split("-")
    if len(parts) != 2 or len(parts[0]) != 4 or len(parts[1]) != 2:
        raise ValueError(f"Mes inválido: '{raw}'. Use el formato YYYY-MM (por ejemplo 2026-12).")
    try:
        year = int(parts[0])
        month = int(parts[1])
    except ValueError as exc:
        raise ValueError(
            f"Mes inválido: '{raw}'. Use el formato YYYY-MM (por ejemplo 2026-12)."
        ) from exc
    if not 1 <= month <= 12:
        raise ValueError(f"Mes inválido: '{raw}'. El mes debe estar entre 01 y 12.")
    return year, month


def extract_format_option(argv: Sequence[str], default: str) -> str:
    """Inspect CLI arguments for --format without fully parsing subcommands."""
    for idx, token in enumerate(argv):
        if token == "--format" and idx + 1 < len(argv):
            return argv[idx + 1]
        if token.startswith("--format="):
            return token.split("=", maxsplit=1)[1]
    return default


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for all expense-tracker CLI subcommands."""
    format_parent = argparse.ArgumentParser(add_help=False)
    format_parent.add_argument(
        "--format",
        choices=("text", "json"),
        default=argparse.SUPPRESS,
        help="Formato de salida (text o json).",
    )

    parser = argparse.ArgumentParser(
        prog="expense-tracker",
        description="Sistema de control de gastos personales.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default=None,
        help="Formato de salida (text o json).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # budget
    budget_parser = subparsers.add_parser(
        "budget",
        parents=[format_parent],
        help="Gestionar presupuestos mensuales.",
    )
    budget_sub = budget_parser.add_subparsers(dest="budget_command", required=True)
    budget_set = budget_sub.add_parser(
        "set",
        parents=[format_parent],
        help="Definir o actualizar el presupuesto mensual de una categoría.",
    )
    budget_set.add_argument("--category", required=True, help="Nombre de la categoría.")
    budget_set.add_argument("--amount", required=True, help="Monto mensual en Bs.")

    # expense
    expense_parser = subparsers.add_parser(
        "expense",
        parents=[format_parent],
        help="Registrar y consultar gastos.",
    )
    expense_sub = expense_parser.add_subparsers(dest="expense_command", required=True)

    expense_add = expense_sub.add_parser(
        "add",
        parents=[format_parent],
        help="Registrar un nuevo gasto.",
    )
    expense_add.add_argument("--amount", required=True, help="Monto del gasto en Bs.")
    expense_add.add_argument("--category", required=True, help="Nombre de la categoría.")
    expense_add.add_argument(
        "--date",
        default=None,
        help="Fecha del gasto en formato YYYY-MM-DD (por defecto hoy).",
    )
    expense_add.add_argument("--description", default="", help="Descripción opcional del gasto.")

    expense_list = expense_sub.add_parser(
        "list",
        parents=[format_parent],
        help="Listar gastos de un mes.",
    )
    expense_list.add_argument("--month", required=True, help="Mes en formato YYYY-MM.")
    expense_list.add_argument("--category", default=None, help="Filtrar por categoría.")

    # summary
    summary_parser = subparsers.add_parser(
        "summary",
        parents=[format_parent],
        help="Mostrar resumen mensual por categoría.",
    )
    summary_parser.add_argument("--month", required=True, help="Mes en formato YYYY-MM.")

    # seed
    subparsers.add_parser(
        "seed",
        parents=[format_parent],
        help="Cargar presupuestos y gastos de ejemplo.",
    )

    return parser


def _previous_year_month(today: datetime.date) -> tuple[int, int]:
    """Return (year, month) for the calendar month immediately preceding today."""
    if today.month == 1:
        return today.year - 1, 12
    return today.year, today.month - 1


def _run_seed(use_cases: UseCases) -> str:
    """Populate sample budgets and expenses for current and previous months."""
    today = use_cases.clock.today()
    prev_year, prev_month = _previous_year_month(today)

    budgets = [
        ("Alimentación", Decimal("800")),
        ("Transporte", Decimal("500")),
        ("Estudios", Decimal("400")),
        ("Ocio", Decimal("300")),
    ]
    for category, amount in budgets:
        use_cases.set_budget.execute(SetBudgetInput(category=category, amount=amount))

    def current_month_date(days_ago: int) -> datetime.date:
        day = max(1, today.day - days_ago)
        return datetime.date(today.year, today.month, day)

    sample_expenses = [
        # Previous month (4 expenses)
        (
            Decimal("120.00"),
            "Alimentación",
            datetime.date(prev_year, prev_month, 5),
            "Mercado mes anterior",
        ),
        (
            Decimal("60.00"),
            "Transporte",
            datetime.date(prev_year, prev_month, 10),
            "Tarjeta de transporte",
        ),
        (
            Decimal("95.00"),
            "Estudios",
            datetime.date(prev_year, prev_month, 15),
            "Material de clase",
        ),
        (Decimal("55.00"), "Ocio", datetime.date(prev_year, prev_month, 20), "Cine"),
        # Current month (6 expenses, keeping every category well below alert threshold)
        (Decimal("85.50"), "Alimentación", current_month_date(4), "Supermercado"),
        (Decimal("64.50"), "Alimentación", current_month_date(1), "Almuerzo semanal"),
        (Decimal("45.00"), "Transporte", current_month_date(3), "Pasajes"),
        (Decimal("110.00"), "Estudios", current_month_date(2), "Libro de arquitectura"),
        (Decimal("65.00"), "Ocio", current_month_date(1), "Salida con amigos"),
        (Decimal("120.00"), "Servicios", current_month_date(0), "Internet mensual"),
    ]
    for amount, category, expense_date, description in sample_expenses:
        use_cases.register_expense.execute(
            RegisterExpenseInput(
                amount=amount,
                category=category,
                date=expense_date,
                description=description,
            )
        )

    return f"{today.year:04d}-{today.month:02d}"


def run(
    argv: Sequence[str],
    use_cases: UseCases,
    presenter: Presenter,
    owner_name: str,
) -> int:
    """Execute the CLI command specified in argv and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(list(argv))

    header = presenter.header(owner_name)
    if header:
        print(header)

    try:
        if args.command == "budget" and args.budget_command == "set":
            amount = _parse_decimal(args.amount)
            output = use_cases.set_budget.execute(
                SetBudgetInput(category=args.category, amount=amount)
            )
            print(presenter.budget_set(output))
            return 0

        if args.command == "expense" and args.expense_command == "add":
            amount = _parse_decimal(args.amount)
            expense_date = _parse_date(args.date)
            output = use_cases.register_expense.execute(
                RegisterExpenseInput(
                    amount=amount,
                    category=args.category,
                    date=expense_date,
                    description=args.description,
                )
            )
            print(presenter.expense_registered(output))
            return 0

        if args.command == "expense" and args.expense_command == "list":
            year, month = _parse_month(args.month)
            output = use_cases.list_expenses.execute(
                ListExpensesInput(year=year, month=month, category=args.category)
            )
            print(presenter.expense_list(output))
            return 0

        if args.command == "summary":
            year, month = _parse_month(args.month)
            output = use_cases.monthly_summary.execute(MonthlySummaryInput(year=year, month=month))
            print(presenter.monthly_summary(output))
            return 0

        if args.command == "seed":
            period = _run_seed(use_cases)
            year, month = _parse_month(period)
            summary = use_cases.monthly_summary.execute(MonthlySummaryInput(year=year, month=month))
            print(presenter.monthly_summary(summary))
            return 0

        print(presenter.error("Comando no reconocido."))
        return 1
    except (DomainError, ValueError) as exc:
        print(presenter.error(str(exc)))
        return 1
