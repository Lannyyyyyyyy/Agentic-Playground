---
type: sql-pattern
status: current
last_updated: 2026-07-07T21:04:35Z
links:
  - "[[ae-concierge-master-lh]]"
  - "[[ae-concierge-sto]]"
  - "[[ae-concierge-mece]]"
  - "[[handled-customers]]"
  - "[[handled-customer-itt]]"
  - "[[handle-rate]]"
  - "[[aht]]"
---

# Daily KPI Digest — SQL Pattern

The queries that power the daily KPI digest. Funnel queries use a 7-day window ending yesterday; ITT comes exclusively from Query B (STO + targets).

## Query A: Call Funnel (from master_lh)

```sql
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
  FROM aht_base GROUP BY 1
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
        THEN cc_id
    END) AS offered_cc_id,
    COUNT(DISTINCT CASE
        WHEN offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND'
         AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
        THEN cc_id
    END) AS handled_cc_id,
    a.aht_min
FROM <REDACTED_TABLE> m
JOIN aht_by_day a ON a.report_date = CAST(m.contact_start_ts AS DATE)
WHERE CAST(m.contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
  AND CAST(m.contact_start_ts AS DATE) < CURRENT_DATE()
  AND CAST(m.contact_start_ts AS DATE) >= DATE '2025-11-15'
GROUP BY CAST(m.contact_start_ts AS DATE), a.aht_min
ORDER BY 1
```

**⚠️ Do NOT select `target_handled` in Query A** (removed 2026-07-07). That column is `<REDACTED_TABLE>` joined by calendar date — the daily forecast of **NEW handled customers** (first-ever-handled phones), not a target for total daily handled. Dividing `handled_customer` by it produced a 1,867% ITT on 2026-07-06 data. ITT comes from Query B below.

## Query B: Official ITT + Forecast Targets (STO + ae_concierge_target)

`REFRESH TABLE <REDACTED_TABLE>` first (skip on failure), then:

```sql
SELECT s.contact_date,
       s.cumulative_actuals,
       s.itt_cumulative,
       s.itt_7d,
       s.franchise_start_auth_cumulative,
       s.franchise_start_auth_itt_cumulative,
       s.franchise_start_auth_7ditt_cumulative,
       s.franchise_complete_auth_cum,
       s.franchise_complete_auth_itt_cumulative,
       s.<REDACTED_GDOC_ID>,
       CAST(t.handled_customer   AS INT) AS tgt_new_handled,
       CAST(t.franchise_start    AS INT) AS tgt_franchise_start,
       CAST(t.franchise_complete AS INT) AS tgt_franchise_complete
FROM <REDACTED_TABLE> s
LEFT JOIN <REDACTED_TABLE> t
  ON s.contact_date = DATE(t.fcst_date)
WHERE s.contact_date >= DATE_SUB(CURRENT_DATE(), 9)
ORDER BY s.contact_date
```

**Derived daily actuals** (day-over-day deltas of cumulative columns — matches STO first-event attribution by construction):
- `daily_new_handled[d]` = cumulative_actuals[d] − cumulative_actuals[d−1]
- `daily_franchise_start[d]` = franchise_start_auth_cumulative[d] − [d−1]
- `daily_franchise_complete[d]` = franchise_complete_auth_cum[d] − [d−1]

