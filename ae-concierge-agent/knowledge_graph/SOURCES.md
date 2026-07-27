# Knowledge Graph Sources

Controls which external documents and channels are synced into Layer 3 (context/).
Configuration files: `config/channels.yaml` and `config/gdocs.yaml`.

## Slack Channels (13 channels)

### Primary (scraped daily)

| Channel | ID | Purpose |
|---------|-----|---------|
| #activate-experts-lead-gen-tt-concierge | <REDACTED_CHANNEL_ID> | Main concierge channel — KPI digest, program decisions, IVA/routing |
| #ae-data-team | <REDACTED_CHANNEL_ID> | Data team — metric changes, table updates, SQL patterns |
| #cg-concierge-alerts | <REDACTED_CHANNEL_ID> | Concierge operational alerts |

### Monitor (scraped weekly — Mondays only)

| Channel | ID | Purpose |
|---------|-----|---------|
| #concierge-2nd-peak-mission-team-room | <REDACTED_CHANNEL_ID> | Peak season war room |
| #virtual-concierge-staffing | <REDACTED_CHANNEL_ID> | Staffing changes |
| #fy26-activate-experts-vp-lt | <REDACTED_CHANNEL_ID> | VP/leadership updates |
| #concierge-sales-enablement-workgroup | <REDACTED_CHANNEL_ID> | Sales enablement / training |
| #tmp-concierge-vep-4th-qtr-planning | <REDACTED_CHANNEL_ID> | VEP planning |
| #crm-ae-support | <REDACTED_CHANNEL_ID> | CRM support / outbound |
| #ae_store-queues-and-data | <REDACTED_CHANNEL_ID> | Store-level queue data |

## Google Docs / Slides / Sheets (12 sources)

### Primary (synced daily)

| Name | Type | Owner | ID |
|------|------|-------|----|
| Activate Experts Exec Dash TY25 (STO) | Spreadsheet | <REDACTED> | `<REDACTED_GDOC_ID>` |
| AE Concierge E2E (Evergreen) | Presentation | <REDACTED> O'Connor | `<REDACTED_GDOC_ID>` |
| FY26 TOF Growth / AE Status Evergreen | Document | <REDACTED> O'Connor | `<REDACTED_GDOC_ID>` |
| Virtual Concierge Metrics | Spreadsheet | <REDACTED> | `<REDACTED_GDOC_ID>` |

### Monitor (synced weekly — Mondays only)

| Name | Type | Owner | ID |
|------|------|-------|----|
| TY25 AE CER Evergreen | Presentation | <REDACTED> | `<REDACTED_GDOC_ID>` |
| AE Off Season / Year Round Evergreen | Presentation | <REDACTED> <REDACTED> | `<REDACTED_GDOC_ID>` |
| Virtual Concierge Performance Overview | Presentation | <REDACTED> | `<REDACTED_GDOC_ID>` |
| AE ICS DS&A Metrics SOT | Spreadsheet | <REDACTED> <REDACTED> | `<REDACTED_GDOC_ID>` |
| TY25 Concierge Performance Insights | Spreadsheet | <USER> | `<REDACTED_GDOC_ID>` |
| Concierge Lead Tracker | Spreadsheet | <REDACTED> O'Connor | `<REDACTED_GDOC_ID>` |
| FY26 AE Capacity Planning | Spreadsheet | <REDACTED> | `<REDACTED_GDOC_ID>` |
| Concierge Unit Economics | Spreadsheet | <REDACTED> | `<REDACTED_GDOC_ID>` |

## External Automations (not part of this agent — writes to sources we read)

| Automation | Schedule | What It Does | Source |
|---|---|---|---|
| STO Concierge Auto-Update | 9:00 AM PT daily (macOS launchd) | Queries `ae_concierge_sto`, writes concierge rows 179-193 to STO Google Sheet | `<USER>-DLE-Playground/STO Concierge Automation/scripts/run.py` |

The agent reads the STO sheet via Layer 3 sync; the launchd script writes to it. They do not conflict.

## Refresh Behavior

- **Slack (primary):** Scraped daily at ~7:00 AM PT. Only today's messages extracted.
- **Slack (monitor):** Scraped Mondays only. Last 7 days of messages.
- **Google Docs (primary):** Re-read daily. Only synced if `last_modified` changed since last sync.
- **Google Docs (monitor):** Checked Mondays only. Only synced if modified in last 7 days.
- **Layer 3 expiry:** 1 day. Context older than yesterday auto-archives.
- **Archive cleanup:** Files older than 30 days deleted by weekly staleness check.
