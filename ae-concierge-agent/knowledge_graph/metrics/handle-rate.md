---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-master-lh]]"
  - "[[daily-kpi-digest]]"
---

# Handle Rate

## Definition
Percentage of offered calls that were handled. Uses **queue filter only, no concierge_type filter** — this intentionally exposes the gap between offered and handled calls across all agent types in concierge queues.

## Formula
```
handle_rate = handled_cc_id / offered_cc_id * 100
```

## SQL — Numerator (handled_cc_id)
```sql
COUNT(DISTINCT CASE
    WHEN offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND'
     AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    THEN cc_id
END)
```

## SQL — Denominator (offered_cc_id)
```sql
COUNT(DISTINCT CASE
    WHEN offered_flg = 1 AND leg_direction = 'INBOUND'
     AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    THEN cc_id
END)
```

## CRITICAL: No concierge_type Filter
Handle rate uses **queue filter only**. Do NOT add `concierge_type IN (...)` to the offered or handled counts. This is by design — it captures total queue throughput.

## Thresholds
- > 95% → green
- 90–95% → yellow
- < 90% → red

## Source Table
`<REDACTED_TABLE>`

## Common Errors
- Adding concierge_type filter — undercounts offered calls, inflates rate
- Using customer_phone instead of cc_id — handle rate is call-level, not customer-level
- Forgetting leg_direction = 'INBOUND'

## Related Nodes
- [[ae-concierge-master-lh]] — source table
- [[daily-kpi-digest]] — SQL pattern
- [[daily-kpi-thresholds]] — threshold definitions
