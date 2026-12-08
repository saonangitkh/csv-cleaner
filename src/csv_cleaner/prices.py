"""Price parsing: '$5.00', '5,000៛', '5000 riel' -> amount + currency (USD/KHR)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

USD = "USD"
KHR = "KHR"

# Longer markers first so 'us$' is removed before '$' and 'riels' before 'riel'.
_MARKERS: dict[str, tuple[str, ...]] = {
    USD: ("us$", "usd", "dollars", "dollar", "$"),
    KHR: ("៛", "khr", "riels", "riel"),
}
_NUMBER = re.compile(r"^-?\s*(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$")
_CENTS = Decimal("0.01")


@dataclass(frozen=True)
class Price:
    amount: Decimal
    currency: str | None  # None when the value had no currency marker


def detect_currency(value: str) -> tuple[str | None, str]:
    """Return (currency, value without markers). Raises ValueError if both appear."""
    text = value.lower()
    found: set[str] = set()
    for currency, markers in _MARKERS.items():
        for marker in markers:
            if marker in text:
                found.add(currency)
                text = text.replace(marker, " ")
    if len(found) > 1:
        raise ValueError(f"mixed currencies in {value!r}")
    return (found.pop() if found else None), text


def parse_amount(text: str) -> Decimal | None:
    """'5,000' -> 5000, '-4.50' -> -4.50; anything else -> None."""
    number = text.strip()
    if not _NUMBER.match(number):
        return None
    try:
        return Decimal(re.sub(r"[,\s]", "", number))
    except InvalidOperation:
        return None


def parse_price(value: str) -> Price | None:
    """Parse a price string; None if it is not a price."""
    try:
        currency, rest = detect_currency(value.strip())
    except ValueError:
        return None
    amount = parse_amount(rest.strip())
    return Price(amount, currency) if amount is not None else None


def has_currency_marker(value: str) -> bool:
    try:
        return detect_currency(value)[0] is not None
    except ValueError:
        return True


def format_amount(amount: Decimal, currency: str | None) -> str:
    """USD gets at least 2 decimals (never rounded), whole riel amounts get none,
    unknown stays as given."""
    if currency == USD:
        has_cents = amount.as_tuple().exponent <= -2
        return f"{amount:f}" if has_cents else f"{amount.quantize(_CENTS):f}"
    if currency == KHR and amount == amount.to_integral_value():
        return str(int(amount))
    return str(amount)


def looks_like_price_column(values: Sequence[str]) -> bool:
    """True when some value has a currency marker and at least half are prices."""
    filled = [v for v in values if v]
    if not any(has_currency_marker(v) for v in filled):
        return False
    parsed = sum(1 for v in filled if parse_price(v) is not None)
    return parsed * 2 >= len(filled)


def column_currency(values: Sequence[str]) -> str | None:
    """The single currency used by the marked values, or None if mixed/absent.

    Lets bare numbers in a '$'-only column be read as USD.
    """
    currencies = {p.currency for p in map(parse_price, values) if p and p.currency}
    return currencies.pop() if len(currencies) == 1 else None
