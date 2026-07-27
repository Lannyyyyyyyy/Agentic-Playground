-- =====================================================================
-- Virtual Concierge Metrics — Daily KPI Book (long-format output table)
-- =====================================================================
-- Reproduces the "Virtual Concierge Metrics" Google Sheet Inbound block:
--   metrics x sites (Total/FH/ORL/SD) x windows (Yesterday / Last-7d / YTD)
--
-- Output: ONE tidy long table — one row per (window x site x metric).
-- Designed for a daily Superglue job. Pivot downstream for the Sheet/HTML.
--
-- Validated 2026-06-09 against the 6/8 tab (FH = Total that day):
--   Handled 217 | AHT 9.3 | Transfer(all) 45.3% (~45.1) | Appt 19.4% |
--   FS Warm Transfer 7.8% | Appt+Transfer 27.2% | SQS 94.3 | SAS 61.3
--   Assisted Starts (FH) 13 | Franchise Complete 7d ITT 175.0 (STO)
--
-- SOURCES
--   <REDACTED_TABLE>           -- call funnel (per leg)
--   <REDACTED_TABLE> -- SQS/SAS/Assisted Starts/Franchise (by concierge_location)
--   <REDACTED_TABLE>              -- franchise targets (program-total) for ITT rates
--
-- SITE MAPPING (normalized to FH/ORL/SD)
--   <REDACTED_TABLE>:      'FH/Orlando/SD/Promoted Concierge'
--   scorecard.concierge_location:  'Farmington Hills' | 'Orlando' | 'San Diego'
--   Total = all concierge rows (LIKE '%concierge%' — excludes blank + TPA)
--
-- KEY DEFINITIONS (see ae-concierge-agent KG: virtual-concierge-metrics-book.md)
--   Transfer Rate (all): ANY transferred_flg=1 / handled, cc_id grain — INCLUDES PS transfers
--   FS Warm Transfer Rate: transferred_to_queue LIKE '%conc_warmtransfer%' / handled — EXCLUDES PS
--   Appt Rate: appointment_booked_ind=1 / handled, phone grain
--   Assisted Starts: scorecard concierge_comp_starts (= comp/assisted starts, <REDACTED> <REDACTED>)
--
-- FRANCHISE NOTE (decided 2026-06-09 w/ <USER>):
--   Franchise Starts    = concierge_comp_starts (scorecard) — PROVEN == sheet by site
--                         (FH 18,175 / ORL 16,512 / SD 586 / Total 35,279). Same metric as
--                         "Assisted Starts" — the sheet uses comp-starts for both columns.
--   Franchise Completes = scorecard franchise_completes (by site). Total (33,420) ties to the
--                         sheet (33,416); per-site uses scorecard's stricter attribution
--                         (FH 16,840) which differs from the sheet's FH 19,349 — documented,
--                         chosen for clean site split. Revisit if author confirms a different def.
--   Franchise Rates (ITT) = SUM(actual)/SUM(daily target). ae_concierge_target is program-total
--                         (no site), so franchise rates are TOTAL-ONLY. Site rows show counts only.
-- =====================================================================

DROP TABLE IF EXISTS <REDACTED_TABLE>;
CREATE TABLE <REDACTED_TABLE> USING PARQUET AS (

WITH
params AS (
  SELECT
    DATE_SUB(CURRENT_DATE(), 1) AS yday,
    DATE_SUB(CURRENT_DATE(), 7) AS d7_start,
    DATE '2026-01-01'           AS ytd_start,      -- calendar YTD (Jan 1) — legacy window
    DATE '2025-11-15'           AS season_floor    -- TY26 concierge season open — TYTD window + daily-series floor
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

-- Inspect Yesterday/Total:
-- SELECT metric_name, metric_value FROM <REDACTED_TABLE>
-- WHERE window_label='Yesterday' AND site='Total' ORDER BY metric_name;
