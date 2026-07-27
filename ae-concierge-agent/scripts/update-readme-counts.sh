#!/usr/bin/env bash
# update-readme-counts.sh — Auto-sync README.md domain counts with actual KG file counts.
#
# Usage:
#   ./scripts/update-readme-counts.sh           # Update in place
#   ./scripts/update-readme-counts.sh --check   # Exit 1 if counts don't match (for CI / pre-push hook)
#
# How it works:
#   The README has HTML comment markers that delimit auto-managed sections:
#     <!-- BEGIN_AUTO_COUNTS:domain_table -->  ...  <!-- END_AUTO_COUNTS:domain_table -->
#     <!-- BEGIN_AUTO_COUNTS:title -->          ...  <!-- END_AUTO_COUNTS:title -->
#     <!-- BEGIN_AUTO_COUNTS:architecture -->   ...  <!-- END_AUTO_COUNTS:architecture -->
#     <!-- BEGIN_AUTO_COUNTS:vf_ce -->          ...  <!-- END_AUTO_COUNTS:vf_ce -->
#   This script rewrites whatever lives between each pair. Content outside the markers is never touched.
#
#   If markers are missing, the script does NOT guess — it prints instructions and exits.

set -euo pipefail

# --- Locate repo root ---
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
README="$REPO_ROOT/README.md"
KG="$REPO_ROOT/knowledge_graph"

if [ ! -f "$README" ] || [ ! -d "$KG" ]; then
  echo "Error: run this script from inside the ae-concierge-agent repo (README.md or knowledge_graph/ not found)" >&2
  exit 2
fi

