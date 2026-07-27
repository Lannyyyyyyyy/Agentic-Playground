---
type: program
status: current
last_updated: 2026-04-21
source_of_truth: <REDACTED> (tooling), <REDACTED> (data logic), <REDACTED> (ops), <REDACTED> (ops)
data_snapshot: 2026-04-21 (pydatalake query against <REDACTED_TABLE>)
links:
  - "[[concierge-team]]"
  - "[[outbound-campaign-performance]]"
  - "[[ae-ob-campaign-reporting-dashboard]]"
---

# Outbound Campaigns — Program Overview

## What
Concierge-driven outbound phone outreach to warm, lapsed, abandoned, or opportunity customer cohorts. Complements the inbound concierge program and activates during low-inbound-demand windows (off-peak, post-deadline). As of 2026-04-21 there are **22 distinct OB campaigns** in TY25 — this is not a single monolithic program.

## Tooling Stack (launched 2026-02-26)

| Component | Purpose |
|-----------|---------|
| **Human Assisted Dialer (Connect & Sell, "CAS")** | Automated dialing, routes answered calls to concierge |
| **Salesforce Sales Engagement** | Campaign creation + cadence management |
| **Campaign name tagging** | Ties outbound calls to the originating campaign for attribution |

Source: <REDACTED> (2026-04-21, #ae-concierge-eos-learnings)

Before 2026-02-26 concierges made manual outbound calls via CCT only. After 2026-02-26 both manual (`call_source = 'manual'`) and automated (`call_source = 'cas'`) are unified in the attribution model. Dashboard also emits a **pre-aggregated `call_source = 'ALL'` roll-up** — never double-count by summing cas + manual + ALL; use either the ALL row OR cas/manual splits.

## Attribution Model

From `ae_ob_campaign_reporting_dashboard.sql` (see [[ae-ob-campaign-reporting-dashboard]]):

- **Single-credit, deterministic, last-touch.** Each call-touch is attributed to exactly one campaign.
- **Eligible call** = attempt-based (not answered-only).
  - Manual CCT: `offered_flg = 1`
  - CAS: `type = 'CAS Attempt'`; marked answered if a later `CAS Conversation` exists for same lead.
- **Eligibility window:** `call_ts >= campaign_start_ts AND (campaign_end_ts IS NULL OR call_ts <= campaign_end_ts)`
- **`campaign_start_ts` override:** equals `createddate` except **`<REDACTED_CAMPAIGN>`** and **`November TTO Turnaway`** where it equals `startdate` (audiences were worked before SFDC createddate).
- **Multiple eligible campaigns** → credit to the one with the most recent `campaign_start_ts`.
- **CAS attribution key:** `lead_id`. **Manual CCT attribution key:** `customer_phone`.
- **Downstream events** (appointments, starts, completes, warm transfers) are credited last-touch only if they occur **after** an eligible call-touch. No fallback to campaign assignment.

## All TY25 Campaigns

Enumerated from `<REDACTED_TABLE>` on 2026-04-21. Leads = distinct lead_id per campaign. Typed by delivery channel: **CAS** (automated dialer-dominant), **Manual** (CCT-only), **Mixed**.

### Tier 1 — High-scale CAS-driven (≥50K leads)

| Campaign | Channel | Window | Leads | Calls | Answered | Appts Booked | Warm Transfers | FS Completes | Notes |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| **Post Auth Pre Engage** | CAS (99%) | 2/25 – ongoing | 141,846 | 165,749 | 17,650 | 1,419 | 111 | 17,656 | **Largest OB cohort of the season.** Post-auth customers who haven't engaged with an expert. Strong FS completion tail (17.7K FS completes attributed). |
| **<REDACTED_CAMPAIGN> — Concierge** | CAS (99.8%) | 3/19 – ongoing | 129,409 | 56,858 | 3,264 | 81 | 1 | 69 | Dual-arm test (concierge handling) — see "Experts" arm |
| **<REDACTED_CAMPAIGN> — Experts** | CAS (100%) | 3/19 – ongoing | 117,558 | 46,711 | 2,324 | 11 | 1 | 37 | Dual-arm test (experts handling). Lower conversion than Concierge arm |
| **TY25 Retention** | CAS (99.9%) | 4/2 – ongoing | 54,189 | 18,159 | 1,387 | 7 | 0 | 140 | Prior-year customer outreach for TY25 retention |

### Tier 2 — Mid-scale CAS campaigns (5K–15K leads)

| Campaign | Channel | Window | Leads | Calls | Answered | FS Completes | Notes |
|---|---|---|---:|---:|---:|---:|---|
| **Sole Proprietor WIP** | CAS (99.8%) | 4/12 – ongoing | 14,271 | 4,335 | 424 | 1 | Sole prop segment retention outreach |
| **Inactive WIP — Client Review** | CAS (99.9%) | 3/31 – ongoing | 7,236 | 12,593 | 1,400 | 1,099 | Highest FS complete rate per lead of any WIP sub-campaign (15.2% FS complete rate). These customers were closest to filing. |
| **Early Abandoners — DIY** | CAS (99.8%) | 4/8 – 4/16 (ENDED at peak) | 5,976 | 445 | 43 | 2 | Customers abandoned during DIY flow. **Did NOT continue post-peak** (per <REDACTED>, 2026-04-22). |
| **Early Abandoners — DIWM** | CAS (98.2%) | 4/8 – 4/16 (ENDED at peak) | 5,945 | 278 | 38 | 1 | Customers abandoned during DIWM flow. **Did NOT continue post-peak** (per <REDACTED>, 2026-04-22). |
| **Inactive WIP — Preparing Return** | CAS (99.3%) | 3/31 – ongoing | 5,211 | 1,386 | 177 | 121 | WIP customers whose expert was preparing the return |

### Tier 3 — Small focused campaigns (1K–5K leads)

| Campaign | Channel | Window | Leads | Calls | Answered | FS Completes | Notes |
|---|---|---|---:|---:|---:|---:|---|
| **Inactive WIP — Gathering Info** | CAS (99.6%) | 3/31 – ongoing | 4,998 | 4,538 | 513 | 343 | WIP at doc-gathering stage — higher call vol per lead |
| **Early Abandoners — FS** | CAS (99.3%) | 4/8 – 4/16 (ENDED at peak) | 3,537 | 1,899 | 270 | 92 | FS-specific abandoner cohort. **Did NOT continue post-peak** (per <REDACTED>, 2026-04-22). |
| **November TTO Turnaway** | **Manual only** | 12/14 – ongoing | 2,970 | 4,292 | 1,038 | 66 | Off-season turnaway list — pre-tooling, **uses `startdate` for attribution** |
| **Inactive WIP — Welcome Call** | CAS (99.8%) | 3/31 – ongoing | 2,901 | 3,384 | 324 | 98 | WIP at welcome-call stage |
| **Missed Appointments** | CAS (96.4%) | 3/3 – ongoing | 2,664 | 2,968 | 393 | 195 | Customers who missed scheduled appts |
| **Expert Missed Appt Service Recovery** | CAS (99.3%) | 4/6 – ongoing | 2,174 | 3,840 | 624 | 140 | Recovery outreach after expert-side missed appts |
| **Adhoc CAS fld_ty25_atc_local** | CAS (97.7%) | 3/9 – ongoing | 2,098 | 1,917 | 146 | 4 | Ad hoc local-audience test |
| **New Full Service Auths** | **Manual only** | 2/17 – 4/17 | 1,949 | 1,118 | 125 | 26 | Newly auth'd FS customers |
| **Fresh Entitlements WIP** | CAS (98.8%) | 4/12 – ongoing | 1,184 | 2,201 | 276 | 119 | Replacement for exhausted Inactive WIP list. **+106 ITH conversion lift** (<REDACTED> 4/15). |
| **<REDACTED_CAMPAIGN>** | **Manual only** | 1/10 – 4/17 | 1,012 | 2,172 | 762 | 246 | **Highest conversion per lead of any campaign.** Small curated list, 35% answer rate, 24% FS complete rate per lead. Pre-tooling, **uses `startdate` for attribution**. |

### Tier 4 — Specialty / small

| Campaign | Channel | Window | Leads | Notes |
|---|---|---|---:|---|
| **Expert Led Events Registered** | Manual only | 3/5 – 4/15 | 160 | Registered for expert-led event |
| **Expert Led Events Attended** | Manual only | 3/5 – 4/16 | 85 | Attended expert-led event |
| **Test Campaign 1** | — | 2/17 – 2/26 | 102 | **Test data — filter out of production reporting** |

## Post-Peak Status (after 4/16 Tax Day)

The OB program shifted focus at Tax Day. Peak-period acquisition campaigns wound down; the team pivoted to two forward-looking plays for the remainder of TY25 and into TY26.

### Active post-peak

| Campaign | Strategic role |
|---|---|
| **TY26 FS Appointments** | Locking in next year's filers — prior-year customers committing to file with Full Service for TY26 |
| **TY25 Extension Filers** | Extension customers still in flight — may still complete TY25 returns in coming weeks/months |

Volumes/outcomes are pending dashboard refresh. They will appear in `<REDACTED_TABLE>` once Salesforce campaigns are loaded. Use `WHERE campaign_name LIKE '%FS Appointments%'` or `WHERE campaign_name LIKE '%Extension%'` to find them.

Independent confirmation in Layer 3 context (Slack 2026-04-27): <REDACTED> flagged TY25 Extension Filers OB as actively impacted by the post-5/1 virtual availability gap — campaign is operationally live.

### Wound down at Tax Day (4/16)

- **All 3 Early Abandoners variants** (FS, DIY, DIWM) — peak-period play; did not extend post-peak
- **All 4 Inactive WIP sub-campaigns** (Welcome Call, Gathering Info, Preparing Return, Client Review) — list-based, exhausted by season end
- **Fresh Entitlements WIP** — replacement list also exhausted
- **Sole Proprietor WIP** — list-based, exhausted
- **Post Auth Pre Engage, <REDACTED_CAMPAIGN>, TY25 Retention** — major scale campaigns that ran through season; check dashboard for actual end dates

### Source

<REDACTED> (2026-04-22, #ae-concierge-eos-learnings): "Early Abandoners is not continuing post-peak. We are, however, working TY26 FS Appointments and TY25 Extension Filers, which both may be worth calling out."

## Nuance / Key Distinctions

### Inactive WIP is 4 sub-campaigns, not one
The "Inactive WIP" program is split by funnel stage:
- **Welcome Call** — customer assigned to expert but no initial contact
- **Gathering Info** — customer in doc-gathering stage
- **Preparing Return** — expert is actively building the return
- **Client Review** — expert done, waiting for customer approval

Sub-campaign volume inversely correlates with FS completion rate. Client Review has the fewest leads (7,236) but the highest completion rate (15.2%) because those customers are furthest along the funnel.

### Early Abandoners splits by product flow
- **FS** — abandoned during FS
- **DIY** — abandoned during DIY
- **DIWM** — abandoned during DIWM
Each has distinct cohort logic and the CRM complement (Sylvia Lee team) sends parallel email campaigns.

### <REDACTED_CAMPAIGN> dual-arm structure
**<REDACTED_CAMPAIGN> — Concierge** (129K leads) and **<REDACTED_CAMPAIGN> — Experts** (117K leads) are matched test cells comparing whether concierge or expert staff produce better outbound results on the same cohort type. CAS-driven, started together 3/19.

### Three Manual-only campaigns (specialized)
- **<REDACTED_CAMPAIGN>** — small curated list, highest-conversion campaign
- **November TTO Turnaway** — pre-season off-tooling
- **New Full Service Auths** — personal follow-up
- **Expert Led Events (Registered/Attended)** — event follow-up
All use CCT dialing only (no CAS automation). Scale campaigns all went CAS after 2/26.

### Pre-tooling campaigns need `startdate` attribution
`<REDACTED_CAMPAIGN>` and `November TTO Turnaway` have audiences worked before the SFDC `createddate`, so the SQL overrides `campaign_start_ts` to `startdate`. If you see attribution gaps for these campaigns, check the override logic.

## Stakeholders

| Role | People |
|------|--------|
| OB program lead | <REDACTED>, <REDACTED> |
| Ops / list management | <REDACTED>, <REDACTED>, <REDACTED>, <REDACTED> |
| Data logic | <REDACTED> (dashboards), <USER> |
| Tooling | <REDACTED> |
| Cohort strategy | <REDACTED>, <REDACTED> |
| Campaign owners | <REDACTED>, <REDACTED>, YouMei Wang, Devaki Kulkarni |
| CRM counterpart | Sylvia Lee (abandoner email flows) |

## Slack Channels

| Channel | ID | Purpose |
|---------|-----|---------|
| #tmp-concierge-wip-outbound-plan | <REDACTED_CHANNEL_ID> | WIP outbound planning & execution |
| #concierge-outbound-abandoner-campaign | <REDACTED_CHANNEL_ID> | Expert Review abandoner campaign |
| #concierge-outbound-* (multiple) | — | Per-campaign operational channels |

## Related Nodes
- [[outbound-campaign-performance]] — KPI metric definitions
- [[ae-ob-campaign-reporting-dashboard]] — source SQL and table schema
- [[concierge-team]] — agent staffing (OB: SD + FH concierge types)
- [[ae-concierge-master-lh]] — inbound call events (warm transfer source for OB attribution)
