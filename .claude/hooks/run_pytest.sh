#!/bin/sh
# PostToolUse hook: run the test suite after every file edit.
# On failure, exit 2 so the pytest output is shown to Claude.
cd "$CLAUDE_PROJECT_DIR" || exit 0
if output=$(.venv/bin/pytest -q 2>&1); then
  exit 0
fi
printf 'pytest failed after this edit:\n%s\n' "$output" | tail -40 >&2
exit 2
