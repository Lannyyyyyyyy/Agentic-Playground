---
type: threshold
status: current
last_updated: 2026-04-20
links:
  - "[[handled-customer-itt]]"
  - "[[handle-rate]]"
  - "[[aht]]"
  - "[[expert-handoff-rate]]"
  - "[[franchise-start-itt]]"
  - "[[franchise-complete-itt]]"
  - "[[et2s]]"
  - "[[s2c]]"
---

# Daily KPI Thresholds

## ITT Render Convention (VF-22)

All ITT values are rendered as **bare integers with no `%` sign** (e.g. `ITT: 48`, not `48%` or `47.7%`). ITT is an attainment index, not a percentage. Raw rates (handle rate, ET2S raw, S2C raw, etc.) still carry `%`. Thresholds below apply to the integer ITT value.

## Handled Customer ITT
| Condition | Flag |
|-----------|------|
| >= 100 | :white_check_mark: green |
| 85–99 | :large_yellow_circle: yellow |
| < 85 | :red_circle: red |

## Handle Rate
| Condition | Flag |
|-----------|------|
| > 95% | :white_check_mark: green |
| 90–95% | :large_yellow_circle: yellow |
| < 90% | :red_circle: red |

## AHT
| Condition | Flag |
|-----------|------|
| < 10 min | :white_check_mark: green |
| 10–11 min | :large_yellow_circle: yellow |
| > 11 min | :red_circle: red |

## Expert Handoff Rate
Compare yesterday to prior 6-day average:
| Condition | Flag |
|-----------|------|
| Within 5pts | :white_check_mark: green |
| 5–10pts below | :large_yellow_circle: yellow |
| > 10pts below | :red_circle: red |

## Franchise Start ITT / Franchise Complete ITT
| Condition | Flag |
|-----------|------|
| >= 100 | :white_check_mark: green |
| 85–99 | :large_yellow_circle: yellow |
| < 85 | :red_circle: red |

## ET2S (season target 25%)
Applied to cumulative season value, not daily. Daily ET2S swings widely.
| Condition | Flag |
|-----------|------|
| ITT >= 100 (raw >= 25%) | :white_check_mark: green |
| ITT 85–99 (raw 21.3–24.9%) | :large_yellow_circle: yellow |
| ITT < 85 (raw < 21.3%) | :red_circle: red |

## S2C (season target 53%)
Applied to cumulative season value, not daily.
| Condition | Flag |
|-----------|------|
| ITT >= 100 (raw >= 53%) | :white_check_mark: green |
| ITT 85–99 (raw 45–52.9%) | :large_yellow_circle: yellow |
| ITT < 85 (raw < 45%) | :red_circle: red |

## Root Cause Triggers (only if yellow/red)
- ITT < 100: check if offered_cc_id >15% below 7-day avg
- Handle rate yellow/red: flag "Handle rate at X%"
- AHT yellow/red: flag "AHT at X min — above target"
- Expert handoff dropped >5pp vs prior 6d avg: flag with delta
- Keep to 1–3 bullets max
