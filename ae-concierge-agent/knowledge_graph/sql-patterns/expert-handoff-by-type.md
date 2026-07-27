---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-mece]]"
  - "[[expert-handoff-rate]]"
---

# Expert Handoff by Concierge Type — Yesterday

```sql
WITH handoff AS (
  SELECT
    concierge_type,
    count(distinct funnel_customer_phone) AS expert_handoff
  FROM <REDACTED_TABLE>
  WHERE date(contact_start_ts) = DATE_SUB(CURRENT_DATE(), 1)
    AND detailed_start_status IN ('not started in TY25','not started before contact')
    AND funnel_stage IN ('appt sched','biztax warm transfer','diwm warm transfer','fs warm transfer','pyr warm transfer')
  GROUP BY 1
),
denom AS (
  SELECT
    concierge_type,
    count(distinct funnel_customer_phone) AS handled_not_started
  FROM <REDACTED_TABLE>
  WHERE date(contact_start_ts) = DATE_SUB(CURRENT_DATE(), 1)
    AND detailed_start_status IN ('not started in TY25','not started before contact')
  GROUP BY 1
)
SELECT d.concierge_type, d.handled_not_started, h.expert_handoff,
  ROUND(h.expert_handoff * 100.0 / NULLIF(d.handled_not_started, 0), 0) AS handoff_rate_pct
FROM denom d
LEFT JOIN handoff h ON d.concierge_type = h.concierge_type
WHERE d.concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
ORDER BY d.handled_not_started DESC
```

## Performance Notes

1. **Two-CTE pattern is correct** — separate numerator/denominator CTEs avoid double-counting. Do not collapse.
2. **NULLIF guard** — `NULLIF(d.handled_not_started, 0)` prevents division by zero. Keep this.
3. **Small result set** — only 4 concierge types. Performance is not a concern for this query.
4. **LEFT JOIN is intentional** — catches concierge types with 0 handoffs (shows 0% instead of missing row).

## Use When
"Which concierge type has best/worst handoff rate?", "handoff by location"
