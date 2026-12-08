# csv-cleaner

A small command-line tool that tidies messy CSV files from small online sellers:
supplier price lists, exported order sheets, stock lists. It fixes headers,
dates, prices and phone numbers, trims stray spaces, and drops empty and duplicate rows.

For each input file it writes `<name>.cleaned.csv` next to it and prints a short
report of what it changed. It uses only the Python standard library.

## What it does

- **Headers** become trimmed, lowercase `snake_case`, unique names.
- **Every cell** is trimmed.
- **Date columns** become `YYYY-MM-DD`.
- **Price columns** become a plain number plus a new `<column>_currency` column (`USD` or `KHR`).
- **Phone columns** with Cambodian numbers become `+855…` with no spaces.
- **Fully empty rows** are removed, then **exact duplicate rows** (compared after cleaning).
- **Input** may be `,`, `;`, tab or `|` delimited, in UTF-8 (with or without BOM) or
  Windows-1252. **Output** is always comma-delimited UTF-8.

The input file is never modified.

## Install

You need Python 3 (it is tested with 3.14). There is nothing to install for the tool itself;
pytest is only needed to run the tests.

```sh
python3 -m venv .venv
.venv/bin/pip install pytest
```

## Run it

The code lives in `src/` and is not installed as a package, so put `src` on the path:

```sh
PYTHONPATH=src python -m csv_cleaner samples/supplier_price_list.csv
```

Clean several files at once:

```sh
PYTHONPATH=src python -m csv_cleaner samples/*.csv
```

Print the report without writing anything:

```sh
PYTHONPATH=src python -m csv_cleaner --dry-run samples/supplier_price_list.csv
```

The report for each file looks like this:

```text
samples/supplier_price_list.csv -> samples/supplier_price_list.cleaned.csv
  rows in:            11
  rows out:           7
  empty rows removed: 2
  duplicates removed: 2
  headers renamed:    6
  values fixed:       15 (dates 5, prices 7, phones 0, whitespace 3)
```

Dates, prices and phone numbers the tool could not read are left as they were and
listed as warnings, for example `warning: 1 price(s) not recognised, left as-is`.
Prices whose currency is unknown are listed too. The command exits with status 1
if one of the given paths is not a file.

**Mixed encodings:** a file must be all UTF-8 or all Windows-1252. A UTF-8 file
with even one stray Windows-1252 byte (say an `é` saved by an old program) is
read entirely as Windows-1252, so Khmer text in it comes out garbled. With some
Khmer letters, such as `ថ`, the run stops with a `UnicodeDecodeError`, exits
with status 1, and skips any files after it on the command line. Re-save such a
file as UTF-8 before cleaning it.

## Run the tests

```sh
pytest            # or .venv/bin/pytest; pytest.ini already adds src/ to the path
```

## The cleaners

All examples below come from the files in `samples/`.

### Headers

Each header is trimmed, split into words at spaces, punctuation, symbols and
camelCase boundaries, and joined in lowercase with `_`. Letters from any script,
Khmer included, are kept. A blank header becomes `column_N` (N is its position),
and a repeated name gets `_2`, `_3`, and so on. A UTF-8 byte-order mark in front
of the first header is removed.

| Before | After | Sample |
| --- | --- | --- |
| `" Product Name "` | `product_name` | `supplier_price_list.csv` |
| `" Last Updated "` | `last_updated` | `supplier_price_list.csv` |
| `" No. "` | `no` | `cosmetics_order_sheet.csv` |
| `" Amount (paid) "` | `amount_paid` | `cosmetics_order_sheet.csv` |
| `productCode` (after a BOM) | `product_code` | `phone_accessories_stock.csv` |
| `SellPrice` | `sell_price` | `phone_accessories_stock.csv` |
| `ITEM NAME` | `item_name` | `grocery_supplier_khr.csv` |

### Dates

A column is treated as a date column when at least half of its non-empty values
parse as dates. Every date in it is rewritten as `YYYY-MM-DD`.

Accepted formats include `2026-12-31`, `2026/12/31`, `31/12/2026`, `31-12-2026`,
`31.12.2026`, `31/12/26`, `Dec 31 2026`, `December 31st, 2026`, `31 Dec 2026` and
`31-Dec-2026`.

Slash, dash and dot dates are read **day-first**, as is usual in Cambodia:
`05/01/2026` is 5 January. A month-first date such as `12/31/2026` is accepted
only because day-first is impossible for it. A value that is not a recognised
date is left as it was and counted as a warning.

From `samples/cosmetics_order_sheet.csv`, where one sheet mixes three styles:

| `Date Ordered` before | `date_ordered` after |
| --- | --- |
| `28/11/2026` | `2026-11-28` |
| `Nov 29 2026` | `2026-11-29` |
| `2026-11-30` | `2026-11-30` |
| `01/12/2026` | `2026-12-01` |
| `Dec 2 2026` | `2026-12-02` |

