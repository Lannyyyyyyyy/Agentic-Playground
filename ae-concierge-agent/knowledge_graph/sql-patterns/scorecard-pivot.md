---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-scorecard]]"
  - "[[sas]]"
  - "[[sqs]]"
  - "[[concierge-comp-starts]]"
---

# AE Scorecard Pivot — Full Metrics

Pivots ae_concierge_scorecard_metrics into a single-row-per-date format with all AE metrics.

```sql
SELECT
  reporting_date,
  SUM(CASE WHEN metric_name = 'handled_customers' THEN metric_value END) AS handled_customers,
  SUM(CASE WHEN metric_name = 'franchise_starts' THEN metric_value END) AS franchise_starts,
  SUM(CASE WHEN metric_name = 'franchise_completes' THEN metric_value END) AS franchise_completes,
  SUM(CASE WHEN metric_name = 'franchise_start_total_revenue' THEN metric_value END) AS franchise_revenue,
  SUM(CASE WHEN metric_name = 'concierge_comp_starts' THEN metric_value END) AS comp_starts,
  SUM(CASE WHEN metric_name = 'sas_numerator' THEN metric_value END) AS sas_num,
  SUM(CASE WHEN metric_name = 'sas_denominator' THEN metric_value END) AS sas_den,
  SUM(CASE WHEN metric_name = 'sqs_numerator' THEN metric_value END) AS sqs_num,
  SUM(CASE WHEN metric_name = 'sqs_denominator' THEN metric_value END) AS sqs_den,
  ROUND(100.0 * SUM(CASE WHEN metric_name = 'sas_numerator' THEN metric_value END) /
    NULLIF(SUM(CASE WHEN metric_name = 'sas_denominator' THEN metric_value END), 0), 1) AS sas,
  ROUND(100.0 * SUM(CASE WHEN metric_name = 'sqs_numerator' THEN metric_value END) /
    NULLIF(SUM(CASE WHEN metric_name = 'sqs_denominator' THEN metric_value END), 0), 1) AS sqs
FROM <REDACTED_TABLE>
WHERE metric_type = 'actual'
  AND calculation_type = 'expert_daily'
  AND year_part = 2025
  AND reporting_date >= DATE_SUB(CURRENT_DATE(), 7)
  AND reporting_date < CURRENT_DATE()
GROUP BY reporting_date
ORDER BY reporting_date
```

## Performance Notes

1. **CRITICAL: year_part filter** — `year_part = 2025` (BIGINT) is the partition key. This is the single most important optimization — string `'2025'` triggers a full table scan returning 0 rows.
2. **Pivot via CASE/SUM** — this is the standard Databricks pattern. No UDF or PIVOT keyword needed.
3. **Pre-aggregated source** — `ae_concierge_scorecard_metrics` is already aggregated upstream. This query is fast (<5s) even without additional optimization.
4. **AQE handles the SUM/NULLIF** — no manual optimization needed for the ratio calculations.

## CRITICAL: year_part = 2025 (BIGINT, not string)
