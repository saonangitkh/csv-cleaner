import pytest

from csv_cleaner.phones import looks_like_phone_column, normalize_phone


@pytest.mark.parametrize(
    "raw",
    [
        "012 345 678",
        "012-345-678",
        "012345678",
        "012.345.678",
        "(012) 345 678",
        "+855 12 345 678",
        "+85512345678",
        "+855-12-345-678",
        "+855 (0)12 345 678",
        "+855012345678",
        "00855 12 345 678",
        "855 12 345 678",
        "  012 345 678 ",
    ],
)
def test_normalize_eight_digit_numbers(raw: str) -> None:
    assert normalize_phone(raw) == "+85512345678"


@pytest.mark.parametrize("raw", ["097 123 4567", "0971234567", "+855 97 123 4567"])
def test_normalize_nine_digit_numbers(raw: str) -> None:
    assert normalize_phone(raw) == "+855971234567"


def test_landline_is_accepted() -> None:
    assert normalize_phone("023 123 456") == "+85523123456"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "n/a",
        "12 345 678",  # no trunk 0 or country code
        "012 345 67",  # too short
        "012 345 678 90",  # too long
        "000 345 678",  # national number cannot start with 0
        "+66 81 234 5678",  # Thai number
        "+855 12 345 67a",
        "012 345 678 ext 2",
        "012/345/678",
        "$12.00",
        "31/12/2026",
    ],
)
def test_non_phones_return_none(raw: str) -> None:
    assert normalize_phone(raw) is None


def test_looks_like_phone_column() -> None:
    assert looks_like_phone_column(["012 345 678", "", "+855 98 765 432", "n/a"])
    assert not looks_like_phone_column(["Sok Dara", "Lina", "012 345 678"])
    assert not looks_like_phone_column(["1", "2", "10"])
    assert not looks_like_phone_column(["", ""])
