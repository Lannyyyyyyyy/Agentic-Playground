#!/usr/bin/env python3
"""
AE Concierge Daily KPI Digest — Server-side automation.

Queries Databricks for yesterday's concierge performance data, computes key
metrics with red/yellow/green thresholds, and posts a formatted digest to
Slack channel #activate-experts-lead-gen-tt-concierge.

Designed to run as a GitHub Actions scheduled workflow (9:05 AM PT daily).

ITT fix (2026-07-07): master_lh.target_handled is the daily forecast of NEW
handled customers (first-ever-handled phones, from ae_concierge_target.
handled_customer) — NOT a total-daily-handled target. Dividing all-handled by
it produced 1,867%-style ITT off-season. All ITT now comes from
ae_concierge_sto (official season-cumulative + 7-day ITT) joined to
ae_concierge_target (official daily targets), with a season mode:
  in-season  (daily tgt_new_handled >= 100): daily ITT = day-over-day delta
             of cumulative_actuals / daily target, plus STO 7d ITT
  off-season (target < 100, NULL, or row missing): season-cumulative ITT only
The local ty25_forecast_target.csv is no longer used.

Environment variables required:
  DATABRICKS_HOST          e.g. intuit-e2-...cloud.databricks.com
  DATABRICKS_HTTP_PATH     e.g. /sql/1.0/warehouses/8da963fd21c39bf4
  DATABRICKS_TOKEN         Databricks personal access token
  SLACK_BOT_TOKEN          Slack bot token (xoxb-...)
  SLACK_CHANNEL            Channel ID (default: <REDACTED_CHANNEL_ID>)
"""

import os
import sys
from datetime import date, timedelta
from databricks import sql as databricks_sql
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
CHANNEL_ID = os.environ.get("SLACK_CHANNEL", "<REDACTED_CHANNEL_ID>")
OWNER_USER_ID = "<REDACTED_CHANNEL_ID>"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

QUERY_A = """
WITH aht_base AS (
  SELECT
    CAST(contact_start_ts AS DATE) AS report_date,
    cc_id,
    MAX(handle_seconds_dur) AS call_dur_sec
  FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
    AND CAST(contact_start_ts AS DATE) < CURRENT_DATE()
    AND CAST(contact_start_ts AS DATE) >= DATE '2025-11-15'
    AND offered_flg = 1 AND customer_handle_flg = 1
    AND leg_direction = 'INBOUND'
    AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
  GROUP BY 1, 2
),
aht_by_day AS (
  SELECT report_date, ROUND(AVG(call_dur_sec) / 60.0, 1) AS aht_min
  FROM aht_base
  GROUP BY 1
)
SELECT
    CAST(m.contact_start_ts AS DATE) AS report_date,
    COUNT(DISTINCT CASE
        WHEN offered_flg = 1 AND customer_handle_flg = 1
         AND leg_direction = 'INBOUND'
         AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
         AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
        THEN customer_phone
    END) AS handled_customer,
    COUNT(DISTINCT CASE
        WHEN offered_flg = 1 AND leg_direction = 'INBOUND'
         AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
         AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
        THEN cc_id
    END) AS offered_cc_id,
    COUNT(DISTINCT CASE
        WHEN offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND'
         AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
         AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
        THEN cc_id
    END) AS handled_cc_id,
    a.aht_min,
    (
        COUNT(DISTINCT CASE WHEN appointment_create_ind = '1'
             AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
            THEN customer_phone END)
        + COUNT(DISTINCT CASE WHEN transferred_flg = 1
             AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
             AND transferred_to_queue IN ('<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>')
             AND agent_routing_profile IN ('<REDACTED_QUEUE>','<REDACTED_QUEUE>','<REDACTED_QUEUE>')
             AND handle_seconds_dur > 60
             AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
            THEN customer_phone END)
    ) AS expert_handoff,
    COUNT(DISTINCT CASE
        WHEN start_sku_rollup IS NOT NULL
         AND CAST(pam_start_date AS DATE) >= CAST(contact_start_ts AS DATE)
         AND CAST(pam_start_date AS DATE) >= DATE '2025-11-15'
         AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
        THEN auth_id
    END) AS franchise_start,
    COUNT(DISTINCT CASE
        WHEN completed_flag = 1
         AND CAST(pam_complete_date AS DATE) >= CAST(contact_start_ts AS DATE)
         AND CAST(pam_start_date AS DATE) >= CAST(contact_start_ts AS DATE)
         AND CAST(pam_start_date AS DATE) >= DATE '2025-11-15'
         AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
        THEN auth_id
    END) AS franchise_complete
FROM <REDACTED_TABLE> m
JOIN aht_by_day a ON a.report_date = CAST(m.contact_start_ts AS DATE)
WHERE CAST(m.contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
  AND CAST(m.contact_start_ts AS DATE) < CURRENT_DATE()
  AND CAST(m.contact_start_ts AS DATE) >= DATE '2025-11-15'
GROUP BY CAST(m.contact_start_ts AS DATE), a.aht_min
ORDER BY 1
"""

