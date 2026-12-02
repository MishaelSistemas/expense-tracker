"""Human-readable Spanish text presenter."""

from __future__ import annotations

from decimal import Decimal

from expense_tracker.application.dto import (
    ListExpensesOutput,
    MonthlySummaryOutput,
    RegisterExpenseOutput,
    SetBudgetOutput,
)


def _format_money(amount: Decimal) -> str:
    """Format a Decimal amount with 2 decimal places and Bolivianos currency."""
    return f"{amount:.2f} Bs"


def _render_table(headers: list[str], rows: list[list[str]], right_align: set[int]) -> str:
    """Render an aligned plain-text table."""
    widths = [len(header) for header in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    def format_row(cells: list[str]) -> str:
        parts = [
            cell.rjust(widths[idx]) if idx in right_align else cell.ljust(widths[idx])
            for idx, cell in enumerate(cells)
        ]
        return "  ".join(parts)

    separator = "  ".join("-" * width for width in widths)
    lines = [format_row(headers), separator, *(format_row(row) for row in rows)]
    return "\n".join(lines)


class TextPresenter:
    """Presenter producing readable Spanish text output."""

    def header(self, owner_name: str) -> str:
        """Render the welcome/report header with owner name and separator."""
        title = f"Control de gastos personales — {owner_name}"
        return f"{title}\n{'=' * len(title)}"

    def budget_set(self, output: SetBudgetOutput) -> str:
        """Format confirmation for a configured monthly budget."""
        return f"Presupuesto mensual guardado: {output.category} -> {_format_money(output.amount)}"

    def expense_registered(self, output: RegisterExpenseOutput) -> str:
        """Format details of a newly registered expense and any budget alert."""
        budget_text = (
            _format_money(output.budget) if output.budget is not None else "Sin presupuesto"
        )
        lines = [
            f"Gasto registrado (#{output.id}):",
            f"  Fecha:       {output.date.isoformat()}",
            f"  Categoría:   {output.category}",
            f"  Monto:       {_format_money(output.amount)}",
            f"  Descripción: {output.description or '—'}",
            f"  Total mes:   {_format_money(output.month_total)}",
            f"  Presupuesto: {budget_text}",
        ]
        if output.alert is not None:
            lines.append(f"⚠ ALERTA: {output.alert}")
        return "\n".join(lines)

    def expense_list(self, output: ListExpensesOutput) -> str:
        """Format a monthly list of expenses as an aligned table."""
        period = f"{output.year:04d}-{output.month:02d}"
        title = f"Gastos del mes {period}"
        if output.category is not None:
            title += f" — Categoría: {output.category}"

        if not output.expenses:
            return (
                f"{title}\n"
                "No se encontraron gastos para este período.\n"
                f"Total: {_format_money(output.total)}"
            )

        headers = ["ID", "Fecha", "Categoría", "Monto", "Descripción"]
        rows = [
            [
                str(item.id),
                item.date.isoformat(),
                item.category,
                _format_money(item.amount),
                item.description or "—",
            ]
            for item in output.expenses
        ]
        table = _render_table(headers, rows, right_align={0, 3})
        return f"{title}\n{table}\nTotal: {_format_money(output.total)}"

    def monthly_summary(self, output: MonthlySummaryOutput) -> str:
        """Format the monthly summary across all categories as an aligned table."""
        period = f"{output.year:04d}-{output.month:02d}"
        title = f"Resumen mensual {period}"

        headers = ["Categoría", "Gastado", "Presupuesto", "Restante", "Estado"]
        rows = [
            [
                row.category,
                _format_money(row.spent),
                _format_money(row.budget) if row.budget is not None else "—",
                _format_money(row.remaining) if row.remaining is not None else "—",
                row.status,
            ]
            for row in output.rows
        ]
        table = _render_table(headers, rows, right_align={1, 2, 3})
        return f"{title}\n{table}"

    def error(self, message: str) -> str:
        """Format an error message in Spanish."""
        return f"Error: {message}"
