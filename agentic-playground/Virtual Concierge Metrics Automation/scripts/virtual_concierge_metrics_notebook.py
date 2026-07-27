# Databricks notebook source
# =====================================================================
# Virtual Concierge Metrics — daily refresh notebook (Superglue-scheduled)
# =====================================================================
# Pipeline:
#   1. Run the metrics SQL -> build <REDACTED_TABLE> (long table)
#   2. Read it back into a pandas frame
#   3. Pivot to the sheet's block layout
#   4. Publish: (a) GitHub Pages HTML dashboard, (b) mirror of (a) to the CGCS
#      Report Hub (CGCSData/cgcs-reports) via auto-merged PR, (c) Google Sheet dated tab
#
# Schedule via Superglue ("non-clean data flow" ON — this writes HTML/Sheet, not just a table).
# Cron: run after ~9:15am PT once upstream (master_lh, scorecard, STO) has landed.
#
# PAT / service-account secrets are passed as Superglue Base Parameters -> notebook widgets.
# Never hardcode credentials.
#
# SQL source of truth: ../sql/virtual_concierge_metrics.sql (kept in sync — see README).
# =====================================================================

# COMMAND ----------

import os, json, base64, datetime as dt
import requests

IS_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ

# ---- config ----
REPO        = "<USER>/<USER>-agentic-playground"          # GHE repo for the dashboard
HTML_PATH   = "reports/Concierge/virtual-concierge-metrics/index.html"
DATA_PATH   = "reports/Concierge/virtual-concierge-metrics/data.json"
GITHUB_API  = "<REDACTED_INTERNAL_URL>"
SHEET_ID    = "1eFa4LBbrID2NCUE7tqyx2I8kFtxy9rF4PkbYJ6BcuJg"  # Concierge Metrics Automation (write target)

# ---- CGCS Report Hub mirror ----
# Hub master rejects direct contents-API commits (409: required "Jira PMC" status
# check, verified 2026-06-10), so the daily refresh lands via the vcm-live-data
# branch + an auto-merged PR. <REDACTED_JIRA> must STAY "In Progress" in Jira or the
# PMC check fails and the mirror PRs stop merging (playground/sheet unaffected).
HUB_REPO    = "CGCSData/cgcs-reports"
HUB_HTML    = "reports/<USER>/virtual_concierge_metrics/index.html"
HUB_DATA    = "reports/<USER>/virtual_concierge_metrics/data.json"
HUB_BRANCH  = "vcm-live-data"
HUB_JIRA    = "<REDACTED_JIRA>"   # standing Story under Epic <REDACTED_JIRA>

# ---- season window floors (single source of truth) ----
# SEASON_FLOOR = the earliest day the dashboard's daily series carries (data.json day_min).
# Pushed back to 2025-11-15 (TY26 concierge season open) so the daily charts + the new TYTD
# window cover Nov/Dec 2025. Actual first concierge call lands ~2025-11-17, so day_min will
# show 11/17 (11/15-16 are empty); that's expected. Thread SEASON_FLOOR through every query
# floor below — do NOT reintroduce a bare date literal.
# CALENDAR_YTD_FLOOR = the Jan-1 floor that the legacy "YTD" preset keeps (calendar year-to-date),
# kept distinct from TYTD per the dashboard's two coexisting cumulative windows.
# Franchise targets (ae_concierge_target) only start 2025-12-01 — so TYTD franchise *rates*
# (ITT = actual/target) effectively measure Dec-1-onward targets; the LEFT JOIN drops the
# untargeted Nov days from the denominator. Counts are unaffected.
SEASON_FLOOR       = "2025-11-15"
CALENDAR_YTD_FLOOR = "2026-01-01"

# ---- secrets via IDPS (runtime fetch — no Superglue Base Params needed) ----
# Superglue can't edit Base Params on an existing pipeline, so we fetch secrets from
# Intuit IDPS at runtime, exactly like the STO automation (run.py) does for the SA key.
IDPS_ENDPOINT   = "<REDACTED_INTERNAL_HOST>"
IDPS_ASSET_ID   = "<REDACTED_ID>"
IDPS_SA_KEY     = "cgcs-gsheet-2"            # existing: Google service-account JSON (cg-cs-analytics)
IDPS_GITHUB_KEY = "cgcs-github-pat"          # NEW: GHE PAT (repo scope) — create this in IDPS

def _idps_secret(key):
    """Fetch a secret string from IDPS. Returns '' on any failure (fail-soft)."""
    try:
        from idps_sdk import idps_client
        client = idps_client.IdpsClientFactory.get_instance(
            endpoint=IDPS_ENDPOINT, resource_asset_id=IDPS_ASSET_ID)
        return client.get_secret(name=key).get_string_value()
    except Exception as e:
        print(f"IDPS fetch failed for {key}: {e}")
        return ""

def _resolve(idps_key, *env_names):
    """env var (any of env_names) -> widget -> IDPS. Lets local/CI override; Superglue uses IDPS."""
    for n in env_names:
        v = os.environ.get(n, "")
        if v:
            return v
    if IS_DATABRICKS:
        for n in env_names:
            try:
                dbutils.widgets.text(n, "")
                v = dbutils.widgets.get(n)
                if v:
                    return v
            except Exception:
                pass
    return _idps_secret(idps_key)

# GitHub PAT: env/widget override, else IDPS. (raw token string)
GITHUB_PAT = _resolve(IDPS_GITHUB_KEY, "github_token", "GITHUB_TOKEN")

# Google SA: env/widget may pass base64 OR raw JSON; IDPS returns raw JSON string.
_sa_raw = _resolve(IDPS_SA_KEY, "gsheet_sa_json", "GOOGLE_SA_JSON")
if _sa_raw and _sa_raw.lstrip().startswith("{"):
    GSHEET_SA_JSON = base64.b64encode(_sa_raw.encode()).decode()   # normalize raw JSON -> base64
else:
    GSHEET_SA_JSON = _sa_raw                                        # already base64 (or empty)

# COMMAND ----------

# ---- Step 1: build the long table ----
# The SQL file is the source of truth. Inline it here (Superglue notebooks are self-contained).
# If you edit sql/virtual_concierge_metrics.sql, re-paste the CREATE statement body below.
METRICS_SQL = r"""
DROP TABLE IF EXISTS <REDACTED_TABLE>;
CREATE TABLE <REDACTED_TABLE> USING PARQUET AS (

WITH
params AS (
  SELECT
    DATE_SUB(CURRENT_DATE(), 1)   AS yday,
    DATE_SUB(CURRENT_DATE(), 7)   AS d7_start,
    DATE '{{CALENDAR_YTD_FLOOR}}' AS ytd_start,     -- calendar YTD (Jan 1) — legacy window
    DATE '{{SEASON_FLOOR}}'       AS season_floor   -- TY26 concierge season open — TYTD window
),

-- ============== 1) CALL-FUNNEL (master_lh) ==============
lh_base AS (
  SELECT
    m.offered_flg, m.customer_handle_flg, m.transferred_flg, m.transferred_to_queue,
    m.appointment_booked_ind, m.customer_phone, m.cc_id, m.handle_seconds_dur,
    CASE
      WHEN m.concierge_type = 'FH Concierge'       THEN 'FH'
      WHEN m.concierge_type = 'Orlando Concierge'  THEN 'ORL'
      WHEN m.concierge_type = 'SD Concierge'       THEN 'SD'
      WHEN m.concierge_type = 'Promoted Concierge' THEN 'PROMO'
      ELSE 'OTHER'
    END AS site,
    CAST(m.contact_start_ts AS DATE) AS contact_dt
  FROM <REDACTED_TABLE> m
  CROSS JOIN params p
  WHERE m.leg_direction = 'INBOUND'
    AND LOWER(m.concierge_type) LIKE '%concierge%'
    AND CAST(m.contact_start_ts AS DATE) BETWEEN p.season_floor AND p.yday
),
aht_legs AS (
  SELECT site, contact_dt, cc_id, MAX(handle_seconds_dur) AS dur_sec
  FROM lh_base
  WHERE offered_flg = 1 AND customer_handle_flg = 1
  GROUP BY site, contact_dt, cc_id
),
-- explode rows across the windows they belong to (per-site)
lh_win AS (
  SELECT b.*, w.window_label
  FROM lh_base b CROSS JOIN params p
  LATERAL VIEW EXPLODE(ARRAY(
    CASE WHEN b.contact_dt = p.yday                          THEN 'Yesterday'   END,
    CASE WHEN b.contact_dt BETWEEN p.d7_start     AND p.yday THEN 'Last 7 Days' END,
    CASE WHEN b.contact_dt BETWEEN p.ytd_start    AND p.yday THEN 'YTD'         END,
    CASE WHEN b.contact_dt BETWEEN p.season_floor AND p.yday THEN 'TYTD'        END
  )) w AS window_label
  WHERE w.window_label IS NOT NULL
),
aht_win AS (
  SELECT a.*, w.window_label
  FROM aht_legs a CROSS JOIN params p
  LATERAL VIEW EXPLODE(ARRAY(
    CASE WHEN a.contact_dt = p.yday                          THEN 'Yesterday'   END,
    CASE WHEN a.contact_dt BETWEEN p.d7_start     AND p.yday THEN 'Last 7 Days' END,
    CASE WHEN a.contact_dt BETWEEN p.ytd_start    AND p.yday THEN 'YTD'         END,
    CASE WHEN a.contact_dt BETWEEN p.season_floor AND p.yday THEN 'TYTD'        END
  )) w AS window_label
  WHERE w.window_label IS NOT NULL
),
-- per-site + Total, computed via GROUPING SETS so distinct counts are correct at both levels
lh_agg AS (
  SELECT
    window_label,
    CASE WHEN GROUPING(site)=1 THEN 'Total' ELSE site END AS site,
    COUNT(DISTINCT CASE WHEN offered_flg=1 AND customer_handle_flg=1 THEN customer_phone END) AS handled_phone,
    COUNT(DISTINCT CASE WHEN customer_handle_flg=1 THEN cc_id END)                            AS handled_cc,
    COUNT(DISTINCT CASE WHEN customer_handle_flg=1 AND transferred_flg=1 THEN cc_id END)      AS transfer_all_cc,
    COUNT(DISTINCT CASE WHEN appointment_booked_ind=1 THEN customer_phone END)                AS appt_phone,
    COUNT(DISTINCT CASE WHEN transferred_flg=1 AND transferred_to_queue LIKE '%conc_warmtransfer%'
                        THEN customer_phone END)                                              AS fs_warm_phone
  FROM lh_win
  GROUP BY window_label, site GROUPING SETS ((window_label, site), (window_label))
),
aht_agg AS (
  SELECT
    window_label,
    CASE WHEN GROUPING(site)=1 THEN 'Total' ELSE site END AS site,
    ROUND(AVG(dur_sec)/60.0, 1) AS aht_min
  FROM aht_win
  GROUP BY window_label, site GROUPING SETS ((window_label, site), (window_label))
),

-- ============== 2) SCORECARD (SQS / SAS / Assisted Starts) ==============
sc_base AS (
  SELECT
    CASE
      WHEN concierge_location = 'Farmington Hills' THEN 'FH'
      WHEN concierge_location = 'Orlando'          THEN 'ORL'
      WHEN concierge_location = 'San Diego'        THEN 'SD'
      ELSE 'OTHER'
    END AS site,
    reporting_date, metric_name, metric_value
  FROM <REDACTED_TABLE>
  CROSS JOIN params p
  WHERE year_part = 2025 AND metric_type='actual' AND calculation_type='expert_daily'
    AND reporting_date BETWEEN p.season_floor AND p.yday
),
sc_win AS (
  SELECT s.*, w.window_label
  FROM sc_base s CROSS JOIN params p
  LATERAL VIEW EXPLODE(ARRAY(
    CASE WHEN s.reporting_date = p.yday                          THEN 'Yesterday'   END,
    CASE WHEN s.reporting_date BETWEEN p.d7_start     AND p.yday THEN 'Last 7 Days' END,
    CASE WHEN s.reporting_date BETWEEN p.ytd_start    AND p.yday THEN 'YTD'         END,
    CASE WHEN s.reporting_date BETWEEN p.season_floor AND p.yday THEN 'TYTD'        END
  )) w AS window_label
  WHERE w.window_label IS NOT NULL
),
sc_agg AS (
  SELECT
    window_label,
    CASE WHEN GROUPING(site)=1 THEN 'Total' ELSE site END AS site,
    ROUND(100.0*SUM(CASE WHEN metric_name='sqs_numerator' THEN metric_value END)
              / NULLIF(SUM(CASE WHEN metric_name='sqs_denominator' THEN metric_value END),0),1) AS sqs,
    ROUND(100.0*SUM(CASE WHEN metric_name='sas_numerator' THEN metric_value END)
              / NULLIF(SUM(CASE WHEN metric_name='sas_denominator' THEN metric_value END),0),1) AS sas,
    SUM(CASE WHEN metric_name='concierge_comp_starts' THEN metric_value END)                    AS assisted_starts,
    SUM(CASE WHEN metric_name='handled_customers'     THEN metric_value END)                    AS sc_handled,
    -- Franchise Starts = concierge_comp_starts (proven == sheet by site). Completes = scorecard franchise_completes.
    SUM(CASE WHEN metric_name='concierge_comp_starts' THEN metric_value END)                    AS franchise_starts,
    SUM(CASE WHEN metric_name='franchise_completes'   THEN metric_value END)                    AS franchise_completes
  FROM sc_win
  GROUP BY window_label, site GROUPING SETS ((window_label, site), (window_label))
),

-- ============== 3) FUNNEL + SCORECARD COMBINED (wide) ==============
funnel_wide AS (
  SELECT
    COALESCE(l.window_label, s.window_label) AS window_label,
    COALESCE(l.site, s.site)                 AS site,
    l.handled_phone,
    a.aht_min,
    s.sqs, s.sas,
    ROUND(100.0 * l.transfer_all_cc / NULLIF(l.handled_cc, 0), 1)                       AS transfer_rate_all,
    ROUND(100.0 * l.appt_phone      / NULLIF(l.handled_phone, 0), 1)                    AS appt_rate,
    ROUND(100.0 * l.fs_warm_phone   / NULLIF(l.handled_phone, 0), 1)                    AS fs_warm_transfer_rate,
    ROUND(100.0 * (l.appt_phone + l.fs_warm_phone) / NULLIF(l.handled_phone, 0), 1)     AS appt_plus_transfer_rate,
    s.assisted_starts,
    ROUND(100.0 * s.assisted_starts / NULLIF(COALESCE(s.sc_handled, l.handled_phone), 0), 1) AS assisted_start_rate,
    s.franchise_starts,
    s.franchise_completes
  FROM lh_agg l
  FULL OUTER JOIN sc_agg s ON l.window_label = s.window_label AND l.site = s.site
  LEFT JOIN aht_agg a      ON l.window_label = a.window_label AND l.site = a.site
),

-- unpivot the 12 funnel/scorecard/franchise COUNT metrics to long (by site)
funnel_long AS (
  SELECT window_label, site, metric_name, metric_value
  FROM funnel_wide
  LATERAL VIEW STACK(12,
    'Customers Handled',       CAST(handled_phone           AS DOUBLE),
    'AHT',                     CAST(aht_min                 AS DOUBLE),
    'SQS',                     CAST(sqs                     AS DOUBLE),
    'SAS',                     CAST(sas                     AS DOUBLE),
    'Transfer Rate (all)',     CAST(transfer_rate_all       AS DOUBLE),
    'Appt Rate',               CAST(appt_rate               AS DOUBLE),
    'FS Warm Transfer Rate',   CAST(fs_warm_transfer_rate   AS DOUBLE),
    'Appt + Transfer Rate',    CAST(appt_plus_transfer_rate AS DOUBLE),
    'Assisted Starts',         CAST(assisted_starts         AS DOUBLE),
    'Assisted Start Rate',     CAST(assisted_start_rate     AS DOUBLE),
    'Franchise Starts',        CAST(franchise_starts        AS DOUBLE),
    'Franchise Completes',     CAST(franchise_completes     AS DOUBLE)
  ) tab AS metric_name, metric_value
  WHERE site IN ('Total','FH','ORL','SD')
),

-- ============== 4) FRANCHISE RATES (ITT, Total-only — targets are program-total) ==============
-- Franchise Start/Complete COUNTS come from sc_agg above (by site).
-- Rates (ITT) need targets, which ae_concierge_target carries only at program-total level,
-- so franchise rates are Total-only. Rate = SUM(actual) / SUM(daily target) over the window.
tgt AS (
  SELECT
    w.window_label,
    SUM(t.franchise_start)    AS tgt_fr_start,
    SUM(t.franchise_complete) AS tgt_fr_complete
  FROM <REDACTED_TABLE> t
  CROSS JOIN params p
  LATERAL VIEW EXPLODE(ARRAY(
    CASE WHEN t.fcst_date = p.yday                          THEN 'Yesterday'   END,
    CASE WHEN t.fcst_date BETWEEN p.d7_start     AND p.yday THEN 'Last 7 Days' END,
    CASE WHEN t.fcst_date BETWEEN p.ytd_start    AND p.yday THEN 'YTD'         END,
    CASE WHEN t.fcst_date BETWEEN p.season_floor AND p.yday THEN 'TYTD'        END
  )) w AS window_label
  WHERE w.window_label IS NOT NULL
  GROUP BY w.window_label
),
franchise_rates AS (
  SELECT
    f.window_label, 'Total' AS site,
    f.franchise_starts, f.franchise_completes,
    ROUND(100.0 * f.franchise_starts    / NULLIF(t.tgt_fr_start, 0), 1)    AS franchise_start_rate,
    ROUND(100.0 * f.franchise_completes / NULLIF(t.tgt_fr_complete, 0), 1) AS franchise_complete_rate
  FROM funnel_wide f
  LEFT JOIN tgt t ON f.window_label = t.window_label
  WHERE f.site = 'Total'
),
franchise_long AS (
  SELECT window_label, site, metric_name, metric_value
  FROM franchise_rates
  LATERAL VIEW STACK(2,
    'Franchise Start Rate',    CAST(franchise_start_rate    AS DOUBLE),
    'Franchise Complete Rate', CAST(franchise_complete_rate AS DOUBLE)
  ) tab AS metric_name, metric_value
)

SELECT DATE_SUB(CURRENT_DATE(), 1) AS report_date, window_label, site, metric_name, metric_value
FROM funnel_long
UNION ALL
SELECT DATE_SUB(CURRENT_DATE(), 1) AS report_date, window_label, site, metric_name, metric_value
FROM franchise_long
);
"""

