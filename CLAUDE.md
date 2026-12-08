# csv-cleaner

A small command-line tool that cleans messy CSV files from small online sellers
(supplier price lists, exported order sheets). Standard library only; pytest for tests.

## What it does

For each input file it writes `<name>.cleaned.csv` next to it and prints a short
report (rows in, rows out, empty rows and duplicates removed, values fixed).

Cleaning rules:
- Headers: trimmed, lowercase `snake_case` (`" Unit Price ($)"` -> `unit_price`,
  `OrderDate` -> `order_date`); blank headers become `column_N`, duplicates get `_2`.
- Every cell is trimmed.
- Date columns (at least half the values parse as dates) become `YYYY-MM-DD`.
  Slash dates are day-first (`05/01/2026` = 5 Jan); `12/31/2026` is accepted
  because day-first is impossible. Unrecognised dates are left as-is and reported.
- Price columns (some value has a currency marker and at least half parse as prices)
  become a plain number plus a new `<column>_currency` column (`USD` or `KHR`).
  `$`, `USD`, `US$` -> USD; `៛`, `KHR`, `riel` -> KHR. Bare numbers take the
  column's currency when the column uses only one; otherwise the currency is left
  blank and reported.
  USD amounts get at least 2 decimals and are never rounded (`$2` -> `2.00`,
  `$0.0045` -> `0.0045`); whole riel amounts get none. Values in a price column that
  are not prices (`ask`) are left as-is and reported.
- Phone columns (at least half the values are Cambodian numbers) become `+855` plus the
  national number without its leading `0`: `012 345 678`, `012-345-678`, `+855 12 345 678`
  -> `+85512345678`. 8- or 9-digit national numbers; spaces, `-`, `.`, `()` ignored.
  Unrecognised numbers are left as-is and reported.
- Fully empty rows are removed, then exact duplicate rows (compared after cleaning).
- Input may be `,`, `;`, tab or `|` delimited, UTF-8 (with or without BOM) or Windows-1252.
  Output is always comma-delimited UTF-8.

## Layout

- `src/csv_cleaner/headers.py` – header normalization
- `src/csv_cleaner/dates.py` – date parsing and date-column detection
- `src/csv_cleaner/prices.py` – price parsing, currency detection, formatting
- `src/csv_cleaner/phones.py` – Cambodian phone number normalization and phone-column detection
- `src/csv_cleaner/cleaner.py` – the pipeline that applies the rules to a table and counts fixes
- `src/csv_cleaner/cli.py` – argument parsing, file reading/writing, the report
- `tests/` – pytest tests, one file per module
- `samples/` – messy example CSVs (the `*.cleaned.csv` files are generated output)

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install pytest
```

## Run it

The code lives in `src/` and is not installed as a package, so put `src` on the path:

```sh
PYTHONPATH=src python -m csv_cleaner <file>
PYTHONPATH=src python -m csv_cleaner samples/orders.csv samples/prices.csv   # several files at once
PYTHONPATH=src python -m csv_cleaner --dry-run <file>   # print the report only, write nothing
```

## Run the tests

```sh
pytest            # or .venv/bin/pytest; pytest.ini already adds src/ to the path
```

## Code style

- Type hints on every function signature.
- Small, single-purpose functions; keep parsing rules in their own module
  (headers / dates / prices / phones) and keep `cli.py` free of cleaning logic.
- Standard library only in `src/`. Do not add dependencies.
- Every behaviour change gets a test in the matching `tests/test_<module>.py`.

## Rules

- **Always run `pytest` after changing code**, and make sure it passes before finishing.
