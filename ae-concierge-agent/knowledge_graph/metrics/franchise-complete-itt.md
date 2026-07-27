---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[franchise-completes]]"
  - "[[ty25-forecast-target]]"
  - "[[daily-kpi-thresholds]]"
---

# Franchise Complete ITT

## Formula
```
ITT = franchise_complete_actual / franchise_complete_target * 100 (integer)
```

## Target Source
`ty25_forecast_target.csv` — match `fcst_date = yesterday`, column: `franchise_complete`

## Thresholds
- >= 100% → green
- 85–99% → yellow
- < 85% → red

## Related Nodes
- [[franchise-completes]] — actual value
- [[ty25-forecast-target]] — target source
