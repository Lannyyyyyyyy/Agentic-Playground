---
type: analytical
status: current
last_updated: 2026-04-10
sourced_from:
  - <ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_mece_prep.sql
  - <ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_mece.sql
links:
  - "[[ae-concierge-mece]]"
  - "[[expert-handoff-rate]]"
  - "[[mece-overview]]"
  - "[[funnel-stages]]"
  - "[[data-pipeline]]"
---

# MECE Pipeline — How the Funnel Table Is Built

Two-stage pipeline: `mece_prep` (customer-phone grain classification) → `mece` (join back to full master_lh).

## Stage 1: ae_concierge_mece_prep

**Grain:** One row per `customer_phone` (deduplicated to the customer level)

**Source:** `ae_concierge_master_lh` (from 2025-11-15)

### CTEs

| CTE | Purpose |
|-----|---------|
| `base` | All rows from master_lh with key columns |
| `overall` | Per-phone: first start date, first/latest contact timestamps. Filtered to inbound + offered + handled + concierge queues |
| `first_call` | First call duration per phone (ROW_NUMBER partitioned by phone, ordered by contact_start_ts) |
| `ae_online` | AE Online engagement flags via auth_id → `ae_online_master` (CTA click, appointment booked) |
| `appt` | Appointment scheduled flag (`appointment_create_ind = '1'`) |
| `fs` | FS warm transfer flag |
| `biz` | BizTax warm transfer flag |
| `pyr` | PYR warm transfer flag |
| `spanish` | Spanish warm transfer flag |
| `diwm` | DIWM warm transfer flag (queue pattern: `<REDACTED_QUEUE>%`) |
| `ps` | PS transfer flag (queue pattern: `%ps%`) |

### Transfer Flag Requirements (ALL transfers)
Every transfer flag requires ALL of these:
- `transferred_flg = 1`
- Queue: `<REDACTED_QUEUE>` OR `<REDACTED_QUEUE>` OR `<REDACTED_QUEUE>%`
- Agent routing profile: concierge, concierge_priority, or concierge_biz
- `handle_seconds_dur > 60` (minimum 60 seconds — filters out misroutes/drops)
- `LOWER(concierge_type) LIKE '%concierge%'`

### Transfer-to-Queue Mapping

| Transfer Type | `transferred_to_queue` Values |
|--------------|------------------------------|
| FS | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` |
| BizTax | `<REDACTED_QUEUE>` |
| PYR | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` |
| Spanish | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` |
| DIWM | `LOWER(transferred_to_queue) LIKE '<REDACTED_QUEUE>%'` |
| PS | `LOWER(transferred_to_queue) LIKE '%ps%'` |

### Funnel Stage Waterfall (MECE — priority order)

Each customer is assigned exactly ONE stage. First match wins:

```
1. appt sched                  → appointment_create_ind = '1'
2. fs warm transfer             → transferred to FS queues
3. biztax warm transfer         → transferred to BizTax queue
4. pyr warm transfer            → transferred to PYR queues
5. spanish warm transfer        → transferred to Spanish queues
6. diwm warm transfer           → transferred to DIWM queues (<REDACTED_QUEUE>%)
7. ps transfer                  → transferred to PS queues (%ps%)
8. w/ sales opp - AE online     → first_call_dur >= 180 AND (ae_online_cta OR ae_online_appt)
9. w/ sales opp - no AE actions → first_call_dur >= 180 AND no AE online engagement
10. w/o sales opportunity        → all others (call < 3 min, no transfer, no appt)
```

### Start Status Classification

| Value | Logic |
|-------|-------|
| `not started in TY25` | `first_start_date IS NULL` |
| `started before contact` | `first_start_date < DATE(first_contact_ts)` |
| `not started before contact` | `first_start_date >= DATE(first_contact_ts)` (started on or after first contact) |

### Key Insight: "Sales Opportunity" Tiers
Customers who didn't get transferred or book an appointment are split by engagement quality:
- **With sales opportunity (AE online engaged):** Call lasted 3+ minutes AND customer had prior AE Online engagement (CTA click or appointment booked online)
- **With sales opportunity (no AE actions):** Call lasted 3+ minutes but no AE Online history
- **Without sales opportunity:** Call < 3 minutes, no transfer, no appointment — likely misroutes, quick PS questions, or drops

## Stage 2: ae_concierge_mece

**Grain:** Same as `ae_concierge_master_lh` (one row per call leg) — enriched with phone-level funnel classification

**Build:** Simple LEFT JOIN:
```sql
SELECT a.*, b.customer_phone AS funnel_customer_phone, b.funnel_stage, b.detailed_start_status, ...
FROM ae_concierge_master_lh a
LEFT JOIN ae_concierge_mece_prep b ON a.customer_phone = b.customer_phone
```

### Columns Added by Join

| Column | Source | Notes |
|--------|--------|-------|
| `funnel_customer_phone` | prep.customer_phone | NULL if phone not in prep (non-concierge legs) |
| `first_start_date` | prep | Customer's first TY25 start date |
| `first_contact_date` | prep | Customer's first handled concierge contact |
| `latest_contact_date` | prep | Customer's latest handled concierge contact |
| `detailed_start_status` | prep.status | not started in TY25 / started before contact / not started before contact |
| `appt_flg` | prep | 0/1 appointment scheduled |
| `fs_flg` | prep | 0/1 FS warm transfer |
| `ps_flg` | prep | 0/1 PS transfer |
| `funnel_stage` | prep | MECE classification (10 stages) |
| `start_status` | prep | started / not started |

### Why funnel_customer_phone Can Be NULL
The MECE join is a LEFT JOIN from master_lh. Rows in master_lh that don't match a customer_phone in mece_prep (e.g., outbound-only contacts never handled inbound) will have NULL for all funnel columns. Always filter to `funnel_customer_phone IS NOT NULL` when computing funnel metrics.

## Pipeline Dependencies

```
ae_concierge_master_lh (refreshed first)
  + ae_online_master (AE Online engagement data)
      ↓
ae_concierge_mece_prep (customer-phone grain, MECE classification)
      ↓
ae_concierge_mece (full legs enriched with funnel stage)
```

## Related Nodes
- [[ae-concierge-mece]] — table schema
- [[expert-handoff-rate]] — uses funnel_stage for numerator
- [[mece-overview]] — funnel architecture overview
- [[funnel-stages]] — stage definitions (update this node with the full 10-stage waterfall)
- [[data-pipeline]] — master_lh pipeline (upstream)