def _floors(sql):
    """Substitute the season-floor tokens into a SQL string. Single source of truth for the
    daily-series floor (SEASON_FLOOR = TYTD floor) and the calendar-YTD floor. Brace-token style
    (not .format()) so SQL stays brace-safe and the tokens are grep-able / copy-pasteable to the
    standalone .sql files."""
    return (sql.replace("{{SEASON_FLOOR}}", SEASON_FLOOR)
               .replace("{{CALENDAR_YTD_FLOOR}}", CALENDAR_YTD_FLOOR))

# Run each statement (DROP, then CREATE) — spark.sql runs one statement at a time.
for stmt in [s.strip() for s in _floors(METRICS_SQL).split(";") if s.strip() and not s.strip().startswith("--")]:
    spark.sql(stmt)

# COMMAND ----------

# ---- Step 2: read the long table back ----
pdf = spark.sql("""
  SELECT report_date, window_label, site, metric_name, metric_value
  FROM <REDACTED_TABLE>
""").toPandas()

report_date = str(pdf["report_date"].iloc[0]) if len(pdf) else str(dt.date.today() - dt.timedelta(days=1))
print(f"Loaded {len(pdf)} metric rows for report_date={report_date}")

# COMMAND ----------

# ---- Step 3: pivot to nested layout {window: {site: {metric: value}}} ----
WINDOWS = ["Yesterday", "Last 7 Days", "YTD", "TYTD"]
SITES   = ["Total", "FH", "ORL", "SD"]
# ORL (Orlando) is CLOSED — only show it in the cumulative windows (YTD/TYTD, where it has
# season history). Hide it from Yesterday & Last-7-Day so those tables aren't cluttered with
# empty rows.
HIDE_SITES_BY_WINDOW = {"Yesterday": {"ORL"}, "Last 7 Days": {"ORL"}, "YTD": set(), "TYTD": set()}
def sites_for(window):
    hidden = HIDE_SITES_BY_WINDOW.get(window, set())
    return [s for s in SITES if s not in hidden]
# Order matches the sheet's Inbound block columns. Franchise Starts == Assisted Starts source
# (concierge_comp_starts); both shown. Franchise *rates* are Total-only (targets are program-total).
METRICS = ["Customers Handled","AHT","SQS","SAS","Transfer Rate (all)","Appt Rate",
           "FS Warm Transfer Rate","Appt + Transfer Rate","Assisted Starts","Assisted Start Rate",
           "Franchise Starts","Franchise Start Rate","Franchise Completes","Franchise Complete Rate"]

grid = {w: {s: {} for s in SITES} for w in WINDOWS}
for _, r in pdf.iterrows():
    w, s, m, v = r["window_label"], r["site"], r["metric_name"], r["metric_value"]
    if w in grid and s in grid[w]:
        grid[w][s][m] = (None if v is None else round(float(v), 1))

payload = {
    "report_date": report_date,
    "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "windows": WINDOWS, "sites": SITES, "metrics": METRICS,
    "sites_by_window": {w: sites_for(w) for w in WINDOWS},  # ORL hidden in Yesterday/7d (closed)
    "grid": grid,
    # static targets from the sheet (AHT/SQS/SAS/Appt+Transfer/Assisted Start Rate)
    "targets": {"AHT": 9.4, "SQS": 85.0, "SAS": 75.0,
                "Appt + Transfer Rate": 54.0, "Assisted Start Rate": 30.0},
}

# COMMAND ----------

# ---- Step 3b: build the INTERACTIVE dashboard payload from daily atomic components ----
# The summary `grid`/`payload` above feeds the Google Sheet (fixed 3-window block layout).
# The interactive dashboard needs DAILY components so the browser can pool ANY date range
# client-side (viewers need no data access). Five validated component queries feed it — kept
# in sync with ../sql/drilldown_q*.sql (see README). All recompute is client-side.

# q1: daily per-site raw components (handled/transfer/appt/fswarm phone+cc, aht, sqs/sas num+den,
#     comp_starts, sc_handled, fr_completes, franchise targets). Site = FH/ORL/SD + 'Total'.
Q1_COMPONENTS = r"""
WITH ml_raw AS (
  SELECT CAST(contact_start_ts AS DATE) AS reporting_date,
    CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END AS site0,
    cc_id, customer_phone, offered_flg, customer_handle_flg, transferred_flg, transferred_to_queue, appointment_booked_ind, handle_seconds_dur
  FROM <REDACTED_TABLE>
  WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%'
    AND CAST(contact_start_ts AS DATE) >= DATE'{{SEASON_FLOOR}}' AND CAST(contact_start_ts AS DATE) < current_date()),
ml AS (SELECT r.*, s.site FROM ml_raw r LATERAL VIEW explode(array(site0,'Total')) s AS site),
ml_agg AS (SELECT reporting_date, site,
    COUNT(DISTINCT CASE WHEN offered_flg=1 AND customer_handle_flg=1 THEN customer_phone END) AS handled_phone,
    COUNT(DISTINCT CASE WHEN customer_handle_flg=1 THEN cc_id END) AS handled_cc,
    COUNT(DISTINCT CASE WHEN customer_handle_flg=1 AND transferred_flg=1 THEN cc_id END) AS transfer_cc,
    COUNT(DISTINCT CASE WHEN appointment_booked_ind=1 THEN customer_phone END) AS appt_phone,
    COUNT(DISTINCT CASE WHEN transferred_flg=1 AND transferred_to_queue LIKE '%conc_warmtransfer%' THEN customer_phone END) AS fswarm_phone
  FROM ml WHERE site IN ('FH','ORL','SD','Total') GROUP BY reporting_date, site),
aht_cc AS (SELECT reporting_date, site0, cc_id, MAX(handle_seconds_dur) AS cc_handle_sec FROM ml_raw WHERE offered_flg=1 AND customer_handle_flg=1 GROUP BY reporting_date, site0, cc_id),
aht AS (SELECT a.reporting_date, s.site, a.cc_handle_sec FROM aht_cc a LATERAL VIEW explode(array(site0,'Total')) s AS site),
aht_agg AS (SELECT reporting_date, site, SUM(cc_handle_sec) AS aht_sec_sum, COUNT(*) AS aht_cc_cnt FROM aht WHERE site IN ('FH','ORL','SD','Total') GROUP BY reporting_date, site),
sc_raw AS (SELECT reporting_date, CASE concierge_location WHEN 'Farmington Hills' THEN 'FH' WHEN 'Orlando' THEN 'ORL' WHEN 'San Diego' THEN 'SD' ELSE 'OTHER' END AS site0, metric_name, TRY_CAST(metric_value AS DOUBLE) AS v
  FROM <REDACTED_TABLE> WHERE year_part=2025 AND metric_type='actual' AND calculation_type='expert_daily' AND reporting_date >= DATE'{{SEASON_FLOOR}}' AND reporting_date < current_date()),
sc_exp AS (SELECT r.reporting_date, s.site, r.metric_name, r.v FROM sc_raw r LATERAL VIEW explode(array(site0,'Total')) s AS site),
sc_agg AS (SELECT reporting_date, site,
    SUM(CASE WHEN metric_name='sqs_numerator' THEN v END) AS sqs_num, SUM(CASE WHEN metric_name='sqs_denominator' THEN v END) AS sqs_den,
    SUM(CASE WHEN metric_name='sas_numerator' THEN v END) AS sas_num, SUM(CASE WHEN metric_name='sas_denominator' THEN v END) AS sas_den,
    SUM(CASE WHEN metric_name='concierge_comp_starts' THEN v END) AS comp_starts, SUM(CASE WHEN metric_name='handled_customers' THEN v END) AS sc_handled,
    SUM(CASE WHEN metric_name='franchise_completes' THEN v END) AS fr_completes
  FROM sc_exp WHERE site IN ('FH','ORL','SD','Total') GROUP BY reporting_date, site),
tgt AS (SELECT fcst_date AS reporting_date, 'Total' AS site, SUM(TRY_CAST(franchise_start AS DOUBLE)) AS tgt_fr_start, SUM(TRY_CAST(franchise_complete AS DOUBLE)) AS tgt_fr_complete
  FROM <REDACTED_TABLE> WHERE fcst_date >= DATE'{{SEASON_FLOOR}}' AND fcst_date < current_date() GROUP BY fcst_date)
SELECT COALESCE(m.reporting_date,a.reporting_date,s.reporting_date,t.reporting_date) AS reporting_date,
  COALESCE(m.site,a.site,s.site,t.site) AS site,
  m.handled_phone, m.handled_cc, m.transfer_cc, m.appt_phone, m.fswarm_phone, a.aht_sec_sum, a.aht_cc_cnt,
  s.sqs_num, s.sqs_den, s.sas_num, s.sas_den, s.comp_starts, s.sc_handled, s.fr_completes, t.tgt_fr_start, t.tgt_fr_complete
FROM ml_agg m
FULL OUTER JOIN aht_agg a ON m.reporting_date=a.reporting_date AND m.site=a.site
FULL OUTER JOIN sc_agg s ON COALESCE(m.reporting_date,a.reporting_date)=s.reporting_date AND COALESCE(m.site,a.site)=s.site
FULL OUTER JOIN tgt t ON COALESCE(m.reporting_date,a.reporting_date,s.reporting_date)=t.reporting_date AND COALESCE(m.site,a.site,s.site)=t.site
"""

