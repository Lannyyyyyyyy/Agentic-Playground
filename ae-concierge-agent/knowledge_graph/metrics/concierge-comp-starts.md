---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-scorecard]]"
  - "[[scorecard-pivot]]"
  - "[[attribution-logic]]"
---

# Concierge Comp Starts

## Definition
Stricter attribution than franchise starts. FS + DIWM only. Available from 2026-01-01.

## Attribution Rules (stricter than franchise starts)
- **FS:** TTLF SKU, no time restriction
- **DIWM:** TTL non-TTLF, within 2 days of contact
- CCT contacts from 2026-01-01 only
- Auth resolved via 4-source COALESCE: C360 phone → CCT → SMS → appointment

## Source
`<REDACTED_TABLE>`
- metric_name: `concierge_comp_starts`

## CRITICAL: year_part is BIGINT
Use `year_part = 2025` (unquoted).

## Related Nodes
- [[ae-concierge-scorecard]] — source table
- [[attribution-logic]] — full attribution rules
- [[scorecard-pivot]] — SQL pattern
