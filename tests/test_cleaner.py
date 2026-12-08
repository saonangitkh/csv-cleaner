from csv_cleaner.cleaner import (
    DATE_FIXED,
    DATE_UNPARSED,
    NO_CURRENCY,
    PHONE_FIXED,
    PHONE_UNPARSED,
    PRICE_FIXED,
    PRICE_UNPARSED,
    TRIMMED,
    clean_table,
)

RAW = [
    [],
    [" Product Name ", "Unit Price", "Order Date", "Qty"],
    [" Rice 5kg ", "$5.00", "31/12/2026", " 2 "],
    ["Fish sauce", "5,000៛", "2026-12-31", "1"],
    ["", "  ", "", ""],
    ["Rice 5kg", "$5.00", "Dec 31 2026", "2"],  # duplicate after cleaning
    ["Soy sauce", "4500", "Jan 2 2027", "3"],  # unknown currency (column is mixed)
    [],
    ["Noodles", "5000 riel", "someday", "10"],
]


def test_header_gets_snake_case_and_currency_column() -> None:
    result = clean_table(RAW)
    assert result.header == [
        "product_name",
        "unit_price",
        "unit_price_currency",
        "order_date",
        "qty",
    ]


def test_rows_are_cleaned_and_deduplicated() -> None:
    result = clean_table(RAW)
    assert result.rows == [
        ["Rice 5kg", "5.00", "USD", "2026-12-31", "2"],
        ["Fish sauce", "5000", "KHR", "2026-12-31", "1"],
        ["Soy sauce", "4500", "", "2027-01-02", "3"],
        ["Noodles", "5000", "KHR", "someday", "10"],
    ]


def test_stats_add_up() -> None:
    stats = clean_table(RAW).stats
    assert stats.rows_in == 7
    assert stats.rows_out == 4
    assert stats.empty_rows_removed == 2
    assert stats.duplicates_removed == 1
    assert stats.rows_in == stats.rows_out + stats.empty_rows_removed + stats.duplicates_removed
    assert stats.headers_renamed == 4


def test_fix_counts_only_kept_rows() -> None:
    events = clean_table(RAW).stats.events
    assert events[PRICE_FIXED] == 3  # $5.00, 5,000៛, 5000 riel
    assert events[DATE_FIXED] == 2  # 31/12/2026, Jan 2 2027
    assert events[TRIMMED] == 2  # ' Rice 5kg ', ' 2 '
    assert events[DATE_UNPARSED] == 1
    assert events[NO_CURRENCY] == 1
    assert events[PRICE_UNPARSED] == 0


def test_single_currency_column_fills_bare_numbers() -> None:
    result = clean_table([["item", "price"], ["a", "$5"], ["b", "4.5"]])
    assert result.rows == [["a", "5.00", "USD"], ["b", "4.50", "USD"]]


def test_unparsed_price_is_kept_and_reported() -> None:
    result = clean_table(
        [["item", "price"], ["a", "$5"], ["b", "$6"], ["c", " ask "], ["d", "$5 or 20000៛"], ["e", ""]]
    )
    assert result.rows[2:] == [["c", "ask", ""], ["d", "$5 or 20000៛", ""], ["e", "", ""]]
    assert result.stats.events[PRICE_UNPARSED] == 2
    assert result.stats.events[PRICE_FIXED] == 2


def test_short_rows_are_padded() -> None:
    result = clean_table([["a", "b", "c"], ["1"]])
    assert result.rows == [["1", "", ""]]


def test_phone_column_is_normalized() -> None:
    result = clean_table(
        [
            ["Customer", "Phone"],
            ["Sok", "012 345 678"],
            ["Dara", "+855 98 765 432"],
            ["Lina", "077-111-222"],
            ["Mom", "ask at shop"],
            ["Vuthy", ""],
        ]
    )
    assert [row[1] for row in result.rows] == [
        "+85512345678",
        "+85598765432",
        "+85577111222",
        "ask at shop",
        "",
    ]
    assert result.stats.events[PHONE_FIXED] == 3
    assert result.stats.events[PHONE_UNPARSED] == 1
    assert result.stats.values_fixed == 3


def test_same_phone_in_different_formats_is_a_duplicate() -> None:
    result = clean_table([["name", "phone"], ["Sok", "012 345 678"], ["Sok", "+85512345678"]])
    assert result.rows == [["Sok", "+85512345678"]]
    assert result.stats.duplicates_removed == 1


def test_numbers_without_trunk_zero_stay_text() -> None:
    result = clean_table([["qty"], ["12345678"], ["2"]])
    assert result.rows == [["12345678"], ["2"]]


def test_empty_input() -> None:
    result = clean_table([[], ["", " "]])
    assert result.header == []
    assert result.rows == []
