---
type: metric
status: current
last_updated: 2026-04-20
links:
  - "[[ae-concierge-master-lh]]"
  - "[[ae-concierge-sto]]"
  - "[[ty25-forecast-target]]"
  - "[[franchise-complete-itt]]"
  - "[[attribution-logic]]"
  - "[[franchise-period-cumulative]]"
---

# Franchise Completes

## Definition
Number of TurboTax franchise returns completed by customers handled through concierge.

## Source
**Primary for period/season totals:** `<REDACTED_TABLE>` — column `franchise_complete_auth_cum` (pre-aggregated, Exec Dash-matching). See VF-21.
**Fallback (daily recompute or when STO is stale):** `<REDACTED_TABLE>` with full attribution filter per VF-20.

## Attribution (CRITICAL — see VF-20)
- `completed_flag = 1`
- `pam_complete_date >= CAST(contact_start_ts AS DATE)` — complete must be on or after concierge contact
- `pam_start_date >= CAST(contact_start_ts AS DATE)` — start must also be post-contact
- Dedupe by `auth_id`

**Common error (CE-11):** Filtering only by `pam_complete_date BETWEEN <window>` without `>= contact_start_ts` over-counts by ~2x.

See [[attribution-logic]] for full rules and [[franchise-period-cumulative]] for validated SQL.

## Targets
Daily targets in `ae_concierge_target` table — column: `franchise_complete`. Season target TY25: ~40K.

## Related Nodes
- [[franchise-complete-itt]] — ITT calculation
- [[ty25-forecast-target]] — target source
- [[franchise-period-cumulative]] — SQL patterns for period queries
