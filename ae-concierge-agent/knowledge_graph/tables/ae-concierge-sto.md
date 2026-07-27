---
type: table
status: current
last_updated: 2026-04-10
sourced_from: <ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_sto.sql
links:
  - "[[franchise-starts]]"
  - "[[franchise-completes]]"
  - "[[sto-attribution]]"
---

# ae_concierge_sto

`<REDACTED_TABLE>`

Pre-aggregated daily STO metrics table for the concierge section of the STO Google Sheet. Built from 5 CTEs joined on date, each computing cumulative and 7-day rolling metrics with ITT.

## Architecture — 5 CTEs

| CTE | Metric | Numerator Logic | Target Column |
|-----|--------|----------------|---------------|
| `a` | Handled Customers | Cumulative distinct new `customer_phone` (first handled date per phone) | `<REDACTED_TABLE>` |
| `b` | Appt Sched + FS Warm Transfer | Daily + cumulative distinct phones with appt_create OR qualifying warm transfer | `<REDACTED_TABLE>` |
| `c` | Appt Handled + FS Warm Transfer | Daily + cumulative distinct phones with appt booked+handled OR qualifying warm transfer | `<REDACTED_TABLE>` |
| `d` | Franchise Starts | Cumulative distinct `auth_id` with `start_sku_rollup IS NOT NULL AND pam_start_date >= contact_start_ts` | `<REDACTED_TABLE>` |
| `e` | Franchise Completes | Cumulative distinct `auth_id` with `completed_flag = '1' AND pam_complete_date >= contact_start_ts AND pam_start_date >= contact_start_ts` | `<REDACTED_TABLE>` |

## Key Columns (final output)

| Column | Type | Notes |
|--------|------|-------|
| `contact_date` | DATE | Date (from CTE `a`) |
| `cumulative_actuals` | INT | Handled customers cumulative |
| `itt_cumulative` | DECIMAL | Handled customer ITT (cumulative) |
| `itt_7d` | DECIMAL | Handled customer ITT (7-day rolling) |
| `appt_sched_warm_transfer_cumulative` | INT | Appt sched + WT cumulative |
| `appt_sched_warm_transfer_itt_cumulative` | DECIMAL | |
| `<REDACTED_GDOC_ID>` | DECIMAL | |
| `appt_handled_transfer_cumulative` | INT | Appt handled + WT cumulative |
| `appt_handled_transfer_itt_cumulative` | DECIMAL | |
| `appt_handled_transfer_7ditt_cumulative` | DECIMAL | |
| `franchise_start_auth_cumulative` | INT | Franchise starts cumulative (by auth_id) |
| `franchise_start_auth_itt_cumulative` | DECIMAL | |
| `franchise_start_auth_7ditt_cumulative` | DECIMAL | |
| `franchise_complete_auth_cum` | INT | Franchise completes cumulative (by auth_id) |
| `franchise_complete_auth_itt_cumulative` | DECIMAL | |
| `<REDACTED_GDOC_ID>` | DECIMAL | |

## Key Design Decisions

1. **Cumulative = distinct new customers** — uses first-event-per-customer pattern (MIN date → new daily count → running SUM). This prevents re-counting the same customer across days.
2. **Target forward-fill** — targets come from `ae_concierge_target` at sparse dates. Uses `LAST_VALUE(target, true) OVER (ORDER BY dt)` to fill every calendar day.
3. **Warm transfer logic** — same queue/routing/duration filters as MECE but applied directly in CTEs b and c. Includes `handle_seconds_dur > 60` minimum.
4. **Franchise start attribution** — requires `start_sku_rollup IS NOT NULL AND pam_start_date >= contact_start_ts` (started on or after concierge contact).
5. **Franchise complete attribution** — requires `completed_flag = '1' AND pam_complete_date >= contact_start_ts AND pam_start_date >= contact_start_ts`.
6. **Data starts 2025-12-05** in the output (WHERE filter), though underlying data goes back to 2025-11-15.

## Usage
```sql
SELECT * FROM <REDACTED_TABLE>
WHERE contact_date = DATE_SUB(CURRENT_DATE(), 1)
```

## Related Nodes
- [[franchise-starts]], [[franchise-completes]] — metrics this table computes
- [[sto-attribution]] — STO sheet context and last-touch deduplication
