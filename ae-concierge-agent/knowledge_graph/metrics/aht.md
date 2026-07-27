---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-master-lh]]"
  - "[[aht-by-routing-profile]]"
  - "[[daily-kpi-digest]]"
---

# AHT (Average Handle Time)

## Definition
Average call duration in minutes for handled concierge calls. Requires deduplication because the source table has multiple rows per call (one per leg).

## Formula
```
Step 1: MAX(handle_seconds_dur) per cc_id (deduplicate legs)
Step 2: AVG(step1_result) / 60.0 → minutes
```

## SQL (CTE pattern — REQUIRED)
```sql
WITH aht_base AS (
  SELECT
    CAST(contact_start_ts AS DATE) AS report_date,
    cc_id,
    MAX(handle_seconds_dur) AS call_dur_sec
  FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) >= DATE_SUB(CURRENT_DATE(), 7)
    AND CAST(contact_start_ts AS DATE) < CURRENT_DATE()
    AND CAST(contact_start_ts AS DATE) >= DATE '2025-11-15'
    AND offered_flg = 1 AND customer_handle_flg = 1
    AND leg_direction = 'INBOUND'
    AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
  GROUP BY 1, 2
)
SELECT report_date, ROUND(AVG(call_dur_sec) / 60.0, 1) AS aht_min
FROM aht_base
GROUP BY 1
```

## CRITICAL: Must Use CTE with MAX per cc_id
The table has multiple rows per call (one per leg). Direct `AVG(handle_seconds_dur)` overcounts massively. Always use `MAX() per cc_id` first, THEN `AVG()`.

## Units
**Minutes** in AE Concierge context. (Note: Manager Hub tables use seconds — never mix.)

## Thresholds
- < 10 min → green
- 10–11 min → yellow
- > 11 min → red

## Source Table
`<REDACTED_TABLE>`

## Common Errors
- Direct AVG without MAX-per-cc_id CTE — overcounts by 2-3x
- Forgetting to divide by 60 — reporting seconds instead of minutes
- Missing concierge_type filter — includes non-concierge agents

## Related Nodes
- [[ae-concierge-master-lh]] — source table
- [[aht-by-routing-profile]] — drill-down SQL
- [[daily-kpi-digest]] — daily pull SQL
