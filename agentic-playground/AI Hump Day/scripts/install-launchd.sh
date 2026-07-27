#!/bin/bash
# Install or uninstall the AI Hump Day forum-processor launchd job.
# Runs every 30 min independent of Claude Code — survives reboots.
#
# Usage:
#   ./scripts/install-launchd.sh install      # turn it on
#   ./scripts/install-launchd.sh uninstall    # turn it off
#   ./scripts/install-launchd.sh status       # is it running?
#   ./scripts/install-launchd.sh logs         # tail recent runs
#   ./scripts/install-launchd.sh test         # fire one run manually

set -eu

LABEL="com.user.ai-hump-day-forum"
SRC_PLIST="$(cd "$(dirname "$0")" && pwd)/com.user.ai-hump-day-forum.plist"
DEST_PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$HOME/.ai-hump-day-processor.log"

cmd="${1:-status}"

case "$cmd" in
  install)
    if [[ ! -f "$SRC_PLIST" ]]; then
      echo "❌ Source plist missing: $SRC_PLIST"
      exit 1
    fi
    # Copy to ~/Library/LaunchAgents (the conventional location)
    mkdir -p "$(dirname "$DEST_PLIST")"
    cp "$SRC_PLIST" "$DEST_PLIST"
    # Use bootstrap (modern launchd) — falls back to load for older macOS
    launchctl bootout "gui/$(id -u)" "$DEST_PLIST" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$DEST_PLIST"
    echo "✅ Installed: $LABEL"
    echo "   plist: $DEST_PLIST"
    echo "   wrapper: $SRC_PLIST"
    echo "   log:    $LOG"
    echo ""
    echo "Fires every 30 minutes + once at login."
    echo "Run \`./scripts/install-launchd.sh status\` to verify."
    ;;

  uninstall)
    launchctl bootout "gui/$(id -u)" "$DEST_PLIST" 2>/dev/null || \
      echo "⚠️  Job was not loaded (already stopped or never installed)."
    rm -f "$DEST_PLIST"
    echo "✅ Uninstalled. Plist removed from $DEST_PLIST"
    echo "   (Log file $LOG kept — delete manually if you don't want it)"
    ;;

  status)
    if launchctl list | grep -q "$LABEL"; then
      echo "✅ Loaded:"
      launchctl list | grep "$LABEL" | awk '{print "   PID="$1"  exit="$2"  label="$3}'
    else
      echo "❌ Not loaded. Run \`./scripts/install-launchd.sh install\` to start it."
    fi
    if [[ -f "$DEST_PLIST" ]]; then
      echo "   Plist at: $DEST_PLIST"
    fi
    if [[ -f "$LOG" ]]; then
      LAST=$(grep -E "^🐱 forum-processor" "$LOG" | tail -1 || echo "")
      if [[ -n "$LAST" ]]; then
        echo "   Last run: $LAST"
      fi
    fi
    ;;

  logs)
    if [[ ! -f "$LOG" ]]; then
      echo "❌ No log file yet at $LOG"
      echo "   (Job hasn't run yet, or has been uninstalled.)"
      exit 1
    fi
    # Show last 5 runs (each starts with the banner line)
    tail -200 "$LOG"
    ;;

  test)
    echo "🐱 Firing one manual run..."
    bash "$(cd "$(dirname "$0")" && pwd)/run-forum-processor.sh"
    EXIT=$?
    echo ""
    echo "── Exit: $EXIT"
    echo "── See full output: tail $LOG"
    ;;

  *)
    echo "Usage: $0 {install|uninstall|status|logs|test}"
    exit 2
    ;;
esac