# q2: daily transfer destination counts (drilldown — % breakdown of where handled+transferred calls go)
Q2_TRANSFER = r"""
SELECT CAST(contact_start_ts AS DATE) AS reporting_date, transferred_to_queue AS destination, COUNT(DISTINCT cc_id) AS n_cc
FROM <REDACTED_TABLE>
WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%' AND transferred_flg=1 AND customer_handle_flg=1
  AND CAST(contact_start_ts AS DATE) >= DATE'{{SEASON_FLOOR}}' AND CAST(contact_start_ts AS DATE) < current_date()
GROUP BY CAST(contact_start_ts AS DATE), transferred_to_queue
"""

# q3 SAS: per-marker daily num/den (4 active sales markers, concierge-scoped via tier-1 access rules)
Q3_SAS = r"""
WITH conc_corpid AS (SELECT DISTINCT corp_id FROM <REDACTED_TABLE> WHERE current_row_ind='Y' AND access_rule IN ('CTG Concierge Agent Tier 1','CTG Alt Source Concierge Agent Tier 1','CTG Concierge Manager Manager')),
sas_base AS (SELECT DATE(cct.contact_start_ts) AS reporting_date, sas.open_ended_discovery_classification AS m_open_ended, sas.key_customer_info_classification AS m_key_info, sas.Emphasized_Value AS m_emph_value, sas.Clear_Next_Steps_Confirmed AS m_clear_next
  FROM <REDACTED_TABLE> sas
  INNER JOIN <REDACTED_TABLE> cct ON sas.Contact_id = cct.agent_source_key
  INNER JOIN conc_corpid el ON cct.agent_corp_id = el.corp_id
  WHERE sas.Sales_eligibility_flag='Eligible' AND DATE(cct.contact_start_ts) >= DATE'{{SEASON_FLOOR}}' AND DATE(cct.contact_start_ts) < current_date())
SELECT reporting_date, 'SAS' AS framework, marker, SUM(CASE WHEN val='1' THEN 1 ELSE 0 END) AS numer, COUNT(*) AS denom
FROM sas_base LATERAL VIEW stack(4,'open_ended_discovery',m_open_ended,'key_customer_info',m_key_info,'emphasized_value',m_emph_value,'clear_next_steps',m_clear_next) t AS marker, val
GROUP BY reporting_date, marker
"""

# q3 SQS: per-marker daily num/den (9 quality markers, concierge-scoped via leg_agent=corp_login)
Q3_SQS = r"""
WITH conc_login AS (SELECT DISTINCT corp_login FROM <REDACTED_TABLE> WHERE current_row_ind='Y' AND access_rule IN ('CTG Concierge Agent Tier 1','CTG Alt Source Concierge Agent Tier 1','CTG Concierge Manager Manager')),
sqs_base AS (SELECT DATE(s.Call_date) AS reporting_date, s.greeting_numerator,s.greeting_denominator,s.introduction_numerator,s.introduction_denominator,s.customer_name_numerator,s.customer_name_denominator,s.disconnect_numerator,s.disconnect_denominator,s.avoidance_numerator,s.avoidance_denominator,s.escalation_numerator,s.escalation_denominator,s.empathy_numerator,s.empathy_denominator,s.expectation_numerator,s.expectation_denominator,s.ownership_numerator,s.ownership_denominator
  FROM <REDACTED_TABLE> s INNER JOIN conc_login c ON s.leg_agent = c.corp_login
  WHERE DATE(s.Call_date) >= DATE'{{SEASON_FLOOR}}' AND DATE(s.Call_date) < current_date())
SELECT reporting_date, 'SQS' AS framework, marker, SUM(num) AS numer, SUM(den) AS denom
FROM sqs_base LATERAL VIEW stack(9,'greeting',greeting_numerator,greeting_denominator,'introduction',introduction_numerator,introduction_denominator,'customer_name',customer_name_numerator,customer_name_denominator,'disconnect',disconnect_numerator,disconnect_denominator,'avoidance',avoidance_numerator,avoidance_denominator,'escalation',escalation_numerator,escalation_denominator,'empathy',empathy_numerator,empathy_denominator,'expectation',expectation_numerator,expectation_denominator,'ownership',ownership_numerator,ownership_denominator) t AS marker, num, den
GROUP BY reporting_date, marker
"""

# q4: concierge-restricted MECE Expert Handoff daily num/den (matches the KPI digest's definition,
#     NOT funnel-wide). num = not-started callers handed off (appt/warm transfer); den = not-started.
Q4_HANDOFF = r"""
WITH ch AS (
  SELECT DISTINCT CAST(contact_start_ts AS DATE) AS dt, customer_phone
  FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) >= DATE '{{SEASON_FLOOR}}' AND CAST(contact_start_ts AS DATE) < current_date()
    AND offered_flg=1 AND customer_handle_flg=1 AND leg_direction='INBOUND'
    AND (leg_queue='<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
)
SELECT CAST(m.contact_start_ts AS DATE) AS reporting_date,
  COUNT(DISTINCT CASE WHEN m.detailed_start_status IN ('not started in TY25','not started before contact')
     AND m.funnel_stage IN ('appt sched','fs warm transfer','diwm warm transfer','pyr warm transfer','biztax warm transfer')
     THEN m.funnel_customer_phone END) AS handoff_num,
  COUNT(DISTINCT CASE WHEN m.detailed_start_status IN ('not started in TY25','not started before contact')
     THEN m.funnel_customer_phone END) AS handoff_den
FROM <REDACTED_TABLE> m
INNER JOIN ch c ON CAST(m.contact_start_ts AS DATE)=c.dt AND m.funnel_customer_phone=c.customer_phone
WHERE CAST(m.contact_start_ts AS DATE) >= DATE '{{SEASON_FLOOR}}' AND CAST(m.contact_start_ts AS DATE) < current_date()
GROUP BY CAST(m.contact_start_ts AS DATE)
"""

# q5: EXACT distinct Customers Handled per preset window per site. Solves the cross-day
# repeat-caller double-count — COUNT(DISTINCT customer_phone) over the whole window, NOT a
# sum of daily distincts (which inflates: e.g. Last-7 naive 888 vs true 840). Baked as
# window_handled[preset][site]; the dashboard uses it for presets (drops the "≈"), and only
# falls back to the approximate daily-sum for arbitrary custom ranges. Floors anchor to
# yesterday (< current_date()). 'YTD' = calendar floor (Jan 1); 'TYTD' = season floor
# 2025-11-15 (= dashboard day_min). Both cumulative windows are baked exactly.
Q5_WINDOW_HANDLED = r"""
WITH base AS (
  SELECT CAST(contact_start_ts AS DATE) AS d,
    CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END AS site0,
    customer_phone
  FROM <REDACTED_TABLE>
  WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%'
    AND offered_flg=1 AND customer_handle_flg=1
    AND CAST(contact_start_ts AS DATE) >= DATE'{{SEASON_FLOOR}}'
    AND CAST(contact_start_ts AS DATE) <  current_date()
),
exp AS (SELECT b.d, s.site, b.customer_phone FROM base b LATERAL VIEW explode(array(site0,'Total')) s AS site WHERE s.site IN ('FH','ORL','SD','Total')),
bounds AS (
  SELECT 'Yesterday'    AS preset, date_add(current_date(), -1) AS lo UNION ALL
  SELECT 'Last 7 Days',  date_add(current_date(), -7)  UNION ALL
  SELECT 'Last 30 Days', date_add(current_date(), -30) UNION ALL
  SELECT 'MTD',          trunc(date_add(current_date(), -1), 'MM') UNION ALL
  SELECT 'YTD',          DATE'{{CALENDAR_YTD_FLOOR}}' UNION ALL
  SELECT 'TYTD',         DATE'{{SEASON_FLOOR}}'
)
SELECT bo.preset, e.site, COUNT(DISTINCT e.customer_phone) AS handled_distinct
FROM exp e JOIN bounds bo ON e.d >= bo.lo
GROUP BY bo.preset, e.site
"""

# q6: per-day per-site DISTINCT customer phones — powers EXACT Customers Handled for ANY date
# range (the browser unions the baked phone-id sets so repeat callers dedupe across days).
# Phones are encoded to compact base36 ids (no raw numbers shipped). 'Total' is derived in the
# browser by unioning FH/ORL/SD on the shared id space. This supersedes the daily-sum "≈".
Q6_PHONE_SETS = r"""
SELECT CAST(contact_start_ts AS DATE) AS reporting_date,
  CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END AS site,
  customer_phone
FROM <REDACTED_TABLE>
WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%'
  AND offered_flg=1 AND customer_handle_flg=1
  AND CAST(contact_start_ts AS DATE) >= DATE'{{SEASON_FLOOR}}'
  AND CAST(contact_start_ts AS DATE) <  current_date()
  AND concierge_type IN ('FH Concierge','Orlando Concierge','SD Concierge')
GROUP BY CAST(contact_start_ts AS DATE),
  CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END,
  customer_phone
"""


# Static config that mirrors the live data.json (interactive grid + drilldowns + ITT benchmarks).
DASH_METRICS = ["Customers Handled","AHT","SQS","SAS","Expert Handoff","Transfer Rate (all)",
                "Appt Rate","FS Warm Transfer Rate","Appt + Transfer Rate","Assisted Starts",
                "Assisted Start Rate","Franchise Starts","Franchise Start Rate",
                "Franchise Completes","Franchise Complete Rate"]
DASH_PRESETS = ["Yesterday","Last 7 Days","Last 30 Days","MTD","YTD","TYTD"]
SAS_MARKERS  = ["open_ended_discovery","key_customer_info","emphasized_value","clear_next_steps"]
SQS_MARKERS  = ["greeting","introduction","customer_name","disconnect","avoidance",
                "escalation","empathy","expectation","ownership"]
# ITT = Index-to-Target (actual/target*100, 100 = on-target). SAS target is date-aware
# (80 pre-2026-04-01, 75 after). Expert Handoff has no official target (stays raw in ITT mode).
DASH_ITT = {"metrics": ["SQS","SAS","Expert Handoff"], "sqs_target": 85.0,
            "sas_target_pre": 80.0, "sas_target_post": 75.0,
            "sas_switch_date": "2026-04-01", "handoff_target": None}
# These component fields carry through to the browser verbatim (pooled client-side).
COMP_FIELDS = ["handled_phone","handled_cc","transfer_cc","appt_phone","fswarm_phone",
               "aht_sec_sum","aht_cc_cnt","sqs_num","sqs_den","sas_num","sas_den",
               "comp_starts","sc_handled","fr_completes","tgt_fr_start","tgt_fr_complete"]


def _f(v):
    """Spark/pandas value -> JSON-safe float or None (NaN/None -> None)."""
    if v is None:
        return None
    try:
        f = float(v)
        return None if f != f else f  # drop NaN
    except (TypeError, ValueError):
        return None


def build_dashboard_payload(report_date):
    """Run the 5 component queries and assemble the interactive dashboard payload —
    same schema the v2 builder (render_interactive) and the live data.json expect."""
    c = spark.sql(_floors(Q1_COMPONENTS)).toPandas()
    t = spark.sql(_floors(Q2_TRANSFER)).toPandas()
    sas = spark.sql(_floors(Q3_SAS)).toPandas()
    sqs = spark.sql(_floors(Q3_SQS)).toPandas()
    ho = spark.sql(_floors(Q4_HANDOFF)).toPandas()
    wh = spark.sql(_floors(Q5_WINDOW_HANDLED)).toPandas()
    psdf = spark.sql(_floors(Q6_PHONE_SETS)).toPandas()

    # components[date][site] = {field: value or None}  (every date×site present, like live)
    components, day_set, site_set = {}, set(), set()
    for _, r in c.iterrows():
        d = str(r["reporting_date"]); s = str(r["site"])
        day_set.add(d); site_set.add(s)
        components.setdefault(d, {})[s] = {k: _f(r.get(k)) for k in COMP_FIELDS}
    days = sorted(day_set)
    # site order: Total first, then the rest sorted (matches live ['Total','FH','ORL','SD'])
    sites = (["Total"] if "Total" in site_set else []) + sorted(s for s in site_set if s != "Total")

    # transfers[date][destination] = n_cc  (null destination -> "null" string, as in live)
    transfers = {}
    for _, r in t.iterrows():
        d = str(r["reporting_date"]); dest = r["destination"]
        dest = "null" if dest is None else str(dest)
        transfers.setdefault(d, {})[dest] = _f(r["n_cc"])

    # markers[framework][date][marker] = [numer, denom]
    markers = {"SAS": {}, "SQS": {}}
    for df in (sas, sqs):
        for _, r in df.iterrows():
            fw = str(r["framework"]); d = str(r["reporting_date"]); mk = str(r["marker"])
            markers[fw].setdefault(d, {})[mk] = [_f(r["numer"]), _f(r["denom"])]

    # handoff[date] = [num, den]
    handoff = {}
    for _, r in ho.iterrows():
        handoff[str(r["reporting_date"])] = [_f(r["handoff_num"]), _f(r["handoff_den"])]

    # window_handled[preset][site] = exact distinct Customers Handled (true cross-day dedup)
    window_handled = {}
    for _, r in wh.iterrows():
        p = str(r["preset"]); s = str(r["site"]); v = _f(r["handled_distinct"])
        if v is not None:
            window_handled.setdefault(p, {})[s] = int(round(v))

    # phone_sets[date][site] = [base36 phone-ids]. Powers EXACT Customers Handled for ANY range
    # (browser unions the id sets; Total = union across sites on one global id space). No raw
    # phone numbers ship — only opaque ids that only need to match across days.
    _B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
    def _b36(n):
        if n == 0:
            return "0"
        s = ""
        while n:
            s = _B36[n % 36] + s; n //= 36
        return s
    _uniq = sorted({str(r["customer_phone"]) for _, r in psdf.iterrows()})
    _pid = {p: _b36(i) for i, p in enumerate(_uniq)}
    phone_sets = {}
    for _, r in psdf.iterrows():
        d = str(r["reporting_date"]); s = str(r["site"])
        phone_sets.setdefault(d, {}).setdefault(s, set()).add(_pid[str(r["customer_phone"])])
    phone_sets = {d: {s: sorted(ids) for s, ids in sites.items()} for d, sites in phone_sets.items()}

    return {
        "report_date": report_date,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "day_min": days[0] if days else report_date,
        "day_max": days[-1] if days else report_date,
        "days": days,
        "sites": sites,
        "presets": DASH_PRESETS,
        "metrics": DASH_METRICS,
        "targets": {"AHT": 9.4, "SQS": 85.0, "SAS": 75.0,
                    "Appt + Transfer Rate": 54.0, "Assisted Start Rate": 30.0},
        "sas_markers": SAS_MARKERS,
        "sqs_markers": SQS_MARKERS,
        "components": components,
        "transfers": transfers,
        "markers": markers,
        "handoff": handoff,
        "window_handled": window_handled,
        "phone_sets": phone_sets,
        "itt": DASH_ITT,
    }


