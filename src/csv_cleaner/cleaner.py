"""The cleaning pipeline: raw CSV rows in, cleaned rows plus statistics out."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from csv_cleaner.dates import looks_like_date_column, normalize_date
from csv_cleaner.headers import make_unique, normalize_headers
from csv_cleaner.phones import looks_like_phone_column, normalize_phone
from csv_cleaner.prices import (
    column_currency,
    format_amount,
    looks_like_price_column,
    parse_price,
)

TEXT, DATE, PRICE, PHONE = "text", "date", "price", "phone"

# Names of the per-cell events counted in CleanStats.
TRIMMED, DATE_FIXED, PRICE_FIXED = "trimmed", "date_fixed", "price_fixed"
PHONE_FIXED = "phone_fixed"
DATE_UNPARSED, NO_CURRENCY, PHONE_UNPARSED = "date_unparsed", "no_currency", "phone_unparsed"
PRICE_UNPARSED = "price_unparsed"


@dataclass(frozen=True)
class ColumnPlan:
    kind: str = TEXT
    currency: str | None = None  # for price columns that use a single currency


@dataclass
class CleanStats:
    rows_in: int = 0
    rows_out: int = 0
    empty_rows_removed: int = 0
    duplicates_removed: int = 0
    headers_renamed: int = 0
    events: Counter[str] = field(default_factory=Counter)

    @property
    def values_fixed(self) -> int:
        fixes = (TRIMMED, DATE_FIXED, PRICE_FIXED, PHONE_FIXED)
        return sum(self.events[name] for name in fixes)


@dataclass
class CleanResult:
    header: list[str]
    rows: list[list[str]]
    stats: CleanStats


Row = list[str]


def _pad(row: Sequence[str], width: int) -> Row:
    return list(row) + [""] * (width - len(row))


def _find_header_index(rows: Sequence[Sequence[str]]) -> int | None:
    """The header is the first row with any non-blank cell."""
    for index, row in enumerate(rows):
        if any(cell.strip() for cell in row):
            return index
    return None


def plan_column(values: Sequence[str]) -> ColumnPlan:
    """Decide whether a column holds prices, dates, phone numbers or plain text."""
    if looks_like_price_column(values):
        return ColumnPlan(PRICE, column_currency(values))
    if looks_like_date_column(values):
        return ColumnPlan(DATE)
    if looks_like_phone_column(values):
        return ColumnPlan(PHONE)
    return ColumnPlan(TEXT)


def _output_header(header: Sequence[str], plans: Sequence[ColumnPlan]) -> Row:
    """Insert '<name>_currency' right after every price column."""
    taken = set(header)
    result: Row = []
    for name, plan in zip(header, plans):
        result.append(name)
        if plan.kind == PRICE:
            currency_name = make_unique(f"{name}_currency", taken)
            taken.add(currency_name)
            result.append(currency_name)
    return result


def _clean_price(value: str, plan: ColumnPlan) -> tuple[Row, list[str]]:
    if not value:
        return [value, ""], []
    price = parse_price(value)
    if price is None:
        return [value, ""], [PRICE_UNPARSED]
    currency = price.currency or plan.currency
    events = [] if currency else [NO_CURRENCY]
    return [format_amount(price.amount, currency), currency or ""], events


def _clean_date(value: str) -> tuple[Row, list[str]]:
    if not value:
        return [value], []
    iso = normalize_date(value)
    return ([iso], []) if iso else ([value], [DATE_UNPARSED])


def _clean_phone(value: str) -> tuple[Row, list[str]]:
    if not value:
        return [value], []
    phone = normalize_phone(value)
    return ([phone], []) if phone else ([value], [PHONE_UNPARSED])


def clean_cell(raw: str, plan: ColumnPlan) -> tuple[Row, list[str]]:
    """Clean one cell. Returns its output cell(s) and the events that happened."""
    value = raw.strip()
    if plan.kind == PRICE:
        cells, events = _clean_price(value, plan)
        fixed_as = PRICE_FIXED
    elif plan.kind == DATE:
        cells, events = _clean_date(value)
        fixed_as = DATE_FIXED
    elif plan.kind == PHONE:
        cells, events = _clean_phone(value)
        fixed_as = PHONE_FIXED
    else:
        cells, events, fixed_as = [value], [], TRIMMED
    if cells[0] != value:
        events.append(fixed_as)
    elif value != raw:
        events.append(TRIMMED)
    return cells, events


def clean_row(raw: Sequence[str], plans: Sequence[ColumnPlan]) -> tuple[Row, Counter[str]]:
    cells: Row = []
    events: Counter[str] = Counter()
    for value, plan in zip(raw, plans):
        out, cell_events = clean_cell(value, plan)
        cells.extend(out)
        events.update(cell_events)
    return cells, events


def _drop_duplicates(rows: Sequence[tuple[Row, Counter[str]]]) -> list[tuple[Row, Counter[str]]]:
    """Keep the first occurrence of every identical cleaned row."""
    seen: set[tuple[str, ...]] = set()
    kept = []
    for cells, events in rows:
        key = tuple(cells)
        if key not in seen:
            seen.add(key)
            kept.append((cells, events))
    return kept


def clean_table(raw_rows: Sequence[Sequence[str]]) -> CleanResult:
    """Clean a whole table whose first non-blank row is the header."""
    stats = CleanStats()
    header_index = _find_header_index(raw_rows)
    if header_index is None:
        return CleanResult([], [], stats)

    width = max(len(row) for row in raw_rows)
    raw_header = _pad(raw_rows[header_index], width)
    data = [_pad(row, width) for row in raw_rows[header_index + 1 :]]

    header = normalize_headers(raw_header)
    stats.headers_renamed = sum(old != new for old, new in zip(raw_header, header))
    stats.rows_in = len(data)

    filled = [row for row in data if any(cell.strip() for cell in row)]
    stats.empty_rows_removed = len(data) - len(filled)

    columns = [[row[i].strip() for row in filled] for i in range(width)]
    plans = [plan_column(column) for column in columns]

    kept = _drop_duplicates([clean_row(row, plans) for row in filled])
    stats.duplicates_removed = len(filled) - len(kept)
    stats.rows_out = len(kept)
    for _, events in kept:
        stats.events.update(events)

    return CleanResult(_output_header(header, plans), [cells for cells, _ in kept], stats)
