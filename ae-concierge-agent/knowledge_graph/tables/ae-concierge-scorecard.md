---
type: table
status: current
last_updated: 2026-04-10
links:
  - "[[sas]]"
  - "[[sqs]]"
  - "[[concierge-comp-starts]]"
  - "[[scorecard-pivot]]"
---

# ae_concierge_scorecard_metrics

`<REDACTED_TABLE>`

Pre-aggregated daily concierge scorecard metrics. All AE concierge-level metrics stored here. Exclusive source for SAS, SQS, comp starts, assumed ARPC.

## Grain
One row per: `metric_name x metric_type x calculation_type x year_part x concierge x reporting_date`

## CRITICAL: year_part is BIGINT (NOT STRING)

| Correct | Wrong |
|---------|-------|
| `year_part = 2025` | `year_part = '2025'` — silently returns 0 rows |

## Standard Query Filters
```sql
WHERE metric_type = 'actual'
  AND calculation_type = 'expert_daily'
  AND year_part = 2025  -- BIGINT, unquoted
```

## Available metric_name Values

| metric_name | Type | Data Start |
|-------------|------|-----------|
| `handled_customers` | count | 2025-09-29 |
| `scheduled_customer_appointments` | count | 2025-09-29 |
| `fs_warm_transfer_customer` | count | 2025-09-29 |
| `completed_customer_appointments` | count | 2025-09-29 |
| `franchise_starts` | count | 2025-11-15 |
| `franchise_start_total_revenue` | sum | 2025-11-15 |
| `franchise_completes` | count | 2025-11-15 |
| `sqs_numerator` | numerator | TY25 |
| `sqs_denominator` | denominator | TY25 |
| `sas_numerator` | numerator | 2026-01-01 |
| `sas_denominator` | denominator | 2026-01-01 |
| `concierge_comp_starts` | count | 2026-01-01 |

## Key Columns

| Column | Type | Notes |
|--------|------|-------|
| `metric_value` | DECIMAL(19,6) | The metric value |
| `reporting_date` | DATE | Date of metric |
| `concierge_corp_id` | STRING | Agent corp ID |
| `concierge_name` | STRING | Agent display name |
| `concierge_location` | STRING | Orlando / Farmington Hills / San Diego / Other |
| `partner_manager_name` | STRING | Manager hierarchy |

## Related Nodes
- [[sas]], [[sqs]], [[concierge-comp-starts]] — metrics from this table
- [[scorecard-pivot]] — full pivot SQL pattern
