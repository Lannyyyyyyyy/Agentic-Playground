---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-master-lh]]"
  - "[[handled-customers]]"
---

# Volume Breakdown by Concierge Type — Yesterday

```sql
SELECT
  concierge_type,
  COUNT(DISTINCT CASE WHEN offered_flg = 1 AND leg_direction = 'INBOUND' AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%') THEN cc_id END) AS offered,
  COUNT(DISTINCT CASE WHEN offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND' AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%') THEN customer_phone END) AS handled,
  MAX(target_handled) AS target
FROM <REDACTED_TABLE>
WHERE CAST(contact_start_ts AS DATE) = DATE_SUB(CURRENT_DATE(), 1)
  AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
GROUP BY 1 ORDER BY offered DESC
```

## Performance Notes

1. **Single-day scan** — efficient. Filters `CAST(contact_start_ts AS DATE) = DATE_SUB(CURRENT_DATE(), 1)`.
2. **Three COUNT DISTINCT in one pass** — Databricks AQE handles this well. No need to split into separate queries.
3. **concierge_type IN list** — 4 values is small enough that no broadcast join optimization is needed.
4. **Same ZORDER benefit** as other master_lh queries — `ZORDER BY (contact_start_ts, leg_queue)` helps.

## Use When
"Why are handled customers low?", "why is handled customer ITT below target?", "what's driving the volume miss?", "volume breakdown by concierge type"

> **Note on ITT phrasing:** ITT (Index to Target) is *actual / target × 100*. Asking "why is ITT below target?" without naming an underlying metric is a tautology. Always anchor the question to a specific base metric (handled customers, franchise starts, completes, etc.) before running this pattern.
