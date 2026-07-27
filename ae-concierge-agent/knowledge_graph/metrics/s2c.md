---
type: metric
status: current
last_updated: 2026-04-20
links:
  - "[[franchise-starts]]"
  - "[[franchise-completes]]"
  - "[[ae-concierge-sto]]"
  - "[[franchise-period-cumulative]]"
---

# S2C — Start to Complete

## Definition
Conversion rate from Franchise Starts to Franchise Completes. Measures how well started returns progress all the way through completion.

## Formula
```
S2C = Franchise Completes / Franchise Starts
```

Both components must use concierge-attributed values per VF-20:
- Start: `pam_start_date >= contact_start_ts`
- Complete: `pam_complete_date >= contact_start_ts AND pam_start_date >= contact_start_ts`

## Season Target (TY25)
**53%** — per program owner, 2026-04-20.

ITT calculation: `S2C_actual_rate / 0.53 * 100`, rendered as **bare integer with no % sign** per VF-22 (e.g. `ITT: 113`).

## Source
Both components available in `<REDACTED_TABLE>`:
- Numerator: `franchise_complete_auth_cum`
- Denominator: `franchise_start_auth_cumulative`

## TY25 Season Actual (thru 2026-04-16)
| Franchise Starts | Franchise Completes | S2C | Target | ITT |
|---:|---:|---:|---:|---:|
| 54,002 | 32,316 | **60%** | 53% | **113** |

## Interpretation
- **S2C > target** → starts are high-quality — customers who began a return finished at a high rate
- **S2C < target** → customers are starting but dropping mid-flow; investigate SKU-mix, appointment miss rate, or post-start support

## Related Nodes
- [[et2s]] — prior-stage conversion (Handled → Starts)
- [[franchise-starts]] — denominator
- [[franchise-completes]] — numerator
- [[franchise-period-cumulative]] — SQL pattern
