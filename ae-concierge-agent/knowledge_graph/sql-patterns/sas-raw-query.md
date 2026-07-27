---
type: sql_pattern
status: current
last_updated: 2026-04-21
source_of_truth: <REDACTED> <REDACTED> (2026-04-21, #ae-concierge-eos-learnings)
links:
  - "[[sas]]"
  - "[[ae-concierge-scorecard]]"
---

# SAS Raw Query — per-call, per-marker detail

## When to Use
Use this query when you need granular SAS data per call, per marker, or per concierge. For daily aggregate SAS by date, use the scorecard pivot in [[scorecard-pivot]].

## Canonical SQL (from <REDACTED> <REDACTED>)

```sql
SELECT
    sas.Contact_id AS sas_contact_id,
    DATE(cct.contact_start_ts) AS sas_contact_date,
    cct.agent_corp_id AS sas_corp_id,
    el.corp_login AS sas_corp_login,
    el.partner_manager_name AS sas_partner_manager_name,
    CASE
        WHEN state = 'FL' THEN 'Orlando'
        WHEN state = 'MI' THEN 'Farmington Hills'
        WHEN state = 'CA' THEN 'San Diego'
        ELSE 'Other'
    END AS sas_concierge_location,

    sas.Sales_eligibility_flag,
    sas.Sales_Eligibility,

    -- Marker 1: Open-Ended Discovery
    sas.open_ended_discovery_classification                                 AS marker_1_open_ended_discovery,
    CAST(sas.open_ended_discovery_verbatims AS varchar(65535))              AS marker_1_open_ended_discovery_verbatims,
    CAST(sas.open_ended_discovery_chain_of_thought AS varchar(65535))       AS <REDACTED_GDOC_ID>,

    -- Marker 2: Key Customer Info
    sas.key_customer_info_classification                                    AS marker_2_key_customer_info,
    CAST(sas.key_customer_info_verbatims AS varchar(65535))                 AS marker_2_key_customer_info_verbatims,
    CAST(sas.key_customer_info_chain_of_thought AS varchar(65535))          AS <REDACTED_GDOC_ID>,

    -- Marker 3: Offer Mention (retired 2026-04-01)
    sas.offer_mention                                                       AS marker_3_offer_mention,
    CAST(sas.offer_mention_verbatim AS varchar(65535))                      AS marker_3_offer_mention_verbatim,
    CAST(sas.offer_mention_chain_of_thought AS varchar(65535))              AS marker_3_offer_mention_chain_of_thought,

    -- Marker 4: Emphasized Value
    sas.Emphasized_Value                                                    AS marker_4_emphasized_value,
    CAST(sas.Emphasized_Value_chain_of_thought AS varchar(65535))           AS <REDACTED_GDOC_ID>,

    -- Marker 5: Clear Next Steps
    sas.Clear_Next_Steps_Confirmed                                          AS marker_5_clear_next_steps,
    CAST(sas.<REDACTED_GDOC_ID> AS varchar(65535)) AS <REDACTED_GDOC_ID>,

    -- SAS Score Components
    sas.sas_numerator   AS sas_detail_numerator,
    sas.sas_denominator AS sas_detail_denominator,
    sas.sas_score       AS sas_detail_score

FROM <REDACTED_TABLE> sas

INNER JOIN <REDACTED_TABLE> cct
    ON sas.Contact_id = cct.agent_source_key

INNER JOIN <REDACTED_TABLE> el
    ON cct.agent_corp_id = el.corp_id
    AND el.current_row_ind = 'Y'

WHERE 1=1
  AND sas.Sales_eligibility_flag = 'Eligible'
  AND el.access_rule IN ('CTG Concierge Agent Tier 1',
                         'CTG Alt Source Concierge Agent Tier 1',
                         'CTG Concierge Manager Manager')
```

## Guardrails
- **Always filter** `Sales_eligibility_flag = 'Eligible'` — non-eligible calls (tech support, pure service) are not graded and will inflate the denominator
- **Always join to expert lifecycle with `current_row_ind = 'Y'`** — otherwise you get historical rows for agents
- **access_rule filter** is required to scope to concierges only (excludes TTLA/PS/FS)
- **No year_part filter needed** — this table is scoped via contact_start_ts join
- **Offer Mention (marker 3)** was retired 2026-04-01. For dates ≥ 4/1, exclude marker 3 from target comparisons (4 active markers, target 75%)

## Typical Queries

### Daily SAS by concierge location
```sql
WITH base AS ( /* query above */ )
SELECT
  sas_contact_date,
  sas_concierge_location,
  COUNT(*) AS eligible_calls,
  ROUND(100.0 * SUM(sas_detail_numerator) / NULLIF(SUM(sas_detail_denominator), 0), 1) AS sas_pct
FROM base
GROUP BY 1, 2 ORDER BY 1, 2
```

### Weakest marker this week
```sql
WITH base AS ( /* query above, limited to last 7 days */ )
SELECT
  'marker_1_open_ended_discovery' AS marker, ROUND(100.0 * SUM(CASE WHEN marker_1_open_ended_discovery = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pass_rate FROM base
UNION ALL
SELECT 'marker_2_key_customer_info',   ROUND(100.0 * SUM(CASE WHEN marker_2_key_customer_info = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) FROM base
UNION ALL
SELECT 'marker_4_emphasized_value',    ROUND(100.0 * SUM(CASE WHEN marker_4_emphasized_value = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) FROM base
UNION ALL
SELECT 'marker_5_clear_next_steps',    ROUND(100.0 * SUM(CASE WHEN marker_5_clear_next_steps = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) FROM base
ORDER BY pass_rate ASC
```

## Related Nodes
- [[sas]] — metric definition and targets
- [[scorecard-pivot]] — faster query path for aggregate SAS
- [[ae-concierge-scorecard]] — pre-aggregated scorecard table
