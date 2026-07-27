---
type: metric
status: current
last_updated: 2026-04-20
links:
  - "[[handled-customers]]"
  - "[[franchise-starts]]"
  - "[[ae-concierge-sto]]"
  - "[[franchise-period-cumulative]]"
---

# ET2S — Engaged Traffic to Start

## Definition
Conversion rate from Handled Customers ("engaged traffic" past IVA) to Franchise Starts. Measures how effectively concierge interactions turn into franchise starts.

## Formula
```
ET2S = Franchise Starts / Handled Customers
```

Both components must use concierge-attributed values per VF-20 (franchise start requires `pam_start_date >= contact_start_ts`).

## Season Target (TY25)
**25%** — per program owner, 2026-04-20.

ITT calculation: `ET2S_actual_rate / 0.25 * 100`, rendered as **bare integer with no % sign** per VF-22 (e.g. `ITT: 152`).

## Source
Both numerator and denominator available in `<REDACTED_TABLE>`:
- Numerator: `franchise_start_auth_cumulative`
- Denominator: `cumulative_actuals`

## TY25 Season Actual (thru 2026-04-16)
| Handled Customers | Franchise Starts | ET2S | Target | ITT |
|---:|---:|---:|---:|---:|
| 141,941 | 54,002 | **38%** | 25% | **152** |

## Interpretation
- **ET2S > target** → concierge is converting customers efficiently; volume gap (if any) is upstream (IVA, marketing, intake)
- **ET2S < target** → conversion problem within the concierge interaction itself (handoff quality, appt scheduling friction)

## Related Nodes
- [[handled-customers]] — denominator
- [[franchise-starts]] — numerator
- [[s2c]] — next-stage conversion (Starts → Completes)
- [[franchise-period-cumulative]] — SQL pattern
