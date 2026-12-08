"""Clean every CSV in samples/ and write REPORT.md at the project root.

Usage (from the project root): .venv/bin/python .claude/skills/clean-report/scripts/make_report.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from csv_cleaner.cleaner import (  # noqa: E402
    DATE_FIXED,
    DATE_UNPARSED,
    NO_CURRENCY,
    PHONE_FIXED,
    PHONE_UNPARSED,
    PRICE_FIXED,
    PRICE_UNPARSED,
    TRIMMED,
    CleanStats,
    clean_table,
)
from csv_cleaner.cli import output_path, read_rows, write_rows  # noqa: E402

SAMPLES = ROOT / "samples"
REPORT = ROOT / "REPORT.md"

COLUMNS = (
    "File",
    "Rows in",
    "Rows out",
    "Empty rows removed",
    "Duplicates removed",
    "Headers renamed",
    "Dates fixed",
    "Prices fixed",
    "Phones fixed",
    "Whitespace trimmed",
    "Warnings",
)


def source_files(folder: Path) -> list[Path]:
    """Every *.csv in folder except our own *.cleaned.csv output."""
    return sorted(p for p in folder.glob("*.csv") if not p.name.endswith(".cleaned.csv"))


def clean(source: Path) -> CleanStats:
    result = clean_table(read_rows(source))
    write_rows(output_path(source), result)
    return result.stats


def warnings(stats: CleanStats) -> str:
    parts = []
    if stats.events[DATE_UNPARSED]:
        parts.append(f"{stats.events[DATE_UNPARSED]} unrecognised date(s)")
    if stats.events[PRICE_UNPARSED]:
        parts.append(f"{stats.events[PRICE_UNPARSED]} unrecognised price(s)")
    if stats.events[NO_CURRENCY]:
        parts.append(f"{stats.events[NO_CURRENCY]} price(s) with unknown currency")
    if stats.events[PHONE_UNPARSED]:
        parts.append(f"{stats.events[PHONE_UNPARSED]} unrecognised phone number(s)")
    return "; ".join(parts) or "–"


def numbers(stats: CleanStats) -> list[int]:
    events = stats.events
    return [
        stats.rows_in,
        stats.rows_out,
        stats.empty_rows_removed,
        stats.duplicates_removed,
        stats.headers_renamed,
        events[DATE_FIXED],
        events[PRICE_FIXED],
        events[PHONE_FIXED],
        events[TRIMMED],
    ]


def table_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def build_report(results: list[tuple[Path, CleanStats]]) -> str:
    lines = [
        "# CSV cleaning report",
        "",
        f"Cleaned {len(results)} file(s) in `samples/`. "
        "Each `<name>.csv` was written to `<name>.cleaned.csv`.",
        "",
        table_row(list(COLUMNS)),
        table_row(["---"] + ["---:"] * (len(COLUMNS) - 2) + ["---"]),
    ]
    totals = [0] * (len(COLUMNS) - 2)
    for source, stats in results:
        row = numbers(stats)
        totals = [t + n for t, n in zip(totals, row)]
        lines.append(table_row([f"`{source.name}`", *map(str, row), warnings(stats)]))
    lines.append(table_row(["**Total**", *(f"**{t}**" for t in totals), ""]))
    return "\n".join(lines) + "\n"


def main() -> int:
    files = source_files(SAMPLES)
    if not files:
        print(f"error: no CSV files found in {SAMPLES}", file=sys.stderr)
        return 1
    results = [(source, clean(source)) for source in files]
    REPORT.write_text(build_report(results), encoding="utf-8")
    print(f"wrote {REPORT.relative_to(ROOT)} ({len(results)} file(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
