import pytest

from csv_cleaner.headers import make_unique, normalize_headers, to_snake_case


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" Product Name ", "product_name"),
        ("Unit Price ($)", "unit_price"),
        ("OrderDate", "order_date"),
        ("orderID", "order_id"),
        ("Qty.", "qty"),
        ("SKU", "sku"),
        ("customer-phone", "customer_phone"),
        ("﻿Name", "name"),
        ("ឈ្មោះ ផលិតផល", "ឈ្មោះ_ផលិតផល"),
        ("   ", ""),
    ],
)
def test_to_snake_case(raw: str, expected: str) -> None:
    assert to_snake_case(raw) == expected


def test_make_unique_adds_suffix() -> None:
    assert make_unique("price", {"price", "price_2"}) == "price_3"
    assert make_unique("price", set()) == "price"


def test_normalize_headers_fills_blanks_and_dedupes() -> None:
    assert normalize_headers(["Name", "", " name ", "Price"]) == [
        "name",
        "column_2",
        "name_2",
        "price",
    ]
