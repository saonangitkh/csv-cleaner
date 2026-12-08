from decimal import Decimal

import pytest

from csv_cleaner.prices import (
    KHR,
    USD,
    Price,
    column_currency,
    format_amount,
    looks_like_price_column,
    parse_price,
)


@pytest.mark.parametrize(
    ("raw", "amount", "currency"),
    [
        ("$5.00", "5.00", USD),
        ("$ 5", "5", USD),
        ("5.50$", "5.50", USD),
        ("USD 12.5", "12.5", USD),
        ("1,250.00 usd", "1250.00", USD),
        ("US$3", "3", USD),
        ("-$2.00", "-2.00", USD),
        ("5,000៛", "5000", KHR),
        ("៛ 12,500", "12500", KHR),
        ("5000 riel", "5000", KHR),
        ("5000 Riels", "5000", KHR),
        ("KHR 40000", "40000", KHR),
        ("4.50", "4.50", None),
        ("1,000", "1000", None),
    ],
)
def test_parse_price(raw: str, amount: str, currency: str | None) -> None:
    assert parse_price(raw) == Price(Decimal(amount), currency)


@pytest.mark.parametrize("raw", ["", "free", "$", "5$ 3", "$5 or 20000៛", "1,00,000", "abc riel"])
def test_parse_price_rejects_non_prices(raw: str) -> None:
    assert parse_price(raw) is None


def test_format_amount() -> None:
    assert format_amount(Decimal("5"), USD) == "5.00"
    assert format_amount(Decimal("12.5"), USD) == "12.50"
    assert format_amount(Decimal("5000"), KHR) == "5000"
    assert format_amount(Decimal("5000.00"), KHR) == "5000"
    assert format_amount(Decimal("4.50"), None) == "4.50"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("$2", "2.00"),
        ("$12.5", "12.50"),
        ("$5.00", "5.00"),
        ("$0.125", "0.125"),
        ("$1.005", "1.005"),
        ("$0.0045", "0.0045"),
        ("$0.0000001", "0.0000001"),  # no scientific notation
        ("-$4.5", "-4.50"),
    ],
)
def test_usd_keeps_extra_decimals_and_is_never_rounded(raw: str, expected: str) -> None:
    price = parse_price(raw)
    assert price is not None
    assert format_amount(price.amount, USD) == expected


def test_looks_like_price_column() -> None:
    assert looks_like_price_column(["$5.00", "4.50", "5000 riel", ""])
    assert not looks_like_price_column(["1", "2", "3"])  # quantities: no currency marker
    assert not looks_like_price_column(["$5 promo", "call us", "ask"])


def test_column_currency() -> None:
    assert column_currency(["$5.00", "4.50", "$3"]) == USD
    assert column_currency(["$5.00", "5000 riel"]) is None
    assert column_currency(["4", "5"]) is None
