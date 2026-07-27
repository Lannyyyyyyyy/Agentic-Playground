---
type: table
status: current
last_updated: 2026-04-10
links:
  - "[[expert-handoff-rate]]"
  - "[[expert-handoff-trend]]"
  - "[[expert-handoff-by-type]]"
  - "[[mece-overview]]"
  - "[[denominator-rules]]"
---

# ae_concierge_mece

`<REDACTED_TABLE>`

MECE (Mutually Exclusive, Collectively Exhaustive) funnel table for AE Concierge expert handoff analysis. This is the ONLY source for expert handoff rate — never use master_lh for this metric.

## Key Columns

| Column | Type | Notes |
|--------|------|-------|
| `contact_start_ts` | TIMESTAMP | Contact start — use `CAST(... AS DATE)` or `date()` for date filters |
| `funnel_customer_phone` | STRING | Customer phone in funnel context — use this, NOT `customer_phone` |
| `funnel_stage` | STRING | MECE funnel stage (see values below) |
| `detailed_start_status` | STRING | Customer start status relative to first contact |
| `concierge_type` | STRING | SD Concierge, FH Concierge, Orlando Concierge, Promoted Concierge |

## funnel_stage Values

| Stage | In Expert Handoff Numerator? |
|-------|:----------------------------:|
| `appt sched` | Yes |
| `fs warm transfer` | Yes |
| `diwm warm transfer` | Yes |
| `pyr warm transfer` | Yes |
| `biztax warm transfer` | Yes |
| `ps transfer` | **No** — excluded by design |
| `spanish warm transfer` | Does not exist in data |
| (other stages) | No — these are non-handoff outcomes |

## detailed_start_status Values

| Value | In Expert Handoff Denominator? |
|-------|:------------------------------:|
| `not started in TY25` | Yes |
| `not started before contact` | Yes |
| `started before contact` | **No** — excluded from handoff rate |

## Critical Gotchas

1. **Use `funnel_customer_phone`**, not `customer_phone` — they are different columns
2. **Date column:** `CAST(contact_start_ts AS DATE)` — matches dashboard definition
3. **Never use this table for handle rate or AHT** — those come from master_lh
4. **`ps transfer` is excluded** from expert handoff numerator by design

## Related Nodes
- [[expert-handoff-rate]] — the metric this table serves
- [[mece-overview]] — funnel architecture
- [[denominator-rules]] — why not-started-before-contact only
