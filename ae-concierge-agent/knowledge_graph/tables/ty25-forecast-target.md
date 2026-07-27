---
type: table
status: current
last_updated: 2026-04-10
links:
  - "[[franchise-start-itt]]"
  - "[[franchise-complete-itt]]"
---

# ty25_forecast_target.csv

Local CSV file with daily franchise targets. Human-edited — do not auto-modify.

## Location
- Repo: `data/ty25_forecast_target.csv` (relative to agent repo root)
- Also at: `~/Downloads/TY25 Concierge Performance Data Insights - TY25 Forecast_Target.csv`
- Databricks: `/Users/<REDACTED_EMAIL>/concierge-kpi/ty25_forecast_target.csv`

## Key Columns

| Column | Type | Notes |
|--------|------|-------|
| `fcst_date` | DATE | Forecast date — match to yesterday for daily digest |
| `franchise_start` | INT | Daily franchise start target |
| `franchise_complete` | INT | Daily franchise complete target |

## Usage
Match `fcst_date = yesterday` to get today's target values. Sum over 7-day window for rolling targets.

## Related Nodes
- [[franchise-start-itt]], [[franchise-complete-itt]] — ITT calculations using these targets
