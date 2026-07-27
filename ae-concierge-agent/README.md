# AE Concierge Data Agent

Claude Code-native data agent for Intuit's **Activate Experts (AE) Concierge** program. Answers performance questions, produces daily KPI digests, monitors for alerts, runs deep dives, and sends updates via Slack — all powered by a **<!-- BEGIN_AUTO_COUNTS:title -->62<!-- END_AUTO_COUNTS:title -->-node, 3-layer knowledge graph** backed by the CG Analytics Knowledge Engine.

<!-- Counts in this README auto-sync from filesystem via scripts/update-readme-counts.sh. Do not edit anything between BEGIN_AUTO_COUNTS / END_AUTO_COUNTS markers by hand. -->


## Quick Start

1. Clone this repo and open it in Claude Code:
   ```bash
   gh repo clone <USER>/ae-concierge-agent -- --hostname <REDACTED_INTERNAL_HOST>
   cd ae-concierge-agent
   claude
   ```
2. Claude reads `CLAUDE.md` automatically — the agent is ready. Ask it anything:
   - *"What's handle rate today?"*
   - *"Why are handled customers down vs yesterday?"*
   - *"Show me the expert handoff trend by concierge type"*
   - *"What drove the franchise start miss this week?"*
   - *"How is Fresh Entitlements WIP performing vs the other OB campaigns?"*
   - *"Which SAS marker is weakest this week?"*
   - *"Run a deep dive on the IVR prompt performance"*

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                    CLAUDE.md                           │
│               (Agent Brain)                           │
│  Tools, critical rules (17), execution tiers,        │
│  Q&A classification (10 routes), deep dive logic     │
├──────────────────────────────────────────────────────┤
│              Behavioral Guards                        │
│  hookify.sql-validation (VF rules check)             │
│  hookify.ai-disclosure (Slack message gate)          │
│  hookify.red-alert-log (insight logging)             │
└────────────────────┬─────────────────────────────────┘
                     │ reads
                     ▼
┌──────────────────────────────────────────────────────┐
│             knowledge_graph/                          │
│          (3-Layer Knowledge Graph)                    │
│                                                       │
│  Layer 1: INDEX.md, SOURCES.md (structural)          │
│  Layer 2: <!-- BEGIN_AUTO_COUNTS:architecture -->62<!-- END_AUTO_COUNTS:architecture --> curated nodes (permanent)               │
│  Layer 3: context/ (auto-synced, 1-day expiry)       │
│           + insight_log.jsonl (30-day audit trail)   │
└────────────────────┬─────────────────────────────────┘
                     │ queries
                     ▼
