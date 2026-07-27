---
type: analytical
status: current
last_updated: 2026-04-10
sourced_from: Tableau TY25 AE Concierge Dashboard (REST API image export)
links:
  - "[[mece-overview]]"
  - "[[handled-customers]]"
  - "[[expert-handoff-rate]]"
  - "[[franchise-starts]]"
  - "[[franchise-completes]]"
---

# TY25 AE Concierge Dashboard — Structure

Tableau workbook: `TY25AEConciergeDashboard`
Workbook ID: `76b9f356-a1dd-4414-9e79-215fb2125ab3`
Analyst Contact: <USER>
Data Refresh: Daily at 6:30 a.m. PT

## 8 Views (Tabs)

| # | View Name | View ID | Purpose |
|---|-----------|---------|---------|
| 1 | MECE Funnel View | `e7fb5fc6-f6fd-4c88-8cea-511e32bcb991` | Top-of-funnel, MECE detailed funnel, trends, start mix |
| 2 | Key Performance Metrics | `18c98125-bec3-4c05-8625-e23cb4e3891e` | 5 headline KPIs with ITT, start/unit mix, secondary metrics, trend |
| 3 | Key Funnel Metrics | `90f29627-d90b-42d0-ad33-37729369e442` | Horizontal bar funnel, daily metrics trend table |
| 4 | Contact Performance Metrics | `6aacb1ce-8459-48e1-9991-1db3f93328ee` | Contact-level performance detail |
| 5 | Funnel Drop: Handled → Expert Handoff | `1a8d87c6-8ac9-40cc-bb52-6ea3c45aba4a` | Drop-off analysis between handled and expert handoff |
| 6 | Funnel Drop: Appt Sched → Handled | `8b0b8559-fd32-48c0-ad39-2ac9564a5ea1` | Drop-off between appointment scheduled and handled |
| 7 | Funnel Drop: Expert Handed-Off → Franchise Start | `897e98dd-94e7-4a50-883d-bdfb2de48742` | Drop-off between handoff and franchise start |
| 8 | Funnel Drop: S2C | `bfff68ca-a323-41b4-b019-d3d950a7b30c` | Start-to-complete drop-off |

## Tab 1: MECE Funnel View
**Sections:**
- Sales Start Target: percentage bar
- MECE ToF Comparison: `detailed_start_cd` vs `detailed_start_status` side by side
- MECE Detailed Funnel: `funnel_stage` breakdown with percentages
- Comparison/Attribution Selection filter
- MECE ToF Trend: daily time series by start status
- MECE ToF Start Mix: table of start status × period
- MECE Detailed Funnel Trend: daily by funnel stage
- MECE Detailed Funnel Start Mix
- Start Mix Trend: line chart over time

**Filters:** Reporting Date Range, Concierge Type, Comparison/Attribution Selection

## Tab 2: Key Performance Metrics
**5 Headline KPIs (with ITT and color coding):**

| Metric | TYTD Actual | Rate/% | ITT | Color |
|--------|------------|--------|-----|-------|
| Handled Customer | 130,725 | 100% | 50 | Red |
| Appt Sched + FS Warm Transfer | 56,159 | 43% | 38 | Red |
| Appt Handled + FS Warm Transfer | 40,253 | 72% | 29 | Red |
| Franchise Start | 46,434 | 36% | 27 | Red |
| Franchise Complete | 26,411 | 57% | 23 | Red |

*Note: These are TYTD values as of the dashboard snapshot date. The rates are conversion rates between funnel stages.*

**Start Mix table:** New vs Returning across segments (DIY FR, DIY ML, DIWM, BIZTA, FS, CK DIY, Grand)
- New: 12% overall
- Returning: 3% overall
- Grand Total: 15%

**Unit Mix table:** Same breakdown by units

**Secondary Performance Metrics:**
- % PS Customer: 17%
- % DIWM Customer: 4%