dpayload = build_dashboard_payload(report_date)
print(f"Dashboard payload: {len(dpayload['days'])} days, sites={dpayload['sites']}, "
      f"{len(dpayload['transfers'])} transfer-days, {len(dpayload['handoff'])} handoff-days, "
      f"window_handled presets={list(dpayload['window_handled'].keys())}, "
      f"phone_sets days={len(dpayload['phone_sets'])}")

# COMMAND ----------

# ---- Step 4a: publish the INTERACTIVE HTML dashboard to GitHub Pages ----
# Uses the v2 renderer: preset/day/RANGE selection + 3 drilldowns (Transfer/SAS/SQS) + ITT
# toggle + Expert Handoff. All recompute is client-side over the baked-in daily components,
# so viewers need NO data access. Safe DOM only (no innerHTML — a security hook blocks it).
def gh_put(path, content_bytes, message, repo=None, branch="master"):
    """Create/update one file via the Contents API. Re-fetches the current file
    sha each attempt and retries on 409 (sha race with a concurrent push)."""
    url = f"{GITHUB_API}/repos/{repo or REPO}/contents/{path}"
    headers = {"Authorization": f"token {GITHUB_PAT}", "Accept": "application/vnd.github.v3+json"}
    body = {"message": message,
            "content": base64.b64encode(content_bytes).decode(),
            "branch": branch}
    for attempt in range(3):
        r = requests.get(url + f"?ref={branch}", headers=headers)
        if r.status_code == 200:
            body["sha"] = r.json().get("sha")
        else:
            body.pop("sha", None)   # file doesn't exist yet on this ref
        pr = requests.put(url, headers=headers, json=body)
        if pr.status_code == 409 and attempt < 2:
            continue   # sha went stale between GET and PUT — refetch and retry
        if pr.status_code >= 400:
            print(f"gh_put {path} -> HTTP {pr.status_code}: {pr.text[:200]}")
        pr.raise_for_status()
        return pr.json()["content"]["html_url"]


def hub_mirror(html_bytes, data_bytes):
    """Mirror the exact dashboard bytes to the CGCS Report Hub.

    Hub master is protected (required "Jira PMC" status check), so:
      1. force-reset the vcm-live-data branch to current master
      2. PUT index.html + data.json onto that branch
      3. ensure an open PR titled with the standing Jira key (must be In Progress)
      4. poll-merge (squash) — the check normally passes in seconds, but PR head
         propagation can lag, so keep trying for ~5 minutes
    Raises on failure; the caller treats hub staleness as non-fatal.
    """
    import time
    headers = {"Authorization": f"token {GITHUB_PAT}", "Accept": "application/vnd.github.v3+json"}
    base = f"{GITHUB_API}/repos/{HUB_REPO}"

    master_sha = requests.get(f"{base}/git/ref/heads/master", headers=headers).json()["object"]["sha"]
    r = requests.patch(f"{base}/git/refs/heads/{HUB_BRANCH}", headers=headers,
                       json={"sha": master_sha, "force": True})
    if r.status_code == 404:   # branch doesn't exist yet — create it
        r = requests.post(f"{base}/git/refs", headers=headers,
                          json={"ref": f"refs/heads/{HUB_BRANCH}", "sha": master_sha})
    r.raise_for_status()

    gh_put(HUB_HTML, html_bytes, f"{HUB_JIRA}: VCM hub mirror — dashboard, data through {report_date}",
           repo=HUB_REPO, branch=HUB_BRANCH)
    gh_put(HUB_DATA, data_bytes, f"{HUB_JIRA}: VCM hub mirror — data.json, data through {report_date}",
           repo=HUB_REPO, branch=HUB_BRANCH)

    owner = HUB_REPO.split("/")[0]
    prs = requests.get(f"{base}/pulls", headers=headers,
                       params={"state": "open", "head": f"{owner}:{HUB_BRANCH}", "base": "master"}).json()
    if prs:
        pr = prs[0]   # yesterday's PR didn't merge — reuse it (it now has today's files)
    else:
        resp = requests.post(f"{base}/pulls", headers=headers, json={
            "title": f"{HUB_JIRA}: Daily VCM dashboard mirror — data through {report_date}",
            "head": HUB_BRANCH, "base": "master",
            "body": ("Automated daily mirror of the Virtual Concierge Metrics dashboard from "
                     f"`{REPO}` (Superglue VCM notebook). Auto-merges once the Jira PMC check "
                     f"passes. Standing ticket: {HUB_JIRA} (keep it In Progress).")})
        resp.raise_for_status()
        pr = resp.json()
    num = pr["number"]

    last = ""
    for _ in range(20):
        time.sleep(15)
        m = requests.put(f"{base}/pulls/{num}/merge", headers=headers,
                         json={"merge_method": "squash",
                               "commit_title": f"{HUB_JIRA}: Daily VCM dashboard mirror — "
                                               f"data through {report_date} (#{num})"})
        if m.status_code == 200:
            print(f"Hub mirror merged: PR #{num} -> {HUB_REPO}@master | "
                  f"<REDACTED_INTERNAL_URL>'/', 1)[0]}/")
            return
        last = f"HTTP {m.status_code}: {m.text[:200]}"
        if m.status_code not in (405, 409):   # 405 = checks not green yet; 409 = head moved
            break
    raise RuntimeError(f"hub PR #{num} did not merge — {last}")


