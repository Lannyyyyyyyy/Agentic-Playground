#!/usr/bin/env bash
# Refresh data.json for the FS-EP campaign DNIS tracker and republish to GitHub Pages.
# Requires: pydatalake (authed to cg-analytics Databricks) + gh (<REDACTED_INTERNAL_HOST>).
# Usage: ./refresh_data.sh [--dry-run]   (--dry-run builds data.json but does not push)
set -euo pipefail

DNIS='<REDACTED_PHONE>'
QUEUE='<REDACTED_QUEUE>'
TABLE='<REDACTED_TABLE>'
CAMPAIGN_START='2026-07-01'
QUEUE_WINDOW_DAYS=28
REPO='<USER>/<USER>-agentic-playground'
RPATH='reports/Concierge/fs-ep-dnis-tracker/data.json'
DRY_RUN="${1:-}"

WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

METRICS="COUNT(DISTINCT cc_id) AS contacts,
 COUNT(DISTINCT CASE WHEN offered_flag=1 THEN cc_id END) AS offered,
 COUNT(DISTINCT CASE WHEN customer_handled_flag=1 THEN cc_id END) AS handled,
 COUNT(DISTINCT CASE WHEN abandon_flag=1 THEN cc_id END) AS abandoned,
 CAST(AVG(CASE WHEN offered_flag=1 THEN queue_seconds_dur_nbr END) AS INT) AS asa_sec,
 CAST(SUM(CASE WHEN customer_handled_flag=1 THEN customer_handle_seconds_dur_nbr END)
      / NULLIF(COUNT(DISTINCT CASE WHEN customer_handled_flag=1 THEN cc_id END),0) AS INT) AS aht_sec"

echo ">> [1/4] campaign query (dnis=$DNIS, all queues)"
# NOTE: --limit 0 is mandatory — pydatalake CLI otherwise appends LIMIT 100 and silently truncates.
pydatalake query "SELECT contact_start_pst_date AS dt, queue_name_str AS queue, $METRICS
  FROM $TABLE
  WHERE dnis_str = '$DNIS' AND leg_direction_str = 'INBOUND'
    AND contact_start_pst_date >= DATE('$CAMPAIGN_START')
  GROUP BY 1,2 ORDER BY 1,2" \
  --format csv --limit 0 --no-cache > "$WORKDIR/campaign.csv"

echo ">> [2/4] queue baseline query ($QUEUE, last $QUEUE_WINDOW_DAYS days)"
pydatalake query "SELECT contact_start_pst_date AS dt, $METRICS
  FROM $TABLE
  WHERE queue_name_str = '$QUEUE' AND leg_direction_str = 'INBOUND'
    AND contact_start_pst_date >= date_sub(current_date(), $QUEUE_WINDOW_DAYS)
  GROUP BY 1 ORDER BY 1" \
  --format csv --limit 0 --no-cache > "$WORKDIR/queue.csv"

pydatalake query "SELECT CAST(max(contact_start_pst_date) AS STRING) AS through_dt FROM $TABLE" \
  --format csv --limit 0 --no-cache > "$WORKDIR/freshness.csv"

echo ">> [3/4] assemble data.json"
GEN_TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)" WORKDIR="$WORKDIR" DNIS="$DNIS" QUEUE="$QUEUE" \
TABLE="$TABLE" CAMPAIGN_START="$CAMPAIGN_START" QUEUE_WINDOW_DAYS="$QUEUE_WINDOW_DAYS" \
python3 - <<'PYEOF'
import csv, json, os, sys

wd = os.environ["WORKDIR"]

def read_csv(name, int_cols):
    rows = []
    with open(os.path.join(wd, name)) as f:
        for r in csv.DictReader(f):
            for c in int_cols:
                r[c] = int(r[c]) if r.get(c) not in (None, "",) else None
            rows.append(r)
    return rows

INTS = ["contacts", "offered", "handled", "abandoned", "asa_sec", "aht_sec"]
campaign = read_csv("campaign.csv", INTS)
queue = read_csv("queue.csv", INTS)
with open(os.path.join(wd, "freshness.csv")) as f:
    through = list(csv.DictReader(f))[0]["through_dt"]

# Shrink guard — the queue baseline should never be near-empty; abort rather than publish a broken payload.
if len(queue) < 5:
    sys.exit(f"ABORT: queue baseline returned only {len(queue)} rows — refusing to publish")

first_call = min((r["dt"] for r in campaign), default=None)
misroute_queues = sorted({r["queue"] for r in campaign if r["queue"] != os.environ["QUEUE"]})

notes = []
if not campaign:
    notes.append("Campaign number has no inbound traffic yet (pre-launch). Tracking pipeline verified against live queue data.")
if misroute_queues:
    notes.append(f"ATTENTION: campaign calls observed outside the target queue: {', '.join(misroute_queues)} - see misroute panel.")
notes.append("Queue receives no inbound volume on weekends in the off-season - gaps in the context line are closed days, not missing data.")

payload = {
    "meta": {
        "campaign_dnis": os.environ["DNIS"],
        "campaign_dnis_display": "<REDACTED_PHONE>",
        "target_queue": os.environ["QUEUE"],
        "source_table": os.environ["TABLE"],
        "generated_at_utc": os.environ["GEN_TS"],
        "data_through_pst": through,
        "campaign_first_call": first_call,
        "campaign_window_start": os.environ["CAMPAIGN_START"],
        "queue_window_days": int(os.environ["QUEUE_WINDOW_DAYS"]),
        "notes": notes,
    },
    "campaign_daily": campaign,
    "queue_daily": queue,
}
out = os.path.join(wd, "data.json")
with open(out, "w") as f:
    json.dump(payload, f, indent=1)
print(f"   data.json: {len(campaign)} campaign rows, {len(queue)} queue rows, through {through}")
PYEOF

if [[ "$DRY_RUN" == "--dry-run" ]]; then
  echo ">> dry run — data.json left at $WORKDIR/data.json (not pushed)"
  cp "$WORKDIR/data.json" ./data.json.preview
  echo "   copied to ./data.json.preview"
  exit 0
fi

echo ">> [4/4] push to $REPO/$RPATH"
B64="$(base64 < "$WORKDIR/data.json" | tr -d '\n')"
for attempt in 1 2 3; do
  SHA="$(GH_HOST=<REDACTED_INTERNAL_HOST> gh api "repos/$REPO/contents/$RPATH" --jq .sha 2>/dev/null || true)"
  if GH_HOST=<REDACTED_INTERNAL_HOST> gh api -X PUT "repos/$REPO/contents/$RPATH" \
      -f message="Refresh fs-ep-dnis-tracker data ($(date -u +%Y-%m-%dT%H:%M:%SZ))" \
      -f content="$B64" \
      ${SHA:+-f sha="$SHA"} >/dev/null; then
    echo "   pushed (attempt $attempt)"
    echo ">> done: <REDACTED_INTERNAL_URL>"
    exit 0
  fi
  echo "   push failed (attempt $attempt) — retrying after SHA re-fetch"
  sleep 2
done
echo "ABORT: push failed after 3 attempts" >&2
exit 1
