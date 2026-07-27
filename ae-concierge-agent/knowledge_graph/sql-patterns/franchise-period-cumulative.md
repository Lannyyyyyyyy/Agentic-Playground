---
type: sql-pattern
status: current
last_updated: 2026-04-20
links:
  - "[[ae-concierge-sto]]"
  - "[[franchise-starts]]"
  - "[[franchise-completes]]"
  - "[[et2s]]"
  - "[[s2c]]"
  - "[[attribution-logic]]"
---

# Franchise Period & Season Cumulative — SQL Pattern

**Use this pattern whenever a user asks for season-long, period-level, or Exec-Dash-matching franchise start / complete / handled-customer / appt metrics.** Do NOT recompute from `master_lh` — the STO table is already correctly attributed per VF-20.

## Query A: Season-end snapshot (Exec Dash-matching)

```sql
SELECT
  contact_date AS as_of_date,
  cumulative_actuals                          AS handled_customers,
  itt_cumulative                              AS handled_itt_pct,
  appt_sched_warm_transfer_cumulative         AS appt_sched_plus_fs_wt,
  appt_sched_warm_transfer_itt_cumulative     AS appt_sched_itt_pct,
  appt_handled_transfer_cumulative            AS appt_handled_plus_fs_wt,
  appt_handled_transfer_itt_cumulative        AS appt_handled_itt_pct,
  franchise_start_auth_cumulative             AS franchise_starts,
  franchise_start_auth_itt_cumulative         AS fs_start_itt_pct,
  franchise_complete_auth_cum                 AS franchise_completes,
  franchise_complete_auth_itt_cumulative      AS fs_complete_itt_pct
FROM <REDACTED_TABLE>
WHERE contact_date = DATE '<end_date>'     -- e.g. '2026-04-16' for season end
```

Returns one row with the cumulative totals as of that date. The values ARE the season totals — no SUM needed.

## Query B: Incremental period (between two dates)

```sql
WITH end_row AS (
  SELECT * FROM <REDACTED_TABLE>
  WHERE contact_date = DATE '<end_date>'
),
start_row AS (
  SELECT * FROM <REDACTED_TABLE>
  WHERE contact_date = DATE '<start_date_minus_1>'   -- day before period start
)
SELECT
  e.cumulative_actuals - COALESCE(s.cumulative_actuals, 0)                                   AS handled_customers_in_period,
  e.franchise_start_auth_cumulative - COALESCE(s.franchise_start_auth_cumulative, 0)         AS franchise_starts_in_period,
  e.franchise_complete_auth_cum - COALESCE(s.franchise_complete_auth_cum, 0)                 AS franchise_completes_in_period,
  e.appt_sched_warm_transfer_cumulative - COALESCE(s.appt_sched_warm_transfer_cumulative, 0) AS appts_sched_in_period,
  e.appt_handled_transfer_cumulative - COALESCE(s.appt_handled_transfer_cumulative, 0)       AS appts_handled_in_period
FROM end_row e LEFT JOIN start_row s ON 1=1
```

## Query C-alt: Season ET2S & S2C with ITT (bare-integer ITT per VF-22)

```sql
-- Season conversion metrics with ITT vs target (ET2S=25%, S2C=53%)
WITH snapshot AS (
  SELECT
    cumulative_actuals                      AS handled_customers,
    franchise_start_auth_cumulative         AS franchise_starts,
    franchise_complete_auth_cum             AS franchise_completes
  FROM <REDACTED_TABLE>
  WHERE contact_date = DATE '<end_date>'    -- e.g. '2026-04-16'
)
SELECT
  handled_customers,
  franchise_starts,
  franchise_completes,
  ROUND(100.0 * franchise_starts / NULLIF(handled_customers, 0), 1)         AS et2s_pct,
  CAST(ROUND(100.0 * franchise_starts / NULLIF(handled_customers, 0) / 25.0 * 100) AS INT) AS et2s_itt,
  ROUND(100.0 * franchise_completes / NULLIF(franchise_starts, 0), 1)       AS s2c_pct,
  CAST(ROUND(100.0 * franchise_completes / NULLIF(franchise_starts, 0) / 53.0 * 100) AS INT) AS s2c_itt
FROM snapshot
```

