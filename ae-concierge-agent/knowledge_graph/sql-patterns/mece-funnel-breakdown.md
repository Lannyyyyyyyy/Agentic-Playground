---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-mece]]"
  - "[[mece-overview]]"
  - "[[funnel-stages]]"
---

# MECE Funnel Breakdown — Full Stage Distribution

```sql
SELECT
  funnel_stage,
  detailed_start_status,
  COUNT(DISTINCT funnel_customer_phone) AS customers
FROM <REDACTED_TABLE>
WHERE date(contact_start_ts) = DATE_SUB(CURRENT_DATE(), 1)
GROUP BY 1, 2
ORDER BY customers DESC
```

## Performance Notes

1. **Single-day filter is efficient** — `date(contact_start_ts) = DATE_SUB(CURRENT_DATE(), 1)` scans only yesterday's partition. No changes needed.
2. **COUNT DISTINCT on funnel_customer_phone** — for large days (20K+ customers), consider pre-aggregating in a temp view if this is chained with other MECE queries in the same session.
3. **Add funnel_stage ordering:** The `ORDER BY customers DESC` is useful for display but masks the waterfall. For pipeline analysis, order by the funnel stage sequence defined in `funnel/funnel-stages.md`.

## Use When
"Show me the full funnel", "what's the funnel breakdown?", "where are customers dropping off?"
