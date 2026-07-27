---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-master-lh]]"
  - "[[aht]]"
---

# AHT by Routing Profile — Yesterday

```sql
WITH call_dur AS (
  SELECT cc_id, agent_routing_profile, MAX(handle_seconds_dur) AS dur_sec
  FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) = DATE_SUB(CURRENT_DATE(), 1)
    AND offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND'
    AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
  GROUP BY 1,2
)
SELECT agent_routing_profile, COUNT(*) AS calls, ROUND(AVG(dur_sec)/60.0,1) AS aht_min
FROM call_dur GROUP BY 1 ORDER BY calls DESC
```

## Performance Notes

1. **MAX-then-AVG pattern is correct** — the CTE dedup is mandatory (VF-1). No shortcut possible.
2. **Single-day scan** — efficient. The GROUP BY on `agent_routing_profile` typically produces <20 rows.
3. **Delta ZORDER:** If `master_lh` has `ZORDER BY (contact_start_ts, leg_queue)`, this query benefits directly. Verify with `DESCRIBE DETAIL <REDACTED_TABLE>`.

## Use When
"Why is AHT high?", "what's driving AHT?", "AHT by routing profile"
