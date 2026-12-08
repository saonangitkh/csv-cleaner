#!/bin/sh
# PreToolUse hook: refuse Edit/Write/MultiEdit on any file named exactly .env.
# Exit code 2 blocks the tool call and shows stderr to Claude.
path=$(jq -r '.tool_input.file_path // empty')
if [ "$(basename -- "$path")" = ".env" ]; then
  echo "Blocked: editing .env files is not allowed ($path)." >&2
  exit 2
fi
exit 0
