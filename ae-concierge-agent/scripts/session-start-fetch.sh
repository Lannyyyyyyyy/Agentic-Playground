#!/usr/bin/env bash
# session-start-fetch.sh
#
# Fired by the SessionStart hook in .claude/settings.json on every new Claude Code
# conversation in this repo. Decides whether the install is a "reader" of shared
# Layer 3 context, and if so, prints a short reminder so the agent runs the
# ae-context-fetch skill before answering the user's first question.
#
# This script does NOT call gh api or download files — those are agent-side
# operations. The hook's job is to surface the reminder so Claude Code actually
# runs the fetch skill instead of skipping it.
#
# Behavior:
#   - role=reader   → print reminder to run ae-context-fetch
#   - role=writer   → silent (writer publishes via ae-context-sync, never fetches)
#   - role=off      → silent (opted out)
#   - missing file  → silent (not configured for shared context)
#
# Output goes to stdout; Claude Code surfaces it as session-start additional context.
# Keep output tight — long output bloats every session start.

set -euo pipefail

CONFIG_FILE="${CLAUDE_PROJECT_DIR:-$(pwd)}/config/shared_context.yaml"

# Silent exits — no shared-context configured
if [ ! -f "$CONFIG_FILE" ]; then
  exit 0
fi

# Parse fields under shared_backend: without yq dependency.
# We look for indented keys following the shared_backend: line. Simple awk pass
# extracts whatever indented role/owner/repo/branch values appear first.
role=$(awk '/^[[:space:]]+role:/ {gsub(/[",[:space:]]/,"",$2); print $2; exit}' "$CONFIG_FILE")
owner=$(awk '/^[[:space:]]+owner:/ {gsub(/[",[:space:]]/,"",$2); print $2; exit}' "$CONFIG_FILE")
repo=$(awk '/^[[:space:]]+repo:/ {gsub(/[",[:space:]]/,"",$2); print $2; exit}' "$CONFIG_FILE")
branch=$(awk '/^[[:space:]]+branch:/ {gsub(/[",[:space:]]/,"",$2); print $2; exit}' "$CONFIG_FILE")

case "${role:-off}" in
  reader)
    if [ -z "${owner:-}" ] || [ -z "${repo:-}" ] || [ -z "${branch:-}" ]; then
      echo "Shared context: role=reader but shared_backend config is incomplete in config/shared_context.yaml — fetch skipped this session."
      exit 0
    fi
    cat <<EOF
Shared Layer 3 context: this install is configured as a READER (${owner}/${repo}:${branch}).
Before answering the user's first question, run the ae-context-fetch skill:
  - It reads MANIFEST.json from the live-context branch via gh api
  - Downloads any newer files into knowledge_graph/context/
  - Updates config/shared_context.yaml.shared_backend.last_fetched_manifest

If the manifest is >24h old, surface a staleness warning to the user.
If the fetch fails (gh auth, 403, missing manifest), continue using Layer 1+2 only and tell the user.
EOF
    ;;
  writer|off|"")
    # Writer publishes via ae-context-sync; off means opted out. Both silent.
    exit 0
    ;;
  *)
    echo "Shared context: unknown role '${role}' in config/shared_context.yaml. Expected reader/writer/off."
    ;;
esac
