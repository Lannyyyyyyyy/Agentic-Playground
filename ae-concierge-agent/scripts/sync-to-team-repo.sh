#!/usr/bin/env bash
# Compatible with bash 3.2 (macOS default) and bash 4+.
# sync-to-team-repo.sh
#
# Keep <ORG>/<TEAM_REPO>/agents/ae-concierge/ in sync with the personal
# repo (<USER>/ae-concierge-agent on main). Any time you push to the personal
# repo, run this to bring the team repo up to parity via a Jira-prefixed PR.
#
# Behavior (idempotent):
#   1. Diffs personal-repo HEAD against team-repo master.
#   2. If no drift → exits silently.
#   3. If drift → creates/updates a sync branch (<USER>/sync-shared-context-fanout)
#      with the changed files, opens or updates the PR, and reports the URL.
#
# What's gitignored / out of scope:
#   - knowledge_graph/context/, knowledge_graph/archive/, output/ (ephemeral)
#   - sql-patches/ (per the personal repo's gitignore)
#   - config/watermarks.json (auto-managed by sync, churns daily)
#   - knowledge_graph/STALENESS_REPORT.md (auto-generated)
#   - knowledge_graph/KG_PENDING_COMMITS.md (auto-managed staging)
#
# Jira ticket: This script does NOT create a new Jira ticket per run. It expects
# you to either reuse the existing PR (which already has a Jira key in its title)
# or pass --jira CGDA-XXXX to associate a new ticket.
#
# Usage:
#   ./scripts/sync-to-team-repo.sh                  # Reuse existing PR if it exists
#   ./scripts/sync-to-team-repo.sh --jira <REDACTED_JIRA> # Use this Jira key in PR title
#   ./scripts/sync-to-team-repo.sh --dry-run        # Show diff, don't push
#   ./scripts/sync-to-team-repo.sh --new-pr         # Force a fresh PR (close existing first)
#
# Requires:
#   - gh CLI authenticated to <REDACTED_INTERNAL_HOST>
#   - git CLI
#   - You are in the personal repo working tree

set -euo pipefail

# === Configuration ===
PERSONAL_REMOTE_URL="<REDACTED_INTERNAL_URL>"
TEAM_OWNER="<ORG>"
TEAM_REPO="<TEAM_REPO>"
TEAM_BRANCH_BASE="master"
TEAM_AGENT_PATH="agents/ae-concierge"  # path inside team repo
SYNC_BRANCH="<USER>/sync-shared-context-fanout"
GH_HOSTNAME="<REDACTED_INTERNAL_HOST>"

# Files/dirs we never sync — these are ephemeral, machine-managed, or environment-specific
EXCLUDE_PATHS=(
  "knowledge_graph/context/"
  "knowledge_graph/archive/"
  "knowledge_graph/STALENESS_REPORT.md"
  "knowledge_graph/KG_PENDING_COMMITS.md"
  "config/watermarks.json"
  "output/"
  "sql-patches/"
  ".git/"
  ".DS_Store"
  "scheduled-tasks/"  # team repo uses different layout for scheduled-tasks; out of scope
  ".claude/scheduled-tasks/"  # team repo's .gitignore excludes this — environment-specific paths
)

# === Argument parsing ===
DRY_RUN=0
FORCE_NEW_PR=0
JIRA_KEY=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --new-pr) FORCE_NEW_PR=1; shift ;;
    --jira) JIRA_KEY="$2"; shift 2 ;;
    -h|--help)
      grep '^#' "$0" | head -50
      exit 0 ;;
    *)
      echo "Unknown arg: $1" >&2
      exit 2 ;;
  esac
done

# === Pre-flight ===
if ! command -v gh >/dev/null 2>&1; then
  echo "ERROR: gh CLI not found. Install it from https://cli.github.com/" >&2
  exit 1
fi

if ! gh auth status --hostname "$GH_HOSTNAME" >/dev/null 2>&1; then
  echo "ERROR: gh not authenticated to $GH_HOSTNAME. Run: gh auth login --hostname $GH_HOSTNAME" >&2
  exit 1
fi

# Locate the personal repo root (script may be invoked from anywhere)
PERSONAL_ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || {
  echo "ERROR: not in a git working tree. Run from inside ~/Desktop/ae-concierge-agent." >&2
  exit 1
}
cd "$PERSONAL_ROOT"

# Confirm we're in the right repo
ACTUAL_REMOTE=$(git remote get-url origin 2>/dev/null || echo "")
if [[ "$ACTUAL_REMOTE" != *"ae-concierge-agent"* ]]; then
  echo "ERROR: not in the personal ae-concierge-agent repo. origin = $ACTUAL_REMOTE" >&2
  exit 1
