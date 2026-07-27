---
type: analytical
status: current
last_updated: 2026-04-10
---

# Data Quality Quirks

Known pipeline behaviors that can cause incorrect results if not accounted for.

## DQ-1: Multiple Rows Per Call in master_lh
One row per leg per call. A single customer call can have 3-5 rows. Affects AHT and any COUNT of cc_id where you expect unique calls.

## DQ-2: target_handled Is a NEW-Customer Forecast — Never a Daily-Handled Denominator
`target_handled` = `<REDACTED_TABLE>` LEFT JOINed on `date(coalesce(contact_start_ts, lead_created_date)) = fcst_date`. It is the daily forecast of **NEW handled customers** (first-ever-handled phones — STO pipeline definition), not a target for total distinct handled per day. Never compute `handled_customer / target_handled` (produced 1,867% ITT on 2026-07-06 data; fixed 2026-07-07 — see [[handled-customer-itt]]). Values can also vary within a day (rows joining via `lead_created_date` pick up a different fcst_date), which is why old queries used MAX() — moot now that the column is unused. Get ITT from `ae_concierge_sto` instead.

## DQ-3: ae_concierge_sto May Need REFRESH
The STO table sometimes has stale data. `REFRESH TABLE` before querying. If refresh fails, skip silently — the data may just not be available yet.

## DQ-4: Late-Arriving Data
master_lh data for yesterday may not be complete until mid-morning. If Query A returns 0 rows for yesterday, it's likely a data refresh delay, not a real zero.

## DQ-5: Franchise Start/Complete Timing
Franchise starts and completes may attribute to the contact date, not the actual start/complete date. Attribution uses `DATE(pam_start_date) >= DATE(contact_start_ts)`.
