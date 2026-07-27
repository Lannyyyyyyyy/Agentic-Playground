# Agentic-Playground (Public Clone)

> **This is a sanitized clone of two private internal repositories.** It is published here for portfolio/architecture reference only. The project structure, agent design, knowledge-graph layout, and prose documentation are preserved. **All data, business metrics, customer information, internal IDs, internal URLs, table names, and stakeholder names have been redacted.**

**Last refreshed: 2026-07-26** (previous snapshot: 2026-04-26). Each refresh replaces the git history with a single freshly-sanitized root commit, so no un-sanitized content ever exists in any reachable commit.

## What's in here

This repo bundles two internal projects:

### 1. `ae-concierge-agent/`

A Claude Code-native data agent built for an internal "AE Concierge" program. It answers performance questions, produces daily KPI digests, monitors for alerts, runs deep-dive analyses, and posts updates to Slack.

Architecture highlights (preserved):
- **3-layer knowledge graph** (`knowledge_graph/`) — atomic nodes for metrics, tables, SQL patterns, funnel stages, thresholds, stakeholder routing. Layer 3 is daily-refreshed business context with a 1-day expiry (gitignored upstream; never in any clone).
- **CLAUDE.md as agent brain** — critical validation rules, execution tiers, Q&A classification routes, and deep-dive logic.
- **Behavioral guards** via hookify — SQL validation, AI disclosure on outbound messages, red-alert logging.
- **Dual-push workflow** — every change lands in a personal and a team repo (preserved as documentation, references redacted).
- **Configs** for Slack channel sync and Google Drive sync (IDs redacted).

### 2. `agentic-playground/`

A grab-bag personal playground of agentic automation projects:

- **AI Hump Day** — a weekly AI shareout run *with* an AI co-host: session dashboards, Slack rituals, meme/news pipelines, spotlight judging (session data stubbed; media removed).
- **BizTax E3B Automation** — daily scheduled notebook that rebuilds an interactive product-launch funnel dashboard and publishes it back to the repo via API.
- **Concierge KPI Automation** — scheduled daily KPI digest posted to Slack, plus thread monitoring.
- **STO Concierge Automation** — scheduled refresh of a scorecard sheet section.
- **Virtual Concierge Metrics Automation** — daily interactive KPI book (scheduled notebook → self-contained HTML).
- **Customer Cornerstone Project** — customer-journey analysis workspace (all customer-level data removed).
- **GED** — a year-over-year tax-refund explainer prototype: deterministic insight engine + LLM narrative layer. **Ships with fully synthetic sample data** (`SAMPLE_A`, `uuid="synthetic-…"`), so this piece of the clone is runnable end-to-end as-is.
- **list pull** — ad hoc list-pull workflows (CSVs are header-only stubs).
- **module skills** — small reusable Claude Code skills.
- **reports/** — HTML report landing pages (placeholders preserving titles only).

## What was sanitized in this refresh

| Category | Action |
|---|---|
| CSVs (customer lists, partner data) | Header-only stubs with row counts |
| HTML reports (internal metrics, customer info) | Placeholder pages preserving title |
| Report/session JSON data payloads | Schema-only stubs (top-level keys preserved) |
| Slack channel/user IDs and permalinks | `<REDACTED_CHANNEL_ID>` / `<@REDACTED_SLACK_ID>` / `<REDACTED_SLACK_LINK>` |
| Google Doc/Sheet/Slides IDs and links | `<REDACTED_GDOC_ID>` / `<REDACTED_GDOC_LINK>` |
| Warehouse schema + fully-qualified table names | `<REDACTED_TABLE>` (explicit schema deny-list + generic pattern) |
| Routing queue names | `<REDACTED_QUEUE>` |
| Internal company URLs/hosts (GitHub Enterprise, intranet, workspace hosts) | `<REDACTED_INTERNAL_URL>` / `<REDACTED_INTERNAL_HOST>` |
| Internal ticket IDs | `<REDACTED_JIRA>` |
| Long numeric IDs (auth_id-like, ts.ns), sheet gids | `<REDACTED_ID>` |
| Phone numbers, emails | `<REDACTED_PHONE>`, `<REDACTED_EMAIL>` |
| Colleague names (incl. in filenames) | `<REDACTED>` / `<USER>` / renamed files |
| Internal campaign codenames | `<REDACTED_CAMPAIGN>` |
| Org/team repo names | `<ORG>` / `<TEAM_REPO>` |
| Knowledge-graph nodes that were pure business findings, measured results, targets, or forward-looking strategy | Replaced with structure-only stubs |
| Pre-launch initiative folders + strategy reports | Excluded entirely (not even placeholders) |
| Binary media (images, audio, PDFs) | Excluded (35 files) — images can't be regex-scrubbed |
| Scratch SQL / internal security-tooling probes | Excluded entirely |
| Lines referencing restricted-scope or pre-launch topics | `<LINE REDACTED FOR PUBLIC CLONE>` |

This pass applied **~1,450 redactions across 30 rule categories** to 213 swept files (+54 HTML placeholders, +35 JSON/KG stubs, +3 CSV stubs), then ran an independent 19-pattern deny-list verification (hosts, schemas, IDs, names, codenames, token formats) that must — and does — return zero hits on the final tree.

## What's preserved

- Full directory layout of everything that isn't excluded above
- Agent prose: `CLAUDE.md`, `README.md`, knowledge-graph schemas, frontmatter conventions
- SQL pattern *structure* (CTE shapes, dedup logic, filter idioms) with identifiers redacted
- Automation scripts (Python/shell/notebooks) with identifiers redacted
- File names (sometimes meaningful — e.g. `franchise-period-cumulative.md`)
- The GED prototype end-to-end, including its synthetic fixtures

## What this is *not*

- **Mostly not runnable.** Configs point at redacted IDs; CSVs have no data; reports are placeholders. Treat this as a read-only portfolio (the GED prototype is the one runnable exception).
- **Not maintained continuously.** The active versions live in private repos and continue to evolve; this clone is refreshed occasionally.
- **Not a tutorial.** The CLAUDE.md and READMEs are written for the original team's context; some references will be opaque without that context.

## Why publish it

To share the **shape** of working in-house agentic automation: how the knowledge graph is laid out, how the CLAUDE.md acts as a brain, how scheduled tasks / notebooks / Slack rituals are wired together, and how reports are produced. Architecture is portable; the data isn't.
