---
type: funnel
status: current
last_updated: 2026-04-10
links:
  - "[[ae-concierge-mece]]"
  - "[[denominator-rules]]"
---

# Start Status Logic

## detailed_start_status Values

| Value | Meaning | In Handoff Denominator? |
|-------|---------|:-----------------------:|
| `not started in TY25` | Customer has never started a TY25 return | Yes |
| `not started before contact` | Customer had not started a return before this contact | Yes |
| `started before contact` | Customer already started a return before contacting concierge | **No** |

## Why "Started Before Contact" Is Excluded
These customers already began their tax return before calling. The concierge program's value proposition is converting **not-started** customers into expert-assisted filers. Including already-started customers would dilute the handoff rate and misrepresent program effectiveness.
