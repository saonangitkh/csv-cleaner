import pytest

from csv_cleaner.dates import looks_like_date_column, normalize_date


@pytest.mark.parametrize(
    "raw",
    [
        "31/12/2026",
        "2026-12-31",
        "Dec 31 2026",
        "Dec 31, 2026",
        "December 31st, 2026",
        "31 Dec 2026",
        "31-Dec-2026",
        "31.12.2026",
        "31-12-2026",
        "2026/12/31",
        "31/12/26",
        "12/31/2026",
        "  DEC 31 2026 ",
    ],
)
def test_normalize_date_formats(raw: str) -> None:
    assert normalize_date(raw) == "2026-12-31"


def test_ambiguous_slash_date_is_day_first() -> None:
    assert normalize_date("05/01/2026") == "2026-01-05"


@pytest.mark.parametrize("raw", ["", "soon", "2026", "5.00", "32/13/2026", "$5.00"])
def test_non_dates_return_none(raw: str) -> None:
    assert normalize_date(raw) is None


def test_looks_like_date_column() -> None:
    assert looks_like_date_column(["31/12/2026", "", "Jan 2 2026", "n/a"])
    assert not looks_like_date_column(["apple", "banana", "31/12/2026"])
    assert not looks_like_date_column(["", ""])
