# Architecture

**Expense Tracker** follows **Clean Architecture** (Robert C. Martin), organizing the codebase into four concentric layers where source-code dependencies point strictly inward toward the domain core.

## Layer Dependency Diagram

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

## The Dependency Rule

Dependencies may only point **inward**:

1. **Domain (`expense_tracker.domain`)**: Contains entities, value objects, domain policies, and domain exceptions. It imports only the pure Python standard library (`decimal`, `datetime`, `enum`, `dataclasses`, `unicodedata`). It knows nothing about SQLite, JSON, CLI arguments, or outer layers.
2. **Application (`expense_tracker.application`)**: Contains use cases, immutable input/output DTOs, and port interfaces (`ExpenseRepository` and `Clock` defined as `typing.Protocol`). It imports only `domain` and the pure standard library. Use cases accept and return DTOs—never database rows, CLI objects, or raw domain entities.
3. **Adapters (`expense_tracker.adapters`)**: Translates between external representations and the application core:
   - `adapters/repositories/`: `InMemoryExpenseRepository` (for fast unit tests) and `SqliteExpenseRepository` (for persistent storage using `sqlite3`). Repositories perform pure data storage and retrieval with no business validations or aggregations in SQL.
   - `adapters/presenters/`: `TextPresenter` (aligned Spanish tables and alerts) and `JsonPresenter` (UTF-8 JSON serialization).
   - `adapters/cli.py`: `argparse` controller that parses CLI flags into DTOs, invokes injected use cases, and renders output through an injected `Presenter`.
4. **Infrastructure (`expense_tracker.infrastructure`)**: The single composition root (`main.py`), environment configuration loader (`config.py`), and `SystemClock` (`clock.py`). This is the only layer that instantiates concrete repositories, presenters, clock, and use cases.

## Automated Architecture Enforcement

The Dependency Rule is verified automatically on every push and pull request using [`import-linter`](https://import-linter.readthedocs.io/) configured in `pyproject.toml`:

- **Layer contract**: enforces `infrastructure > adapters > application > domain`.
- **Forbidden imports contract**: forbids `domain` and `application` from importing `sqlite3`, `json`, or `argparse`.
