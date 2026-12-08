"""Header normalization: trimmed, lowercase snake_case, unique names."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_UNDERSCORES = re.compile(r"_+")


def _is_separator(char: str) -> bool:
    """Punctuation, symbols, spaces and control characters separate words."""
    return unicodedata.category(char)[0] in "PSZC"


def to_snake_case(name: str) -> str:
    """Turn ' Unit Price ($) ' or 'OrderDate' into 'unit_price' / 'order_date'.

    Letters from any script (e.g. Khmer) are kept; only separators become '_'.
    """
    text = name.replace("﻿", "").strip()
    text = _CAMEL_BOUNDARY.sub("_", text)
    text = "".join("_" if _is_separator(c) else c for c in text)
    return _UNDERSCORES.sub("_", text).strip("_").lower()


def make_unique(name: str, taken: set[str]) -> str:
    """Return name, or name_2, name_3, ... if it is already taken."""
    candidate, n = name, 2
    while candidate in taken:
        candidate, n = f"{name}_{n}", n + 1
    return candidate


def normalize_headers(names: Iterable[str]) -> list[str]:
    """Normalize every header; blank ones become column_N, duplicates get a suffix."""
    result: list[str] = []
    taken: set[str] = set()
    for index, name in enumerate(names, start=1):
        clean = to_snake_case(name) or f"column_{index}"
        clean = make_unique(clean, taken)
        taken.add(clean)
        result.append(clean)
    return result