# Official ITT + daily forecast targets. ae_concierge_sto carries the official
# season-cumulative and 7-day-rolling ITT; ae_concierge_target carries the
# official daily forecast targets for NEW handled customers and franchise
# starts/completes (one row per fcst_date, maintained through the season
# wind-down). This replaces both master_lh.target_handled and the local
# ty25_forecast_target.csv lookup.
QUERY_B = """
SELECT s.contact_date,
       s.cumulative_actuals,
       s.itt_cumulative,
       s.itt_7d,
       s.franchise_start_auth_cumulative,
       s.franchise_start_auth_itt_cumulative,
       s.franchise_start_auth_7ditt_cumulative,
       s.franchise_complete_auth_cum,
       s.franchise_complete_auth_itt_cumulative,
       s.franchise_complete_auth_7ditt_cumulative,
       CAST(t.handled_customer   AS INT) AS tgt_new_handled,
       CAST(t.franchise_start    AS INT) AS tgt_franchise_start,
       CAST(t.franchise_complete AS INT) AS tgt_franchise_complete
FROM <REDACTED_TABLE> s
LEFT JOIN <REDACTED_TABLE> t
  ON s.contact_date = DATE(t.fcst_date)
WHERE s.contact_date >= DATE_SUB(CURRENT_DATE(), 9)
ORDER BY s.contact_date
"""


def run_query(sql: str) -> list[dict]:
    """Execute SQL on Databricks and return rows as list of dicts."""
    host = os.environ["DATABRICKS_HOST"]
    http_path = os.environ["DATABRICKS_HTTP_PATH"]
    token = os.environ["DATABRICKS_TOKEN"]

    with databricks_sql.connect(
        server_hostname=host,
        http_path=http_path,
        access_token=token,
    ) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            if cursor.description is None:  # statements like REFRESH TABLE
                return []
            columns = [desc[0] for desc in cursor.description]
            rows = []
            for row in cursor.fetchall():
                rows.append(dict(zip(columns, row)))
            return rows


def as_date(v) -> date:
    """Normalize a Databricks DATE value (may arrive as str or date)."""
    return date.fromisoformat(v) if isinstance(v, str) else v


def fetch_sto() -> dict[date, dict]:
    """Run Query B and key the rows by contact_date.

    Returns {} on failure so the digest still posts volumes with ITT lines
    omitted — never falls back to master_lh target columns.
    """
    try:
        run_query("REFRESH TABLE <REDACTED_TABLE>")
    except Exception as e:
        print(f"REFRESH skipped: {e}")
    try:
        rows = run_query(QUERY_B)
    except Exception as e:
        print(f"Query B failed ({e}) — posting volumes without ITT", file=sys.stderr)
        return {}
    return {as_date(r["contact_date"]): r for r in rows}


# ---------------------------------------------------------------------------
# Metrics & thresholds
# ---------------------------------------------------------------------------

def fmt(n: int | float | None) -> str:
    """Format number with commas; 'n/a' for None."""
    if n is None:
        return "n/a"
    if isinstance(n, float):
        if n == int(n):
            return f"{int(n):,}"
        return f"{n:,.1f}"
    return f"{n:,}"


def r0(v: int | float | None) -> str:
    """Display as rounded int; 'n/a' for None."""
    return "n/a" if v is None else str(round(v))


def f1(v: int | float | None) -> str:
    """Display with 1 decimal; 'n/a' for None."""
    return "n/a" if v is None else f"{v:.1f}"


def itt_emoji(itt: int | float | None) -> str:
    if itt is None:
        return ""
    if itt >= 100:
        return ":white_check_mark:"
    elif itt >= 85:
        return ":large_yellow_circle:"
    else:
        return ":red_circle:"


def handle_rate_emoji(rate: float) -> str:
    if rate > 95:
        return ":white_check_mark:"
    elif rate >= 90:
        return ":large_yellow_circle:"
    else:
        return ":red_circle:"


