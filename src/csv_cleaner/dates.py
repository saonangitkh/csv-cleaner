"""Date parsing: many input formats in, ISO YYYY-MM-DD out.

Slash/dash/dot dates are read day-first (31/12/2026), as is usual in Cambodia.
A month-first date is only accepted when day-first is impossible (12/31/2026).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date, datetime

DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y.%m.%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%d/%m/%y",
    "%m/%d/%Y",
    "%b %d %Y",
    "%B %d %Y",
    "%d %b %Y",
    "%d %B %Y",
    "%d-%b-%Y",
    "%d-%B-%Y",
)

_ORDINAL = re.compile(r"(?<=\d)(st|nd|rd|th)\b", re.IGNORECASE)
_SPACES = re.compile(r"\s+")


def _prepare(value: str) -> str:
    """'Dec 31st, 2026' -> 'Dec 31 2026'."""
    text = _ORDINAL.sub("", value.replace(",", " "))
    return _SPACES.sub(" ", text).strip()


def parse_date(value: str) -> date | None:
    """Return the date in value, or None if it is not a recognised date."""
    text = _prepare(value)
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def normalize_date(value: str) -> str | None:
    """Return value as YYYY-MM-DD, or None if it is not a recognised date."""
    parsed = parse_date(value)
    return parsed.isoformat() if parsed else None


def looks_like_date_column(values: Sequence[str]) -> bool:
    """True when at least half of the non-empty values are dates."""
    filled = [v for v in values if v]
    if not filled:
        return False
    parsed = sum(1 for v in filled if parse_date(v) is not None)
    return parsed * 2 >= len(filled)
