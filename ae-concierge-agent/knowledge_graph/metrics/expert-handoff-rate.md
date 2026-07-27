---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-mece]]"
  - "[[expert-handoff-trend]]"
  - "[[expert-handoff-by-type]]"
  - "[[mece-overview]]"
  - "[[denominator-rules]]"
---

# Expert Handoff Rate

## Definition
Percentage of handled not-started customers who reach an expert handoff stage. AE Concierge-specific — uses the MECE table, NOT master_lh.

## Formula
```
expert_handoff_rate = expert_handoff_numerator / expert_handoff_denominator * 100
```

## Numerator
Distinct `funnel_customer_phone` where:
- `detailed_start_status IN ('not started in TY25', 'not started before contact')`
- `funnel_stage IN ('appt sched', 'fs warm transfer', 'diwm warm transfer', 'pyr warm transfer', 'biztax warm transfer')`

**Excluded from numerator:**
- `ps transfer` — excluded by design
- `spanish warm transfer` — does not exist in the data

## Denominator
Distinct `funnel_customer_phone` where:
- `detailed_start_status IN ('not started in TY25', 'not started before contact')`

**Excluded from denominator:**
- `started before contact` — these customers already began their return; handoff rate measures conversion of not-started customers only

## Source Table
`<REDACTED_TABLE>`

## Date Column
`CAST(contact_start_ts AS DATE)` — matches dashboard definition

## Thresholds
Compare yesterday to prior 6-day average:
- Within 5pts → green
- 5–10pts below → yellow
- > 10pts below → red

## Common Errors
- Using `ae_concierge_master_lh` instead of `ae_concierge_mece` — WRONG TABLE
- Using `customer_phone` instead of `funnel_customer_phone` — wrong column
- Including `started before contact` in denominator — overcounts
- Including `ps transfer` in numerator stages — excluded by design
- Including `spanish warm transfer` — doesn't exist in data

## Related Nodes
- [[ae-concierge-mece]] — source table (ONLY source for this metric)
- [[expert-handoff-trend]] — 7-day trend SQL
- [[expert-handoff-by-type]] — by concierge_type SQL
- [[mece-overview]] — funnel architecture
- [[denominator-rules]] — why not-started-before-contact
