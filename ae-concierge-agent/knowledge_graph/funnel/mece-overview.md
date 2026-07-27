---
type: funnel
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-mece]]"
  - "[[expert-handoff-rate]]"
  - "[[funnel-stages]]"
  - "[[start-status-logic]]"
  - "[[denominator-rules]]"
---

# MECE Funnel — Overview

## What Is MECE?
Mutually Exclusive, Collectively Exhaustive classification of customer outcomes after being handled by a concierge agent. Every handled customer lands in exactly one funnel stage — no overlaps, no gaps.

## Purpose
Measures how effectively concierge agents convert not-started customers into expert handoffs (appointments, warm transfers). This is the core conversion metric for the AE Concierge program.

## Funnel Flow
```
Customer calls in
  → Handled by concierge agent
    → Customer start status classified:
        ├── not started in TY25 ─────────────┐
        ├── not started before contact ──────┤ ← Expert Handoff denominator
        └── started before contact ──────────┘   (excluded from denominator)
          → Funnel stage assigned:
              ├── appt sched ────────────────┐
              ├── fs warm transfer ──────────┤
              ├── diwm warm transfer ────────┤ ← Expert Handoff numerator
              ├── pyr warm transfer ─────────┤
              ├── biztax warm transfer ──────┘
              ├── ps transfer ───────────────── (excluded from numerator)
              └── (other stages) ───────────── (non-handoff outcomes)
```

## Source Table
`<REDACTED_TABLE>` — see [[ae-concierge-mece]]

## Key Design Decisions
1. **Denominator excludes "started before contact"** — these customers already began their return; measuring handoff rate on them would dilute the metric
2. **ps transfer excluded from numerator** — by design, PS transfers are not counted as expert handoffs
3. **funnel_customer_phone, not customer_phone** — the MECE table uses its own phone column

## Related Nodes
- [[ae-concierge-mece]] — source table
- [[funnel-stages]] — stage definitions
- [[start-status-logic]] — start status classification
- [[denominator-rules]] — denominator logic
- [[expert-handoff-rate]] — the metric this funnel serves
