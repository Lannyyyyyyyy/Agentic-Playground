#!/bin/bash
# Wrapper for launchd — runs the forum processor every 30 min.
# Captures all output to a rolling log so we can debug failures without
# launchd silently swallowing errors.

set -u
PROJECT_ROOT="/Users/<USER>/Desktop/ai-hump-day"
LOG="$HOME/.ai-hump-day-processor.log"
MAX_LOG_LINES=2000   # keep the log small; rotate on grow

# Make sure gh + python3 are on PATH even when launchd strips the env
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

# Rotate log if it grew too big
if [[ -f "$LOG" ]] && [[ $(wc -l < "$LOG") -gt $MAX_LOG_LINES ]]; then
  tail -n $((MAX_LOG_LINES / 2)) "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
fi

# Banner: when did this run fire?
{
  echo ""
  echo "═══════════════════════════════════════════════════════════"
  echo "🐱 forum-processor · $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "═══════════════════════════════════════════════════════════"

  cd "$PROJECT_ROOT" || { echo "❌ project root missing: $PROJECT_ROOT"; exit 1; }

  python3 scripts/process_forum_issues.py 2>&1
  EXIT=$?
  echo "── exit: $EXIT"
} >> "$LOG" 2>&1

exit $EXIT
