---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-master-lh]]"
  - "[[ae-concierge-mece]]"
---

# Customer List Pull — Cohort Extraction Template

Template for pulling specific customer cohorts. Adjust filters based on the cohort definition.

## Example: Customers with long wait times (yesterday)

```sql
SELECT DISTINCT
  customer_phone,
  cc_id,
  CAST(contact_start_ts AS DATE) AS contact_date,
  concierge_type,
  handle_seconds_dur,
  leg_queue
FROM <REDACTED_TABLE>
WHERE CAST(contact_start_ts AS DATE) = DATE_SUB(CURRENT_DATE(), 1)
  AND offered_flg = 1 AND customer_handle_flg = 1
  AND leg_direction = 'INBOUND'
  AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
  AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
  AND handle_seconds_dur > 1200  -- > 20 min
ORDER BY handle_seconds_dur DESC
```

## Example: Customers who did NOT reach expert handoff

```sql
SELECT DISTINCT
  funnel_customer_phone,
  concierge_type,
  funnel_stage,
  detailed_start_status
FROM <REDACTED_TABLE>
WHERE date(contact_start_ts) = DATE_SUB(CURRENT_DATE(), 1)
  AND detailed_start_status IN ('not started in TY25','not started before contact')
  AND funnel_stage NOT IN ('appt sched','fs warm transfer','diwm warm transfer','pyr warm transfer','biztax warm transfer')
```

## Performance Notes

1. **SELECT DISTINCT on wide result set** — for large cohorts (>5K rows), consider adding `LIMIT 1000` for initial exploration, then remove for full pull.
2. **handle_seconds_dur > 1200 filter** — highly selective (typically <5% of calls). Efficient.
3. **Output format matters:** For CSV export, use `pydatalake query "..." --format csv --limit 0 > output/cohort.csv`. For large extracts, pipe to file rather than displaying in terminal.
4. **MECE example query** — the NOT IN list for funnel_stage is correct but could use a subquery if new handoff stages are added. Check `funnel/funnel-stages.md` for the current stage list.

## Notes
- Adapt filters per user request
- For call listening: include cc_id for recording lookup
- Always include date filter to keep result set manageable