fi

# === Build the file list to sync ===
echo "→ Building file inventory from $PERSONAL_ROOT"
EXCLUDE_FIND_ARGS=()
for ex in "${EXCLUDE_PATHS[@]}"; do
  EXCLUDE_FIND_ARGS+=(-not -path "./${ex}*")
done

# Find all tracked-or-tracked-eligible files (bash 3.2-compatible — no mapfile)
SYNC_FILES=()
while IFS= read -r line; do
  SYNC_FILES+=("$line")
done < <(
  find . -type f "${EXCLUDE_FIND_ARGS[@]}" \
    \( -name "*.md" -o -name "*.json" -o -name "*.yaml" -o -name "*.yml" \
       -o -name "*.sh" -o -name "*.py" -o -name "*.txt" \
       -o -name ".gitignore" \) 2>/dev/null \
    | sed 's|^\./||' \
    | sort
)

echo "  Found ${#SYNC_FILES[@]} files in scope."

# === Fetch team repo into a temp clone for diffing ===
TEAM_CLONE=$(mktemp -d -t team-repo-sync-XXXXXX)
trap "rm -rf $TEAM_CLONE" EXIT
echo "→ Cloning team repo ($TEAM_BRANCH_BASE) into $TEAM_CLONE"
git clone --quiet --depth=1 -b "$TEAM_BRANCH_BASE" \
  "https://${GH_HOSTNAME}/${TEAM_OWNER}/${TEAM_REPO}.git" "$TEAM_CLONE" 2>&1 | tail -2 || {
  echo "ERROR: clone failed." >&2
  exit 1
}

# === Diff: which files differ between personal and team? ===
echo "→ Diffing personal repo vs $TEAM_OWNER/$TEAM_REPO/$TEAM_AGENT_PATH/"
DRIFTED_FILES=()
NEW_FILES=()
DELETED_FILES=()

for f in "${SYNC_FILES[@]}"; do
  team_path="$TEAM_CLONE/$TEAM_AGENT_PATH/$f"
  if [ ! -f "$team_path" ]; then
    NEW_FILES+=("$f")
  elif ! diff -q "$f" "$team_path" >/dev/null 2>&1; then
    DRIFTED_FILES+=("$f")
  fi
done

# Files in team repo but not in personal — out of scope (we don't auto-delete from team)
# Just report them for awareness
if [ -d "$TEAM_CLONE/$TEAM_AGENT_PATH" ]; then
  while IFS= read -r tf; do
    rel="${tf#$TEAM_CLONE/$TEAM_AGENT_PATH/}"
    # Skip excluded paths
    skip=0
    for ex in "${EXCLUDE_PATHS[@]}"; do
      [[ "$rel" == "$ex"* ]] && skip=1 && break
    done
    [ $skip -eq 1 ] && continue
    if [ ! -f "$rel" ]; then
      DELETED_FILES+=("$rel")
    fi
  done < <(find "$TEAM_CLONE/$TEAM_AGENT_PATH" -type f \( -name "*.md" -o -name "*.json" -o -name "*.yaml" -o -name "*.yml" -o -name "*.sh" -o -name "*.py" -o -name "*.txt" -o -name ".gitignore" \) 2>/dev/null)
fi