**Performance Metrics Trend:** Daily time series with selectable metrics

**Filters:** Reporting Date Range, Lead Source, Lead Status, Lead Rating, Filing Preference, PY Tax Prep Method, Lead Description, Intuit Phone #, SKU Preference, Detailed SKU Preference

## Tab 3: Key Funnel Metrics
**Horizontal bar funnel:**
```
Handled Customer:           130,725 ████████████████████████████████████
Appt Sched + FS WT:         56,159 ███████████████
Appt Handled + FS WT:       40,253 ██████████
Franchise Start:             46,434 ████████████
Franchise Complete:          26,411 ███████
```

**Funnel Metrics Trend:** Daily table starting 2025-11-14 with columns:
- Day of Contact Date
- # Handled Customer
- # Appt Sched + FS Warm Transfer
- # Appt Handled + FS Warm Transfer
- # Franchise Start
- # Franchise Complete

## Key Observations from Dashboard
1. **All 5 headline KPIs are red** (ITT 23-50) — program significantly below target across the board
2. **Conversion funnel drops**: 43% reach appt/handoff, 72% of those get handled, 36% start, 57% complete
3. **The funnel has 4 explicit drop-off analysis tabs** (tabs 5-8) — each stage-to-stage transition has its own deep-dive
4. **Start Mix reveals SKU distribution risk**: the FS/assisted mix is low (matching the ARPC concern in program overview)
5. **Secondary metrics track PS and DIWM customer %** — relevant for understanding customer mix impact on conversion
6. **Tab 1 distinguishes `detailed_start_cd` vs `detailed_start_status`** — these are two different classification columns

## Dashboard → Knowledge Graph Mapping

| Dashboard Metric | KG Metric Node | Source Table |
|-----------------|----------------|-------------|
| Handled Customer | [[handled-customers]] | master_lh |
| Appt Sched + FS Warm Transfer | (part of [[expert-handoff-rate]] numerator) | mece |
| Appt Handled + FS Warm Transfer | (subset of above — appointment was actually handled) | mece + appts |
| Franchise Start | [[franchise-starts]] | master_lh + sto |
| Franchise Complete | [[franchise-completes]] | master_lh + sto |

---

## Dashboard 2: AE Online Marketing Dash v1

Workbook: `AEOnlineMarketingDash-v1`
Workbook ID: `d2ccc1e7-1d8c-46d3-9f48-ce2e2d15c39d`
URL: <REDACTED_INTERNAL_URL>

### 5 Views

| # | View Name | View ID |
|---|-----------|---------|
| 1 | [Call] Channel Overview | `c1160b51-afce-428a-9f64-7df5bbda7cec` |
| 2 | [Direct] Channel Overview | `88cd84a7-4882-4603-82b9-5030267d158d` |
| 3 | AE Marketing Online Overview | `23b3ceaa-d0cb-4b3a-a72d-28e9e7572675` |
| 4 | [MTA] KPI by Channel | `10f716f0-e714-4629-9a28-eb85497617c4` |
| 5 | [MTA] DMA Overview | `442fafec-1296-48f2-9729-d62af8979be4` |

### Purpose
Top-of-funnel concierge call volume from the marketing perspective. Shows call channel performance, direct channel performance, MTA (multi-touch attribution) by channel and DMA. Use this for understanding **where concierge calls originate** (marketing campaigns, organic, PPC, CRM, etc.).

### Relationship to AE Concierge Dashboard
- AE Concierge Dashboard = what happens **after** the call reaches the concierge (handled, handoff, franchise)
- AE Marketing Dash = what happens **before** — which marketing channels drive the calls

---

## Tableau API Access
- Auth: PAT (configured in `.claude/settings.json` under `tableau` MCP)
- Image export works (used to capture these screenshots)
- CSV data export returns 406 (not enabled on this Tableau Server site)
- Use image export for automated monitoring; use Databricks SQL for data
