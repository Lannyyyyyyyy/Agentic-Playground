---
type: analytical
status: current
last_updated: 2026-04-20
---

# Common Errors

Mistakes the agent has made or could make. Check this before generating any SQL.

## CE-1: Using master_lh for expert handoff rate
**Wrong.** Expert handoff rate comes from ae_concierge_mece only.

## CE-2: Direct AVG for AHT
**Wrong.** Must use MAX-per-cc_id CTE first.

## CE-3: Adding concierge_type filter to handle rate
**Wrong.** Handle rate uses queue filter only.

## CE-4: Using customer_phone instead of funnel_customer_phone in MECE
**Wrong.** They are different columns with different values.

## CE-5: year_part = '2025' (string) in scorecard table
**Wrong.** year_part is BIGINT — use unquoted 2025. String returns 0 rows silently.

## CE-6: Including ps transfer in expert handoff numerator
**Wrong.** Excluded by design.

## CE-7: Including started before contact in handoff denominator
**Wrong.** Only not-started customers are in the denominator.

## CE-8: Querying SAS before 2026-01-01
**Wrong.** No data exists — returns NULL/0.

## CE-9: Missing date boundary (>= 2025-11-15)
**Wrong.** Data before 2025-11-15 is unreliable.

## CE-10: Using raw timestamp comparison instead of CAST AS DATE
**Wrong.** Always cast contact_start_ts to DATE for date filters.

## CE-11: Filtering franchise starts/completes by pam_start_date window only
**Wrong.** Computing franchise starts as `COUNT(DISTINCT auth_id) WHERE pam_start_date BETWEEN <window>` without requiring `pam_start_date >= contact_start_ts` over-counts by ~2x. Every concierge-touched auth gets credited — including auths that started BEFORE they called. Those belong to Online or In-Store pathways, not concierge. See VF-20.

**Right (if computing from master_lh):** Apply `start_sku_rollup IS NOT NULL AND pam_start_date >= CAST(contact_start_ts AS DATE)` and dedupe by auth_id.

**Better:** Query `ae_concierge_sto` directly for cumulative period totals — see VF-21 and `sql-patterns/franchise-period-cumulative.md`.

## CE-12: Summing cumulative_actuals across rows in ae_concierge_sto
**Wrong.** `cumulative_actuals` and all `*_cumulative` columns in `ae_concierge_sto` are already running totals. `SUM(franchise_start_auth_cumulative)` across a date window double-counts.

**Right:** For a period-end total, filter to the last date: `WHERE contact_date = <end_date>` and read the row value directly. For an incremental delta between two dates, subtract: `end_cumulative - start_cumulative`.

## CE-13: Reading "SAS didn't hit target" as a recent problem
SAS never hit target at any point in TY25. Framing it as "this week's issue" is wrong. It's a **structural season-long gap**, not a weekly flag. Reference VF-32 and frame as trajectory, not binary hit/miss.

## CE-14: Reading SQS weekly dips as alerts
SQS moves within a 4.4pp band all season. A 1pp drop week-over-week is noise, not signal. Don't trigger alerts on SQS swings under 2pp. See VF-33.

## CE-15: Using dlprd.<REDACTED_TABLE>.* (3-part prefix)
Unity Catalog is not enabled on the SQL Warehouse. Use 2-part `<REDACTED_TABLE>` instead. See VF-36.

## CE-16: Trying scorecard table before raw
`ae_concierge_scorecard_metrics` is permission-gated. If access fails, fall back to raw tables (`cp_genai_qos_marker_data_raw_data` for SQS, `cp_concierge_genai_sales_markers_data` for SAS). See VF-35.

## CE-17: Summing ALL + cas + manual in OB queries
`<REDACTED_TABLE>` has `call_source` with 3 values: `cas`, `manual`, `ALL`. The `ALL` row is pre-aggregated — summing all three double-counts. Filter `WHERE call_source = 'ALL'` for totals, OR `call_source IN ('cas','manual')` for splits — never both. See CLAUDE.md critical rule #12.

## CE-18: Treating "Inactive WIP" as a single campaign
It's 4 sub-campaigns: Welcome Call, Gathering Info, Preparing Return, Client Review. Always slice. Client Review has the highest FS complete rate per lead (15.2%) — Welcome Call has the lowest (3.4%). See `program/outbound-campaigns.md`.

<LINE REDACTED FOR PUBLIC CLONE>
<LINE REDACTED FOR PUBLIC CLONE>
