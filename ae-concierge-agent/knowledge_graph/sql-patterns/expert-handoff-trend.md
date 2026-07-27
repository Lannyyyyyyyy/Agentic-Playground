---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-mece]]"
  - "[[expert-handoff-rate]]"
---

# Expert Handoff Trend — 7-Day Daily

```sql
WITH handoff AS (
  SELECT
    date(contact_start_ts) AS report_date,
    count(distinct funnel_customer_phone) AS expert_handoff
  FROM <REDACTED_TABLE>
  WHERE date(contact_start_ts) >= DATE_SUB(CURRENT_DATE(), 7)
    AND date(contact_start_ts) < CURRENT_DATE()
    AND detailed_start_status IN ('not started in TY25','not started before contact')
    AND funnel_stage IN ('appt sched','biztax warm transfer','diwm warm transfer','fs warm transfer','pyr warm transfer')
  GROUP BY 1
),
denom AS (
  SELECT
    date(contact_start_ts) AS report_date,
    count(distinct funnel_customer_phone) AS handled_not_started
  FROM <REDACTED_TABLE>
  WHERE date(contact_start_ts) >= DATE_SUB(CURRENT_DATE(), 7)
    AND date(contact_start_ts) < CURRENT_DATE()
    AND detailed_start_status IN ('not started in TY25','not started before contact')
  GROUP BY 1
)
SELECT d.report_date, d.handled_not_started, h.expert_handoff,
  ROUND(h.expert_handoff * 100.0 / NULLIF(d.handled_not_started, 0), 0) AS handoff_rate_pct
FROM denom d
LEFT JOIN handoff h ON d.report_date = h.report_date
ORDER BY 1
```

## Performance Notes

1. **7-day scan with two CTEs** — same pattern as daily KPI digest MECE query but by-day. Efficient.
2. **Consider caching:** If this is called multiple times per session (thread Q&A follow-ups), the 7-day data rarely changes intra-day. Consider storing the result in a session variable or temp view.
3. **Partition pruning active** — `date(contact_start_ts)` filter enables partition skip on date-partitioned tables.

## Use When
Thread Q&A: "what's the handoff trend?", "how is expert handoff tracking?"