**Season mode:** `in_season = tgt_new_handled[yesterday] >= 100` (NULL/missing → off-season).
- In-season: daily ITT = daily actual ÷ daily target; 7-day ITT = STO `itt_7d` / `*_7ditt_cumulative` (use directly, don't recompute).
- Off-season: only season-cumulative ITT (`itt_cumulative`, `*_itt_cumulative`) is valid. Daily targets wind down to ~3–25/day while actual volume stays ~10x higher (validated 2026-07-07: itt_7d = 988%), so daily/7-day ITT must not be shown.

The `~/Downloads/TY25 ... Forecast_Target.csv` is deprecated — `ae_concierge_target` is the same forecast (verified identical for 07/06: franchise_start target 77), fresher, with no local-file dependency.

## Query A2: Expert Handoff Rate — Funnel-Wide (from MECE)

This is the **dashboard-published** number. It counts ALL not-started customers in the funnel — including those who arrived via async/non-concierge entry points (self-serve appts, callbacks, other queues).

```sql
SELECT
    CAST(contact_start_ts AS DATE) AS report_date,
    COUNT(DISTINCT CASE
        WHEN detailed_start_status IN ('not started in TY25','not started before contact')
         AND funnel_stage IN ('appt sched','fs warm transfer','diwm warm transfer','pyr warm transfer','biztax warm transfer')
        THEN funnel_customer_phone
    END) AS expert_handoff_numerator,
    COUNT(DISTINCT CASE
        WHEN detailed_start_status IN ('not started in TY25','not started before contact')
        THEN funnel_customer_phone
    END) AS expert_handoff_denominator
FROM <REDACTED_TABLE>
WHERE CAST(contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
  AND CAST(contact_start_ts AS DATE) < CURRENT_DATE()
GROUP BY CAST(contact_start_ts AS DATE)
ORDER BY 1
```

## Query A3: Expert Handoff Rate — Concierge-Restricted (intersect MECE × master_lh)

Secondary metric. Restricts the MECE numerator/denominator to customers who were ALSO handled by one of the 4 named concierge types (SD/FH/Orlando/Promoted) on the same date. Use this to isolate concierge-team-driven conversion from broader funnel conversion.

**Observed behavior (TY25 7-day window 4/22–4/28):**
- Funnel-wide rate: 68.5% (1,092 / 1,595)
- Concierge-restricted rate: 49.7% (246 / 495)
- ~77% of MECE handoffs come from customers NOT handled by named concierge types

```sql
WITH concierge_handled AS (
  SELECT DISTINCT
    CAST(contact_start_ts AS DATE) AS report_date,
    customer_phone
  FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
    AND CAST(contact_start_ts AS DATE) < CURRENT_DATE()
    AND offered_flg = 1 AND customer_handle_flg = 1
    AND leg_direction = 'INBOUND'
    AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
)
SELECT
    CAST(m.contact_start_ts AS DATE) AS report_date,
    COUNT(DISTINCT CASE
        WHEN m.detailed_start_status IN ('not started in TY25','not started before contact')
         AND m.funnel_stage IN ('appt sched','fs warm transfer','diwm warm transfer','pyr warm transfer','biztax warm transfer')
        THEN m.funnel_customer_phone
    END) AS eh_num_restricted,
    COUNT(DISTINCT CASE
        WHEN m.detailed_start_status IN ('not started in TY25','not started before contact')
        THEN m.funnel_customer_phone
    END) AS eh_den_restricted
FROM <REDACTED_TABLE> m
INNER JOIN concierge_handled c
  ON CAST(m.contact_start_ts AS DATE) = c.report_date
 AND m.funnel_customer_phone = c.customer_phone
WHERE CAST(m.contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
  AND CAST(m.contact_start_ts AS DATE) < CURRENT_DATE()
GROUP BY CAST(m.contact_start_ts AS DATE)
ORDER BY 1
```

## Reconciliation: Why Funnel-Wide Numerator > Handled Customers

The funnel-wide expert handoff numerator is often LARGER than the handled customer count from Query A. This is by design:

- **Different sources:** A handled is from `master_lh`; A2 numerator is from `mece`
- **Different scope:** A is restricted to 4 named concierge types; A2 is funnel-wide
- **Different counting unit:** A uses `customer_phone`; A2 uses `funnel_customer_phone`
- **Async appointments:** MECE includes self-serve appt scheduling, callbacks, and non-concierge queue entries that never appeared on a live concierge call

When the question is "how is the named concierge team converting?" use Query A3 (restricted). When the question is "how is the overall funnel converting?" use Query A2 (funnel-wide).

## Performance Notes

Both queries scan `contact_start_ts` with a 7-day window. Optimization recommendations:

1. **Redundant CAST:** `CAST(contact_start_ts AS DATE)` appears 5 times in Query A. Databricks AQE handles this, but if adding a computed column `report_date` to the table is feasible upstream, it would allow direct partition pruning.
2. **AHT CTE scan overlap:** Query A scans `master_lh` twice (once in `aht_base`, once in the main SELECT). Consider combining into a single scan with conditional aggregation if runtime exceeds 60s.
3. **Delta table optimization:** If `master_lh` is Delta format, ensure `ZORDER BY (contact_start_ts, leg_queue)` is applied — this clusters data for the date + queue filter pattern used by every query.
4. **AQE settings:** For Databricks SQL Warehouse, ensure `spark.sql.adaptive.enabled = true` (default). The CASE-based COUNT DISTINCT benefits from adaptive skew join handling.

## Validation Status
Both queries validated against TY25 AE Concierge Dashboard (Tableau) — exact match confirmed.