# --- Count files per domain ---
metrics=$(find "$KG/metrics" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
tables=$(find "$KG/tables" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
sql_patterns_md=$(find "$KG/sql-patterns" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
sql_patterns_sql=$(find "$KG/sql-patterns" -maxdepth 1 -name '*.sql' 2>/dev/null | wc -l | tr -d ' ')
sql_patterns=$((sql_patterns_md + sql_patterns_sql))
funnel=$(find "$KG/funnel" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
analytical=$(find "$KG/analytical" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
program=$(find "$KG/program" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
thresholds=$(find "$KG/thresholds" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
stakeholders=$(find "$KG/stakeholders" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')

total=$((metrics + tables + sql_patterns + funnel + analytical + program + thresholds + stakeholders))

# --- Count validated facts + common errors ---
vf_count=0
if [ -f "$KG/analytical/validated-facts.md" ]; then
  vf_count=$(grep -cE '^## VF-[0-9]+' "$KG/analytical/validated-facts.md" || echo 0)
fi
ce_count=0
if [ -f "$KG/analytical/common-errors.md" ]; then
  ce_count=$(grep -cE '^## CE-[0-9]+' "$KG/analytical/common-errors.md" || echo 0)
fi

# --- Count active skills ---
skills=0
if [ -d "$REPO_ROOT/.claude/skills" ]; then
  skills=$(find "$REPO_ROOT/.claude/skills" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l | tr -d ' ')
fi

# --- Report ---
echo "Counts from filesystem:"
echo "  metrics        = $metrics"
echo "  tables         = $tables"
echo "  sql-patterns   = $sql_patterns ($sql_patterns_md .md + $sql_patterns_sql .sql)"
echo "  funnel         = $funnel"
echo "  analytical     = $analytical"
echo "  program        = $program"
echo "  thresholds     = $thresholds"
echo "  stakeholders   = $stakeholders"
echo "  -----"
echo "  TOTAL          = $total"
echo "  VFs (analytical/validated-facts.md) = $vf_count"
echo "  CEs (analytical/common-errors.md)   = $ce_count"
echo "  active skills (.claude/skills/)     = $skills"
echo

# --- Check for markers ---
if ! grep -q 'BEGIN_AUTO_COUNTS:domain_table' "$README"; then
  cat <<'EOF' >&2
README is missing auto-count markers. Add these blocks to enable auto-sync:

  In the "Knowledge Graph" section (around the domain table):
    <!-- BEGIN_AUTO_COUNTS:domain_table -->
    | metrics/ | 15 | ... |
    | tables/ | 10 | ... |
    ...
    <!-- END_AUTO_COUNTS:domain_table -->

  In the title line and architecture block (for node-count mentions):
    <!-- BEGIN_AUTO_COUNTS:title -->61<!-- END_AUTO_COUNTS:title -->
    <!-- BEGIN_AUTO_COUNTS:architecture -->61<!-- END_AUTO_COUNTS:architecture -->

  In Key Files references for VF/CE counts:
    <!-- BEGIN_AUTO_COUNTS:vf -->36<!-- END_AUTO_COUNTS:vf -->
    <!-- BEGIN_AUTO_COUNTS:ce -->18<!-- END_AUTO_COUNTS:ce -->

Once those markers exist, re-run this script to refresh.
EOF
  # Still exit 0 in non-check mode since this is a setup message, not an error state
  [ "${1:-}" = "--check" ] && exit 1
  exit 0
fi

# --- Build the new domain table content ---
tmp_body=$(mktemp)
cat > "$tmp_body" <<EOF
| Domain | Nodes | What It Covers |
|--------|------:|----------------|
| **metrics/** | $metrics | Handled customers, handle rate, expert handoff, AHT, franchise starts/completes, ITTs, ET2S, S2C, SAS, SQS, comp starts, outbound campaign performance |
| **tables/** | $tables | Concierge call funnel, MECE, STO, scorecard, forecast targets, VOC, chat conversions, pathway attribution, FS S2C funnel, OB campaign reporting, SAS/SQS raw |
| **sql-patterns/** | $sql_patterns | Daily KPI digest, expert handoff trend/by-type, volume breakdown, AHT drill-down, scorecard pivot, customer list pull, Splunk top-of-funnel, MECE funnel breakdown, franchise-period-cumulative, FS experience comparison, FS S2C by channel, SAS/SQS raw per-marker SQL, full OB build SQL |
| **funnel/** | $funnel | MECE architecture, funnel stages, start status logic, denominator rules |
| **analytical/** | $analytical | $vf_count validated facts, $ce_count common errors, data quality quirks, full upstream pipeline, MECE build pipeline, Tableau dashboards, HTML report templates, TY25 EOS findings |
| **program/** | $program | Program overview, attribution logic, concierge team, store types, targets & pacing, STO scorecard, IVR/IVA flow, outbound campaigns |
| **thresholds/** | $thresholds | Green/yellow/red per metric with root cause triggers |
| **stakeholders/** | $stakeholders | Alert routing (metric → person → Slack ID) |
EOF

# --- Replacement function ---
python3 - "$README" "$tmp_body" "$total" "$vf_count" "$ce_count" "$skills" "${1:-}" <<'PYEOF'
import sys, re, pathlib

readme_path, body_path, total, vfs, ces, skills, flag = sys.argv[1:]
total, vfs, ces, skills = int(total), int(vfs), int(ces), int(skills)

src = pathlib.Path(readme_path).read_text()
body = pathlib.Path(body_path).read_text().rstrip() + "\n"

def replace_block(text, marker, new_content):
    pattern = re.compile(
        r'(<!-- BEGIN_AUTO_COUNTS:' + re.escape(marker) + r' -->)(.*?)(<!-- END_AUTO_COUNTS:' + re.escape(marker) + r' -->)',
        re.DOTALL
    )
    def sub(m):
        return m.group(1) + new_content + m.group(3)
    new_text, n = pattern.subn(sub, text, count=1)
    return new_text, n

new = src
for marker, content in [
    ("domain_table", "\n" + body),
    ("title",        str(total)),
    ("architecture", str(total)),
    ("vf",           str(vfs)),
    ("ce",           str(ces)),
    ("skills",       str(skills)),
    ("total",        str(total)),
]:
    new, n = replace_block(new, marker, content)
    if n == 0:
        print(f"  (marker '{marker}' not found — skipped)", file=sys.stderr)

if flag == "--check":
    if new != src:
        print("README is OUT OF SYNC with KG counts. Run without --check to update.", file=sys.stderr)
        sys.exit(1)
    print("README counts match filesystem — OK.")
    sys.exit(0)

if new == src:
    print("No changes needed — README is already in sync.")
else:
    pathlib.Path(readme_path).write_text(new)
    print("README updated. Diff:")
    import subprocess
    subprocess.run(["git", "diff", "--stat", readme_path], check=False)
PYEOF

rm -f "$tmp_body"
