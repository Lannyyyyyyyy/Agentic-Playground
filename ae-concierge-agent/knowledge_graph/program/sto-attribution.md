---
type: program
status: current
last_updated: 2026-04-10
sourced_from: Google Sheet <REDACTED_GDOC_ID>
links:
  - "[[ae-concierge-sto]]"
  - "[[franchise-starts]]"
  - "[[attribution-logic]]"
---

# STO Scorecard — Full AE View

## What Is STO?
The STO (Store-To-Online) Google Sheet is the **master scorecard for AE** across all channels. 24 sheets covering overall metrics, pathways, GCC concierge, regional DMA, storefront, and more.

## Google Sheet
<REDACTED_GDOC_LINK>

Spreadsheet ID: `<REDACTED_GDOC_ID>`

## Sheet Inventory (24 sheets)

| Sheet | gid | Purpose |
|-------|-----|---------|
| Glossary | <REDACTED_ID> | Term definitions |
| **Assisted Growth - Activate Experts** | **95128928** | **Master scorecard** (main view) |
| Staging Area - AZ/RM/MC/LH+RC/KR+RC/EX+AP | various | Analyst staging areas |
| GCC Aggregate | 24960972 | GCC aggregate view |
| GCC Regional DMA | <REDACTED_ID> | Regional DMA breakdown |
| Assisted Growth - DIWM | <REDACTED_ID> | DIWM-specific view |
| Assisted Growth - FS | <REDACTED_ID> | Full Service-specific view |
| Assisted Growth - BizTax | <REDACTED_ID> | BizTax-specific view |
| (Prototype) GCC | <REDACTED_ID> | GCC prototype |
| **GCC Concierge** | **<REDACTED_ID>** | **Per-store per-phone concierge call data** |
| GCC Concierge PN | 95913602 | Concierge phone numbers |
| GCC Storefront LP | <REDACTED_ID> | Storefront landing pages |
| GCC All AE LPs | <REDACTED_ID> | All AE landing pages |
| Skyler's Weekly Summary | <REDACTED_ID> | Weekly summary |
| FS Start Analysis | <REDACTED_ID> | FS start analysis |

## Main Sheet Structure: "Assisted Growth - Activate Experts"

Daily columns from Dec 5 onward. **7 major sections:**

### Section 1: Overall (rows 1-37) — Owner: <REDACTED>
- Traffic (first touch: MSAM + inbound calls + in-store)
- T2S (Traffic to Start conversion)
- Direct Starts (pathway attributed, total + new)
- Total Incremental Units (Sanchayni's incrementality model)
- Direct Units and Revenue
- Total Marketing Spend
- Each with ITPY, ITT, 3DITT sub-rows

### Section 2: Direct Starts by SKU (rows 39-55) — Owner: <REDACTED>
- FS Starts (+ New)
- DIWM Starts
- DIY Starts
- BizTax SP Starts
- Source: AE Pathway Attribution Master

### Section 3: Direct Starts by Pathway — Last Touch (rows 57-113) — Owner: <REDACTED>
**5 pathways** (the last-touch attribution deduplication happens here):

| Pathway | Metrics Tracked |
|---------|----------------|
| **AE Online** | Traffic, Starts, Starts-New, Starts-New FS, Units, Revenue |
| **Calls** | Traffic, Starts, Starts-New, Starts-New FS, Units, Revenue |
| **Expert Sourced** | Traffic, Starts, Units, Revenue |
| **In Store** | Traffic, Starts, Units, Revenue |

**Last-Touch Rule**: If a customer's last touch is online (AE website visit after a concierge call), they count in "AE Online" not "Calls" — even though they had a concierge call.

### Section 4: AE Online Funnel (rows 115-128) — Owner: <REDACTED>
Traffic → Micro Conversions → Engaged Traffic → Appts Booked → Appts Handled → Starts

### Section 5: Traffic/Starts by Marketing Channel (rows 131-164) — Owner: <REDACTED>
- Digital Media, PPC, CRM, Organic, Others/Local/Events
- Traffic by first touch, Starts by MTA (AE Online) or Last Touch (Calls)

### Section 6: Expert Sourced + MMM (rows 166-176) — Owner: <REDACTED>
- Expert Sourced Referrals (traffic + starts)
- MMM Incrementality (overall TTO revenue from AE marketing, iROAS)

### Section 7: Calls (Concierge) (rows 178-193) — Owner: <USER>
**This is the concierge-centric view** (matches master_lh, NOT last-touch deduped):
- Concierge Handled Customers (Engaged Traffic) — "distinct customers that call in and make it past IVA"
- Concierge Appointments Booked + FS Warm Transfer
- Concierge Appointments Handled + FS Warm Transfer
- Concierge Franchise Starts
- Concierge Franchise Completes
- Each with ITF and 7DITF sub-rows

### Section 8: Lead Nurture (rows 195+) — Owner: <REDACTED>
- Leads (status not converted/unqualified, not started in product)
- Calls Handled (status not new)

## GCC Concierge Sheet
Per-store, per-phone-number concierge call tracking:
- Grouped by city (Chicago, etc.) and DNIS phone number
- 3 metrics per group: Call Volume TYTD, Call to Expert Handled, Expert Handled to Start
- Running TYTD totals from Sep 29 onward

## Key Data Sources Referenced

| Source | Used For |
|--------|----------|
| Marketing (AE Online) Master | Online traffic |
| Concierge Master | Call traffic (master_lh) |
| In-store Master | Store foot traffic |
| AE Pathway Attribution Master | Pathway-attributed starts/units/revenue |
| AE Incrementality Master | Sanchayni's incrementality model |
| Marketing Spend Table | Total marketing spend |

## Concierge vs STO "Calls" — The Deduplication Gap
- **master_lh / Concierge section (rows 178-193)**: counts ALL handled concierge customers
- **"Calls" pathway (rows 74-89)**: counts only customers whose **last touch** was a concierge call
- The delta = customers who called concierge but then visited AE Online or In Store before starting

## STO Sheet Auto-Update (Concierge Section)

The concierge section (rows 179-193) of the STO Google Sheet is auto-updated daily at **9:00 AM PT** by a standalone Python script running via macOS launchd.

**Script:** `<USER>-DLE-Playground/STO Concierge Automation/scripts/run.py`
**Schedule:** macOS launchd agent (`com.user.sto-daily.plist`) — 9am PT daily
**Auth:** Databricks CLI token + Google service account (`cgcs-gsheet-2` via IDPS)

**Flow:**
1. Queries `ae_concierge_sto` for yesterday's `contact_date`
2. Writes 16 columns to `Staging Area - LH + RC` tab (cells A4:P4)
3. Copies staged data to `Assisted Growth - Activate Experts` tab (rows 179-193), inserting a new date column if needed

**This is a separate automation from the AE Concierge Agent.** The agent reads the STO sheet for context (via Layer 3 sync); the launchd script writes to it. They do not conflict.

## Related Nodes
- [[ae-concierge-sto]] — supplemental franchise data table
- [[attribution-logic]] — franchise attribution rules
- [[franchise-starts]] — metric affected by attribution method
- [[dashboard-structure]] — Tableau dashboard (different view of same data)
