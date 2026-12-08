"""Command-line interface: python -m csv_cleaner <file> [<file> ...]."""

from __future__ import annotations

import argparse
import csv
import io
import sys
from collections.abc import Sequence
from pathlib import Path

from csv_cleaner.cleaner import (
    DATE_FIXED,
    DATE_UNPARSED,
    NO_CURRENCY,
    PHONE_FIXED,
    PHONE_UNPARSED,
    PRICE_FIXED,
    PRICE_UNPARSED,
    TRIMMED,
    CleanResult,
    clean_table,
)

DELIMITERS = (",", ";", "\t", "|")


def output_path(source: Path) -> Path:
    """samples/orders.csv -> samples/orders.cleaned.csv"""
    return source.with_name(f"{source.stem}.cleaned.csv")


def read_text(path: Path) -> str:
    """Read UTF-8 (with or without BOM), falling back to Windows-1252."""
    data = path.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def detect_delimiter(text: str) -> str:
    """Pick the delimiter used most in the first non-blank line."""
    first_line = next((line for line in text.splitlines() if line.strip()), "")
    best = max(DELIMITERS, key=first_line.count)
    return best if first_line.count(best) else ","


def read_rows(path: Path) -> list[list[str]]:
    text = read_text(path)
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=detect_delimiter(text)))


def write_rows(path: Path, result: CleanResult) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(result.header)
        writer.writerows(result.rows)


def format_report(source: Path, target: Path, result: CleanResult, dry_run: bool = False) -> str:
    stats, events = result.stats, result.stats.events
    destination = f"{target} (dry run, not written)" if dry_run else str(target)
    lines = [
        f"{source} -> {destination}",
        f"  rows in:            {stats.rows_in}",
        f"  rows out:           {stats.rows_out}",
        f"  empty rows removed: {stats.empty_rows_removed}",
        f"  duplicates removed: {stats.duplicates_removed}",
        f"  headers renamed:    {stats.headers_renamed}",
        f"  values fixed:       {stats.values_fixed}"
        f" (dates {events[DATE_FIXED]}, prices {events[PRICE_FIXED]},"
        f" phones {events[PHONE_FIXED]}, whitespace {events[TRIMMED]})",
    ]
    if events[DATE_UNPARSED]:
        lines.append(f"  warning: {events[DATE_UNPARSED]} date(s) not recognised, left as-is")
    if events[PRICE_UNPARSED]:
        lines.append(f"  warning: {events[PRICE_UNPARSED]} price(s) not recognised, left as-is")
    if events[NO_CURRENCY]:
        lines.append(f"  warning: {events[NO_CURRENCY]} price(s) with unknown currency")
    if events[PHONE_UNPARSED]:
        lines.append(f"  warning: {events[PHONE_UNPARSED]} phone number(s) not recognised, left as-is")
    return "\n".join(lines)


def clean_file(source: Path, dry_run: bool = False) -> str:
    """Clean one file, write <name>.cleaned.csv (unless dry_run) and return the report."""
    result = clean_table(read_rows(source))
    target = output_path(source)
    if not dry_run:
        write_rows(target, result)
    return format_report(source, target, result, dry_run)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csv_cleaner",
        description="Clean messy seller CSV files (headers, whitespace, dates, prices, duplicates).",
    )
    parser.add_argument("files", nargs="+", type=Path, help="CSV file(s) to clean")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the report without writing any file",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    exit_code = 0
    for source in args.files:
        if not source.is_file():
            print(f"error: {source} is not a file", file=sys.stderr)
            exit_code = 1
            continue
        print(clean_file(source, dry_run=args.dry_run))
    return exit_code
