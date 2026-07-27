---
type: metric
status: current
last_updated: 2026-04-10
links:
  - "[[franchise-starts]]"
  - "[[ty25-forecast-target]]"
  - "[[daily-kpi-thresholds]]"
---

# Franchise Start ITT

## Formula
```
ITT = franchise_start_actual / franchise_start_target * 100 (integer)
```

## Target Source
`ty25_forecast_target.csv` — match `fcst_date = yesterday`, column: `franchise_start`

## Thresholds
- >= 100% → green
- 85–99% → yellow
- < 85% → red

## Related Nodes
- [[franchise-starts]] — actual value
- [[ty25-forecast-target]] — target source