def render_interactive(p):
    data_js = json.dumps(p, separators=(",", ":"))
    gu = dt.datetime.strptime(p["generated_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        pt_str = gu.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%b %-d, %Y %-I:%M %p PT")
    except Exception:
        pt_str = (gu - dt.timedelta(hours=7)).strftime("%b %d, %Y %I:%M %p PT")
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Virtual Concierge Metrics</title>
<style>
:root{{--ink:#1a1a2e;--mut:#6b7280;--line:#e5e7eb;--accent:#2563eb;--dark:#2c3e50;--band:#f3f6fb}}
*{{box-sizing:border-box}}
body{{margin:0;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:#f3f4f6}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px}}
h1{{font-size:21px;margin:0 0 2px}}
.sub{{color:var(--mut);font-size:12.5px;margin-bottom:16px}} .sub b{{color:var(--ink)}}
.controls{{display:flex;gap:18px;align-items:flex-end;flex-wrap:wrap;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:8px}}
.ctl label{{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);margin-bottom:5px;font-weight:600}}
.presets{{display:flex;gap:6px;flex-wrap:wrap}}
.presets button{{border:1px solid var(--line);background:#fff;color:var(--ink);padding:6px 12px;border-radius:7px;cursor:pointer;font-size:13px;font-weight:500}}
.presets button:hover{{background:var(--band)}}
.presets button.active{{background:var(--accent);color:#fff;border-color:var(--accent)}}
input[type=date]{{border:1px solid var(--line);border-radius:7px;padding:6px 9px;font:inherit;color:var(--ink)}}
.rng{{display:flex;gap:6px;align-items:center}}
.go{{border:1px solid var(--accent);background:var(--accent);color:#fff;padding:6px 12px;border-radius:7px;cursor:pointer;font-size:13px}}
.viewing{{font-size:13px;color:var(--mut);margin:14px 0 16px}} .viewing b{{color:var(--accent);font-size:15px}}
.legend{{font-size:12px;color:var(--mut);display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-bottom:14px}}
.legend span{{display:inline-flex;align-items:center;gap:5px}} .chip{{width:12px;height:12px;border-radius:3px;display:inline-block}}
.scroll{{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:10px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:8px 11px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}}
thead th{{background:var(--dark);color:#fff;font-size:11px;text-transform:uppercase;letter-spacing:.03em;font-weight:600;position:sticky;top:0}}
thead th:first-child{{text-align:left}}
th.site{{text-align:left;font-weight:600;position:sticky;left:0;background:#fff}}
tbody tr:nth-child(even) td,tbody tr:nth-child(even) th.site{{background:var(--band)}}
td.g{{background:#c7eaca!important}} td.y{{background:#fff2b3!important}} td.r{{background:#f5cccc!important}}
tr.tgt td,tr.tgt th{{background:#eef0f2!important;color:var(--mut);font-style:italic;border-top:2px solid var(--line)}}
.approx{{color:#b45309}}
details{{background:#fff;border:1px solid var(--line);border-radius:10px;margin-top:12px}}
summary{{cursor:pointer;padding:12px 16px;font-weight:600;font-size:14px;color:var(--dark)}}
summary:hover{{background:var(--band)}}
.dd{{padding:0 16px 14px}}
.bar{{height:18px;background:var(--accent);border-radius:3px;display:inline-block;vertical-align:middle}}
.foot{{color:var(--mut);font-size:12px;margin-top:18px;line-height:1.6}} .foot b{{color:var(--ink)}}
.mini{{width:100%;border-collapse:collapse}} .mini td,.mini th{{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right}} .mini th:first-child,.mini td:first-child{{text-align:left}}
.benchwrap{{margin-top:14px;display:flex;gap:14px;align-items:stretch;flex-wrap:wrap}}
.benchcard{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;max-width:520px;flex:0 1 460px}}
.inscard{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;flex:1 1 380px;min-width:340px}}
.istitle{{font-weight:700;font-size:14px;color:var(--dark);margin-bottom:8px}}
.ilist{{margin:0 0 8px;padding-left:18px;font-size:13px;line-height:1.6;color:var(--ink)}}
.ilist li{{margin-bottom:5px}}
.ilist .up{{color:#15803d;font-weight:600}} .ilist .down{{color:#b91c1c;font-weight:600}}
.bctitle{{font-weight:700;font-size:14px;color:var(--dark);margin-bottom:8px}}
.bench{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
.bench th,.bench td{{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;font-size:13px}}
.bench th:first-child,.bench td:first-child{{text-align:left}}
.bench thead th{{font-size:11px;text-transform:uppercase;letter-spacing:.03em;color:var(--mut);font-weight:600}}
.bench .ittg{{color:#15803d;font-weight:700}} .bench .ittr{{color:#b91c1c;font-weight:700}}
.bcnote{{color:var(--mut);font-size:11.5px;margin-top:9px;line-height:1.5}}
.trendwrap{{margin-top:14px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.trendhead{{display:flex;align-items:center;gap:10px;margin-bottom:6px;flex-wrap:wrap}}
.trendtitle{{font-weight:700;font-size:14px;color:var(--dark)}} .trendsub{{color:var(--mut);font-size:12px}}
.trendsel{{border:1px solid var(--line);border-radius:7px;padding:5px 9px;font:inherit;font-size:13px;color:var(--ink);background:#fff;cursor:pointer}}
.trendlegend{{font-size:12px;color:var(--mut);display:flex;gap:16px;flex-wrap:wrap;margin-top:8px}}
.trendlegend span{{display:inline-flex;align-items:center;gap:5px}}
.sw{{width:12px;height:12px;border-radius:3px;display:inline-block}}
#trend_chart{{position:relative}}
#trend_chart svg{{display:block;width:100%;height:auto}}
.tdot{{cursor:default}} .tgrid{{stroke:#eef0f2;stroke-width:1}} .taxis{{fill:var(--mut);font-size:10px}}
.ttip{{position:absolute;pointer-events:none;background:#1f2937;color:#fff;border-radius:8px;padding:8px 11px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.28);display:none;z-index:10;min-width:160px;max-width:280px}}
.ttip .tt-title{{font-weight:700;margin-bottom:4px;color:#e5e7eb}}
.ttip .tt-row{{display:flex;align-items:center;gap:7px;line-height:1.55}}
.ttip .tt-row .sw{{width:9px;height:9px;border-radius:2px;flex:none}}
.ttip .tt-val{{margin-left:auto;font-variant-numeric:tabular-nums;font-weight:600;padding-left:10px}}
</style></head><body><div class=wrap>
<h1>Virtual Concierge Metrics</h1>
<div class=sub>Interactive — preset window, a specific day, or a custom date range. Data through <b id=anchor></b>.</div>

<div class=controls>
  <div class=ctl><label>Window</label><div class=presets id=presets></div></div>
  <div class=ctl><label>Or pick a day</label><input type=date id=daypick></div>
  <div class=ctl><label>Or a date range</label>
    <div class=rng><input type=date id=rstart> <span style="color:#9ca3af">to</span> <input type=date id=rend> <button class=go id=rgo>Apply</button></div>
  </div>
  <div class=ctl><label>Value mode</label>
    <label style="font-weight:400;font-size:13px;display:flex;align-items:center;gap:6px;cursor:pointer;text-transform:none;letter-spacing:0">
      <input type=checkbox id=ittToggle> Show SQS / SAS / Expert Handoff as ITT (index to target, 100 = on-target)</label>
  </div>
</div>

<div class=viewing id=viewing></div>

<div class=legend>Color vs target:
<span><i class="chip" style="background:#c7eaca"></i>&ge; target</span>
<span><i class="chip" style="background:#fff2b3"></i>95&ndash;99%</span>
<span><i class="chip" style="background:#f5cccc"></i>&lt; 95%</span>
<span style="color:#9ca3af">(AHT inverted; colored: AHT, SQS, SAS, Appt+Transfer, Assisted Start Rate)</span>
</div>

<div class=scroll><table id=tbl></table></div>

<!-- VC vs ITT Benchmarks card + Key Insights (both mirror the current selection) -->
<div class=benchwrap>
<div class=benchcard>
  <div class=bctitle id=bc_title>VC vs ITT Benchmarks</div>
  <table class=bench id=bench></table>
  <div class=bcnote>ITT Benchmark = actual ÷ target × 100 (100 = on-target). SAS target is date-aware (80 before 4/1, 75 after). Expert Handoff (concierge-restricted) has no published target.</div>
</div>
<div class=inscard>
  <div class=istitle id=ins_title>Key Insights</div>
  <ul class=ilist id=ins_list></ul>
  <div class=bcnote>Auto-generated from the selected range — recomputed on every selection (targets, prior-period deltas, marker drivers, transfer mix).</div>
</div>
</div>

<!-- Full-season trend (1/1/2026 → latest): pick any metric, daily/weekly/monthly -->
<div class=trendwrap>
  <div class=trendhead>
    <span class=trendtitle>Trend</span>
    <select id=trend_metric class=trendsel></select>
    <select id=trend_gran class=trendsel>
      <option value=daily>Daily</option>
      <option value=weekly>Weekly</option>
      <option value=monthly>Monthly</option>
    </select>
    <select id=trend_site class=trendsel></select>
    <span class=trendsub id=trend_sub></span>
  </div>
  <div id=trend_chart></div>
  <div class=trendlegend id=trend_legend></div>
</div>

<!-- Drilldowns -->
<details id=dd_transfer><summary>▸ Transfer destinations (breakdown of where transfers went)</summary><div class=dd id=dd_transfer_body></div></details>
<details id=dd_sas><summary>▸ SAS — individual sales marker scores</summary><div class=dd id=dd_sas_body></div></details>
<details id=dd_sqs><summary>▸ SQS — individual service-quality marker scores</summary><div class=dd id=dd_sqs_body></div></details>

<div class=foot>
<b>Franchise Starts</b> = concierge comp starts (same as Assisted Starts). Franchise rates are program-total only.
<b>Transfer Rate (all)</b> includes PS transfers; <b>FS Warm Transfer</b> excludes PS. ORL (Orlando) closed — hidden when the selection has no ORL data.<br>
Rates are pooled exactly from daily numerator/denominator over the selection; <b>Customers Handled</b> is an exact distinct-caller count for any range (repeat callers deduped across days). Refreshed <b id=refresh></b> &nbsp;·&nbsp; Contact: <b><USER></b> &nbsp;·&nbsp; Auto-generated daily via Superglue.
</div>

<script>
const D = {data_js};
const PT_REFRESH = {json.dumps(pt_str)};
const TGT_DIR = {{"AHT":"lo","SQS":"hi","SAS":"hi","Appt + Transfer Rate":"hi","Assisted Start Rate":"hi"}};
const COUNTS = new Set(["Customers Handled","Assisted Starts","Franchise Starts","Franchise Completes"]);
document.getElementById('anchor').textContent = D.report_date;
document.getElementById('refresh').textContent = PT_REFRESH;

// ---------- date helpers ----------
function daysInRange(start,end){{ return D.days.filter(d=> d>=start && d<=end); }}
function rangeForPreset(label){{
  const max=D.day_max, maxD=new Date(max+'T00:00:00');
  const iso=d=>d.toISOString().slice(0,10);
  if(label==='Yesterday') return [max,max];
  if(label==='Last 7 Days'){{ const s=new Date(maxD); s.setDate(s.getDate()-6); return [iso(s),max]; }}
  if(label==='Last 30 Days'){{ const s=new Date(maxD); s.setDate(s.getDate()-29); return [iso(s),max]; }}
  if(label==='MTD'){{ return [max.slice(0,8)+'01', max]; }}
  if(label==='YTD'){{ return ['2026-01-01', max]; }}                 // calendar year-to-date (Jan 1)
  if(label==='TYTD'){{ return [D.day_min, max]; }}                   // tax-year-to-date (season floor = day_min, 2025-11-15)
  return [max,max];
}}

// ---------- ITT helpers (Index-to-Target = actual/target*100; 100 = on target) ----------
// SAS target is date-aware (80 pre-2026-04-01, 75 after). Weight target by each day's SAS
// denominator so a span crossing the switch blends correctly.
function sasTargetWeighted(dates){{
  let wsum=0, dsum=0;
  dates.forEach(d=>{{ const c=(D.components[d]||{{}})['Total']; if(!c||!c.sas_den) return;
    const tgt = d < D.itt.sas_switch_date ? D.itt.sas_target_pre : D.itt.sas_target_post;
    wsum += tgt*c.sas_den; dsum += c.sas_den; }});
  return dsum>0 ? wsum/dsum : D.itt.sas_target_post;
}}
function ittTarget(metric, dates){{
  if(metric==='SQS') return D.itt.sqs_target;
  if(metric==='SAS') return sasTargetWeighted(dates);
  return null;
}}

// ---------- shared breakdown helpers (used by the trend chart AND Key Insights) ----------
// pretty label for marker / queue names (acronyms kept uppercase)
const ACR={{"Ps":"PS","Fs":"FS","Er":"ER","Ta":"TA","Cx":"CX","Diwm":"DIWM","Pyr":"PYR","Abr":"ABR","Ny":"NY","Se":"SE","Py":"PY"}};
const pretty=s=>s.replace(/^queue-prefix_/,'').replace(/_/g,' ').replace(/\\b\\w/g,c=>c.toUpperCase())
  .split(' ').map(w=>ACR[w]||w).join(' ');
// pooled marker score / destination share over a set of days. Markers + transfer destinations
// are program-total grain (their queries have no site column) — Total-only by design.
const markerVal=(fw,mk,dates)=>{{ let n=0,dn=0; dates.forEach(d=>{{ const m=(D.markers[fw][d]||{{}})[mk]; if(m){{ n+=m[0]||0; dn+=m[1]||0; }} }}); return dn>0? 100*n/dn : null; }};
const destVal=(dest,dates)=>{{ let n=0,h=0; dates.forEach(d=>{{ const t=D.transfers[d]; if(t&&t[dest]!=null) n+=t[dest]; const c=(D.components[d]||{{}})['Total']; if(c&&c.handled_cc) h+=c.handled_cc; }}); return h>0? 100*n/h : null; }};
const transferDests=()=>{{ const tot={{}}; let h=0;
  D.days.forEach(d=>{{ const t=D.transfers[d]; if(t) for(const k in t) tot[k]=(tot[k]||0)+(t[k]||0);
    const c=(D.components[d]||{{}})['Total']; if(c&&c.handled_cc) h+=c.handled_cc; }});
  return Object.keys(tot).filter(k=>k!=='null' && h>0 && tot[k]/h>=0.02).sort((a,b)=>tot[b]-tot[a]).slice(0,8); }};

// ---------- EXACT distinct Customers Handled over any date range, for one site ----------
// Unions the baked per-day phone-id sets (D.phone_sets[date][site]) so repeat callers across
// days are deduped exactly — true COUNT(DISTINCT) for ANY selection (presets AND custom ranges).
// 'Total' is the union across FH/ORL/SD (one global id space, so a customer who hits two sites
// the same day counts once). Returns null if no phone data exists for the selection.
function exactHandled(dates, site){{
  if(!D.phone_sets) return null;
  const set=new Set(); let saw=false;
  dates.forEach(d=>{{
    const day=D.phone_sets[d]; if(!day) return;
    if(site==='Total'){{ for(const s in day){{ saw=true; const a=day[s]; for(let i=0;i<a.length;i++) set.add(a[i]); }} }}
    else if(day[site]){{ saw=true; const a=day[site]; for(let i=0;i<a.length;i++) set.add(a[i]); }}
  }});
  return saw ? set.size : null;
}}

// ---------- pool main-grid metrics over a set of days, for one site ----------
function poolSite(dates, site){{
  let hcc=0,tcc=0,appt=0,fsw=0,asec=0,acc=0, sqn=0,sqd=0,san=0,sad=0, cs=0,sch=0,frc=0, tgs=0,tgc=0, hfn=0,hfd=0, anyHandled=false, n=0;
  dates.forEach(d=>{{ const c=(D.components[d]||{{}})[site]; if(!c) return; n++;
    if(c.handled_phone!=null){{ anyHandled=true; }}
    hcc+=c.handled_cc||0; tcc+=c.transfer_cc||0; appt+=c.appt_phone||0; fsw+=c.fswarm_phone||0;
    asec+=c.aht_sec_sum||0; acc+=c.aht_cc_cnt||0; sqn+=c.sqs_num||0; sqd+=c.sqs_den||0; san+=c.sas_num||0; sad+=c.sas_den||0;
    cs+=c.comp_starts||0; sch+=c.sc_handled||0; frc+=c.fr_completes||0; tgs+=c.tgt_fr_start||0; tgc+=c.tgt_fr_complete||0;
  }});
  // Expert Handoff (concierge-restricted MECE) is program-total only — pool from D.handoff
  if(site==='Total'){{ dates.forEach(d=>{{ const hh=D.handoff[d]; if(hh){{ hfn+=hh[0]||0; hfd+=hh[1]||0; }} }}); }}
  if(n===0) return null;
  const pct=(a,b)=> b>0 ? Math.round(1000*a/b)/10 : null;
  // EXACT distinct handled via phone-set union. This is BOTH the displayed "Customers Handled"
  // AND the denominator for the handled-based rates (Appt/FS Warm/Appt+Transfer), so those
  // rates are consistent with the count the user sees. Fallback to summed daily handled_phone
  // if phone_sets are unavailable (older payloads).
  let h = exactHandled(dates, site);
  if(h==null){{ h=0; let saw=false; dates.forEach(d=>{{ const c=(D.components[d]||{{}})[site]; if(c&&c.handled_phone!=null){{h+=c.handled_phone; saw=true;}} }}); if(!saw) h=null; }}
  return {{
    "Customers Handled": h,
    "AHT": acc>0 ? Math.round(10*(asec/acc)/60)/10 : null,
    "SQS": pct(sqn,sqd), "SAS": pct(san,sad),
    "Transfer Rate (all)": pct(tcc,hcc),
    "Appt Rate": pct(appt,h),
    "FS Warm Transfer Rate": pct(fsw,h),
    "Appt + Transfer Rate": pct(appt+fsw,h),
    "Assisted Starts": cs,
    "Assisted Start Rate": pct(cs,sch),
    "Franchise Starts": cs,
    "Franchise Start Rate": site==='Total'? pct(cs,tgs) : null,
    "Franchise Completes": frc,
    "Franchise Complete Rate": site==='Total'? pct(frc,tgc) : null,
    "Expert Handoff": site==='Total'? pct(hfn,hfd) : null,
  }};
}}

function fmt(v,m,approx){{
  if(v===null||v===undefined||Number.isNaN(v)) return "-";
  if(m.includes("Rate")) return (+v).toLocaleString(undefined,{{maximumFractionDigits:1}})+"%";
  if(m==="SQS"||m==="SAS"||m==="AHT") return (+v).toLocaleString(undefined,{{maximumFractionDigits:1}});
  if(COUNTS.has(m)){{ const s=Math.round(v).toLocaleString(); return (approx&&m==="Customers Handled")? s+" ≈" : s; }}
  return (+v).toLocaleString();
}}
function cls(v,m){{ if(!(m in TGT_DIR)||v==null||Number.isNaN(v)) return ""; const t=D.targets[m]; const r=TGT_DIR[m]==="hi"?v/t:(v?t/v:0); return r>=1?"g":(r>=0.95?"y":"r"); }}

// ITT-eligible metrics (have a target to index against). Expert Handoff has no official
// target in the digest, so it stays raw even in ITT mode.
const ITT_METRICS = new Set(["SQS","SAS"]);
function ittClass(idx){{ if(idx==null||Number.isNaN(idx)) return ""; return idx>=100?"g":(idx>=95?"y":"r"); }}

// ---------- main table ----------
function renderGrid(dates, multiday){{
  const ittMode = document.getElementById('ittToggle').checked;
  const tbl=document.getElementById('tbl'); tbl.replaceChildren();
  const thead=document.createElement('thead'); const hr=document.createElement('tr');
  const c0=document.createElement('th'); c0.textContent="Site"; hr.appendChild(c0);
  D.metrics.forEach(m=>{{const th=document.createElement('th'); th.textContent=(ittMode&&ITT_METRICS.has(m))?m+" (ITT)":m; hr.appendChild(th);}});
  thead.appendChild(hr); tbl.appendChild(thead);
  const tb=document.createElement('tbody');
  // Customers Handled is now EXACT for any selection (poolSite -> exactHandled via phone-set
  // union), so no preset-only override and no ≈ approximation anymore.
  D.sites.forEach(s=>{{
    const row=poolSite(dates,s)||{{}};
    if(s==='ORL'){{ const h=row['Customers Handled']; if(h===null||h===undefined||h===0) return; }}
    const tr=document.createElement('tr');
    const sh=document.createElement('th'); sh.className='site'; sh.textContent=s; tr.appendChild(sh);
    D.metrics.forEach(m=>{{
      const td=document.createElement('td'); const v=row[m];
      if(ittMode && ITT_METRICS.has(m)){{
        const tgt=ittTarget(m,dates);
        const idx=(v!=null&&tgt)? Math.round(10*v/tgt*100)/10 : null;
        td.className=ittClass(idx);
        td.textContent=(idx==null)?"-":idx.toLocaleString(undefined,{{maximumFractionDigits:1}});
      }} else {{
        td.className=cls(v,m); td.textContent=fmt(v,m,false);
      }}
      tr.appendChild(td);
    }});
    tb.appendChild(tr);
  }});
  const tr=document.createElement('tr'); tr.className='tgt';
  const th=document.createElement('th'); th.className='site'; th.textContent=ittMode?"Target (100=ITT)":"Target"; tr.appendChild(th);
  D.metrics.forEach(m=>{{const td=document.createElement('td');
    if(ittMode && ITT_METRICS.has(m)){{ td.textContent="100"; }}
    else {{ const has=m in D.targets; td.textContent=has?(m.includes("Rate")?D.targets[m]+"%":D.targets[m]):""; }}
    tr.appendChild(td);}});
  tb.appendChild(tr); tbl.appendChild(tb);
}}

// ---------- drilldowns ----------
function bar(pct){{ const b=document.createElement('span'); b.className='bar'; b.style.width=Math.max(2,Math.round(pct*1.6))+'px'; return b; }}
function renderTransfer(dates){{
  const body=document.getElementById('dd_transfer_body'); body.replaceChildren();
  const agg={{}}; let total=0;
  dates.forEach(d=>{{ const x=D.transfers[d]; if(!x) return; for(const dest in x){{ agg[dest]=(agg[dest]||0)+(x[dest]||0); total+=x[dest]||0; }} }});
  if(total===0){{ body.textContent="No transfers in the selected period."; return; }}
  const rows=Object.entries(agg).sort((a,b)=>b[1]-a[1]);
  const t=document.createElement('table'); t.className='mini';
  const hr=document.createElement('tr'); ["Destination","Transfers","% of transfers",""].forEach(h=>{{const th=document.createElement('th'); th.textContent=h; hr.appendChild(th);}}); t.appendChild(hr);
  rows.forEach(([dest,n])=>{{ const pct=Math.round(1000*n/total)/10; const tr=document.createElement('tr');
    const c1=document.createElement('td'); c1.textContent=dest; const c2=document.createElement('td'); c2.textContent=n.toLocaleString();
    const c3=document.createElement('td'); c3.textContent=pct+"%"; const c4=document.createElement('td'); c4.style.textAlign='left'; c4.appendChild(bar(pct));
    tr.append(c1,c2,c3,c4); t.appendChild(tr); }});
  const cap=document.createElement('div'); cap.style.cssText='color:#6b7280;font-size:12px;margin:6px 0'; cap.textContent="Total transfers: "+total.toLocaleString()+" (concierge inbound handled). Includes PS transfers.";
  body.append(cap,t);
}}
function renderMarkers(framework, bodyId, labels){{
  const body=document.getElementById(bodyId); body.replaceChildren();
  const dates=window.__SEL__||[]; const agg={{}};
  dates.forEach(d=>{{ const fm=(D.markers[framework]||{{}})[d]; if(!fm) return; for(const mk in fm){{ const [n,dn]=fm[mk]; if(!agg[mk]) agg[mk]=[0,0]; agg[mk][0]+=n||0; agg[mk][1]+=dn||0; }} }});
  const present=labels.filter(l=>agg[l]&&agg[l][1]>0);
  if(present.length===0){{ body.textContent="No "+framework+" marker data in the selected period."; return; }}
  const t=document.createElement('table'); t.className='mini';
  const hr=document.createElement('tr'); ["Marker","Score","Sample",""].forEach(h=>{{const th=document.createElement('th'); th.textContent=h; hr.appendChild(th);}}); t.appendChild(hr);
  // overall row
  let tn=0,td=0; present.forEach(l=>{{tn+=agg[l][0]; td+=agg[l][1];}});
  const mkLabel=s=>s.replace(/_/g,' ').replace(/\\b\\w/g,c=>c.toUpperCase());
  present.forEach(l=>{{ const [n,dn]=agg[l]; const pct=Math.round(1000*n/dn)/10; const tr=document.createElement('tr');
    const c1=document.createElement('td'); c1.textContent=mkLabel(l); const c2=document.createElement('td'); c2.textContent=pct+"%";
    const c3=document.createElement('td'); c3.textContent=dn.toLocaleString(); const c4=document.createElement('td'); c4.style.textAlign='left'; c4.appendChild(bar(pct));
    tr.append(c1,c2,c3,c4); t.appendChild(tr); }});
  const ov=document.createElement('div'); ov.style.cssText='color:#1a1a2e;font-weight:600;font-size:13px;margin:6px 0';
  ov.textContent="Overall "+framework+": "+(Math.round(1000*tn/td)/10)+"%";
  body.append(ov,t);
}}

// ---------- VC vs ITT Benchmarks card (mirrors the current Total selection) ----------
function renderBench(dates, label){{
  const t=document.getElementById('bench'); t.replaceChildren();
  document.getElementById('bc_title').textContent = "VC vs ITT Benchmarks — "+label;
  const row=poolSite(dates,'Total')||{{}};
  // exact Customers Handled if a preset is active
  const handled=row['Customers Handled'];  // already exact (poolSite -> exactHandled)
  const thead=document.createElement('thead'); const hr=document.createElement('tr');
  ["Metric","Actual","ITT Benchmark"].forEach(h=>{{const th=document.createElement('th');th.textContent=h;hr.appendChild(th);}});
  thead.appendChild(hr); t.appendChild(thead);
  const tb=document.createElement('tbody');
  const addRow=(metric,actualText,idx)=>{{
    const tr=document.createElement('tr');
    const c1=document.createElement('td'); c1.textContent=metric;
    const c2=document.createElement('td'); c2.textContent=actualText;
    const c3=document.createElement('td');
    if(idx==null){{ c3.textContent="—"; }}
    else {{ c3.textContent=idx.toLocaleString(undefined,{{maximumFractionDigits:1}}); c3.className=idx>=100?"ittg":(idx>=95?"":"ittr"); }}
    tr.append(c1,c2,c3); tb.appendChild(tr);
  }};
  // Customers Handled — no published target
  addRow("Customers Handled", handled==null?"-":Math.round(handled).toLocaleString(), null);
  // SQS / SAS — actual + ITT index
  ["SQS","SAS"].forEach(m=>{{
    const v=row[m]; const tgt=ittTarget(m,dates);
    const idx=(v!=null&&tgt)? Math.round(10*v/tgt*100)/10 : null;
    addRow(m, v==null?"-":(+v).toLocaleString(undefined,{{maximumFractionDigits:1}}), idx);
  }});
  // Expert Handoff — actual %, no published target
  const eh=row['Expert Handoff'];
  addRow("Expert Handoff", eh==null?"-":(+eh).toLocaleString(undefined,{{maximumFractionDigits:1}})+"%", null);
  t.appendChild(tb);
}}

// ---------- Key Insights: rule-based bullets recomputed over the current selection ----------
// Deterministic computations (not hand-written text): volume + busiest day, above/below
// target, biggest moves vs the prior equal-length period, SAS/SQS marker drivers, top
// transfer destination, Expert Handoff with raw counts. Program-Total view.
function renderInsights(dates, label){{
  document.getElementById('ins_title').textContent = "Key Insights — "+label;
  const ul=document.getElementById('ins_list'); ul.replaceChildren();
  const li=(parts)=>{{ const e=document.createElement('li');
    parts.forEach(p=>{{ if(typeof p==='string') e.appendChild(document.createTextNode(p)); else e.appendChild(p); }});
    ul.appendChild(e); }};
  const bold=s=>{{const b=document.createElement('b');b.textContent=s;return b;}};
  const span=(s,cls)=>{{const x=document.createElement('span');x.className=cls;x.textContent=s;return x;}};
  const f1=v=>(Math.round(v*10)/10).toLocaleString(undefined,{{maximumFractionDigits:1}});
  const sgn=v=>(v>0?"+":"")+f1(v);

  const cur=poolSite(dates,'Total');
  if(!cur){{ li(["No data in this selection."]); return; }}

  // prior window = the equal-calendar-length window immediately before the selection;
  // if it has no data days (e.g. season start), fall back to the last N data days before.
  const MS=86400000;
  const d0=new Date(dates[0]+'T00:00:00'), d1=new Date(dates[dates.length-1]+'T00:00:00');
  const nCal=Math.round((d1-d0)/MS)+1;
  const iso=d=>d.toISOString().slice(0,10);
  let prevDates=D.days.filter(x=> x>=iso(new Date(d0.getTime()-MS*nCal)) && x<=iso(new Date(d0.getTime()-MS)));
  if(prevDates.length===0) prevDates=D.days.filter(x=>x<dates[0]).slice(-dates.length);
  const prev=prevDates.length? poolSite(prevDates,'Total') : null;
  const prevLab=prevDates.length? (prevDates[0].slice(5)+"–"+prevDates[prevDates.length-1].slice(5)) : null;

  // 1) volume: exact handled + busiest day in the selection
  if(cur['Customers Handled']!=null){{
    let bd=null,bv=-1;
    dates.forEach(d=>{{ const c=(D.components[d]||{{}})['Total']; if(c&&c.handled_phone!=null&&c.handled_phone>bv){{bv=c.handled_phone;bd=d;}} }});
    const parts=[bold(Math.round(cur['Customers Handled']).toLocaleString())," customers handled (exact, repeat callers deduped)"];
    if(bd&&dates.length>1) parts.push("; busiest day "+new Date(bd+'T00:00:00').toLocaleDateString(undefined,{{weekday:'short'}})+" "+bd.slice(5)+" ("+Math.round(bv).toLocaleString()+")");
    parts.push("."); li(parts);
  }}

  // 2) target performance (date-aware SAS target; AHT lower-is-better)
  const sasT=sasTargetWeighted(dates);
  const tgtRows=[["SQS",cur.SQS,D.itt.sqs_target,"pts","hi"],["SAS",cur.SAS,sasT,"pts","hi"],
                 ["AHT",cur.AHT,D.targets["AHT"],"min","lo"],
                 ["Appt + Transfer Rate",cur["Appt + Transfer Rate"],D.targets["Appt + Transfer Rate"],"pp","hi"],
                 ["Assisted Start Rate",cur["Assisted Start Rate"],D.targets["Assisted Start Rate"],"pp","hi"]];
  const above=[],below=[];
  tgtRows.forEach(r=>{{ const m=r[0],v=r[1],tg=r[2],u=r[3],dir=r[4]; if(v==null||tg==null) return;
    const diff=dir==="hi"? v-tg : tg-v; (diff>=0?above:below).push({{m:m,v:v,tg:tg,diff:diff,u:u}}); }});
  if(above.length){{ const p=["Above target: "];
    above.sort((a,b)=>b.diff-a.diff).forEach((r,i)=>{{ if(i)p.push("; ");
      p.push(bold(r.m)," "+f1(r.v)+" (",span("+"+f1(r.diff)+" "+r.u,"up")," vs "+f1(r.tg)+")"); }});
    p.push("."); li(p); }}
  if(below.length){{ const p=["Below target: "];
    below.sort((a,b)=>a.diff-b.diff).forEach((r,i)=>{{ if(i)p.push("; ");
      p.push(bold(r.m)," "+f1(r.v)+" (",span(f1(r.diff)+" "+r.u,"down")," vs "+f1(r.tg)+")"); }});
    p.push("."); li(p); }}

  // 3) biggest moves vs the prior period (threshold 0.5 to skip noise)
  if(prev){{
    const movers=[];
    [["SQS","pts"],["SAS","pts"],["Expert Handoff","pp"],["Transfer Rate (all)","pp"],["Appt Rate","pp"],["AHT","min"]]
      .forEach(r=>{{ const m=r[0],u=r[1]; const a=cur[m],b=prev[m];
        if(a!=null&&b!=null){{ const dd=a-b; if(Math.abs(dd)>=0.5) movers.push({{m:m,d:dd,u:u}}); }} }});
    if(movers.length){{
      movers.sort((a,b)=>Math.abs(b.d)-Math.abs(a.d));
      const p=["vs prior period ("+prevLab+"): "];
      movers.slice(0,3).forEach((r,i)=>{{ if(i)p.push(", ");
        const good=(r.m==="AHT")? r.d<0 : r.d>0;  // for AHT lower is better
        p.push(bold(r.m)," ",span(sgn(r.d)+" "+r.u, good?"up":"down")); }});
      p.push("."); li(p);
    }} else li(["vs prior period ("+prevLab+"): all key metrics steady (moves under 0.5)."]);
  }}

  // 4+5) SAS / SQS marker drivers: weakest marker + biggest decline/gain vs prior
  [["SAS",D.sas_markers],["SQS",D.sqs_markers]].forEach(fwrow=>{{
    const fw=fwrow[0], mks=fwrow[1];
    if(cur[fw]==null||!D.markers[fw]) return;
    const rowsv=mks.map(mk=>({{mk:mk, v:markerVal(fw,mk,dates), p:(prev&&prevDates.length)? markerVal(fw,mk,prevDates):null}})).filter(r=>r.v!=null);
    if(!rowsv.length) return;
    const weakest=rowsv.reduce((a,b)=>a.v<=b.v?a:b);
    const p=[fw+" markers: weakest ",bold(pretty(weakest.mk))," ("+f1(weakest.v)+")"];
    const wd=rowsv.filter(r=>r.p!=null).map(r=>({{mk:r.mk,v:r.v,d:r.v-r.p}}));
    if(wd.length){{
      const neg=wd.reduce((a,b)=>a.d<=b.d?a:b), pos=wd.reduce((a,b)=>a.d>=b.d?a:b);
      if(neg.d<=-1) p.push("; biggest decline ",bold(pretty(neg.mk))," ",span(sgn(neg.d),"down"));
      if(pos.d>=1)  p.push("; biggest gain ",bold(pretty(pos.mk))," ",span(sgn(pos.d),"up"));
    }}
    p.push("."); li(p);
  }});

  // 6) transfer mix: top destination by pooled volume over the selection
  const dt2={{}}; let hcc=0,tcc=0;
  dates.forEach(d=>{{ const t2=D.transfers[d]; if(t2) for(const k in t2){{ if(k!=='null') dt2[k]=(dt2[k]||0)+(t2[k]||0); }}
    const c=(D.components[d]||{{}})['Total']; if(c){{ hcc+=c.handled_cc||0; tcc+=c.transfer_cc||0; }} }});
  const dkeys=Object.keys(dt2);
  if(dkeys.length&&hcc>0&&tcc>0){{
    const top=dkeys.reduce((a,b)=>dt2[a]>=dt2[b]?a:b);
    li(["Top transfer destination: ",bold(pretty(top))," — "+f1(100*dt2[top]/hcc)+"% of handled ("+f1(100*dt2[top]/tcc)+"% of all transfers)."]);
  }}

  // 7) Expert Handoff with raw counts
  let hn=0,hd2=0; dates.forEach(d=>{{ const h=D.handoff[d]; if(h){{hn+=h[0]||0;hd2+=h[1]||0;}} }});
  if(hd2>0) li(["Expert Handoff: ",bold(f1(100*hn/hd2)+"%")," of not-started callers handed off ("+Math.round(hn).toLocaleString()+" of "+Math.round(hd2).toLocaleString()+")."]);
}}

// ---------- Full-season trend: any metric, daily/weekly/monthly, inline SVG ----------
// bucketValue pools the SAME way poolSite does, so a bucket's value == the grid value for
// that date range. Returns the metric's value over `dates` for `site`, or null.
function bucketValue(metric, dates, site){{
  const row = poolSite(dates, site);
  return row ? row[metric] : null;
}}
// Group the full season's days into buckets keyed by daily / ISO-week / month.
function bucketsFor(gran, site){{
  const days = D.days.filter(d => (D.components[d]||{{}})[site] || (site==='Total'));
  const all = D.days.slice();  // already sorted, full season from day_min
  const groups = [];  // each: label, key, dates[]
  if(gran==='daily'){{
    all.forEach(d => groups.push({{label:d.slice(5), key:d, dates:[d]}}));
  }} else if(gran==='monthly'){{
    const m = {{}};
    all.forEach(d => {{ const k=d.slice(0,7); (m[k]=m[k]||[]).push(d); }});
    Object.keys(m).sort().forEach(k => groups.push({{label:k, key:k, dates:m[k]}}));
  }} else {{ // weekly — bucket by the Monday of each ISO week
    const m = {{}};
    all.forEach(d => {{
      const dt=new Date(d+'T00:00:00'); const dow=(dt.getDay()+6)%7;  // Mon=0
      const mon=new Date(dt); mon.setDate(dt.getDate()-dow);
      const k=mon.toISOString().slice(0,10); (m[k]=m[k]||[]).push(d);
    }});
    Object.keys(m).sort().forEach(k => groups.push({{label:k.slice(5), key:k, dates:m[k]}}));
  }}
  return groups;
}}
// metric metadata: is it a 0–100 score/rate (target-able) or a count? + format
function isPctMetric(m){{ return m.includes("Rate") || m==="SQS" || m==="SAS" || m==="Expert Handoff"; }}
function renderTrend(){{
  const metric = document.getElementById('trend_metric').value;
  const gran   = document.getElementById('trend_gran').value;
  const site   = document.getElementById('trend_site').value || 'Total';
  const host=document.getElementById('trend_chart'); host.replaceChildren();
  const groups = bucketsFor(gran, site);
  const pct = isPctMetric(metric);
  const sfx = (metric.includes('Rate')||metric==='Expert Handoff')?'%':'';
  const fmtVal=v=> v==null? '-' : (pct ? (Math.round(v*10)/10).toLocaleString(undefined,{{maximumFractionDigits:1}})+sfx
                                       : Math.round(v).toLocaleString());

  // assemble series: Total (solid) + dashed breakdown lines, mirroring Aili's vc-dashboard
  // trend construction (Total solid 2.5px + per-marker dashed 1.5px, nulls break the line)
  const TOTC="#4f46e5";
  const PAL=["#10b981","#f59e0b","#3b82f6","#ef4444","#8b5cf6","#ec4899","#14b8a6","#f97316","#84cc16","#06b6d4"];
  const totVals=groups.map(g=>{{ const v=bucketValue(metric,g.dates,site); return (v==null||Number.isNaN(v))?null:v; }});
  const S=[];
  const wantBreak=(metric==='SAS'||metric==='SQS'||metric==='Transfer Rate (all)');
  if(site==='Total' && metric==='SAS'){{
    S.push({{name:"Total SAS",color:TOTC,dashed:false,vals:totVals}});
    D.sas_markers.forEach((mk,i)=>S.push({{name:pretty(mk),color:PAL[i%PAL.length],dashed:true,vals:groups.map(g=>markerVal('SAS',mk,g.dates))}}));
  }} else if(site==='Total' && metric==='SQS'){{
    S.push({{name:"Total SQS",color:TOTC,dashed:false,vals:totVals}});
    D.sqs_markers.forEach((mk,i)=>S.push({{name:pretty(mk),color:PAL[i%PAL.length],dashed:true,vals:groups.map(g=>markerVal('SQS',mk,g.dates))}}));
  }} else if(site==='Total' && metric==='Transfer Rate (all)'){{
    S.push({{name:"Total Transfer Rate",color:TOTC,dashed:false,vals:totVals}});
    transferDests().forEach((ds,i)=>S.push({{name:pretty(ds),color:PAL[i%PAL.length],dashed:true,vals:groups.map(g=>destVal(ds,g.dates))}}));
  }} else {{
    S.push({{name:metric,color:TOTC,dashed:false,vals:totVals}});
  }}

  const nz=totVals.filter(v=>v!=null).length;
  document.getElementById('trend_sub').textContent =
    `${{site}} · ${{metric}} · ${{gran}} · ${{D.day_min}} → ${{D.day_max}} (${{nz}} ${{gran==='daily'?'days':gran==='weekly'?'weeks':'months'}})`
    + ((wantBreak && site!=='Total') ? " · breakdown lines shown for Total" : "");

  // legend: one entry per series (+ target refs for SQS/SAS)
  const lg=document.getElementById('trend_legend'); lg.replaceChildren();
  const addLeg=(color,label,line)=>{{ const sp=document.createElement('span'); const i=document.createElement('i'); i.className='sw';
    i.style.background=color; if(line){{i.style.height='2px';i.style.width='14px';i.style.borderRadius='0';}} sp.append(i,document.createTextNode(label)); lg.appendChild(sp); }};
  S.forEach(s=>addLeg(s.color, s.name, s.dashed));
  let sqsT=null, sasT=null;
  if(metric==='SQS') sqsT=D.itt.sqs_target;
  if(metric==='SAS') sasT=sasTargetWeighted(D.days);
  if(sqsT!=null) addLeg("#cbd5e1","target "+sqsT,true);
  if(sasT!=null) addLeg("#cbd5e1","target "+(Math.round(sasT*10)/10)+" (date-aware)",true);

  if(nz===0){{ const e=document.createElement('div'); e.style.cssText='color:#9ca3af;font-size:13px;padding:18px'; e.textContent="No data for "+metric+" at "+site+"."; host.appendChild(e); return; }}

  const SVGNS="http://www.w3.org/2000/svg";
  const W=1000, H=280, PADL=46, PADR=16, PADT=14, PADB=30;
  // y-domain: 0–100 for pct metrics (stable, comparable); data-driven for counts
  let ymin=0, ymax=100;
  if(!pct){{ const mx=Math.max(...totVals.filter(v=>v!=null)); ymax = mx<=0?1:mx*1.1; }}
  const xN=groups.length;
  const xstep=(W-PADL-PADR)/Math.max(1,xN-1);
  const x=i=> xN<=1 ? (PADL+(W-PADL-PADR)/2) : PADL + i*xstep;
  const y=v=> PADT + (ymax-v)/(ymax-ymin)*(H-PADT-PADB);
  const mk=(tag,attrs)=>{{const e=document.createElementNS(SVGNS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);return e;}};
  const svg=document.createElementNS(SVGNS,"svg"); svg.setAttribute("viewBox",`0 0 ${{W}} ${{H}}`);
  svg.setAttribute("role","img"); svg.setAttribute("aria-label",`${{gran}} trend of ${{metric}} for ${{site}}`);
  // gridlines + y labels (5 ticks)
  const fmtY=v=> pct ? (''+Math.round(v)) : (v>=1000? (Math.round(v/100)/10)+'k' : ''+Math.round(v));
  for(let t=0;t<=4;t++){{ const gv=ymin+(ymax-ymin)*t/4;
    svg.appendChild(mk("line",{{class:"tgrid",x1:PADL,x2:W-PADR,y1:y(gv),y2:y(gv)}}));
    const tx=mk("text",{{class:"taxis",x:PADL-6,y:y(gv)+3,"text-anchor":"end"}}); tx.textContent=fmtY(gv); svg.appendChild(tx);
  }}
  // target reference lines
  if(sqsT!=null) svg.appendChild(mk("line",{{x1:PADL,x2:W-PADR,y1:y(sqsT),y2:y(sqsT),stroke:"#cbd5e1","stroke-width":1.5}}));
  if(sasT!=null) svg.appendChild(mk("line",{{x1:PADL,x2:W-PADR,y1:y(sasT),y2:y(sasT),stroke:"#cbd5e1","stroke-width":1.5,"stroke-dasharray":"4 3"}}));
  // x labels: thin out to ~10 max
  const lstep=Math.max(1, Math.ceil(xN/10));
  groups.forEach((g,i)=>{{ if(i%lstep===0 || i===xN-1){{ const tx=mk("text",{{class:"taxis",x:x(i),y:H-9,"text-anchor":"middle"}}); tx.textContent=g.label; svg.appendChild(tx); }} }});
  // polyline segments per series — a null bucket breaks the line (Aili's spanGaps:false)
  const showDots = xN<=62;
  S.forEach(s=>{{
    let run=[];
    const flush=()=>{{ if(run.length>1) svg.appendChild(mk("polyline",{{fill:"none",stroke:s.color,
        "stroke-width":s.dashed?1.5:2.5,"stroke-linejoin":"round","stroke-dasharray":s.dashed?"5 4":"none",
        points:run.map(pt=>`${{x(pt[0])}},${{y(pt[1])}}`).join(" ")}}));
      run=[]; }};
    s.vals.forEach((v,i)=>{{ if(v==null){{ flush(); }} else run.push([i,v]); }});
    flush();
    if(showDots || !s.dashed){{
      s.vals.forEach((v,i)=>{{ if(v==null) return;
        svg.appendChild(mk("circle",{{class:"tdot",cx:x(i),cy:y(v),r:showDots?(s.dashed?2.5:3):1.8,fill:s.color}})); }});
    }}
  }});
  // hover: vertical guide + index-mode tooltip showing EVERY series value at the hovered
  // bucket (mirrors Aili's Chart.js tooltip mode:'index', intersect:false)
  const guide=mk("line",{{x1:0,x2:0,y1:PADT,y2:H-PADB,stroke:"#9ca3af","stroke-width":1,"stroke-dasharray":"3 3",visibility:"hidden"}});
  svg.appendChild(guide);
  const tip=document.createElement('div'); tip.className='ttip'; host.appendChild(tip);
  svg.addEventListener('mousemove', e=>{{
    const r=svg.getBoundingClientRect(); if(r.width===0) return;
    const vx=(e.clientX-r.left)*W/r.width;
    let i=Math.round((vx-PADL)/xstep); i=Math.max(0,Math.min(xN-1,i));
    guide.setAttribute("x1",x(i)); guide.setAttribute("x2",x(i)); guide.setAttribute("visibility","visible");
    tip.replaceChildren();
    const tt=document.createElement('div'); tt.className='tt-title';
    tt.textContent=(gran==='weekly'?"wk of ":"")+groups[i].key; tip.appendChild(tt);
    S.forEach(s=>{{ const v=s.vals[i]; if(v==null) return;
      const row=document.createElement('div'); row.className='tt-row';
      const sw=document.createElement('i'); sw.className='sw'; sw.style.background=s.color;
      const nm=document.createElement('span'); nm.textContent=s.name;
      const vv=document.createElement('span'); vv.className='tt-val'; vv.textContent=fmtVal(v);
      row.append(sw,nm,vv); tip.appendChild(row); }});
    const hostR=host.getBoundingClientRect();
    const px=x(i)*r.width/W + (r.left-hostR.left);
    tip.style.display='block';
    const tw=tip.offsetWidth||170;
    tip.style.left=(px+14+tw>hostR.width ? Math.max(0,px-tw-14) : px+14)+'px';
    tip.style.top=Math.max(0,Math.min(hostR.height-40, e.clientY-hostR.top+12))+'px';
  }});
  svg.addEventListener('mouseleave', ()=>{{ guide.setAttribute("visibility","hidden"); tip.style.display='none'; }});
  host.appendChild(svg);
}}

// ---------- selection driver ----------
function select(label, dates, multiday){{
  window.__SEL__=dates; window.__MULTI__=multiday;
  // __PRESET__ = the preset name when the label matches a known preset (enables exact
  // server-precomputed Customers Handled); null for single-day / custom-range selections.
  window.__PRESET__ = (D.presets && D.presets.indexOf(label) !== -1) ? label : null;
  renderGrid(dates, multiday);
  renderBench(dates, label);
  renderInsights(dates, label);
  // NOTE: the trend chart is full-season + independent of this selection (it has its own
  // metric/granularity/site controls), so it is NOT re-rendered on grid selection changes.
  renderTransfer(dates);
  if(document.getElementById('dd_sas').open) renderMarkers('SAS','dd_sas_body',D.sas_markers);
  if(document.getElementById('dd_sqs').open) renderMarkers('SQS','dd_sqs_body',D.sqs_markers);
  const vw=document.getElementById('viewing'); vw.replaceChildren();
  const b=document.createElement('b'); b.textContent=label; vw.appendChild(document.createTextNode("Showing: ")); vw.appendChild(b);
  if(multiday) vw.appendChild(document.createTextNode(" ("+dates.length+" days: "+dates[0]+" → "+dates[dates.length-1]+")"));
}}
// ITT toggle: re-render the grid for the current selection
document.getElementById('ittToggle').addEventListener('change',()=>{{ if(window.__SEL__) renderGrid(window.__SEL__, window.__MULTI__); }});
// lazy-render markers when a panel is first opened
document.getElementById('dd_sas').addEventListener('toggle',e=>{{ if(e.target.open) renderMarkers('SAS','dd_sas_body',D.sas_markers); }});
document.getElementById('dd_sqs').addEventListener('toggle',e=>{{ if(e.target.open) renderMarkers('SQS','dd_sqs_body',D.sqs_markers); }});

// presets
const pc=document.getElementById('presets');
D.presets.forEach((p,i)=>{{ const b=document.createElement('button'); b.textContent=p; b.dataset.k=p;
  if(i===0) b.classList.add('active');
  b.onclick=()=>{{ document.querySelectorAll('.presets button').forEach(x=>x.classList.remove('active')); b.classList.add('active');
    document.getElementById('daypick').value=""; document.getElementById('rstart').value=""; document.getElementById('rend').value="";
    const [s,e]=rangeForPreset(p); select(p, daysInRange(s,e), p!=='Yesterday'); }};
  pc.appendChild(b); }});
// single day
const dp=document.getElementById('daypick'); dp.min=D.day_min; dp.max=D.day_max;
dp.onchange=()=>{{ if(!dp.value) return; document.querySelectorAll('.presets button').forEach(x=>x.classList.remove('active'));
  document.getElementById('rstart').value=""; document.getElementById('rend').value="";
  if(D.components[dp.value]) select(dp.value,[dp.value],false);
  else {{ document.getElementById('tbl').replaceChildren(); const vw=document.getElementById('viewing'); vw.replaceChildren(); const b=document.createElement('b'); b.textContent=dp.value; vw.appendChild(document.createTextNode("No data for ")); vw.appendChild(b); }} }};
// range
const rs=document.getElementById('rstart'), re=document.getElementById('rend');
rs.min=re.min=D.day_min; rs.max=re.max=D.day_max;
document.getElementById('rgo').onclick=()=>{{
  if(!rs.value||!re.value) return; let a=rs.value,b=re.value; if(a>b){{[a,b]=[b,a];}}
  document.querySelectorAll('.presets button').forEach(x=>x.classList.remove('active')); dp.value="";
  const dates=daysInRange(a,b); if(dates.length===0){{ document.getElementById('viewing').textContent="No data in that range."; return; }}
  select(a+" → "+b, dates, dates.length>1);
}};
// ----- trend controls (full-season, independent of the grid selection) -----
(function(){{
  const ms=document.getElementById('trend_metric');
  // metric dropdown = every grid metric; default to SQS
  D.metrics.forEach(m=>{{ const o=document.createElement('option'); o.value=m; o.textContent=m; if(m==='SQS') o.selected=true; ms.appendChild(o); }});
  const ss=document.getElementById('trend_site');
  D.sites.forEach(s=>{{ const o=document.createElement('option'); o.value=s; o.textContent=s; ss.appendChild(o); }});  // Total default (first)
  ['trend_metric','trend_gran','trend_site'].forEach(id=>document.getElementById(id).addEventListener('change', renderTrend));
}})();

// initial: render the grid (Yesterday) and the trend (full season, SQS daily)
(function(){{ const [s,e]=rangeForPreset('Yesterday'); select('Yesterday', daysInRange(s,e), false); renderTrend(); }})();
</script>
</div></body></html>"""


if GITHUB_PAT:
    data_bytes = json.dumps(dpayload, indent=2).encode()
    html_bytes = render_interactive(dpayload).encode()
    # The hub's "Data as of" card line is parsed from this tag (first 200KB only),
    # so guarantee it survives any future renderer swap.
    if b'name="data-refreshed"' not in html_bytes[:2000]:
        html_bytes = html_bytes.replace(
            b"<head>", b'<head><meta name="data-refreshed" content="' + report_date.encode() + b'">', 1)
    gh_put(DATA_PATH, data_bytes, f"Virtual Concierge Metrics data — {report_date}")
    gh_put(HTML_PATH, html_bytes, f"Virtual Concierge Metrics dashboard — {report_date}")
    print(f"Pushed interactive dashboard + data to GitHub Pages: "
          f"<REDACTED_INTERNAL_URL>'/',1)[0]}/")
    # Mirror the same bytes to the team hub — never blocks the sheet publish below.
    try:
        hub_mirror(html_bytes, data_bytes)
    except Exception as e:
        print(f"Hub mirror FAILED (playground + sheet publishes unaffected): {e}")
else:
    print("No GITHUB_PAT — skipping GitHub Pages publish.")


# COMMAND ----------

# ---- Step 4b: publish Google Sheet dated tab (optional; needs service account) ----
if GSHEET_SA_JSON:
    import gspread
    from google.oauth2.service_account import Credentials
    sa_info = json.loads(base64.b64decode(GSHEET_SA_JSON))
    creds = Credentials.from_service_account_info(
        sa_info, scopes=["https://www.googleapis.com/auth/spreadsheets",
                          "https://www.googleapis.com/auth/drive"])
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(SHEET_ID)

    # tab name = M/D/YYYY of report_date, matching the sheet's convention
    y, m, d = report_date.split("-")
    tab_name = f"{int(m)}/{int(d)}/{y}"
    try:
        ws = sh.worksheet(tab_name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=tab_name, rows=48, cols=len(METRICS) + 2)

    COUNT_METRICS = {"Customers Handled", "Assisted Starts", "Franchise Starts", "Franchise Completes"}

    def cell(v, metric):
        # None/NaN -> "-"; counts -> int; rates -> "x%"; else plain number. Avoids writing "nan".
        if v is None or (isinstance(v, float) and v != v):
            return "-"
        if "Rate" in metric:
            return f"{v:g}%"
        if metric in COUNT_METRICS:
            return int(round(v))
        return v  # AHT / SQS / SAS as numbers

    # Build the Inbound block (Yesterday / Last 7 / YTD): header + per-window site rows + targets.
    # ORL is hidden in Yesterday/7d (closed) via sites_for(). Target row is keyed BY METRIC NAME
    # so it aligns to every column. Returns (rows, site_list) so formatting can reuse the layout.
    def block(window, anchor_label):
        win_sites = sites_for(window)
        rows = [[anchor_label, ""],
                ["Inbound Metrics"] + METRICS]
        for s in win_sites:
            g = grid[window][s]
            rows.append([s] + [cell(g.get(mn), mn) for mn in METRICS])
        tgt = payload["targets"]
        trow = ["Metrics Targets"] + [
            (f"{tgt[mn]:g}%" if (mn in tgt and "Rate" in mn) else (tgt[mn] if mn in tgt else ""))
            for mn in METRICS
        ]
        rows.append(trow)
        return rows, win_sites

    # Assemble, tracking each block's starting row (0-based) so formatting matches exactly.
    out = [["Concierge Metrics Overview"]]
    block_layout = []  # (window, label_row, site_list)
    for wname in WINDOWS:
        rows, win_sites = block(wname, wname)
        block_layout.append((wname, len(out), win_sites))  # label row = current length
        out += rows
        if wname != WINDOWS[-1]:
            out += [[]]  # blank separator between blocks
    ws.update(range_name="A1", values=out)
    print(f"Wrote Google Sheet tab: {tab_name} ({len(out)} rows x {len(METRICS)+1} cols)")

    # ---- Apply formatting (color-code vs target + headers/zebra/borders) ----
    # Matches the dashboard + the original sheet. Computed against THIS tab's sheetId (ws.id).
    sid = ws.id
    TGT_DIR = {"AHT": "lo", "SQS": "hi", "SAS": "hi",
               "Appt + Transfer Rate": "hi", "Assisted Start Rate": "hi"}
    GREEN = {"red": 0.78, "green": 0.92, "blue": 0.79}
    YELLOW = {"red": 1.0, "green": 0.95, "blue": 0.70}
    RED = {"red": 0.96, "green": 0.80, "blue": 0.80}
    DARK = {"red": 0.17, "green": 0.24, "blue": 0.31}
    BLUE = {"red": 0.15, "green": 0.39, "blue": 0.92}
    BAND = {"red": 0.95, "green": 0.96, "blue": 0.98}
    GREY = {"red": 0.93, "green": 0.93, "blue": 0.93}
    WHITE = {"red": 1, "green": 1, "blue": 1}
    MUT = {"red": 0.4, "green": 0.4, "blue": 0.45}

    def color_for(metric, v):
        if metric not in TGT_DIR or v is None or (isinstance(v, float) and v != v):
            return None
        t = payload["targets"][metric]
        ratio = (v / t) if TGT_DIR[metric] == "hi" else (t / v if v else 0)
        return GREEN if ratio >= 1.0 else (YELLOW if ratio >= 0.95 else RED)

    def rng(r0, r1, c0, c1):
        return {"sheetId": sid, "startRowIndex": r0, "endRowIndex": r1,
                "startColumnIndex": c0, "endColumnIndex": c1}

    def fmt_req(r0, r1, c0, c1, bg=None, bold=None, italic=None, fg=None, align=None, fontsize=None):
        cf = {}; tf = {}; fields = []
        if bg is not None: cf["backgroundColor"] = bg; fields.append("userEnteredFormat.backgroundColor")
        if bold is not None: tf["bold"] = bold
        if italic is not None: tf["italic"] = italic
        if fg is not None: tf["foregroundColor"] = fg
        if fontsize is not None: tf["fontSize"] = fontsize
        if tf: cf["textFormat"] = tf; fields.append("userEnteredFormat.textFormat")
        if align is not None: cf["horizontalAlignment"] = align; fields.append("userEnteredFormat.horizontalAlignment")
        return {"repeatCell": {"range": rng(r0, r1, c0, c1), "cell": {"userEnteredFormat": cf},
                               "fields": ",".join(fields)}}

    NC = len(METRICS) + 1  # total columns (label + metrics)
    reqs = [
        fmt_req(0, 1, 0, NC, bg=DARK, bold=True, fg=WHITE, fontsize=13),  # title
    ]
    # Use block_layout (computed above): each block's label row + its per-window site list,
    # so formatting tracks the variable number of site rows (ORL hidden in Yesterday/7d).
    for wname, lr, win_sites in block_layout:
        hdr = lr + 1; s0 = lr + 2; tr = s0 + len(win_sites)
        reqs.append(fmt_req(lr, lr + 1, 0, NC, bg=BLUE, bold=True, fg=WHITE))          # window label
        reqs.append(fmt_req(hdr, hdr + 1, 0, NC, bg=DARK, bold=True, fg=WHITE, align="CENTER"))  # header
        for i, site in enumerate(win_sites):
            r = s0 + i
            if i % 2 == 1:
                reqs.append(fmt_req(r, r + 1, 0, NC, bg=BAND))
            reqs.append(fmt_req(r, r + 1, 0, 1, bold=True))                  # site name
            reqs.append(fmt_req(r, r + 1, 1, NC, align="CENTER"))            # center values
            for ci, metric in enumerate(METRICS):
                col = color_for(metric, grid[wname][site].get(metric))
                if col:
                    reqs.append(fmt_req(r, r + 1, 1 + ci, 2 + ci, bg=col, align="CENTER"))
        reqs.append(fmt_req(tr, tr + 1, 0, NC, bg=GREY, italic=True, fg=MUT, align="CENTER"))  # targets
        reqs.append(fmt_req(tr, tr + 1, 0, 1, bold=True, italic=True))
    # freeze first column + column widths
    reqs.append({"updateSheetProperties": {"properties": {"sheetId": sid,
                 "gridProperties": {"frozenColumnCount": 1}}, "fields": "gridProperties.frozenColumnCount"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS",
                 "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 150}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS",
                 "startIndex": 1, "endIndex": NC}, "properties": {"pixelSize": 95}, "fields": "pixelSize"}})
    sh.batch_update({"requests": reqs})
    print(f"Formatted tab {tab_name}: {len(reqs)} requests")
else:
    print("No GSHEET_SA_JSON — skipping Google Sheet publish.")

# COMMAND ----------
print("Done.")
