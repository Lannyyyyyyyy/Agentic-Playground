#!/bin/bash
# Publish AI Hump Day project to <USER>-agentic-playground/AI Hump Day/
#
# Lives IN the repo (scripts/publish.sh) — the old /tmp/publish-aihumpday.sh
# got wiped on every reboot, which made the forum processor's publish step
# silently fail. This copy is permanent.
#
# Uses scripts/upload_one.py (Python + gh CLI) per file — no jq, no payload
# size limits, SHA-aware updates.
set -uo pipefail

REPO="<USER>/<USER>-agentic-playground"
BRANCH="master"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
DEST_PREFIX="AI Hump Day"
PY="${PYTHON:-/opt/homebrew/bin/python3}"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

# Top-level files (explicit list — stable artifacts)
TOP_FILES=(
  "README.md"
  "dashboard/index.html"
  "dashboard/styles.css"
  "dashboard/dashboard.js"
  "dashboard/data.json"
  "assets/minion-wave.png"
  "assets/minion-laughing.png"
  "assets/minion-presenting.png"
  "assets/minion-listening.png"
  "assets/minion-thinking.png"
  "assets/minion-paw.png"
  "assets/minion-face-smile.png"
  "assets/minion-face-surprised.png"
  "assets/minion-face-wink.png"
  "assets/minion-face-smug.png"
  "assets/music/chill-coffee.mp3"
  "assets/music/airport-lounge.mp3"
  "assets/music/bossa-antigua.mp3"
  "assets/music/tracks.json"
  "slack-templates/tuesday-signup-post.md"
  "docs/v0-checklist.md"
  "docs/zoom-integration.md"
  "docs/meme-finding.md"
  "docs/news-finding.md"
  "docs/signups.md"
  "docs/launchd-setup.md"
  "scripts/start.sh"
  "scripts/find_meme.py"
  "scripts/find_news.py"
  "scripts/archive_session.py"
  "scripts/manage_signups.py"
  "scripts/upload_one.py"
  "scripts/delete_one.py"
  "scripts/add_forum_topic.py"
  "scripts/draft_weekly_theme.py"
  "scripts/process_forum_issues.py"
  "scripts/promote_pending_shareout.py"
  "scripts/install-launchd.sh"
  "scripts/run-forum-processor.sh"
  "scripts/com.user.ai-hump-day-forum.plist"
  "scripts/publish.sh"
  "sessions/index.html"
  "signups/index.html"
  "signups/signups.json"
  "forum/index.html"
  "forum/topics.json"
  "slack-templates/weekly-themes/README.md"
  "slack-templates/weekly-themes/theme-01-prompt-off.md"
  "slack-templates/weekly-themes/theme-02-ai-nugget.md"
  "slack-templates/weekly-themes/theme-03-struggle-bus.md"
  "slack-templates/weekly-themes/theme-04-hallucination.md"
  "slack-templates/weekly-themes/theme-05-personas.md"
  "slack-templates/weekly-themes/theme-06-experiments.md"
  "slack-templates/weekly-themes/spotlight-monday.md"
  "slack-templates/weekly-themes/seed-content.md"
)

upload_one() {
  local rel="$1"
  local local_path="$SRC/$rel"
  local remote_path="$DEST_PREFIX/$rel"

  if [[ ! -f "$local_path" ]]; then
    echo "SKIP (missing): $rel"
    return 0
  fi
  "$PY" "$SRC/scripts/upload_one.py" "$REPO" "$BRANCH" "$local_path" "$remote_path" "Update $rel"
}

echo "🐱 Publishing AI Hump Day to $REPO under '$DEST_PREFIX/'..."
echo ""

echo "=== Top-level files ==="
for f in "${TOP_FILES[@]}"; do
  upload_one "$f" || true
done

echo ""
echo "=== Memes folder (excluding local candidates/) ==="
if [[ -d "$SRC/memes" ]]; then
  while IFS= read -r -d '' f; do
    rel="${f#$SRC/}"
    upload_one "$rel" || true
  done < <(find "$SRC/memes" -type f -not -path "*/candidates/*" -print0)
fi

echo ""
echo "=== Sessions folder (per-week snapshots + index) ==="
if [[ -d "$SRC/sessions" ]]; then
  while IFS= read -r -d '' f; do
    rel="${f#$SRC/}"
    upload_one "$rel" || true
  done < <(find "$SRC/sessions" -type f -print0)
fi

echo ""
echo "=== Pending shareouts (if any) ==="
if [[ -d "$SRC/signups/pending-shareouts" ]]; then
  while IFS= read -r -d '' f; do
    rel="${f#$SRC/}"
    upload_one "$rel" || true
  done < <(find "$SRC/signups/pending-shareouts" -type f -print0)
fi

echo ""
echo "✅ Done. Browse: <REDACTED_INTERNAL_URL>"
echo "   Live:        <REDACTED_INTERNAL_URL>"
echo "   Past:        <REDACTED_INTERNAL_URL>"
