---
type: metric
status: current
last_updated: 2026-04-20
links:
  - "[[ae-concierge-master-lh]]"
  - "[[ae-concierge-sto]]"
  - "[[ty25-forecast-target]]"
  - "[[franchise-start-itt]]"
  - "[[attribution-logic]]"
  - "[[franchise-period-cumulative]]"
---

# Franchise Starts

## Definition
Number of TurboTax franchise returns started by customers handled through concierge. All SKUs included. Available from 2025-11-15.

## Source
**Primary for period/season totals:** `<REDACTED_TABLE>` — column `franchise_start_auth_cumulative` (pre-aggregated, Exec Dash-matching). See VF-21.
**Fallback (daily recompute or when STO is stale):** `<REDACTED_TABLE>` with full attribution filter per VF-20.

## Attribution (CRITICAL — see VF-20)
- `start_sku_rollup IS NOT NULL`
- `pam_start_date >= CAST(contact_start_ts AS DATE)` — start must be on or after concierge contact
- Dedupe by `auth_id` (last concierge per `auth_id` per `reporting_date` wins)

**Common error (CE-11):** Filtering only by `pam_start_date BETWEEN <window>` without `>= contact_start_ts` over-counts by ~2x (credits concierge for starts that happened before the call).

See [[attribution-logic]] for full rules and [[franchise-period-cumulative]] for validated SQL.

## Targets
Daily targets in `ty25_forecast_target.csv` — column: `franchise_start`

## Related Nodes
- [[franchise-start-itt]] — ITT calculation
- [[ty25-forecast-target]] — target source
- [[attribution-logic]] — attribution rules