From `samples/facebook_shop_orders.csv`:

| `Order Date` before | `order_date` after |
| --- | --- |
| `4/12/2026` | `2026-12-04` |
| `December 5th 2026` | `2026-12-05` |

### Prices

A column is treated as a price column when at least one value has a currency
marker and at least half of its non-empty values parse as prices. Each price
becomes a plain number, and a new `<column>_currency` column is added right after
it.

| Marker | Currency |
| --- | --- |
| `$`, `USD`, `US$`, `dollar(s)` | `USD` |
| `៛`, `KHR`, `riel(s)` | `KHR` |

Markers may come before or after the number, in any letter case. Commas as
thousands separators are removed (`5,000៛` -> `5000`). A dot is always a decimal
point, so `5.000៛` is read as 5 riel. USD amounts get at least two decimals and
are never rounded: `$2` -> `2.00`, `$12.5` -> `12.50`, `$0.0045` -> `0.0045`.
Whole riel amounts get no decimals.

A bare number with no marker takes the column's currency when the column uses
only one currency. In a column that mixes USD and KHR the currency of a bare
number is left blank and counted as a warning.

A value in a price column that is not a price at all, such as `ask` or
`$5 or 20000៛` (two currencies), is kept as it was with a blank currency and
reported as `warning: N price(s) not recognised, left as-is`. Empty cells are
not counted.

From `samples/supplier_price_list.csv`:

| `Unit Price` before | `unit_price` after | `unit_price_currency` |
| --- | --- | --- |
| `" $6.50 "` | `6.50` | `USD` |
| `"5,000៛"` | `5000` | `KHR` |
| `4500 riel` | `4500` | `KHR` |
| `"KHR 18,000"` | `18000` | `KHR` |
| `" USD 3.20"` | `3.20` | `USD` |

From `samples/phone_accessories_stock.csv`, where one column mixes currencies:

| `SellPrice` before | `sell_price` after | `sell_price_currency` |
| --- | --- | --- |
| `$2.50` | `2.50` | `USD` |
| `"10,000 riel"` | `10000` | `KHR` |
| `"20,000៛"` | `20000` | `KHR` |
| `USD 15` | `15.00` | `USD` |
| `$2` | `2.00` | `USD` |

### Phone numbers

A column is treated as a phone column when at least half of its non-empty values
are Cambodian phone numbers. The check runs after the price and date checks, so
a column that is already a price or date column is never read as phones.

Each number is written as `+855` followed by the national number without its
leading `0`, with no separators: `012 345 678`, `012-345-678` and
`+855 12 345 678` all become `+85512345678`.

What is accepted:

- National numbers of 8 or 9 digits after the leading `0`, mobile or landline:
  `012 345 678` and `023 456 789` have 8, and `097 123 4567` has 9 (it becomes
  `+855971234567`).
- The prefixes `0`, `+855`, `00855` and `855`, and the form `+855 (0)12 345 678`.
- Spaces, `-`, `.` and `(` `)` as separators.

A number needs one of those prefixes: `12 345 678` on its own is not recognised.
Values that are not recognised, such as `call shop`, are left as they were and
reported as `warning: N phone number(s) not recognised, left as-is`.

From `samples/facebook_shop_orders.csv`:

| `Phone` before | `phone` after |
| --- | --- |
| `012 345 678` | `+85512345678` |
| `098 765 432` | `+85598765432` |
| `077 111 222` | `+85577111222` |
| `010 222 333` | `+85510222333` |

Duplicates are found after cleaning, so two otherwise identical rows that write
the same number as `012 345 678` and `+855 12 345 678` count as one row.

### Whitespace, empty rows and duplicates

Every cell is trimmed. Rows where every cell is empty are removed, and then rows
that are exact copies of an earlier row are removed. Duplicates are compared
**after** cleaning, so rows that differ only in spacing or in how a date or price
was written still count as the same row.

In `samples/grocery_supplier_khr.csv` these two rows become one:

```text
Lemongrass;bundle;"1,500៛";2000 riel;01/12/2026;
Lemongrass ;bundle;"1,500៛";2000 riel;01/12/2026;
```

```text
Lemongrass,bundle,1500,KHR,2000,KHR,2026-12-01,
```

## Project layout

```text
src/csv_cleaner/
  headers.py   header normalization
  dates.py     date parsing and date-column detection
  prices.py    price parsing, currency detection, formatting
  phones.py    Cambodian phone number normalization and phone-column detection
  cleaner.py   the pipeline that applies the rules to a table and counts fixes
  cli.py       argument parsing, file reading/writing, the report
tests/         pytest tests, one file per module
samples/       messy example CSVs (*.cleaned.csv files are generated output)
```
