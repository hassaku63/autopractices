#!/usr/bin/env bash
# Fail when a file listed in tools/line-budgets has more lines than allowed.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
status=0
while IFS=' ' read -r path max; do
  case "$path" in '' | '#'*) continue ;; esac
  file="$root/$path"
  [ -f "$file" ] || continue
  lines="$(wc -l <"$file" | tr -d ' ')"
  if [ "$lines" -gt "$max" ]; then
    echo "::error file=$path::$path has $lines lines; the budget is $max (tools/line-budgets)"
    status=1
  fi
done <"$root/tools/line-budgets"
exit "$status"
