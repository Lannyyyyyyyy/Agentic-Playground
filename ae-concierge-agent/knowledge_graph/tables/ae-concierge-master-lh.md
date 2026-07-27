---
type: table
status: current
last_updated: 2026-04-10
sourced_from: <ORG>/cg-published-ustax/sql/customer_care/activate_experts/ae_concierge_master_lh.sql
links:
  - "[[handled-customers]]"
  - "[[handle-rate]]"
  - "[[aht]]"
  - "[[franchise-starts]]"
  - "[[franchise-completes]]"
  - "[[daily-kpi-digest]]"
  - "[[data-pipeline]]"
---

# ae_concierge_master_lh

`<REDACTED_TABLE>`

Primary call funnel table for AE Concierge. Contains one row **per call leg** (not per call — must deduplicate for AHT). Built as a `CREATE TABLE ... AS` with 13 CTEs, UNION of inbound + outbound flows, joined to targets.

## Key Columns

| Column | Type | Notes |
|--------|------|-------|
| `record_source` | STRING | `INBOUND_FLOW` or `OUTBOUND_FLOW` |
| `contact_start_ts` | TIMESTAMP | Contact start — use `CAST(... AS DATE)` for date filters |
| `customer_phone` | STRING | Customer ANI (from CC foundations) |
| `cc_id` | STRING | Call identifier (one per call, multiple legs per call) |
| `offered_flg` | INT | 1 if call was offered to agent |
| `customer_handle_flg` | INT | 1 if customer was handled |
| `agent_handle_flg` | INT | 1 if agent handled the call |
| `leg_direction` | STRING | INBOUND or OUTBOUND |
| `leg_queue` | STRING | Queue name — filter: `<REDACTED_QUEUE>` or `<REDACTED_QUEUE>%` |
| `concierge_type` | STRING | SD Concierge, FH Concierge, Orlando Concierge, Promoted Concierge, TPA |
| `agent_corp_id` | STRING | Agent corporate ID |
| `agent_routing_profile` | STRING | Agent routing profile (for AHT drill-down) |
| `handle_seconds_dur` | DECIMAL | Handle time in seconds per leg (must MAX per cc_id for AHT) |
| `hold_seconds_dur` | DECIMAL | Hold time in seconds |
| `talk_seconds_dur` | DECIMAL | Talk time in seconds |
| `queue_seconds_dur` | DECIMAL | Queue wait time in seconds |
| `acw_seconds_dur` | DECIMAL | After-call work time in seconds |
| `transferred_flg` | INT | 1 if call was transferred |
| `transferred_to_queue` | STRING | Destination queue if transferred |
| `prompt` | STRING | IVR/IVA prompt selection (`customer_prompt_select_cd`) |
| `lead_id` | STRING | Salesforce lead ID (via task_lead mapping) |
| `lead_status` | STRING | Salesforce lead status |
| `lead_created_date` | DATE | When the lead was created |
| `leadsource` | STRING | Lead source |
| `rating` | STRING | Lead rating |
| `filing_preferences__c` | STRING | Customer filing preferences |
| `prior_year_tax_prep_method__c` | STRING | How customer filed last year |
| `appointment_id` | STRING | Appointment ID (if scheduled) |
| `appointment_booked_ind` | INT | 1 if appointment was booked |
| `handled_ind` | INT | 1 if appointment was handled |
| `missed_ind` | INT | 1 if appointment was missed |
| `booking_config_template_name` | STRING | Appointment type (in-person/virtual, pre/post-auth) |
| `auth_id` | STRING | TurboTax auth ID (via auth_mapping: ANI → auth_id) |
| `pseudonym_id` | STRING | Pseudonym ID from PAM |
| `start_sku` | STRING | TurboTax start SKU |
| `start_sku_rollup` | STRING | Start SKU rollup category |
| `completed_sku` | STRING | Completed SKU |
| `completed_flag` | INT | 1 if return was completed |
| `tto_segment_rollup` | STRING | TTO segment |
| `pam_start_date` | DATE | Date of first start |
| `pam_complete_date` | DATE | Date of first completion |
| `sku_pref` | STRING | Customer's SKU preference (from lead detail) |
| `engagement_id` | STRING | Engagement ID |
| `engagement_type` | STRING | Engagement type |
| `engagement_status` | STRING | Current engagement status |
| `current_milestone_name` | STRING | Current milestone in engagement |
| `channel` | STRING | Mapped channel from ae_concierge_call_channel |
| `target_handled` | INT | Daily forecast of **NEW** handled customers (first-ever-handled phones), from `<REDACTED_TABLE>`. ⚠️ NOT a total-daily-handled target — never divide `handled_customer` by it (see [[handled-customer-itt]]) |
| `target_warm_transfer` | INT | Daily warm transfer target |
| `target_appt_sched` | INT | Daily appointment scheduled target |
| `target_appt_complete` | INT | Daily appointment complete target |
| `target_franchise_start` | INT | Daily franchise start target |
| `target_franchise_complete` | INT | Daily franchise complete target |

## Concierge Type Classification Logic
Derived from `<REDACTED_TABLE>` access rules:

| access_rule | state | concierge_type |
|-------------|-------|----------------|
| `CTG Alt Source Concierge Agent Tier 1` | any | SD Concierge |
| `CTG Concierge Agent Tier 1` | MI | FH Concierge |
| `CTG Concierge Agent Tier 1` | FL | Orlando Concierge |
| `CTG Concierge Manager Manager` | any | Promoted Concierge |
| anything else (incl. `%tax prep assistant%`) | any | TPA |

## Two-Branch Architecture
The table is a UNION ALL of:
1. **INBOUND** — driven from `cc_inbound` (calls matching concierge DNIS)
2. **OUTBOUND** — driven from `cct` where `leg_direction = 'OUTBOUND'`

Both branches join through the same chain: CC → CCT → Task → Lead → Appointments → Auth → PAM

## Upstream Source Tables

| CTE | Source Table | Purpose |
|-----|-------------|---------|
| `agents` | `<REDACTED_TABLE>` | Agent roster + concierge_type classification |
| `phone` | `ae_concierge_cc_standardized_cache` :warning: DEPRECATING — migrate to `<REDACTED_TABLE>` (see [[rpt-contacts-center]]) | DNIS for 3 routing profiles |
| `cc_inbound` | `ae_concierge_cc_standardized_cache` :warning: DEPRECATING — migrate to `<REDACTED_TABLE>` | Inbound calls (filtered by DNIS, excludes 3 numbers) |
| `cct` | `<REDACTED_TABLE>` :warning: DEPRECATING per <REDACTED> 2026-05-27 — migrate to `<REDACTED_TABLE>` by 2026-07-31 | Core CCT interaction data |
| `task_lead` | `<REDACTED_TABLE>` | AWS Connect ID → Salesforce lead mapping |
| `leads` | `<REDACTED_TABLE>` + `user` | Lead attributes from Salesforce |
| `appts` | `ae_appointment_summary` + `appt_with_manual_connect_intrm` | Appointment lifecycle |
| `lead_detail` | Customer lead details Delta table | SKU preferences, link URLs |
| `auth_mapping` | `ae_concierge_auth_mapping_lh` | ANI → auth_id mapping |
| `pam` | `<REDACTED_TABLE>` | TY2025 product analytics |
| `eng` | Engagement lifecycle Delta + `dim_engagement` | Engagement status |
| `channel` | `ae_concierge_call_channel` | Phone → channel mapping |

## Routing Profiles (DNIS selection)
```
<REDACTED_QUEUE>
<REDACTED_QUEUE>
<REDACTED_QUEUE>
```

## Excluded DNIS
3 numbers excluded from inbound: `<REDACTED_PHONE>`, `<REDACTED_PHONE>`, `<REDACTED_PHONE>`

## Appointment Templates (filtered in appts CTE)
```
CG_TC_InPerson_OneToOne
CG_TC_Virtual_OneToOne
CG_TC_PreAuth_InPerson_OneToOne
CG_TC_PreAuth_Virtual_OneToOne
```

## Targets Table
`<REDACTED_TABLE>` — joined on `date(coalesce(contact_start_ts, lead_created_date)) = fcst_date`

6 target columns: handled_customer, warm_transfer, appt_sched, appt_complete, franchise_start, franchise_complete

**Semantics (verified 2026-07-07 against the STO pipeline):** these are daily forecasts for **first-event metrics** — `handled_customer` targets NEW handled customers (first-ever-handled phone), franchise columns target first-attributed starts/completes. One row per fcst_date, maintained through the season wind-down (TY25 curve runs through 2026-07-31; in-season ~3,000–8,200/day, off-season ~3–25/day). The old `~/Downloads/TY25 ... Forecast_Target.csv` is an export of this table — use the table, not the CSV.

## Critical Gotchas

1. **Multiple rows per call** — each leg is a separate row. For AHT: `MAX(handle_seconds_dur)` per `cc_id` first, then `AVG()`.
2. **Date filter** — always use `CAST(contact_start_ts AS DATE)`, not raw timestamp comparison.
3. **Data start date** — meaningful data from `2025-11-15`. Always include `>= DATE '2025-11-15'` in filters.
4. **Queue filter for handle rate** — no concierge_type (see [[handle-rate]]).
5. **Queue filter for handled customers** — includes concierge_type (see [[handled-customers]]).
6. **Inbound vs Outbound** — `record_source` distinguishes the two flows. Most KPI queries filter to inbound only via `leg_direction = 'INBOUND'`.
7. **TPA agents included** — the agent CTE includes TPA agents. Always filter to specific concierge_types for KPI reporting.
8. **Lead chain can be NULL** — not every call maps to a lead (task_lead is a LEFT JOIN). Lead-dependent columns may be NULL.
9. **Auth mapping can be NULL** — not every ANI maps to an auth_id. PAM columns may be NULL.

## Date Column
`CAST(contact_start_ts AS DATE)` — there is no native DATE column.

## Related Nodes
- [[handled-customers]], [[handle-rate]], [[aht]], [[franchise-starts]], [[franchise-completes]] — metrics derived from this table
- [[daily-kpi-digest]] — primary SQL pattern
- [[data-pipeline]] — full upstream pipeline documentation