TOTAL_CHANGES=$((${#DRIFTED_FILES[@]} + ${#NEW_FILES[@]}))

echo ""
echo "=== Drift Report ==="
echo "Modified: ${#DRIFTED_FILES[@]} files"
[ ${#DRIFTED_FILES[@]} -gt 0 ] && printf '  M  %s\n' "${DRIFTED_FILES[@]}"
echo "New:      ${#NEW_FILES[@]} files (only in personal)"
[ ${#NEW_FILES[@]} -gt 0 ] && printf '  +  %s\n' "${NEW_FILES[@]}"
echo "Team-only: ${#DELETED_FILES[@]} files (in team repo, not in personal — NOT auto-deleted)"
[ ${#DELETED_FILES[@]} -gt 0 ] && printf '  ?  %s\n' "${DELETED_FILES[@]}"
echo ""

if [ $TOTAL_CHANGES -eq 0 ]; then
  echo "✅ No drift. Personal repo and team repo are in sync."
  exit 0
fi

if [ $DRY_RUN -eq 1 ]; then
  echo "Dry run — exiting without pushing."
  exit 0
fi

# === Apply changes to a sync branch in the team clone ===
cd "$TEAM_CLONE"

# Decide whether to reuse or create the sync branch
EXISTING_PR=$(gh api --hostname "$GH_HOSTNAME" \
  "/repos/${TEAM_OWNER}/${TEAM_REPO}/pulls?state=open&head=${TEAM_OWNER}:${SYNC_BRANCH}" 2>/dev/null \
  | /opt/homebrew/bin/python3 -c "import json,sys; d=json.loads(sys.stdin.read()); print(d[0]['number']) if d else None" 2>/dev/null || true)

if [ $FORCE_NEW_PR -eq 1 ] && [ -n "$EXISTING_PR" ]; then
  echo "→ Closing existing PR #$EXISTING_PR (--new-pr)"
  gh pr close "$EXISTING_PR" --repo "${TEAM_OWNER}/${TEAM_REPO}" 2>&1 | tail -2 || true
  EXISTING_PR=""
fi

if [ -n "$EXISTING_PR" ]; then
  echo "→ Reusing existing PR #$EXISTING_PR — fetching its branch"
  git fetch --quiet origin "$SYNC_BRANCH" 2>&1 | tail -2 || true
  git checkout "$SYNC_BRANCH" 2>&1 | tail -2
else
  echo "→ Creating new branch $SYNC_BRANCH from $TEAM_BRANCH_BASE"
  git checkout -b "$SYNC_BRANCH" 2>&1 | tail -2
fi

# Copy each drifted/new file from personal into team clone
for f in "${DRIFTED_FILES[@]}" "${NEW_FILES[@]}"; do
  target="$TEAM_AGENT_PATH/$f"
  mkdir -p "$(dirname "$target")"
  cp "$PERSONAL_ROOT/$f" "$target"
  # Preserve executable bit on .sh files
  if [[ "$f" == *.sh ]]; then chmod +x "$target"; fi
  git add "$target"
done

# Commit
NUM_M=${#DRIFTED_FILES[@]}
NUM_N=${#NEW_FILES[@]}
COMMIT_MSG="Sync from personal repo: $NUM_M modified + $NUM_N new

Files synced from <USER>/ae-concierge-agent main branch.
Run timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)
Personal HEAD: $(cd $PERSONAL_ROOT && git rev-parse --short HEAD)

Modified:
$(printf '  - %s\n' "${DRIFTED_FILES[@]}" 2>/dev/null || true)
New:
$(printf '  - %s\n' "${NEW_FILES[@]}" 2>/dev/null || true)"

git -c user.email="<REDACTED_EMAIL>" -c user.name="<USER>" commit -m "$COMMIT_MSG" 2>&1 | tail -2

# Push
echo "→ Pushing $SYNC_BRANCH"
git push --quiet -u origin "$SYNC_BRANCH" 2>&1 | tail -2

# === Open or update PR ===
PR_TITLE_PREFIX=""
if [ -n "$JIRA_KEY" ]; then
  PR_TITLE_PREFIX="${JIRA_KEY}: "
fi

if [ -z "$EXISTING_PR" ]; then
  PR_TITLE="${PR_TITLE_PREFIX}Sync personal repo to team repo"
  PR_BODY="## Summary
Auto-sync from \`<USER>/ae-concierge-agent\` to \`${TEAM_OWNER}/${TEAM_REPO}\`/${TEAM_AGENT_PATH}/.

Run by \`scripts/sync-to-team-repo.sh\` on $(date -u +%Y-%m-%dT%H:%M:%SZ).

**Files modified:** ${NUM_M}
**Files added:**    ${NUM_N}

If Jira PMC fails, ensure the PR title contains a valid CGDA-XXXX key and the ticket is in 'In Progress' status."

  echo "→ Opening new PR"
  gh pr create \
    --base "$TEAM_BRANCH_BASE" \
    --head "$SYNC_BRANCH" \
    --title "$PR_TITLE" \
    --body "$PR_BODY" 2>&1 | tail -3
else
  echo "✅ Pushed to existing PR #$EXISTING_PR"
  echo "   https://${GH_HOSTNAME}/${TEAM_OWNER}/${TEAM_REPO}/pull/${EXISTING_PR}"
fi

echo ""
echo "✅ Sync complete."
echo "   Personal HEAD: $(cd $PERSONAL_ROOT && git rev-parse --short HEAD)"
echo "   Team branch:   $SYNC_BRANCH"
echo "   View on GitHub: https://${GH_HOSTNAME}/${TEAM_OWNER}/${TEAM_REPO}/tree/${SYNC_BRANCH}/${TEAM_AGENT_PATH}"
