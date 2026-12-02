# Expense Tracker

[![CI](https://github.com/MishaelSistemas/expense-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/MishaelSistemas/expense-tracker/actions/workflows/ci.yml)

A personal expense tracker with monthly budgets per category, built in Python with **Clean Architecture**.

**Author:** Mishael Manrrique Taboada — Systems Engineering student, Universidad Autónoma Tomás Frías (UATF) · GitHub: [@MishaelSistemas](https://github.com/MishaelSistemas)

## Requirements

- **Python** `3.12.16`
- **uv** `0.13.12`
- **Git** `2.56.0`

**Development dependencies** (managed via `pyproject.toml` and `uv.lock`):
- `pytest` `9.2.0`
- `ruff` `0.17.6`
- `import-linter` `2.17`

## Installation

```bash
git clone https://github.com/MishaelSistemas/expense-tracker.git
cd expense-tracker
uv sync
```

If Python 3.12 is not installed on your machine, `uv` will automatically download and manage it for this project.

## Configuration

No configuration is required to run the application. By default, it stores data in `data/expenses.db`, and both the directory and SQLite tables are created automatically on first run.

| Environment Variable | Allowed Values | Default | Description |
| --- | --- | --- | --- |
| `EXPENSE_REPOSITORY` | `sqlite` \| `memory` | `sqlite` | Persistence backend (`memory` is ephemeral). |
| `EXPENSE_DB_PATH` | File path | `data/expenses.db` | Path to the SQLite database file. |
| `OUTPUT_FORMAT` | `text` \| `json` | `text` | Default output format (`--format` overrides it). |

**PowerShell example:**

```powershell
$env:EXPENSE_DB_PATH = "data/personal.db"
$env:OUTPUT_FORMAT = "json"
uv run expense-tracker summary --month 2026-12
```

**Bash example:**

```bash
EXPENSE_DB_PATH=data/personal.db OUTPUT_FORMAT=json uv run expense-tracker summary --month 2026-12
```

## Usage

Populate sample budgets and expenses for the current and previous month:

```bash
uv run expense-tracker seed
```

Set or update a monthly budget for a category:

```bash
uv run expense-tracker budget set --category Alimentación --amount 800
```

Register a new expense (omitting `--date` uses today's date):

```bash
uv run expense-tracker expense add --amount 85.50 --category Alimentación --date 2026-12-01 --description "Supermercado"
```

List expenses for a given month (optionally filtered by category):

```bash
uv run expense-tracker expense list --month 2026-12 --category Alimentación
```

Show the monthly summary across all categories:

```bash
uv run expense-tracker summary --month 2026-12
```

Request JSON output for any command:

```bash
uv run expense-tracker --format json summary --month 2026-12
```

### Example Summary Output

```text
Control de gastos personales — Mishael Manrrique Taboada
========================================================
Resumen mensual 2026-12
Categoría     Gastado    Presupuesto   Restante   Estado
------------  ---------  -----------  ----------  ---------------
Alimentación  150.00 Bs    800.00 Bs   650.00 Bs  OK
Transporte     45.00 Bs    500.00 Bs   455.00 Bs  OK
Estudios      110.00 Bs    400.00 Bs   290.00 Bs  OK
Ocio           65.00 Bs    300.00 Bs   235.00 Bs  OK
Servicios     120.00 Bs            —           —  SIN PRESUPUESTO
```

## Business Rules

All business rules live inside the domain core and use exact `Decimal` arithmetic for money and `datetime.date` for dates:

- **Categories (5 fixed):** `Alimentación`, `Transporte`, `Estudios`, `Ocio`, `Servicios` (input matching ignores case and accents).
- **Amount limits (R1):** Every expense must be strictly greater than `0 Bs` and at most **`300 Bs`** (`MAX_EXPENSE_AMOUNT = Decimal("300")`; `300 Bs` is accepted).
- **Valid category (R2):** Every expense and budget must belong to one of the 5 domain categories.
- **No future dates (R3):** Expense dates cannot be after today; today's date is accepted. The current date is supplied through the `Clock` port, never by calling `date.today()` in the core.
- **Alert threshold (R4):** When registering an expense, the monthly total for its category in the expense's month (including the new expense) is compared against the category's monthly budget:
  - `> 100%` → **`EXCEDIDO`** (the expense is still recorded)
  - `>= 74%` and `<= 100%` (including exactly `100%`) → **`CERCA DEL LÍMITE`**
  - `< 74%` → **`OK`** (no alert)
  - No budget configured → **`SIN PRESUPUESTO`** (no alert)
- **Personalized policy constants:** Both `ALERT_THRESHOLD_PERCENT = 74` (`70 + last digit`) and `MAX_EXPENSE_AMOUNT = Decimal("300")` (`(second-to-last digit + 1) × 100`) are derived from the author's university ID card (carnet) and defined once in `domain/policy.py`.

## Development

Run the full quality suite locally (same checks executed in GitHub Actions CI):

```bash
uv run pytest
uv run ruff format --check .
uv run ruff check .
uv run lint-imports
```

## Project Structure

```text
expense-tracker/
├── docs/                                    # Architecture documentation and diagrams
├── src/expense_tracker/
│   ├── domain/                              # Entities, value objects, policies, and domain errors
│   ├── application/                         # Ports (Protocols), immutable DTOs, and use cases
│   │   └── use_cases/                       # SetBudget, RegisterExpense, ListExpenses, MonthlySummary
│   ├── adapters/                            # CLI controller, presenters, and repository implementations
│   │   ├── presenters/                      # Presenter protocol, TextPresenter, JsonPresenter
│   │   └── repositories/                    # InMemoryExpenseRepository, SqliteExpenseRepository
│   └── infrastructure/                      # Composition root (main.py), env config, SystemClock
└── tests/
    ├── unit/                                # Fast unit tests (domain, use cases, presenters, CLI)
    └── integration/                         # SQLite repository persistence tests
```

## Architecture

This project enforces Clean Architecture's **Dependency Rule**: dependencies only point inward from outer delivery/infrastructure layers toward the pure domain core.

```mermaid
flowchart TB
    subgraph INFRA["Infrastructure (Composition Root & External Runtime)"]
        I1["infrastructure/main.py — main()"]
        I2["infrastructure/config.py — AppConfig, load_config(), OWNER_NAME"]
        I3["infrastructure/clock.py — SystemClock"]
    end

    subgraph ADAPTERS["Adapters (CLI, Presenters & Persistence)"]
        A1["adapters/cli.py — run(), UseCases, argparse"]
        A2["adapters/presenters/ — Presenter, TextPresenter, JsonPresenter"]
        A3["adapters/repositories/ — InMemoryExpenseRepository, SqliteExpenseRepository"]
    end

    subgraph APP["Application (Use Cases, Ports & DTOs)"]
        U1["application/use_cases/ — SetBudget, RegisterExpense, ListExpenses, MonthlySummary"]
        U2["application/ports.py — ExpenseRepository, Clock (Protocols)"]
        U3["application/dto.py — Immutable Input/Output DTOs"]
    end

    subgraph DOMAIN["Domain (Core Business Rules — Pure Python stdlib)"]
        D1["domain/expense.py — Expense"]
        D2["domain/budget.py — Budget"]
        D3["domain/category.py — Category"]
        D4["domain/budget_status.py — BudgetStatus, evaluate_status()"]
        D5["domain/policy.py — ALERT_THRESHOLD_PERCENT, MAX_EXPENSE_AMOUNT"]
        D6["domain/errors.py — DomainError hierarchy"]
    end

    INFRA --> ADAPTERS
    INFRA --> APP
    ADAPTERS --> APP
    ADAPTERS --> DOMAIN
    APP --> DOMAIN
```

- **Domain:** Pure business rules (`Expense`, `Budget`, `Category`, `BudgetStatus`, `evaluate_status`, `policy`, `errors`) using only Python's standard library.
- **Application:** Orchestrates domain rules through use cases, immutable DTOs, and port protocols (`ExpenseRepository`, `Clock`).
- **Adapters:** Implements persistence (`InMemoryExpenseRepository`, `SqliteExpenseRepository`), formatting (`TextPresenter`, `JsonPresenter`), and CLI parsing (`argparse`).
- **Infrastructure:** Wires concrete implementations in `main.py` based on environment configuration (`config.py`) and provides `SystemClock`.

See [docs/architecture.md](docs/architecture.md) for the full architectural reference.

## Sources

- Robert C. Martin, *Clean Architecture: A Craftsman's Guide to Software Structure and Design* (Prentice Hall, 2017)
- Robert C. Martin, [The Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html) (2012)
- Python 3.12 Official Documentation:
  - [`sqlite3`](https://docs.python.org/3.12/library/sqlite3.html)
  - [`decimal`](https://docs.python.org/3.12/library/decimal.html)
  - [`argparse`](https://docs.python.org/3.12/library/argparse.html)
  - [`dataclasses`](https://docs.python.org/3.12/library/dataclasses.html)
  - [`typing.Protocol`](https://docs.python.org/3.12/library/typing.html#typing.Protocol)
- [uv Documentation](https://docs.astral.sh/uv/)
- [Ruff Documentation](https://docs.astral.sh/ruff/)
- [pytest Documentation](https://docs.pytest.org/)
- [import-linter Documentation](https://import-linter.readthedocs.io/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
