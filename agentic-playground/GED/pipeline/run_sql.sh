#!/usr/bin/env bash
# Reliable pydatalake runner.
#   Usage: ./run_sql.sh path/to/query.sql [csv|table] [limit]
#     limit: max rows (default 100). Use 0 for NO limit (needed for large samples/pulls).
#
# Uses pydatalake's `-f` (read SQL from file) so leading `--` SQL comments don't
# break arg parsing, and `--limit` so the default 100-row cap doesn't silently
# truncate big result sets. Filters the upgrade banner from stderr.
set -euo pipefail
SQL_FILE="$1"; FMT="${2:-csv}"; LIMIT="${3:-100}"
pydatalake query -f "$SQL_FILE" --format "$FMT" --limit "$LIMIT" \
  2> >(grep -vE 'Update available|pydatalake upgrade|pip install|pipx|→|╭|╰|│|INFO pydatalake' >&2)