def aht_emoji(aht: float) -> str:
    if aht < 10:
        return ":white_check_mark:"
    elif aht <= 11:
        return ":large_yellow_circle:"
    else:
        return ":red_circle:"


def compute_all(rows: list[dict], sto: dict[date, dict], yesterday: date):
    """Compute yesterday + 7-day volumes/rates (Query A) and season-aware ITT (Query B).

    Volumes and rates come from Query A. ITT comes exclusively from the STO
    join (Query B) — NEVER handled_customer / target_handled, whose mismatched
    definitions (all distinct handled / new-customer forecast) caused the
    1,867%-style ITT bug fixed on 2026-07-07.
    """
    yday_row = next((r for r in rows if as_date(r["report_date"]) == yesterday), None)
    if not yday_row:
        return None  # no data for yesterday

    # Yesterday volumes/rates
    y_handled = int(yday_row["handled_customer"])
    y_offered = int(yday_row["offered_cc_id"])
    y_handled_cc = int(yday_row["handled_cc_id"])
    y_aht = float(yday_row["aht_min"])
    y_expert = int(yday_row["expert_handoff"])

    y_handle_rate = round(y_handled_cc / y_offered * 100, 0) if y_offered else 0
    y_expert_rate = round(y_expert / y_handled * 100, 0) if y_handled else 0

    # 7-day totals
    s_handled = sum(int(r["handled_customer"]) for r in rows)
    s_offered = sum(int(r["offered_cc_id"]) for r in rows)
    s_handled_cc = sum(int(r["handled_cc_id"]) for r in rows)
    s_expert = sum(int(r["expert_handoff"]) for r in rows)
    s_fstart = sum(int(r["franchise_start"]) for r in rows)
    s_fcomplete = sum(int(r["franchise_complete"]) for r in rows)

    # Weighted AHT
    total_handle_min = sum(float(r["aht_min"]) * int(r["handled_cc_id"]) for r in rows)
    s_aht = round(total_handle_min / s_handled_cc, 1) if s_handled_cc else 0

    s_handle_rate = round(s_handled_cc / s_offered * 100, 0) if s_offered else 0
    s_expert_rate = round(s_expert / s_handled * 100, 0) if s_handled else 0

    # Season-aware ITT — all inputs from Query B.
    # Daily targets forecast NEW handled customers; in-season they run
    # 3,000-8,200/day, off-season they wind down to ~3-25/day while actual
    # new customers keep running ~10x higher, so daily/7d ITT are meaningless
    # off-season — only season-cumulative ITT is valid there.
    sto_y = sto.get(yesterday)
    sto_prev = sto.get(yesterday - timedelta(days=1))
    in_season = bool(
        sto_y and sto_prev
        and sto_y["tgt_new_handled"] is not None
        and int(sto_y["tgt_new_handled"]) >= 100
    )

    itt: dict = {}
    if sto_y:
        fl = lambda v: None if v is None else float(v)
        itt["season_handled"] = fl(sto_y["itt_cumulative"])
        itt["season_fstart"] = fl(sto_y["franchise_start_auth_itt_cumulative"])
        itt["season_fcomplete"] = fl(sto_y["franchise_complete_auth_itt_cumulative"])
        itt["fstart_cum"] = int(sto_y["franchise_start_auth_cumulative"])
        itt["fcomplete_cum"] = int(sto_y["franchise_complete_auth_cum"])
        if sto_prev:
            itt["daily_new"] = max(0, int(sto_y["cumulative_actuals"]) - int(sto_prev["cumulative_actuals"]))
            itt["daily_fstart"] = max(0, int(sto_y["franchise_start_auth_cumulative"]) - int(sto_prev["franchise_start_auth_cumulative"]))
            itt["daily_fcomplete"] = max(0, int(sto_y["franchise_complete_auth_cum"]) - int(sto_prev["franchise_complete_auth_cum"]))
        if in_season:
            tgt_h = sto_y["tgt_new_handled"]
            tgt_fs = sto_y["tgt_franchise_start"]
            tgt_fc = sto_y["tgt_franchise_complete"]
            itt["daily"] = int(itt["daily_new"] / int(tgt_h) * 100) if tgt_h else None
            itt["daily_fstart_itt"] = int(itt["daily_fstart"] / int(tgt_fs) * 100) if tgt_fs else None
            itt["daily_fcomplete_itt"] = int(itt["daily_fcomplete"] / int(tgt_fc) * 100) if tgt_fc else None
            itt["itt_7d"] = fl(sto_y["itt_7d"])
            itt["fstart_7d"] = fl(sto_y["franchise_start_auth_7ditt_cumulative"])
            itt["fcomplete_7d"] = fl(sto_y["franchise_complete_auth_7ditt_cumulative"])

    # Date range
    dates = [as_date(r["report_date"]) for r in rows]

    return {
        "yesterday": yesterday,
        "first_date": min(dates),
        "last_date": max(dates),
        # Yesterday (Query A)
        "y_handled": y_handled,
        "y_handle_rate": y_handle_rate,
        "y_expert": y_expert,
        "y_expert_rate": y_expert_rate,
        "y_aht": y_aht,
        # 7-day (Query A)
        "s_handled": s_handled,
        "s_handle_rate": s_handle_rate,
        "s_expert": s_expert,
        "s_expert_rate": s_expert_rate,
        "s_aht": s_aht,
        "s_fstart": s_fstart,
        "s_fcomplete": s_fcomplete,
        # Season-aware ITT (Query B)
        "in_season": in_season,
        "sto_y": sto_y,
        "itt": itt,
    }