┌──────────────────────────────────────────────────────┐
│                External Tools                         │
│  pydatalake (SQL) · Slack MCP + plugin commands      │
│  Google Drive (sheets) · Tableau (REST API)          │
│  Playwright (dashboard screenshots) · Figma MCP      │
└──────────────────────────────────────────────────────┘
```

## Knowledge Graph — <!-- BEGIN_AUTO_COUNTS:total -->62<!-- END_AUTO_COUNTS:total --> Nodes, 8 Domains

<!-- BEGIN_AUTO_COUNTS:domain_table -->
| Domain | Nodes | What It Covers |
|--------|------:|----------------|
| **metrics/** | 15 | Handled customers, handle rate, expert handoff, AHT, franchise starts/completes, ITTs, ET2S, S2C, SAS, SQS, comp starts, outbound campaign performance |
| **tables/** | 10 | Concierge call funnel, MECE, STO, scorecard, forecast targets, VOC, chat conversions, pathway attribution, FS S2C funnel, OB campaign reporting, SAS/SQS raw |
| **sql-patterns/** | 15 | Daily KPI digest, expert handoff trend/by-type, volume breakdown, AHT drill-down, scorecard pivot, customer list pull, Splunk top-of-funnel, MECE funnel breakdown, franchise-period-cumulative, FS experience comparison, FS S2C by channel, SAS/SQS raw per-marker SQL, full OB build SQL |
| **funnel/** | 4 | MECE architecture, funnel stages, start status logic, denominator rules |
| **analytical/** | 8 | 36 validated facts, 18 common errors, data quality quirks, full upstream pipeline, MECE build pipeline, Tableau dashboards, HTML report templates, TY25 EOS findings |
| **program/** | 8 | Program overview, attribution logic, concierge team, store types, targets & pacing, STO scorecard, IVR/IVA flow, outbound campaigns |
| **thresholds/** | 1 | Green/yellow/red per metric with root cause triggers |
| **stakeholders/** | 1 | Alert routing (metric → person → Slack ID) |
<!-- END_AUTO_COUNTS:domain_table -->

**Recent expansion (2026-04-21):** Added full outbound campaign coverage (Post Auth Pre Engage, <REDACTED_CAMPAIGN>, TY25 Retention, Inactive WIP sub-campaigns, <REDACTED_CAMPAIGN>, Fresh Entitlements WIP, Early Abandoners, and 15 others) plus SAS/SQS raw-marker analysis paths. See commit `5354279f` for the OB + SAS/SQS expansion.

## 3-Layer Knowledge Design

| Layer | Contents | Lifecycle | Updated By |
|-------|----------|-----------|------------|
| **Layer 1 — Structural** | INDEX.md, SOURCES.md, navigation rules | Rarely changes | Human |
| **Layer 2 — Curated** | Metric definitions, table schemas, SQL patterns, funnel logic, validated facts | Permanent until explicitly updated | Human-gated via `KG_PENDING_COMMITS.md` |
| **Layer 3 — Live Context** | Slack channel scrapes, Google Docs sync, daily KPI findings, `insight_log.jsonl` audit trail | **1-day expiry** (today + yesterday, older → archive); insight log: 30-day retention | Auto-synced daily (incremental watermarking via `config/watermarks.json`) |

## Scheduled Automation

| Task | Schedule | What It Does |
|------|----------|--------------|
| `ae-context-sync` | 6:53 AM PT weekdays | Scrapes 4 primary Slack channels + syncs 5 Google Docs into Layer 3 |
| `ae-concierge-daily-kpi` | 9:05 AM PT daily | Runs KPI SQL, posts digest to Slack, writes findings to Layer 3 |
| `concierge-kpi-thread-monitor` | Every hour, 24/7 | Polls KPI thread, answers questions with data + Layer 3 context |
| `ae-concierge-forum-monitor` | Every hour, 24/7 | Polls #ae-concierge-forum, answers questions + runs deep dives |
| `ae-staleness-check` | 7:27 AM PT Mondays | Audits Layer 2 freshness, suggests promotions, cleans archive |

**Live polling (session-scoped):** When a Claude Code session is open, the forum is polled every 5 minutes for near-real-time responses. Dies when the session closes; the hourly task is the safety net.

**External dependency:** STO Google Sheet concierge section (rows 179-193) auto-updated at 9am PT by launchd script.

## Capabilities

| # | Capability | Status | Channel |
|---|-----------|--------|---------|
| 1 | Daily KPI digest | **Live** | #activate-experts-lead-gen-tt-concierge |
| 2 | Hourly thread Q&A | **Live** | KPI digest thread |
| 3 | Public channel Q&A + deep dives | **Live** | **#ae-concierge-forum** |
| 4 | Advanced analytics on demand | **Live** | #ae-concierge-forum (Tier 3-4 deep dives) |
| 5 | Shareable HTML dashboards + screenshots | **Live** | Published to [<USER>-agentic-playground/reports](<REDACTED_INTERNAL_URL>) |
| 6 | Outbound campaign analytics | **Live** | Queries `ae_ob_campaign_reporting_dashboard` · covers 22 TY25 campaigns |
| 7 | SAS/SQS per-marker quality analysis | **Live** | Queries raw marker tables via `sas-raw-query.md` and `sqs-raw-query.md` |
| 8 | Customer/contact list pulls | Planned | On-demand |
| 9 | Auto-tag stakeholders on red alerts (4-tier escalation) | **Ready** | #ae-concierge-forum + #cg-concierge-alerts |
| 10 | Insight logging + weekly pattern detection | **Ready** | Automated |
| 11 | Weekly Google Slides report | Planned | Weekly |

### Deep Dive Workflow

When users request analysis in #ae-concierge-forum:
1. **Confirm** — restate interpretation, ask user to confirm before executing
2. **Search existing** — check findings/, output/, use `/slack:find-discussions` to search for prior analysis, check Tableau
3. **Refresh or build** — if found, refresh with latest data; if not, produce new analysis
4. **Share** — post results in thread, generate HTML dashboard + PNG screenshot for Tier 3-4

## Published Reports

Shareable HTML dashboards published to [<USER>-agentic-playground/reports](<REDACTED_INTERNAL_URL>):

| Report | What It Covers |
|--------|----------------|
| [AE Concierge Agent Presentation (2026-04-29)](<REDACTED_INTERNAL_URL>) | Stakeholder walkthrough of the agent — architecture, 3-layer knowledge graph, capabilities, and use cases |
| [TY25 Season Story (Timeline)](<REDACTED_INTERNAL_URL>) | 20 operational actions + KPI deltas + 7 OB campaign highlights + Figma interactive timeline |
| [TY25 End-of-Season Recap](<REDACTED_INTERNAL_URL>) | Topline KPIs, FS S2C vs Non-AE (2.1× lift), ET2S/S2C by mechanic, SKU mix, channel analysis |
| [IVR Prompt 1 vs 2 Analysis](<REDACTED_INTERNAL_URL>) | Customer intent + downstream conversion behind the 4/10 routing change |
| [Concierge → PS Transfer Analysis](<REDACTED_INTERNAL_URL>) | Warm transfer volumes, reasons, downstream impact |

## Skills (`.claude/skills/`)

| Skill | Purpose |
|-------|---------|
| `ae-context-sync` | Daily Layer 3 sync — scrapes Slack channels + Google Docs with incremental watermarking. Uses `/slack:channel-digest` when available. |
| `ae-html-dashboard` | Generates self-contained HTML dashboards (<100 KB) from KPI data — 5 dashboard types |
| `ae-dashboard-screenshot` | Renders HTML dashboards via Playwright, captures PNG screenshots for Slack sharing |
| `ae-insight-logger` | JSONL audit trail — logs every digest, Q&A, deep dive, and alert. Weekly pattern detection on Mondays. |
| `ae-staleness-check` | Weekly Layer 2 health audit — cross-reference validation, metadata drift, orphan detection |

## Behavioral Guards (Hookify)

Three `.claude/hookify.*.local.md` rules fire automatically at critical moments:

| Guard | Triggers On | What It Checks |
|-------|-------------|----------------|
| **SQL Validation** | Any `pydatalake query` | AHT dedup (VF-1), handle rate filter (VF-2), wrong table (VF-3), year_part type (VF-5), date floor (VF-6), row truncation |
| **AI Disclosure** | Any `slack_send_message` | Opening disclosure, sign-off, third person, HARD GATE approval |
| **Red Alert Logging** | `pydatalake query.*ae_concierge` | Reminder to log findings to `insight_log.jsonl` |

These are `action: warn` guards — they display reminders without blocking execution. They represent declarative behavioral middleware: no code, just YAML frontmatter + markdown instructions.

## Tableau Dashboards

| Dashboard | Views | Purpose |
|-----------|------:|---------|
| [TY25 AE Concierge Dashboard](<REDACTED_INTERNAL_URL>) | 8 | MECE funnel, KPIs, contact performance, 4 funnel drop-off tabs |
| [AE Online Marketing Dash](<REDACTED_INTERNAL_URL>) | 5 | Call channel overview, direct channel, MTA by channel/DMA |

## Key Tables

| Table | Schema | Use For |
|-------|--------|---------|
| `ae_concierge_master_lh` | `<REDACTED_TABLE>` | Call funnel — 45+ columns, 13 upstream CTEs, inbound+outbound UNION |
| `ae_concierge_mece` | `<REDACTED_TABLE>` | Expert handoff — 10-stage MECE funnel (**only** source for handoff rate) |
| `ae_concierge_mece_prep` | `<REDACTED_TABLE>` | Customer-phone grain MECE classification (upstream of mece) |
| `ae_concierge_sto` | `<REDACTED_TABLE>` | STO metrics — 5 CTEs, cumulative + 7-day rolling with ITT |
| `ae_concierge_scorecard_metrics` | `<REDACTED_TABLE>` | SAS, SQS, comp starts — **`year_part` is BIGINT, not string** |
| `ae_concierge_target` | `<REDACTED_TABLE>` | Daily forecast targets (6 metrics) |
| `ae_concierge_contacts` | `<REDACTED_TABLE>` | VOC: contact × tNPS survey (verbatims, friction, scores) |
| `rpt_care_voc` | `<REDACTED_TABLE>` | VOC: GenAI call summaries + OIT contact driver taxonomy |
| **`ae_ob_campaign_reporting_dashboard`** | **`<REDACTED_TABLE>`** | **Outbound campaigns — 22 TY25 campaigns, 18 KPIs, single-credit last-touch attribution** |
| **`cp_concierge_genai_sales_markers_data`** | **`<REDACTED_TABLE>`** | **SAS raw per-call per-marker data (5 sales markers)** |
| **`cp_genai_qos_marker_data_raw_data`** | **`<REDACTED_TABLE>`** | **SQS raw per-call per-marker data (9 service markers)** |

## Critical Rules (Top 7)

The full list (**17 critical rules in CLAUDE.md**, backed by <!-- BEGIN_AUTO_COUNTS:vf -->36<!-- END_AUTO_COUNTS:vf --> validated facts and <!-- BEGIN_AUTO_COUNTS:ce -->18<!-- END_AUTO_COUNTS:ce --> common errors) is in [`knowledge_graph/analytical/validated-facts.md`](knowledge_graph/analytical/validated-facts.md).

1. **AHT: MAX per cc_id, then AVG.** Table has multiple rows per call. Direct AVG overcounts 2-3x.
2. **Handle rate: queue filter only, NO concierge_type.** Intentional design.
3. **Expert handoff: MECE table only.** Never `master_lh`. Use `funnel_customer_phone`.
4. **`year_part = 2025` (BIGINT).** String `'2025'` silently returns 0 rows.
5. **Queue filter uses wildcard:** `leg_queue LIKE '<REDACTED_QUEUE>%'`
6. **IVA Option 2 re-routed (4/10/2026).** Press 2 customers bypass concierge queues. Expect volume drops in offered/handled after this date.
7. **OB: `call_source` has 3 values — `cas`, `manual`, `ALL`.** ALL is pre-aggregated — never sum ALL + splits or you double-count. Filter `WHERE call_source = 'ALL'` for totals.

**Newer OB/SAS/SQS rules (added 2026-04-21):**
- 22 distinct OB campaigns — never treat as monolithic; always slice by `campaign_name`
- OB Franchise ≠ FS (subset relationship, never sum them)
- <REDACTED_CAMPAIGN> + November TTO Turnaway use `startdate` for attribution, not `createddate`
- SAS target dropped 80→75% on 4/1/2026 when $150 offer marker retired
- SAS/SQS always require eligibility filtering (`Sales_eligibility_flag = 'Eligible'` + concierge access rules)

## Data Sources Read

| Source | What We Extracted |
|--------|------------------|
| [`ae_concierge_master_lh.sql`](<REDACTED_INTERNAL_URL>) | Full pipeline: 13 CTEs, 8+ upstream tables, join chains, agent classification |
| [`ae_concierge_mece_prep.sql`](<REDACTED_INTERNAL_URL>) | MECE classification: 10 CTEs, transfer queue mappings, sales opp tiers, AE Online flags |
| [`ae_concierge_mece.sql`](<REDACTED_INTERNAL_URL>) | MECE join: LEFT JOIN prep to master_lh |
| [`ae_concierge_sto.sql`](<REDACTED_INTERNAL_URL>) | STO table: 5 CTEs — handled, appt sched+WT, appt handled+WT, franchise starts, completes |
| [`ae_ob_campaign_reporting_dashboard.sql`](<REDACTED_INTERNAL_URL>) | **OB dashboard: 1,104-line build — unified manual CCT + CAS attribution, 18 KPIs, 22 TY25 campaigns** |
| [TY25 AE Concierge Dashboard](<REDACTED_INTERNAL_URL>) | 8 views via Tableau REST API image export |
| [AE Marketing Dashboard](<REDACTED_INTERNAL_URL>) | 5 views — call channel, MTA, DMA |
| [STO Google Sheet](<REDACTED_GDOC_LINK>) | 24 sheets via Google Sheets API |
| Slack (8+ channels searched) | IVR/IVA V1-V4 evolution, queue changes, prompt data, volume impacts, VOC analysis, **outbound campaign logs, SAS/SQS launch docs** |
| VOC tables | `rpt_care_voc` (GenAI summaries + OIT drivers), `ae_concierge_contacts` (tNPS surveys) |

## Layer 3 Sources (auto-synced)

| Type | Count | Sync Frequency |
|------|------:|---------------|
| Slack channels (primary) | 4 | Daily |
| Slack channels (monitor) | 10 | Weekly (Mondays) |
| Google Docs/Slides/Sheets (primary) | 5 | Daily |
| Google Docs/Slides/Sheets (monitor) | 7 | Weekly (Mondays) |

Full source list in [`config/channels.yaml`](config/channels.yaml) and [`config/gdocs.yaml`](config/gdocs.yaml).

## Knowledge Engine Integration

This agent's domain knowledge is also formalized in the [CG Analytics Knowledge Engine](<REDACTED_INTERNAL_URL>) — the team's shared knowledge system for SQL contracts, metric definitions, and guardrails. The KE versions are authoritative for shared patterns; this agent's knowledge graph is authoritative for concierge-specific facts.

### What's in the KE

| Type | Files | What They Cover |
|------|-------|-----------------|
| **Table Contracts** | 5 `ref_table_ae_concierge_*.md` files | Column-level metadata, join keys, gotchas for all 5 concierge tables |
| **Guardrails** | `ref_ae_concierge_guardrails.md` | All 31 validated facts formalized with SQL examples |
| **Skills** | `ae-thread-qa-classifier`, `ae-daily-kpi-digest` | Reusable agent workflows extracted from capabilities #1 and #2 |

### When to Use KE vs Local Knowledge Graph

- **Local `knowledge_graph/`** — fast, concierge-specific answers. Metric definitions, SQL patterns, funnel logic, thresholds, OB campaign landscape, SAS/SQS marker analysis.
- **KE contracts** — cross-referencing shared CG Analytics patterns (timezone handling, partition pruning, YoY alignment), validating against team conventions, or composing queries that mix concierge and non-concierge data.

Full cross-reference paths are listed in [`knowledge_graph/INDEX.md`](knowledge_graph/INDEX.md) under "External Knowledge."

## Related Repos

| Repo | Relationship |
|------|-------------|
| [<USER>/<USER>-agentic-playground](<REDACTED_INTERNAL_URL>) | Parent playground — KPI automation, STO automation, published HTML reports |
| [<USER>/cgds-context-knowledge-engine](<REDACTED_INTERNAL_URL>) | CG Analytics Knowledge Engine — shared table contracts, guardrails, reusable skills |
| [<ORG>/cg-published-ustax](<REDACTED_INTERNAL_URL>) | Upstream — production SQL for all concierge tables (including OB dashboard) |
| [CS-service-analytics/service_performance_cg_data_agent](<REDACTED_INTERNAL_URL>) | Architecture reference — CG Data Agent (134-node KG with Neo4j) |

## Slack Channels

| Channel | ID | Purpose |
|---------|-----|---------|
| **#ae-concierge-forum** | **`<REDACTED_CHANNEL_ID>`** | **Public channel — daily updates, alerts, deep dives, interactive Q&A** |
| #activate-experts-lead-gen-tt-concierge | `<REDACTED_CHANNEL_ID>` | KPI digest + thread Q&A |
| #ae-data-team | `<REDACTED_CHANNEL_ID>` | Data team discussions |
| #cg-concierge-alerts | `<REDACTED_CHANNEL_ID>` | Concierge operational alerts |
| #ae-concierge-eos-learnings | `<REDACTED_CHANNEL_ID>` | TY25 EOS learnings — timeline + OB retrospective |
| #concierge-outbound-abandoner-campaign | `<REDACTED_CHANNEL_ID>` | Expert Review abandoner OB campaign |
| #tmp-concierge-wip-outbound-plan | `<REDACTED_CHANNEL_ID>` | WIP outbound campaign execution |
| #concierge-sales-enablement-workgroup | `<REDACTED_CHANNEL_ID>` | Sales enablement / SAS coaching |
| #cnx-concierge-call-quality-mission-team | `<REDACTED_CHANNEL_ID>` | SAS/SQS call quality frameworks |
