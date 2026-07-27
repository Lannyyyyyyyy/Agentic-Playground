---
type: analytical
status: current
last_updated: 2026-04-10
sourced_from: <ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_master_lh.sql
links:
  - "[[ae-concierge-master-lh]]"
---

# Data Pipeline — ae_concierge_master_lh

## Pipeline Source
`<ORG>/cg-published-ustax` → `sql/customer_care/activate_experts/ae_concierge_master_lh.sql`

## Architecture
```
                    ┌──────────────────┐
                    │  dw_expert_       │
                    │  lifecycle        │──── agents CTE (roster + type classification)
                    └──────────────────┘
                              │
┌──────────────────┐          │
│ ae_concierge_cc_ │          │
│ standardized_    │──── phone CTE (DNIS) ──── cc_inbound CTE
│ cache            │                            cc_all CTE
└──────────────────┘                              │
                                                  │
┌──────────────────┐                              │
│ rpt_cct_         │                              │
│ interactions     │──── cct CTE ─────────────────┤
└──────────────────┘        │                     │
                            │                     │
┌──────────────────┐        │                     │
│ sfb2ccstmrcare   │        │                     │
│ .task            │──── task_lead ────┐          │
└──────────────────┘                   │          │
                                       ▼          │
┌──────────────────┐              ┌────────┐      │
│ sfb2ccstmrcare   │              │ leads  │      │
│ .lead + .user    │─────────────►│ CTE    │      │
└──────────────────┘              └────┬───┘      │
                                       │          │
┌──────────────────┐                   │          │
│ ae_appointment_  │              ┌────▼───┐      │
│ summary + appt_  │─────────────►│ appts  │      │
│ with_manual_     │              │ CTE    │      │
│ connect_intrm    │              └────────┘      │
└──────────────────┘                              │
                                                  │
┌──────────────────┐                              │
│ customer_lead_   │                              │
│ details_delta    │──── lead_detail CTE ─────────┤
└──────────────────┘                              │
                                                  │
┌──────────────────┐                              │
│ ae_concierge_    │                              │
│ auth_mapping_lh  │──── auth_mapping CTE ────────┤
└──────────────────┘                              │
                                                  │
┌──────────────────┐                              │
│ product_         │                              │
│ analytics_master │──── pam CTE ─────────────────┤
└──────────────────┘                              │
                                                  │
┌──────────────────┐                              │
│ engagement_      │                              │
│ lifecycle_delta  │──── eng CTE ─────────────────┤
│ + dim_engagement │                              │
└──────────────────┘                              │
                                                  │
┌──────────────────┐                              │
│ ae_concierge_    │                              │
│ call_channel     │──── channel CTE ─────────────┤
└──────────────────┘                              │
                                                  ▼
                                          ┌───────────────┐
                                          │  INBOUND flow  │
                                          │  (cc_inbound   │
                                          │   as driver)   │
                                          └───────┬───────┘
                                                  │
                                          ┌───────▼───────┐
                                          │  UNION ALL     │
                                          └───────┬───────┘
                                                  │
                                          ┌───────▼───────┐
                                          │  OUTBOUND flow │
                                          │  (cct as       │
                                          │   driver)      │
                                          └───────┬───────┘
                                                  │
                                          ┌───────▼───────┐
                                          │  LEFT JOIN     │
                                          │  ae_concierge_ │
                                          │  target        │
                                          └───────┬───────┘
                                                  │
                                                  ▼
                                    ae_concierge_master_lh
```

## Join Chain (Inbound Flow)
```
cc_inbound (cc_id)
  → LEFT JOIN cct (cc_id)
    → LEFT JOIN task_lead (aws_connect_id)
      → LEFT JOIN leads (lead_id)
        → LEFT JOIN appts (lead_id)
        → LEFT JOIN lead_detail (lead_id)
        → LEFT JOIN eng (lead_id)
  → LEFT JOIN auth_mapping (ani = customer_phone)
    → LEFT JOIN pam (auth_id)
  → LEFT JOIN channel (intuit_phone)
```

## Join Chain (Outbound Flow)
```
cct (WHERE leg_direction = 'OUTBOUND')
  → LEFT JOIN cc_all (cc_id)
  → LEFT JOIN task_lead (aws_connect_id)
    → LEFT JOIN leads (lead_id)
      → (same chain as inbound)
  → LEFT JOIN auth_mapping (ani = cc.customer_phone)
    → LEFT JOIN pam (auth_id)
  → LEFT JOIN channel (cc.intuit_phone)
```

## ANI Encryption (2026-07-13)

<LINE REDACTED FOR PUBLIC CLONE>

## Refresh Dependencies
The SQL file refreshes these tables before building:
1. `<REDACTED_TABLE>`
<LINE REDACTED FOR PUBLIC CLONE>
<LINE REDACTED FOR PUBLIC CLONE>

> **Migration in progress (2026-05-28):** A v2 rewrite sourcing from `<REDACTED_TABLE>` is drafted at `sql-patches/<REDACTED_GDOC_ID>.sql`. Run `sql-patches/validation/rpt_contacts_center_parity_check.sql` for 7 days before cutting over. See [[rpt-contacts-center]] for column mapping + acceptance criteria.
4. `<REDACTED_TABLE>`
5. `<REDACTED_TABLE>`
6. `<REDACTED_TABLE>`
7. `ae_appointment_summary`
8. `appt_with_manual_connect_intrm`
9. `ae_concierge_auth_mapping_lh`
10. `<REDACTED_TABLE>`
11. Customer lead details Delta table

If any upstream is stale, the master_lh table will have stale data.

## Key Design Decisions
1. **LEFT JOINs everywhere** — not every call has a lead, appointment, auth, or PAM record. Many columns will be NULL.
2. **DNIS-driven inbound** — inbound is identified by matching DNIS to concierge routing profiles, not by leg_direction alone.
3. **3 excluded DNIS numbers** — `<REDACTED_PHONE>`, `<REDACTED_PHONE>`, `<REDACTED_PHONE>` are excluded from inbound even though they match routing profiles.
4. **TPA included** — agents with `%tax prep assistant%` access rules are included as TPA type. Filter to specific concierge_types for KPI reporting.