def build_flags(m: dict) -> str:
    """Build 1-3 root cause flags. ITT flags are season-aware (Query B only)."""
    flags = []
    itt, sto_y = m["itt"], m["sto_y"]

    if m["in_season"]:
        if itt.get("daily") is not None and itt["daily"] < 100:
            gap = int(sto_y["tgt_new_handled"]) - itt["daily_new"]
            flags.append(
                f":large_yellow_circle: Daily Handled ITT at {itt['daily']} "
                f"— new customers ({fmt(itt['daily_new'])}) came in {fmt(gap)} "
                f"below daily target ({fmt(int(sto_y['tgt_new_handled']))})"
            )
        if itt.get("itt_7d") is not None and itt["itt_7d"] < 85:
            flags.append(
                f":red_circle: 7-day Handled ITT at {r0(itt['itt_7d'])} "
                f"(season-to-date {f1(itt.get('season_handled'))}); "
                f"handle rate is {int(m['s_handle_rate'])}%"
            )
        if (itt.get("fstart_7d") is not None and itt["fstart_7d"] < 85) or (
            itt.get("fcomplete_7d") is not None and itt["fcomplete_7d"] < 85
        ):
            flags.append(
                f":red_circle: 7-day Franchise ITT — Starts {r0(itt.get('fstart_7d'))}, "
                f"Completes {r0(itt.get('fcomplete_7d'))}"
            )
    elif sto_y:
        if itt.get("season_handled") is not None and itt["season_handled"] < 85:
            flags.append(
                f":red_circle: Season-to-date Handled ITT at {f1(itt['season_handled'])} "
                f"— cumulative vs plan (no daily target off-season)"
            )
        sf, sc = itt.get("season_fstart"), itt.get("season_fcomplete")
        if (sf is not None and sf < 85) or (sc is not None and sc < 85):
            flags.append(
                f":red_circle: Season-to-date Franchise ITT — Starts {f1(sf)}, Completes {f1(sc)}"
            )

    if m["y_aht"] >= 10:
        flags.append(f":large_yellow_circle: AHT at {m['y_aht']} min — above target")

    if m["y_handle_rate"] < 90:
        flags.append(
            f":red_circle: Handle rate at {int(m['y_handle_rate'])}% — possible audio/call drop issues"
        )

    if not flags:
        return ":white_check_mark: All metrics on track"

    return "\n".join(f"• {f}" for f in flags[:3])


# ---------------------------------------------------------------------------
# Message formatting
# ---------------------------------------------------------------------------

def format_header(m: dict) -> str:
    yday_str = m["yesterday"].strftime("%m/%d")
    return (
        f":chart_with_upwards_trend: *AE Concierge Daily KPI — Data for {yday_str} (yesterday)* "
        f"· Handled: {fmt(m['y_handled'])} "
        f"· Expert Handoff: {fmt(m['y_expert'])} "
        f"· Handle Rate: {int(m['y_handle_rate'])}% "
        f"· AHT: {m['y_aht']} min"
    )


