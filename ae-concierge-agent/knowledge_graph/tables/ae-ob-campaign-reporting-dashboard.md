---
type: table
status: current
last_updated: 2026-04-21
source_of_truth: <REDACTED> — ae_ob_campaign_reporting_dashboard.sql
schema_verified: 2026-04-21 via DESCRIBE
links:
  - "[[outbound-campaigns]]"
  - "[[outbound-campaign-performance]]"
---

# ae_ob_campaign_reporting_dashboard

## Location
`<REDACTED_TABLE>`

## Source SQL
- **GitHub:** <REDACTED_INTERNAL_URL>
- **Local copy:** `knowledge_graph/sql-patterns/ae_ob_campaign_reporting_dashboard.sql` (1,104 lines — last fetched 2026-04-21)

## Purpose
Single source of truth for outbound campaign performance across **22 distinct TY25 OB campaigns**. Unifies manual CCT calls + CAS (Connect & Sell) automated dialer calls into one attribution layer, then measures downstream outcomes (appointments, starts, completes, warm transfers) per campaign.

## Schema (verified 2026-04-21)

| Column | Type | Notes |
|--------|------|-------|
| `reporting_date` | date | Event date |
| `metric` | string | 18 human-readable metric names (see [[outbound-campaign-performance]]) |
| `tax_year` | string | '2025' |
| `campaign_name` | string | 22 distinct values as of 2026-04-21 |
| `call_source` | string | **3 values: 'cas', 'manual', 'ALL'** — ALL is pre-aggregated, don't double-count |
| `booking_type` | string | Appointment dim (Virtual, In-Person, ...) |
| `customer_auth_type` | string | Appointment dim |
| `appt_location` | string | Appointment dim |
| `appointment_outcome` | string | Appointment dim |
| `value` | bigint | Integer count |

## Grain
Long fact. One row per `(reporting_date, metric, tax_year, campaign_name, call_source, booking_type, customer_auth_type, appt_location, appointment_outcome)`.

For most analyses you only need: `reporting_date × metric × campaign_name × call_source`. Dimensional columns (`booking_type`, `customer_auth_type`, `appt_location`, `appointment_outcome`) are only populated for appointment-related metrics — for non-appointment metrics they are NULL.

## Build Process Summary
From the build SQL (see [[outbound-campaigns]] for narrative):
1. Agents CTE — concierges from `dw_expert_lifecycle` (SD + FH, access_rule includes 'concierge' and 'ctg')
2. CCT manual calls — `rpt_cct_interactions` with `initiated_type IN ('OUTBOUND PHONE','OUTBOUND VOICE')`
3. Leads × campaign assignment — from SFDC `lead × campaignmember × campaign`
4. Appointments — from `ae_appointments_funnel_kr_v2`
5. Auth mapping — `<REDACTED_TABLE> → auth_id`
6. PAM — `<REDACTED_TABLE>` for starts/completes
7. Warm transfers — from `ae_concierge_master_lh` (FS-related queues)
8. Unified call-touch layer — manual + CAS stacked
9. Last-touch attribution — most recent eligible `campaign_start_ts` wins
10. Event attribution — `event_ts >= call_ts` required (no fallback)
11. UNION ALL → long fact

## Key Constraints

- **`call_source` triplet rule:** ALL row is pre-aggregated. Either use ALL, OR sum cas + manual. Never both.
- **Attribution is attempt-based**, not answered-only. A CAS Attempt counts as a call-touch even if no pickup.
- **Campaign start override:** `<REDACTED_CAMPAIGN>` and `November TTO Turnaway` use `startdate` not `createddate` (audiences pre-SFDC).
- **CAS Conversation pairing:** paired to nearest prior CAS Attempt for same lead. If inverted (log order vs wall-clock), pair to nearest within 1 hour. Beyond 1 hour → not paired.
- **Single-credit:** campaign × call_source splits reconcile to ALL roll-up without duplication.
- **Event attribution requires a call-touch.** No fallback to campaign assignment alone — a customer in a campaign never called → no attributed appt/start/complete.
- **Starts vs Completes independence:** a customer can be attributed as a complete but not a start (start pre-dated campaign, complete occurred after).
- **FS metrics are subsets:** `FS Starts ⊆ Franchise Starts`, `FS Completes ⊆ Franchise Completes`. Never sum them together.
- **Test Campaign 1** is production test data — filter out.

## Refresh Cadence
The SQL is a `DROP TABLE ... CREATE TABLE` pattern. Check with <REDACTED> for current cadence.

## Typical Queries

