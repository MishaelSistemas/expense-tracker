"""Test doubles for unit and integration tests."""

from __future__ import annotations

import datetime


class FixedClock:
    """Deterministic Clock implementation returning a fixed date."""

    def __init__(self, current_date: datetime.date) -> None:
        self._current_date = current_date

    def today(self) -> datetime.date:
        """Return the configured fixed date."""
        return self._current_date