def format_body(m: dict) -> str:
    yday_str = m["yesterday"].strftime("%m/%d")
    first_str = m["first_date"].strftime("%m/%d")
    last_str = m["last_date"].strftime("%m/%d")
    itt, sto_y = m["itt"], m["sto_y"]

    # Season-aware ITT lines — every ITT/target value here comes from Query B
    if sto_y is None:
        handled_line = f"• Handled Customers: {fmt(m['y_handled'])} _(ITT unavailable — STO row missing)_"
        franchise_block = (
            "*:chart_with_upwards_trend: Franchise — Yesterday*\n"
            "• _Unavailable — STO row missing_"
        )
        handled_7d_line = f"• Handled: {fmt(m['s_handled'])}"
        franchise_7d_lines = ""
    elif m["in_season"]:
        handled_line = (
            f"• Handled Customers: {fmt(m['y_handled'])}\n"
            f"   ◦ New customers: {fmt(itt['daily_new'])} vs target {fmt(int(sto_y['tgt_new_handled']))} "
            f"→ Daily ITT: {r0(itt['daily'])} {itt_emoji(itt['daily'])} · Season ITT: {f1(itt.get('season_handled'))}"
        )
        franchise_block = (
            "*:chart_with_upwards_trend: Franchise — Yesterday*\n"
            f"• Franchise Starts: {fmt(itt['daily_fstart'])} (target: {fmt(sto_y['tgt_franchise_start'])}) "
            f"→ Daily ITT: {r0(itt['daily_fstart_itt'])} {itt_emoji(itt['daily_fstart_itt'])} · Season: {f1(itt.get('season_fstart'))}\n"
            f"• Franchise Completes: {fmt(itt['daily_fcomplete'])} (target: {fmt(sto_y['tgt_franchise_complete'])}) "
            f"→ Daily ITT: {r0(itt['daily_fcomplete_itt'])} {itt_emoji(itt['daily_fcomplete_itt'])} · Season: {f1(itt.get('season_fcomplete'))}"
        )
        if itt.get("itt_7d") is not None:
            handled_7d_line = (
                f"• Handled: {fmt(m['s_handled'])} → 7d ITT: {r0(itt['itt_7d'])} {itt_emoji(itt['itt_7d'])}"
            )
        else:
            handled_7d_line = f"• Handled: {fmt(m['s_handled'])}"
        if itt.get("fstart_7d") is not None:
            franchise_7d_lines = (
                f"\n• Franchise Starts (7d): {fmt(m['s_fstart'])} → 7d ITT: {r0(itt['fstart_7d'])} {itt_emoji(itt['fstart_7d'])}"
                f"\n• Franchise Completes (7d): {fmt(m['s_fcomplete'])} → 7d ITT: {r0(itt['fcomplete_7d'])} {itt_emoji(itt['fcomplete_7d'])}"
            )
        else:
            franchise_7d_lines = ""
    else:
        handled_line = (
            f"• Handled Customers: {fmt(m['y_handled'])}\n"
            f"   ◦ Season ITT: {f1(itt.get('season_handled'))} {itt_emoji(itt.get('season_handled'))} "
            f"_(cumulative vs plan; no daily target off-season)_"
        )
        franchise_block = (
            "*:chart_with_upwards_trend: Franchise — Yesterday (season-to-date)*\n"
            f"• Franchise Starts: {fmt(itt['fstart_cum'])} → ITT: {f1(itt.get('season_fstart'))} {itt_emoji(itt.get('season_fstart'))}\n"
            f"• Franchise Completes: {fmt(itt['fcomplete_cum'])} → ITT: {f1(itt.get('season_fcomplete'))} {itt_emoji(itt.get('season_fcomplete'))}"
        )
        handled_7d_line = f"• Handled: {fmt(m['s_handled'])}"
        franchise_7d_lines = ""

    flags = build_flags(m)

    return f"""_Data as of yesterday ({yday_str}) · Source: ae_concierge_master_lh + ae_concierge_sto + ae_concierge_target_

━━━━━━━━━━━━━━━━━━━━━━━━
*:telephone_receiver: Call Funnel — Yesterday*
{handled_line}
• Handle Rate: {int(m['y_handle_rate'])}% {handle_rate_emoji(m['y_handle_rate'])}
• Expert Handoff (Appt Sched + Warm Transfer): {fmt(m['y_expert'])} ({int(m['y_expert_rate'])}% of handled)
• AHT: {m['y_aht']} min {aht_emoji(m['y_aht'])}

{franchise_block}

━━━━━━━━━━━━━━━━━━━━━━━━
*7-Day Rolling ({first_str}–{last_str})*
{handled_7d_line}
• Handle Rate: {int(m['s_handle_rate'])}% {handle_rate_emoji(m['s_handle_rate'])}
• Expert Handoff: {fmt(m['s_expert'])} ({int(m['s_expert_rate'])}%)
• AHT: {m['s_aht']} min {aht_emoji(m['s_aht'])}{franchise_7d_lines}

━━━━━━━━━━━━━━━━━━━━━━━━
*:vertical_traffic_light: Flags*
{flags}

━━━━━━━━━━━━━━━━━━━━━━━━
_Dashboard: <<REDACTED_INTERNAL_URL> Funnel> · <<REDACTED_INTERNAL_URL> Performance>_"""


