---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-master-lh]]"
  - "[[daily-kpi-digest]]"
  - "[[handled-customer-itt]]"
---

# Handled Customers

## Definition
Distinct inbound customers handled by concierge agents. This is the primary volume metric for AE Concierge.

## Formula
```sql
COUNT(DISTINCT CASE
    WHEN offered_flg = 1 AND customer_handle_flg = 1
     AND leg_direction = 'INBOUND'
     AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
     AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
    THEN customer_phone
END)
```

## Key Filters
- `offered_flg = 1` AND `customer_handle_flg = 1` — must be both offered and handled
- `leg_direction = 'INBOUND'` — outbound legs excluded
- Queue filter: `<REDACTED_QUEUE>` OR `<REDACTED_QUEUE>%`
- Concierge type filter: SD, FH, Orlando, Promoted only

## Grain
- Count of distinct `customer_phone` per day
- One customer can have multiple calls but counts once per day

## Source Table
`<REDACTED_TABLE>`

## Common Errors
- Forgetting `leg_direction = 'INBOUND'` — includes outbound callbacks
- Using `cc_id` instead of `customer_phone` — cc_id counts calls, not customers
- Missing concierge_type filter — includes non-concierge agents

## Related Nodes
- [[ae-concierge-master-lh]] — source table
- [[handled-customer-itt]] — ITT calculation
- [[daily-kpi-digest]] — SQL pattern
