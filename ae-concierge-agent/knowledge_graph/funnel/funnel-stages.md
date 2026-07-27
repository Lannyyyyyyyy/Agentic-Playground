---
type: funnel
status: current
last_updated: 2026-04-10
sourced_from: <ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_mece_prep.sql
links:
  - "[[ae-concierge-mece]]"
  - "[[mece-overview]]"
  - "[[mece-pipeline]]"
---

# Funnel Stages — Full 10-Stage MECE Waterfall

Each handled customer is assigned exactly ONE `funnel_stage`. First match wins (priority order). This is a strict waterfall — the SQL uses a `CASE WHEN` chain.

## Expert Handoff Stages (in numerator) — Priority 1-6

| Priority | Stage | Transfer Logic | In Expert Handoff Numerator? |
|:--------:|-------|---------------|:----------------------------:|
| 1 | `appt sched` | `appointment_create_ind = '1'` | **Yes** |
| 2 | `fs warm transfer` | `transferred_to_queue` IN FS queues | **Yes** |
| 3 | `biztax warm transfer` | `transferred_to_queue` = BizTax queue | **Yes** |
| 4 | `pyr warm transfer` | `transferred_to_queue` IN PYR queues | **Yes** |
| 5 | `spanish warm transfer` | `transferred_to_queue` IN Spanish queues | **Yes** (note: exists in SQL but your KPI digest excludes it) |
| 6 | `diwm warm transfer` | `transferred_to_queue` LIKE `<REDACTED_QUEUE>%` | **Yes** |

## Non-Handoff Stages — Priority 7-10

| Priority | Stage | Logic | In Expert Handoff Numerator? |
|:--------:|-------|-------|:----------------------------:|
| 7 | `ps transfer` | `transferred_to_queue` LIKE `%ps%` | **No** — excluded by design |
| 8 | `w/ sales opp - AE online engaged` | `first_call_dur >= 180` AND (ae_online_cta OR ae_online_appt) | **No** |
| 9 | `w/ sales opp - no AE actions` | `first_call_dur >= 180`, no AE online engagement | **No** |
| 10 | `w/o sales opportunity` | All others (call < 3 min, no transfer, no appt) | **No** |

## Transfer-to-Queue Mapping (exact values from SQL)

| Transfer Type | `transferred_to_queue` Values |
|--------------|------------------------------|
| **FS** | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` |
| **BizTax** | `<REDACTED_QUEUE>` |
| **PYR** | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` |
| **Spanish** | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` |
| **DIWM** | `LOWER(transferred_to_queue) LIKE '<REDACTED_QUEUE>%'` |
| **PS** | `LOWER(transferred_to_queue) LIKE '%ps%'` |

## Requirements for ALL Transfer Flags

Every warm transfer (stages 2-7) requires ALL of:
- `transferred_flg = 1`
- Queue: `<REDACTED_QUEUE>` OR `<REDACTED_QUEUE>` OR `<REDACTED_QUEUE>%`
- Routing profile: `<REDACTED_QUEUE>` / `_priority` / `_biz`
- `handle_seconds_dur > 60` (filters misroutes/drops)
- `LOWER(concierge_type) LIKE '%concierge%'`

## "Sales Opportunity" Logic (Stages 8-10)

Customers who didn't transfer or book an appointment are classified by engagement quality:

| Stage | First Call Duration | AE Online Engagement | Interpretation |
|-------|:------------------:|:--------------------:|----------------|
| w/ sales opp - AE online engaged | >= 180 sec (3 min) | Had CTA click or online appt | Meaningful conversation + digital engagement |
| w/ sales opp - no AE actions | >= 180 sec (3 min) | None | Meaningful conversation but phone-only |
| w/o sales opportunity | < 180 sec | Any | Too short — likely misroute, quick question, or drop |

AE Online engagement is determined by joining `auth_id` to `<REDACTED_TABLE>` (<REDACTED>'s table).

## KPI Digest vs Full MECE — Numerator Difference

The **daily KPI digest** uses a **subset** of expert handoff stages in its numerator:
```
appt sched, fs warm transfer, diwm warm transfer, pyr warm transfer, biztax warm transfer
```
It **excludes** `spanish warm transfer` from the numerator (by design — see VF-9 in validated-facts).

The **full MECE funnel** (Tableau dashboard) includes all 10 stages.

## Related Nodes
- [[ae-concierge-mece]] — source table
- [[mece-overview]] — funnel architecture
- [[mece-pipeline]] — full build pipeline (prep → mece)
- [[expert-handoff-rate]] — uses stages 1-6 (minus spanish in KPI digest)
