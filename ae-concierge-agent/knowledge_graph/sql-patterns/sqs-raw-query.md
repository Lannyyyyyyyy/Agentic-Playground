---
type: sql_pattern
status: current
last_updated: 2026-04-21
source_of_truth: <REDACTED> <REDACTED> (2026-04-21, #ae-concierge-eos-learnings)
links:
  - "[[sqs]]"
  - "[[ae-concierge-scorecard]]"
---

# SQS Raw Query — per-call, per-marker detail

## When to Use
Use this query for granular SQS data per call, per marker, or per concierge. For daily aggregate SQS, use the scorecard pivot.

## Canonical SQL (from <REDACTED> <REDACTED>)

```sql
WITH concierges AS (
  SELECT
      corp_id              AS concierge_corp_id,
      corp_login           AS concierge_corp_login,
      access_rule,
      partner_manager_name AS manager_name,
      manager_corplogin_m1 AS manager_corp_login,
      CASE
        WHEN state = 'FL' THEN 'Orlando'
        WHEN state = 'MI' THEN 'Farmington Hills'
        WHEN state = 'CA' THEN 'San Diego'
        ELSE 'Other'
      END AS concierge_type
  FROM dlprd.<REDACTED_TABLE>
  WHERE current_row_ind = 'Y'
    AND access_rule IN ('CTG Concierge Agent Tier 1',
                        'CTG Alt Source Concierge Agent Tier 1',
                        'CTG Concierge Manager Manager')
)

SELECT
    call_date                   AS sqs_call_date,
    concierge_corp_login        AS sqs_concierge_corp_login,
    concierge_type              AS sqs_concierge_type,
    manager_name                AS sqs_manager_name,

    -- Per-marker numerator/denominator (9 markers)
    SUM(greeting_numerator)         AS greeting_numerator,
    SUM(greeting_denominator)       AS greeting_denominator,
    SUM(introduction_numerator)     AS introduction_numerator,
    SUM(introduction_denominator)   AS introduction_denominator,
    SUM(customer_name_numerator)    AS customer_name_numerator,
    SUM(customer_name_denominator)  AS customer_name_denominator,
    SUM(disconnect_numerator)       AS disconnect_numerator,
    SUM(disconnect_denominator)     AS disconnect_denominator,
    SUM(avoidance_numerator)        AS avoidance_numerator,
    SUM(avoidance_denominator)      AS avoidance_denominator,
    SUM(escalation_numerator)       AS escalation_numerator,
    SUM(escalation_denominator)     AS escalation_denominator,
    SUM(empathy_numerator)          AS empathy_numerator,
    SUM(empathy_denominator)        AS empathy_denominator,
    SUM(expectation_numerator)      AS expectation_numerator,
    SUM(expectation_denominator)    AS expectation_denominator,
    SUM(ownership_numerator)        AS ownership_numerator,
    SUM(ownership_denominator)      AS ownership_denominator,

    -- Aggregate SQS
    SUM(SQS_numerator)   AS sqs_detail_numerator,
    SUM(SQS_denominator) AS sqs_detail_denominator,
    SUM(SQS_numerator) / NULLIF(SUM(SQS_denominator), 0) AS SQS
FROM <REDACTED_TABLE> s
INNER JOIN concierges c
    ON s.leg_agent = c.concierge_corp_login
GROUP BY 1, 2, 3, 4
```

## Guardrails
- **Always join to expert lifecycle CTE** with `current_row_ind = 'Y'` and concierge access rules — otherwise you get TTLA/PS/FS agents
- **Key: leg_agent → corp_login** — this is the join key into the raw marker data
- **No concierge_type filter in the raw table** — scoping is done entirely via the CTE
- Aggregate is stable even without year_part since data only exists from 2026-01-09 onwards

## Typical Queries

### Per-marker pass rate this week
```sql
WITH base AS ( /* query above, limited to last 7 days */ )
SELECT
  'greeting'      AS marker, ROUND(100.0 * SUM(greeting_numerator)      / NULLIF(SUM(greeting_denominator),0),      1) AS pass_rate FROM base
UNION ALL SELECT 'introduction',   ROUND(100.0 * SUM(introduction_numerator)   / NULLIF(SUM(introduction_denominator),0),   1) FROM base
UNION ALL SELECT 'customer_name',  ROUND(100.0 * SUM(customer_name_numerator)  / NULLIF(SUM(customer_name_denominator),0),  1) FROM base
UNION ALL SELECT 'disconnect',     ROUND(100.0 * SUM(disconnect_numerator)     / NULLIF(SUM(disconnect_denominator),0),     1) FROM base
UNION ALL SELECT 'avoidance',      ROUND(100.0 * SUM(avoidance_numerator)      / NULLIF(SUM(avoidance_denominator),0),      1) FROM base
UNION ALL SELECT 'escalation',     ROUND(100.0 * SUM(escalation_numerator)     / NULLIF(SUM(escalation_denominator),0),     1) FROM base
UNION ALL SELECT 'empathy',        ROUND(100.0 * SUM(empathy_numerator)        / NULLIF(SUM(empathy_denominator),0),        1) FROM base
UNION ALL SELECT 'expectation',    ROUND(100.0 * SUM(expectation_numerator)    / NULLIF(SUM(expectation_denominator),0),    1) FROM base
UNION ALL SELECT 'ownership',      ROUND(100.0 * SUM(ownership_numerator)      / NULLIF(SUM(ownership_denominator),0),      1) FROM base
ORDER BY pass_rate ASC
```

### By concierge_type
```sql
WITH base AS ( /* query above */ )
SELECT
  sqs_concierge_type,
  SUM(sqs_detail_numerator)   AS num,
  SUM(sqs_detail_denominator) AS denom,
  ROUND(100.0 * SUM(sqs_detail_numerator) / NULLIF(SUM(sqs_detail_denominator), 0), 1) AS sqs_pct
FROM base
GROUP BY 1 ORDER BY sqs_pct DESC
```

## Related Nodes
- [[sqs]] — metric definition and target
- [[scorecard-pivot]] — faster query path for aggregate SQS
- [[ae-concierge-scorecard]] — pre-aggregated scorecard table
