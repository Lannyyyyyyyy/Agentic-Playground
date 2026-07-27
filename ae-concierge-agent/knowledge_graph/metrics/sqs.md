---
type: metric
status: current
last_updated: 2026-04-21
source_of_truth: <REDACTED> <REDACTED> (2026-04-21, #ae-concierge-eos-learnings)
links:
  - "[[ae-concierge-scorecard]]"
  - "[[scorecard-pivot]]"
  - "[[sas]]"
  - "[[sqs-raw-query]]"
---

# SQS (Service Quality Score) — AE

## Definition
AI-evaluated score measuring service quality on concierge calls. Score is 0–100 (percent of eligible markers satisfied). AE-specific — `Service_Type = 'CONCIERGE'` distinguishes from TTLA/PS/FS SQS which use different Service_Type values.

Launched in the Concierge Scorecard Dashboard on **2026-01-09**.

## Nine Service Markers
Each marker has a numerator/denominator pair. All nine contribute equally to the aggregate SQS score.

| # | Marker | Meaning |
|---|--------|---------|
| 1 | Greeting | Agent properly greeted the customer |
| 2 | Introduction | Agent introduced themselves by name |
| 3 | Customer Name | Agent used the customer's name |
| 4 | Disconnect | Call did not disconnect unexpectedly |
| 5 | Avoidance | Agent did not avoid the customer's question |
| 6 | Escalation | Agent handled escalation appropriately |
| 7 | Empathy | Agent demonstrated empathy |
| 8 | Expectation | Agent set clear expectations |
| 9 | Ownership | Agent took ownership of the issue |

## Target
**85%** (constant since launch)

## Season Actuals (TY25, corrected 2026-04-22)

**Weekly SQS values from `cp_genai_qos_marker_data_raw_data` joined to concierges CTE (<REDACTED> <REDACTED>'s canonical SQL). Filter: `access_rule IN ('CTG Concierge Agent Tier 1', 'CTG Alt Source Concierge Agent Tier 1', 'CTG Concierge Manager Manager')`.**

| Week Start | SQS % |
|---|---:|
| 2026-01-05 | 93.4% |
| 2026-01-12 | 93.6% |
| 2026-01-19 | 93.5% |
| 2026-01-26 | 93.2% |
| 2026-02-02 | 92.3% |
| 2026-02-09 | **92.2%** (low) |
| 2026-02-16 | 92.9% |
| 2026-02-23 | 93.2% |
| 2026-03-02 | 92.9% |
| 2026-03-09 | 93.0% |
| 2026-03-16 | 93.6% |
| 2026-03-23 | 93.3% |
| 2026-03-30 | 93.5% |
| 2026-04-06 | 93.4% |
| 2026-04-13 | **93.8%** (peak, stable weeks) |
| 2026-04-20 | 94.3% (small sample, ~305 denom) |

**Season summary:**
- Range: **92.2% – 94.3%** (or 92.2 – 93.8% excluding small-sample final week)
- Typical: **93%**
- **Hit 85% target EVERY week** — no misses
- Weighted season average ≈ 93.2% (~8pp above target)
- **Service quality was both stable AND substantially above target** across the season

**Contrast with SAS:** same agents, same window, but SAS ran 62–66% — never hit the 80% target. Concierges are excellent at service delivery but have a structural gap in sales-motion adherence. This is the TY25 quality headline.

## Earlier (incorrect) numbers — DO NOT USE

On 2026-04-21 I initially queried this table WITHOUT the concierges CTE filter, which aggregated all Service_Types (TTLA, PS, FS, etc.) producing numbers that looked like 83–88%. Those numbers are **wrong for AE Concierge**. Always use the concierges CTE join per <REDACTED>'s canonical SQL in `sql-patterns/sqs-raw-query.md`. See VF-33 for the corrected interpretation.

## Two Query Paths

### Path 1 — Scorecard pivot (fast, daily)
Source: `<REDACTED_TABLE>`

| metric_name | role |
|-------------|------|
| `sqs_numerator` | numerator |
| `sqs_denominator` | denominator |

```sql
SELECT
  reporting_date,
  ROUND(100.0 * SUM(CASE WHEN metric_name = 'sqs_numerator'   THEN metric_value END)
              / NULLIF(SUM(CASE WHEN metric_name = 'sqs_denominator' THEN metric_value END), 0), 1) AS sqs_pct
FROM <REDACTED_TABLE>
WHERE year_part = 2025
  AND reporting_date >= DATE '2026-01-09'
GROUP BY 1 ORDER BY 1
```

### Path 2 — Raw marker detail (granular)
Source: `<REDACTED_TABLE>` joined to expert lifecycle.

Use when you need:
- Per-marker breakdown (is Empathy dragging the score?)
- By-concierge-type or by-manager analysis
- Specific marker trend over time

See [[sqs-raw-query]] for <REDACTED>'s canonical SQL.

## Documentation Links
- [SQS Design Doc](<REDACTED_GDOC_LINK>)
- [Quality of Service — Tech Driven Expert Behavioral Markers](<REDACTED_GDOC_LINK>)

## Common Errors
- Using TTLA/PS SQS definition for AE — different Service_Type filter
- Using `year_part = '2025'` (string) → returns 0 rows silently
- Summing metric_value directly — SQS is a ratio; always pivot + divide
- Querying before 2026-01-09 — no SQS data exists

## Related Nodes
- [[ae-concierge-scorecard]] — pre-aggregated scorecard table
- [[scorecard-pivot]] — pivot SQL pattern
- [[sqs-raw-query]] — raw marker SQL
- [[sas]] — sibling AE quality metric
