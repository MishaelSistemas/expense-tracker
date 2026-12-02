"""Expense category value object."""

from __future__ import annotations

import unicodedata
from enum import StrEnum

from expense_tracker.domain.errors import InvalidCategoryError


def _normalize(text: str) -> str:
    """Return a trimmed, lowercase, accent-free representation of text."""
    decomposed = unicodedata.normalize("NFD", text.strip())
    without_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return without_accents.casefold()


class Category(StrEnum):
    """Allowed personal expense categories."""

    FOOD = "Alimentación"
    TRANSPORT = "Transporte"
    STUDIES = "Estudios"
    LEISURE = "Ocio"
    UTILITIES = "Servicios"

    @classmethod
    def from_text(cls, value: str) -> Category:
        """Parse a category from user text, ignoring case and accents."""
        if not isinstance(value, str):
            valid = ", ".join(c.value for c in cls)
            raise InvalidCategoryError(
                f"Categoría inválida: {value!r}. Las categorías válidas son: {valid}."
            )

        normalized = _normalize(value)
        for category in cls:
            if _normalize(category.value) == normalized:
                return category

        valid = ", ".join(c.value for c in cls)
        raise InvalidCategoryError(
            f"Categoría inválida: '{value}'. Las categorías válidas son: {valid}."
        )
