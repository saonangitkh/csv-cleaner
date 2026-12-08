---
name: inspect-csv
description: Look inside a raw CSV before cleaning it and report how csv-cleaner will read it (delimiter, encoding, columns, which columns count as dates, prices and phones, and values it will not recognise). Read-only; writes nothing.
argument-hint: <file.csv>
context: fork
agent: Explore
---

Inspect this CSV file without changing anything: $ARGUMENTS

If no file was given, inspect every file in `samples/` whose name does not end in
`.cleaned.csv`.

Work from the project root. Use the project's own code so the answer matches what the
tool will really do, for example:

```sh
PYTHONPATH=src .venv/bin/python -c "
from pathlib import Path
from csv_cleaner import cli
text = cli.read_text(Path('FILE'))
print(repr(cli.detect_delimiter(text)))
"
```

Read `src/csv_cleaner/cli.py` and `cleaner.py` first to find the right function names;
do not guess them. Also run the tool with `--dry-run`, which prints the report and
writes nothing:

```sh
PYTHONPATH=src .venv/bin/python -m csv_cleaner --dry-run FILE
```

Never run it without `--dry-run`, and never create, edit or delete a file.

Reply with, for each file:

1. Encoding (UTF-8, UTF-8 with BOM, or Windows-1252) and delimiter.
2. A table of columns: original header, cleaned header, detected type (date, price,
   phone or text), and an example value before and after.
3. The values the tool will leave as-is and warn about, with row and column.
4. Anything that will go wrong before cleaning starts, such as a title line above the
   header or rows with more cells than the header.
