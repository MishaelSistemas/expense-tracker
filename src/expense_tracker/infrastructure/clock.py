"""System clock implementation for production."""

from __future__ import annotations

import datetime


class SystemClock:
    """Clock implementation delegating to datetime.date.today()."""

    def today(self) -> datetime.date:
        """Return the current local system date."""
        return datetime.date.today()
