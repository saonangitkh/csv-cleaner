import csv
from pathlib import Path

import pytest

from csv_cleaner.cli import detect_delimiter, main, output_path


def test_output_path() -> None:
    assert output_path(Path("samples/orders.csv")) == Path("samples/orders.cleaned.csv")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a,b,c\n1,2,3", ","),
        ("\n\na;b;c\n1;2;3", ";"),
        ("a\tb\n1\t2", "\t"),
        ("single", ","),
    ],
)
def test_detect_delimiter(text: str, expected: str) -> None:
    assert detect_delimiter(text) == expected


def test_main_writes_cleaned_file_and_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "orders.csv"
    source.write_text(
        "﻿Order Date; Total \n31/12/2026;$5.00\n;\n31/12/2026; $5.00 \n",
        encoding="utf-8",
    )

    assert main([str(source)]) == 0

    with (tmp_path / "orders.cleaned.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows == [["order_date", "total", "total_currency"], ["2026-12-31", "5.00", "USD"]]

    report = capsys.readouterr().out
    assert "rows in:            3" in report
    assert "rows out:           1" in report
    assert "duplicates removed: 1" in report
    assert "values fixed:       2" in report


def test_main_reports_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "nope.csv")]) == 1
    assert "is not a file" in capsys.readouterr().err


def test_main_handles_quoted_multiline_cells(tmp_path: Path) -> None:
    source = tmp_path / "notes.csv"
    source.write_text('name,note\nA,"line one\nline two"\n', encoding="utf-8")
    assert main([str(source)]) == 0
    with (tmp_path / "notes.cleaned.csv").open(encoding="utf-8", newline="") as handle:
        assert list(csv.reader(handle))[1] == ["A", "line one\nline two"]


def test_report_counts_phones_and_warns_on_unrecognised(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "customers.csv"
    source.write_text("Name,Phone\nSok,012 345 678\nDara,098-765-432\nLina,call shop\n", encoding="utf-8")

    assert main(["--dry-run", str(source)]) == 0

    report = capsys.readouterr().out
    assert "phones 2" in report
    assert "warning: 1 phone number(s) not recognised, left as-is" in report


def test_report_warns_on_unrecognised_prices(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "prices.csv"
    source.write_text("Item,Price\nRice,$5\nFish,$6\nSoap,ask\n", encoding="utf-8")

    assert main(["--dry-run", str(source)]) == 0

    report = capsys.readouterr().out
    assert "warning: 1 price(s) not recognised, left as-is" in report


def test_dry_run_prints_report_without_writing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "orders.csv"
    source.write_text("Order Date,Total\n31/12/2026,$5.00\n31/12/2026,$5.00\n", encoding="utf-8")

    assert main(["--dry-run", str(source)]) == 0

    assert not (tmp_path / "orders.cleaned.csv").exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["orders.csv"]
    report = capsys.readouterr().out
    assert "(dry run, not written)" in report
    assert "rows out:           1" in report
    assert "duplicates removed: 1" in report
