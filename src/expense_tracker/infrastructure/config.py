"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

OWNER_NAME: str = "Mishael Manrrique Taboada"

VALID_REPOSITORIES = frozenset({"sqlite", "memory"})
VALID_FORMATS = frozenset({"text", "json"})


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration for wiring repositories and presenters."""

    repository: str
    db_path: Path
    output_format: str
    owner_name: str = OWNER_NAME


def load_config() -> AppConfig:
    """Read application configuration from environment variables with defaults."""
    repository = os.environ.get("EXPENSE_REPOSITORY", "sqlite").strip().lower()
    if repository not in VALID_REPOSITORIES:
        raise ValueError(f"EXPENSE_REPOSITORY inválido: '{repository}'. Use 'sqlite' o 'memory'.")

    db_path = Path(os.environ.get("EXPENSE_DB_PATH", "data/expenses.db"))

    output_format = os.environ.get("OUTPUT_FORMAT", "text").strip().lower()
    if output_format not in VALID_FORMATS:
        raise ValueError(f"OUTPUT_FORMAT inválido: '{output_format}'. Use 'text' o 'json'.")

    return AppConfig(
        repository=repository,
        db_path=db_path,
        output_format=output_format,
        owner_name=OWNER_NAME,
    )