### All campaigns current totals
```sql
SELECT
  campaign_name,
  MIN(reporting_date) AS first_date,
  MAX(reporting_date) AS last_date,
  SUM(CASE WHEN metric = 'Lead Count'             THEN value END) AS leads,
  SUM(CASE WHEN metric = 'Calls Made'             THEN value END) AS calls_made,
  SUM(CASE WHEN metric = 'Calls Answered'         THEN value END) AS calls_answered,
  SUM(CASE WHEN metric = 'Total Appointments Booked' THEN value END) AS appts,
  SUM(CASE WHEN metric = 'Warm Transfers'         THEN value END) AS wts,
  SUM(CASE WHEN metric = 'Franchise Starts'       THEN value END) AS starts,
  SUM(CASE WHEN metric = 'FS Starts'              THEN value END) AS fs_starts,
  SUM(CASE WHEN metric = 'Franchise Completes'    THEN value END) AS completes,
  SUM(CASE WHEN metric = 'FS Completes'           THEN value END) AS fs_completes
FROM <REDACTED_TABLE>
WHERE call_source = 'ALL'   -- CRITICAL: use ALL, not sum of cas+manual+ALL
  AND campaign_name != 'Test Campaign 1'
GROUP BY campaign_name
ORDER BY leads DESC
```

### Daily trend for one campaign
```sql
SELECT
  reporting_date,
  SUM(CASE WHEN metric = 'Calls Made'     THEN value END) AS calls_made,
  SUM(CASE WHEN metric = 'Calls Answered' THEN value END) AS calls_answered,
  SUM(CASE WHEN metric = 'Total Appointments Booked' THEN value END) AS appts,
  SUM(CASE WHEN metric = 'FS Starts'      THEN value END) AS fs_starts,
  SUM(CASE WHEN metric = 'FS Completes'   THEN value END) AS fs_completes
FROM <REDACTED_TABLE>
WHERE campaign_name = 'Fresh Entitlements WIP'
  AND call_source = 'ALL'
GROUP BY reporting_date
ORDER BY reporting_date
```

### CAS vs Manual split for one campaign
```sql
SELECT
  call_source,
  SUM(CASE WHEN metric = 'Lead Count'     THEN value END) AS leads,
  SUM(CASE WHEN metric = 'Calls Made'     THEN value END) AS calls_made,
  SUM(CASE WHEN metric = 'Calls Answered' THEN value END) AS calls_answered
FROM <REDACTED_TABLE>
WHERE campaign_name = 'Post Auth Pre Engage'
  AND call_source IN ('cas', 'manual')   -- Exclude ALL to avoid double-count
GROUP BY call_source
```

### Conversion funnel per campaign
```sql
WITH agg AS (
  SELECT
    campaign_name,
    SUM(CASE WHEN metric = 'Lead Count'                THEN value END) AS leads,
    SUM(CASE WHEN metric = 'Calls Made'                THEN value END) AS attempts,
    SUM(CASE WHEN metric = 'Calls Answered'            THEN value END) AS conversations,
    SUM(CASE WHEN metric = 'Total Appointments Booked' THEN value END) AS appts,
    SUM(CASE WHEN metric = 'Warm Transfers'            THEN value END) AS wts,
    SUM(CASE WHEN metric = 'FS Completes'              THEN value END) AS fs_completes
  FROM <REDACTED_TABLE>
  WHERE call_source = 'ALL'
    AND campaign_name != 'Test Campaign 1'
  GROUP BY campaign_name
)
SELECT
  campaign_name, leads, attempts, conversations, appts, wts, fs_completes,
  ROUND(100.0 * attempts      / NULLIF(leads, 0), 1)         AS attempt_rate,
  ROUND(100.0 * conversations / NULLIF(attempts, 0), 1)      AS conv_rate,
  ROUND(100.0 * fs_completes  / NULLIF(leads, 0), 2)         AS fs_complete_per_lead
FROM agg ORDER BY leads DESC
```

### Appointment breakdown by booking type
```sql
SELECT
  campaign_name,
  booking_type,
  SUM(CASE WHEN metric = 'Total Appointments Booked' THEN value END) AS appts_booked,
  SUM(CASE WHEN metric = 'Handled Appointments'      THEN value END) AS appts_handled,
  SUM(CASE WHEN metric = 'Missed Appointments'       THEN value END) AS appts_missed
FROM <REDACTED_TABLE>
WHERE call_source = 'ALL'
  AND booking_type IS NOT NULL
GROUP BY campaign_name, booking_type
ORDER BY campaign_name, booking_type
```

## Related Nodes
- [[outbound-campaigns]] — program overview with 22-campaign roster
- [[outbound-campaign-performance]] — KPI definitions, benchmarks, campaign nuance
- [[ae-concierge-master-lh]] — warm transfer source
