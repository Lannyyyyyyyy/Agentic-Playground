---
type: metric
status: current
last_updated: 2026-07-07T21:04:35Z
links:
  - "[[handled-customers]]"
  - "[[ae-concierge-sto]]"
  - "[[daily-kpi-thresholds]]"
---

# Handled Customer ITT

## Definition (season-aware, corrected 2026-07-07)

The official target (`<REDACTED_TABLE>`, surfaced in master_lh as `target_handled`) is a daily forecast of **NEW handled customers** — each `customer_phone` counts once per season, on its first-ever handled date (STO pipeline CTE `a` in `<ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_sto.sql`). It is **NOT** a target for total distinct customers handled in a day.

```
Season mode: in_season = (daily tgt_new_handled >= 100); NULL/missing → off-season

In-season:
  Daily ITT  = daily_new_handled / tgt_new_handled * 100
  7-day ITT  = <REDACTED_TABLE>  (use directly)
  Season ITT = <REDACTED_TABLE>

Off-season:
  Season ITT = <REDACTED_TABLE>  (the ONLY valid ITT)
  daily_new_handled = delta of <REDACTED_TABLE>
```

## FORBIDDEN formula

```
ITT = handled_customer / target_handled * 100   -- WRONG in all seasons
```

Numerator counts ALL distinct customers handled that day (incl. repeat callers); denominator is a NEW-customer target. In-season this inflated ITT by ~15–20pts (e.g. 2026-04-06: 92% shown vs 76.5% true); off-season it exploded (2026-07-06: 336/18 = 1,867%). Bug fixed 2026-07-07.

## Why daily/7-day ITT is off-season-invalid

The TY25 forecast winds down to ~3–25 new customers/day after the season while actual new customers keep running 150–300/day (program extension through 7/31). Daily ITT ≈ 1,000%+ is a forecast-assumption artifact, not performance signal. Season-cumulative ITT (49.1% as of 2026-07-06) remains meaningful.

## Thresholds (apply to whichever ITT is displayed per season mode)
- >= 100% → green
- 85–99% → yellow
- < 85% → red

## Related Nodes
- [[handled-customers]] — the daily ops volume metric (all distinct handled; still reported, just never divided by target_handled)
- [[ae-concierge-sto]] — source of official cumulative/7d ITT
- [[daily-kpi-thresholds]] — threshold definitions