def format_pending(yesterday: date) -> str:
    yday_str = yesterday.strftime("%m/%d")
    return f":hourglass: *AE Concierge Daily KPI — {yday_str}* · Pending data refresh, will update later"


# ---------------------------------------------------------------------------
# Slack posting
# ---------------------------------------------------------------------------

def post_to_slack(header: str, body: str | None) -> str | None:
    """Post header + optional threaded body. Returns thread ts."""
    token = os.environ["SLACK_BOT_TOKEN"]
    client = WebClient(token=token)

    try:
        resp = client.chat_postMessage(channel=CHANNEL_ID, text=header)
        ts = resp["ts"]
        print(f"Header posted: ts={ts}")

        if body:
            client.chat_postMessage(
                channel=CHANNEL_ID,
                text=body,
                thread_ts=ts,
            )
            print("Body posted in thread")

        return ts

    except SlackApiError as e:
        print(f"Slack error: {e.response['error']}", file=sys.stderr)
        return None


def already_posted(yesterday: date) -> bool:
    """True if today's digest header is already in the channel.

    The digest has three senders (Databricks notebook 9:00 PT, GitHub Actions
    9:05 PT, local Claude Code fallback 9:15 PT). Whoever posts first wins;
    later senders see the header and skip. Fail-open: any error returns False
    so a guard hiccup never blocks the digest — a rare duplicate is cheaper
    than a missing digest.
    """
    token = os.environ.get("SLACK_BOT_TOKEN")
    if not token:
        return False
    marker = f"AE Concierge Daily KPI — Data for {yesterday.strftime('%m/%d')}"
    try:
        client = WebClient(token=token)
        resp = client.conversations_history(channel=CHANNEL_ID, limit=15)
        return any(marker in (msg.get("text") or "") for msg in resp["messages"])
    except Exception as e:
        print(f"Already-posted check failed ({e}) — proceeding with digest", file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    yesterday = date.today() - timedelta(days=1)
    print(f"Running digest for {yesterday}")

    if already_posted(yesterday):
        print(f"Digest for {yesterday} already in channel — another sender posted first, skipping")
        sys.exit(0)

    # Query Databricks
    print("Querying Databricks (Query A — volumes/rates)...")
    rows = run_query(QUERY_A)
    print(f"Got {len(rows)} rows")

    if not rows:
        print("No data returned — posting pending message")
        post_to_slack(format_pending(yesterday), None)
        sys.exit(0)

    if not any(as_date(r["report_date"]) == yesterday for r in rows):
        print(f"No data for yesterday ({yesterday}) — posting pending message")
        post_to_slack(format_pending(yesterday), None)
        sys.exit(0)

    print("Querying Databricks (Query B — STO ITT + forecast targets)...")
    sto = fetch_sto()
    print(f"Got {len(sto)} STO rows")

    # Compute
    metrics = compute_all(rows, sto, yesterday)
    if not metrics:
        print("compute_all returned None — posting pending")
        post_to_slack(format_pending(yesterday), None)
        sys.exit(0)

    print(f"Season mode: {'in-season' if metrics['in_season'] else 'off-season'} "
          f"| Season ITT: {metrics['itt'].get('season_handled')} "
          f"| Daily ITT: {metrics['itt'].get('daily')} "
          f"| 7d ITT: {metrics['itt'].get('itt_7d')}")

    # Format
    header = format_header(metrics)
    body = format_body(metrics)

    # Post
    print("Posting to Slack...")
    ts = post_to_slack(header, body)

    if ts:
        # Write ts to file for artifact upload
        with open("thread_ts.txt", "w") as f:
            f.write(f"{yesterday} {ts} {CHANNEL_ID}\n")
        print(f"Thread ts saved: {yesterday} {ts} {CHANNEL_ID}")
    else:
        print("Failed to post to Slack", file=sys.stderr)
        sys.exit(1)

    print("Done!")


if __name__ == "__main__":
    main()
