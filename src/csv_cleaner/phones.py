"""Cambodian phone numbers: '012 345 678', '+855 12 345 678' -> '+85512345678'.

A national number is a trunk '0' plus 8 or 9 digits (012 345 678, 097 123 4567).
The international form drops the '0' after +855; '+855 (0)12 ...' is also accepted.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

COUNTRY_CODE = "855"
_SEPARATORS = re.compile(r"[\s\-.()]")
_INTERNATIONAL_PREFIXES = ("+855", "00855", "855")


def _national_digits(compact: str) -> str | None:
    """'+85512345678' or '012345678' -> '12345678'; None if no Cambodian prefix."""
    for prefix in _INTERNATIONAL_PREFIXES:
        if compact.startswith(prefix):
            rest = compact[len(prefix) :]
            return rest[1:] if rest.startswith("0") else rest
    if compact.startswith("0"):
        return compact[1:]
    return None


def normalize_phone(value: str) -> str | None:
    """Return value as +855XXXXXXXX(X), or None if it is not a Cambodian phone number."""
    compact = _SEPARATORS.sub("", value)
    digits = _national_digits(compact)
    if digits is None or not digits.isdigit():
        return None
    if len(digits) not in (8, 9) or digits.startswith("0"):
        return None
    return f"+{COUNTRY_CODE}{digits}"


def looks_like_phone_column(values: Sequence[str]) -> bool:
    """True when at least half of the non-empty values are Cambodian phone numbers."""
    filled = [v for v in values if v]
    if not filled:
        return False
    parsed = sum(1 for v in filled if normalize_phone(v) is not None)
    return parsed * 2 >= len(filled)
