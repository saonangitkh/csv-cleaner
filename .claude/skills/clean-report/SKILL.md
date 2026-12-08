---
name: clean-report
description: Clean every CSV in samples/ and write REPORT.md summarising each file (rows in, rows out, problems fixed).
disable-model-invocation: true
allowed-tools: Bash(.venv/bin/python .claude/skills/clean-report/scripts/make_report.py), Read(REPORT.md)
---

# /clean-report

1. From the project root, run:

   ```sh
   .venv/bin/python .claude/skills/clean-report/scripts/make_report.py
   ```

   The script cleans every `samples/*.csv` (skipping the generated `*.cleaned.csv`
   files), writes each `<name>.cleaned.csv`, and writes `REPORT.md` at the project root
   with one table row per file plus a totals row.

2. If the script fails, show the user the full error output and stop. Do not write
   `REPORT.md` by hand.

3. Otherwise read `REPORT.md` and reply in two or three sentences: how many files
   were cleaned, total rows in → out, and any warnings (unrecognised dates, prices
   with unknown currency), naming the files they came from.