**Rendering:** Display `et2s_pct` / `s2c_pct` with `%` sign and 1 decimal; display `et2s_itt` / `s2c_itt` as **bare integer, no `%` sign** per VF-22.

## Query C: Monthly trend (incremental deltas)

```sql
WITH month_ends AS (
  SELECT contact_date,
         cumulative_actuals, franchise_start_auth_cumulative, franchise_complete_auth_cum,
         LAG(cumulative_actuals) OVER (ORDER BY contact_date) AS prev_handled,
         LAG(franchise_start_auth_cumulative) OVER (ORDER BY contact_date) AS prev_fs_start,
         LAG(franchise_complete_auth_cum) OVER (ORDER BY contact_date) AS prev_fs_comp
  FROM <REDACTED_TABLE>
  WHERE contact_date IN (
    DATE '2025-11-30', DATE '2025-12-31', DATE '2026-01-31',
    DATE '2026-02-28', DATE '2026-03-31', DATE '2026-04-16'
  )
)
SELECT
  contact_date AS month_end,
  cumulative_actuals - COALESCE(prev_handled, 0) AS handled_in_month,
  franchise_start_auth_cumulative - COALESCE(prev_fs_start, 0) AS fs_starts_in_month,
  franchise_complete_auth_cum - COALESCE(prev_fs_comp, 0) AS fs_completes_in_month
FROM month_ends
ORDER BY contact_date
```

## Fallback: Direct from master_lh (only if STO is stale or missing)

Use only when STO table is behind. Apply the full attribution constraint from VF-20.

```sql
-- Franchise Starts
SELECT COUNT(DISTINCT auth_id) AS franchise_starts
FROM <REDACTED_TABLE>
WHERE CAST(contact_start_ts AS DATE) BETWEEN DATE '<start>' AND DATE '<end>'
  AND CAST(contact_start_ts AS DATE) >= DATE '2025-11-15'
  AND start_sku_rollup IS NOT NULL
  AND pam_start_date >= CAST(contact_start_ts AS DATE)    -- CRITICAL per VF-20

-- Franchise Completes
SELECT COUNT(DISTINCT auth_id) AS franchise_completes
FROM <REDACTED_TABLE>
WHERE CAST(contact_start_ts AS DATE) BETWEEN DATE '<start>' AND DATE '<end>'
  AND CAST(contact_start_ts AS DATE) >= DATE '2025-11-15'
  AND completed_flag = 1
  AND pam_complete_date >= CAST(contact_start_ts AS DATE)  -- CRITICAL per VF-20
  AND pam_start_date >= CAST(contact_start_ts AS DATE)     -- CRITICAL per VF-20
```

**Warning:** Omitting the `>= contact_start_ts` constraints over-counts by ~2x because it credits concierge for starts that happened BEFORE the call (which actually belong to Online or In-Store pathways). See CE-11.

## Validation (2026-04-20)

Season-end values (thru 2026-04-16) from STO table match Exec Dash TY25:

| Metric | Value | ITT (bare int) | Exec Dash |
|---|---:|---:|---:|
| Handled Customers | 141,941 | 48 | ✓ |
| Franchise Starts | 54,002 | 81 | ✓ |
| Franchise Completes | 32,316 | 80 | ✓ |
| ET2S | 38% (54,002/141,941) | 152 (vs 25% target) | — |
| S2C | 60% (32,316/54,002) | 113 (vs 53% target) | — |

## Performance Notes

1. **STO is pre-aggregated** — sub-second queries. No ZORDER or partition concerns.
2. **Avoid recomputing from master_lh** — duplicates work already done in the STO pipeline and risks attribution errors (CE-11).
3. **Cumulative columns are running totals** — never SUM across rows (see CE-12).
4. **First STO row is 2025-12-05** — for dates before that, STO returns NULL. Fall back to master_lh with VF-20 constraint.

## Use When

"What are franchise starts this season?", "season total", "Exec Dash numbers", "cumulative through <date>", "how did we do vs target?", "end-of-season recap", "period-level franchise metrics", "match the dashboard", "ET2S", "S2C", "start-to-complete conversion", "engaged traffic to start"
