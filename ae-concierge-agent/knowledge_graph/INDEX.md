# AE Concierge Knowledge Graph — Agent Navigation Index

This is the agent's entry point to the knowledge graph. Read this file first to orient, then navigate to the specific nodes needed for the current request.

---

## Domain Map

### Metrics (15 nodes)

| Node | Definition |
|------|-----------|
| [`metrics/handled-customers.md`](metrics/handled-customers.md) | Distinct customer_phone — inbound, handled, concierge queues |
| [`metrics/handle-rate.md`](metrics/handle-rate.md) | handled_cc_id / offered_cc_id — queue filter only, no concierge_type |
| [`metrics/expert-handoff-rate.md`](metrics/expert-handoff-rate.md) | MECE: handoff stages / not-started-before-contact denominator |
| [`metrics/aht.md`](metrics/aht.md) | MAX per cc_id then AVG — deduplicates multi-leg rows |
| [`metrics/franchise-starts.md`](metrics/franchise-starts.md) | All SKUs from master_lh, from 2025-11-15 |
| [`metrics/franchise-completes.md`](metrics/franchise-completes.md) | From master_lh |
| [`metrics/franchise-start-itt.md`](metrics/franchise-start-itt.md) | actual / target from CSV |
| [`metrics/franchise-complete-itt.md`](metrics/franchise-complete-itt.md) | actual / target from CSV |
| [`metrics/handled-customer-itt.md`](metrics/handled-customer-itt.md) | handled_customer / target_handled * 100 |
| [`metrics/et2s.md`](metrics/et2s.md) | **ET2S — Franchise Starts / Handled Customers. Season target 25%** |
| [`metrics/s2c.md`](metrics/s2c.md) | **S2C — Franchise Completes / Franchise Starts. Season target 53%** |
| [`metrics/sas.md`](metrics/sas.md) | **SAS** — 5-marker GenAI sales adherence. Launched 2/23/2026. Target 80% (75% from 4/1) |
| [`metrics/sqs.md`](metrics/sqs.md) | **SQS** — 9-marker GenAI service quality. Launched 1/9/2026. Target 85% |
| [`metrics/concierge-comp-starts.md`](metrics/concierge-comp-starts.md) | FS + DIWM only, from 2026-01-01 |
| [`metrics/outbound-campaign-performance.md`](metrics/outbound-campaign-performance.md) | **OB** — 18 KPIs from ae_ob_campaign_reporting_dashboard. Single-credit, last-touch attribution |

### Tables (10 nodes)

| Node | Purpose |
|------|---------|
| [`tables/ae-concierge-master-lh.md`](tables/ae-concierge-master-lh.md) | Call funnel — handled, offered, AHT, franchise starts/completes |
| [`tables/ae-concierge-mece.md`](tables/ae-concierge-mece.md) | MECE expert handoff funnel — funnel_customer_phone, funnel_stage |
| [`tables/ae-concierge-sto.md`](tables/ae-concierge-sto.md) | STO franchise data (supplemental) |
| [`tables/ae-concierge-scorecard.md`](tables/ae-concierge-scorecard.md) | Pre-aggregated scorecard — SAS, SQS, comp starts, ARPC |
| [`tables/ty25-forecast-target.md`](tables/ty25-forecast-target.md) | Franchise daily targets (CSV) |
| [`tables/ae-concierge-contacts-voc.md`](tables/ae-concierge-contacts-voc.md) | VOC: contact × tNPS survey (verbatims, friction, IR, scores) — survey ID `SV_0B1LnyoBoxKvpEG` |
| [`tables/cc-ty25-chat-conversions.md`](tables/cc-ty25-chat-conversions.md) | FS chat control — cc_ty25_chat_conversions; use `primary_leg_queue = '<REDACTED_QUEUE>'` for narrow FS cohort |
| [`tables/ae-pathway-attribution-master.md`](tables/ae-pathway-attribution-master.md) | Pathway attribution — last-touch dedup across Calls / Online / In-Store / Expert Sourced (all-SKU) |
| [`tables/fs-s2c-funnel-master.md`](tables/fs-s2c-funnel-master.md) | **CANONICAL S2C comparison source** — backs TY25 FS S2C Funnel Performance dashboard; always dedupe by auth_id |
| [`tables/ae-ob-campaign-reporting-dashboard.md`](tables/ae-ob-campaign-reporting-dashboard.md) | **OB campaign reporting** — long fact; 18 KPIs across manual CCT + CAS dialer calls. Single-credit last-touch attribution |

### SQL Patterns (15 nodes)

| Node | Use When |
|------|----------|
| [`sql-patterns/splunk-top-of-funnel.md`](sql-patterns/splunk-top-of-funnel.md) | Top-of-funnel IVR/IVA data — all inbound calls before queue (Splunk, not SQL) |
| [`sql-patterns/daily-kpi-digest.md`](sql-patterns/daily-kpi-digest.md) | Daily KPI pull — 7-day window, call funnel + MECE |
| [`sql-patterns/expert-handoff-trend.md`](sql-patterns/expert-handoff-trend.md) | 7-day MECE handoff by day |
| [`sql-patterns/expert-handoff-by-type.md`](sql-patterns/expert-handoff-by-type.md) | Handoff rate by concierge_type |
| [`sql-patterns/volume-breakdown-by-type.md`](sql-patterns/volume-breakdown-by-type.md) | Offered/handled by concierge_type |
| [`sql-patterns/aht-by-routing-profile.md`](sql-patterns/aht-by-routing-profile.md) | AHT drill-down by agent_routing_profile |
| [`sql-patterns/scorecard-pivot.md`](sql-patterns/scorecard-pivot.md) | Full AE scorecard from ae_concierge_scorecard_metrics |
| [`sql-patterns/customer-list-pull.md`](sql-patterns/customer-list-pull.md) | Cohort extraction template |
| [`sql-patterns/mece-funnel-breakdown.md`](sql-patterns/mece-funnel-breakdown.md) | Full funnel stage distribution |
| [`sql-patterns/franchise-period-cumulative.md`](sql-patterns/franchise-period-cumulative.md) | Period/season franchise starts, completes, handled, appts — Exec Dash-matching |
| [`sql-patterns/fs-experience-comparison.md`](sql-patterns/fs-experience-comparison.md) | ET2S/S2C comparison: AE Concierge vs FS Chat vs Pathways — V1 (cohort, FS-only) + V2 (pathway, all-SKU) |
| [`sql-patterns/fs-s2c-by-channel.md`](sql-patterns/fs-s2c-by-channel.md) | **FS S2C by marketing channel** — Concierge vs AE Online vs Non-AE. Tests selection vs treatment effect. |
| [`sql-patterns/sas-raw-query.md`](sql-patterns/sas-raw-query.md) | **SAS per-call per-marker detail** — from `cp_concierge_genai_sales_markers_data`. Use for weakest-marker analysis |
| [`sql-patterns/sqs-raw-query.md`](sql-patterns/sqs-raw-query.md) | **SQS per-call per-marker detail** — from `cp_genai_qos_marker_data_raw_data`. Use for weakest-marker analysis |
| [`sql-patterns/ae_ob_campaign_reporting_dashboard.sql`](sql-patterns/ae_ob_campaign_reporting_dashboard.sql) | **Full OB build SQL** (1,104 lines) — source of truth for `<REDACTED_TABLE>`. Reference before rebuilding |

### Funnel (4 nodes)

| Node | Purpose |
|------|---------|
| [`funnel/mece-overview.md`](funnel/mece-overview.md) | MECE funnel architecture and design |
| [`funnel/funnel-stages.md`](funnel/funnel-stages.md) | Each stage definition |
| [`funnel/start-status-logic.md`](funnel/start-status-logic.md) | not-started-before-contact vs started-before-contact |
| [`funnel/denominator-rules.md`](funnel/denominator-rules.md) | Which denominator for which metric |

### Analytical (8 nodes)

| Node | Purpose |
|------|---------|
| [`analytical/validated-facts.md`](analytical/validated-facts.md) | **36 hard-won rules (VF-1 to VF-36)** — AHT dedup, queue filters, SAS/SQS trajectory, SQL gotchas |
| [`analytical/data-quality-quirks.md`](analytical/data-quality-quirks.md) | Known pipeline behaviors and gotchas |
| [`analytical/common-errors.md`](analytical/common-errors.md) | **18 mistakes the agent must never make** — includes OB double-count, dlprd prefix, scorecard permissions |
| [`analytical/data-pipeline.md`](analytical/data-pipeline.md) | Full upstream pipeline — 13 CTEs, 8+ source tables, join chain, refresh deps |
| [`analytical/dashboard-structure.md`](analytical/dashboard-structure.md) | Tableau dashboard — 8 views, 5 headline KPIs, funnel drop-off tabs, API access |
| [`analytical/html-report-templates.md`](analytical/html-report-templates.md) | 7 existing HTML reports as format templates for capability #5 |
| [`analytical/mece-pipeline.md`](analytical/mece-pipeline.md) | Full MECE build pipeline — prep (10 CTEs, waterfall classification) → join to master_lh |
| [`analytical/ty25-eos-findings.md`](analytical/ty25-eos-findings.md) | **TY25 season narratives** — SAS/SQS divergence, routing vs demand, 22-campaign OB landscape, TY26 watch list, permission topology |

### Program (9 nodes)

| Node | Purpose |
|------|---------|
| [`program/program-overview.md`](program/program-overview.md) | AE program structure, stores, expert archetypes |
| [`program/attribution-logic.md`](program/attribution-logic.md) | Franchise start/complete attribution rules |
| [`program/concierge-team.md`](program/concierge-team.md) | CONCENTRIX BPO, access rules, staffing |
| [`program/store-types.md`](program/store-types.md) | Flagship, Retail, Service Office |
| [`program/targets-and-pacing.md`](program/targets-and-pacing.md) | $146M stretch target, pacing, SKU mix |
| [`program/sto-attribution.md`](program/sto-attribution.md) | STO last-touch deduplication — concierge vs online attribution |
| [`program/ivr-iva-flow.md`](program/ivr-iva-flow.md) | **Full IVA/IVR flow** — pre-queue routing, prompt selection data, queue architecture, volume impact events, V1-V4 evolution |
| [`program/outbound-campaigns.md`](program/outbound-campaigns.md) | **Outbound program** — tooling stack (HAD + SFDC SE, launched 2/26), attribution model, major campaigns (Inactive WIP, Fresh Entitlements, Expert Review Abandoner), stakeholders |
| [`program/ae-evergreen-strategy.md`](program/ae-evergreen-strategy.md) | **AE Year-Round Evergreen Strategy** — 5 use cases (Foundational, Personal Tax Need, Consults, Money/CK, E3B, QuickBooks), 10 LOFAs, 3 staffing models, FY26 demand projections. Source: 161-slide leadership deck (<REDACTED> <REDACTED>) |

### Thresholds (1 node)

| Node | Purpose |
|------|---------|
| [`thresholds/daily-kpi-thresholds.md`](thresholds/daily-kpi-thresholds.md) | Green/yellow/red per metric |

### Stakeholders (1 node)

| Node | Purpose |
|------|---------|
| [`stakeholders/alert-routing.md`](stakeholders/alert-routing.md) | Metric → person → Slack ID for auto-tagging |

### External Knowledge (Knowledge Engine cross-references)

These references point to the shared CG Analytics Knowledge Engine for authoritative definitions that supplement this agent's domain-specific knowledge graph. The KE is team-maintained — when a SQL guardrail or metric definition is updated there, the agent inherits it.

| KE Resource | Local Path | Purpose |
|-------------|-----------|---------|
| SQL Guardrails | `~/cgds-context-knowledge-engine/cg/knowledge/data/contracts/data/guardrails/` | Timezone rules, date boundary rules, partition pruning conventions |
| AE Concierge Guardrails | `~/cgds-context-knowledge-engine/cg/knowledge/data/contracts/data/guardrails/ref_ae_concierge_guardrails.md` | All 19 validated facts formalized with SQL examples |
| AE Table Contracts | `~/cgds-context-knowledge-engine/cg/knowledge/data/contracts/data/tables/ref_table_ae_concierge_*.md` | Column-level metadata for all 5 concierge tables |
| Shared Table Contracts | `~/cgds-context-knowledge-engine/cg/knowledge/data/contracts/data/tables/` | Column-level metadata for shared tables (PAM, ISMV, MAM) |
| Metric Catalog | `~/cgds-context-knowledge-engine/cg/knowledge/data/contracts/data/metrics/` | Production metric definitions with validated SQL |
| Dimension Playbook | `~/cgds-context-knowledge-engine/cg/knowledge/data/contracts/data/dimensions/ref_dimension_playbook.md` | Valid dimension values, source tables, join keys |
| SQL Best Practices | `~/cgds-context-knowledge-engine/cg/knowledge/data/guides/guide_sql_generation_best_practices.md` | Team SQL conventions for Databricks |
| Thread Q&A Classifier | `~/cgds-context-knowledge-engine/cg/skills/ae-thread-qa-classifier/SKILL.md` | Reusable 7-category question classifier with escalation rules |
| Daily KPI Digest | `~/cgds-context-knowledge-engine/cg/skills/ae-daily-kpi-digest/SKILL.md` | Reusable 6-step KPI workflow with threshold table and 4-tier alerts |

**Navigation rule:** For concierge-specific metrics (AHT, handle rate, expert handoff), always use this agent's knowledge graph first — it has domain-specific validated facts. For shared CG Analytics patterns (timezone handling, partition pruning, YoY alignment), check the KE references above. The KE table contracts and guardrails doc are the team-canonical versions of this agent's local knowledge — consult them when composing cross-domain queries or onboarding new analysts.

### Context (Layer 3 — auto-synced, 1-day expiry)

| Folder | Source | Lifecycle |
|--------|--------|-----------|
| `context/slack/` | Designated Slack channels | Today + yesterday, older → archive |
| `context/gdocs/` | Google Docs/Slides | Overwritten on each sync (always current) |
| `context/findings/daily/` | Written by daily KPI task | 2 days (DoD comparison), older → archive |
| `context/findings/rca/` | Written by RCA analyses | 2 days, older → archive |
| `context/findings/insight_log.jsonl` | Written by insight logger | Accumulates (30-day archive) |
| `context/meetings/` | On-demand ingestion | 1 day, older → archive |

---

## Navigation Rules

**For any data question:**
1. Classify: is this a metric lookup, SQL request, funnel question, or business context question?
2. Read the relevant metric node for definition + thresholds
3. Read the relevant table node for schema + gotchas
4. Read `analytical/validated-facts.md` for hard rules
5. Check `analytical/common-errors.md` before generating SQL

**For daily KPI digest:**
1. Read `sql-patterns/daily-kpi-digest.md` for validated queries
2. Read `thresholds/daily-kpi-thresholds.md` for flag rules
3. After posting: write flags to `context/findings/daily/YYYY-MM-DD.md`

**For expert handoff questions:**
1. Read `funnel/mece-overview.md` first
2. Read `funnel/denominator-rules.md` for correct denominator
3. Read `metrics/expert-handoff-rate.md` for formula
4. Use SQL from `sql-patterns/expert-handoff-trend.md` or `expert-handoff-by-type.md`

**For thread Q&A:**
1. Classify the question (ITT/volume, AHT, handle rate, expert handoff)
2. Read relevant metric + SQL pattern nodes
3. Check `context/slack/` (today) for recent business context
4. Check `context/findings/daily/` (today + yesterday) for recent flags

**For public channel Q&A (#ae-concierge-forum):**
1. Same as thread Q&A, plus:
2. Check `context/gdocs/` for latest program strategy context
3. If question requires business context not in the graph: search Slack MCP
4. If answer reveals a new validated fact: write to `KG_PENDING_COMMITS.md`

---

## Graph Stats

| Domain | Nodes | Status |
|--------|-------|--------|
| Metrics | 15 | Populated (SAS/SQS now include season actuals) |
| Tables | 10 | Populated |
| SQL Patterns | 15 | Populated (all include Performance Notes) |
| Funnel | 4 | Populated |
| Analytical | 8 | Populated (+1: ty25-eos-findings) |
| Program | 9 | Populated (+1: ae-evergreen-strategy from Year-Round leadership deck) |
| Thresholds | 1 | Populated |
| Stakeholders | 1 | Populated — routing rules, escalation tiers, dynamic resolution |
| **Total** | **63** | |

## Recent Updates

### 2026-04-27

**New strategic context node:** [`program/ae-evergreen-strategy.md`](program/ae-evergreen-strategy.md)
- Synthesized 161-slide "AE Off Season / Year Round Evergreen" deck (<REDACTED> <REDACTED>, 2/20/26) into one navigable KG node via Google Drive MCP
- 5 strategic use cases: Foundational Capabilities, Personal Tax Need, Personal Consults (NEW SKU-less engagement), Money/CK pilot, E3B (Small Business), QuickBooks (4 learning tracks)
- 10 master LOFAs (Lines of Future Achievement) — testable strategic hypotheses
- 3 staffing models (Single Super Expert, **Hybrid In-Person+Virtual recommended backbone**, Dual In-Person+Virtual)
- FY26 demand projections: $6.0M from 22K units / 183K leads (mid case); outbound concierge = $0.7M of $6.0M (~12%)
- Updated `context/gdocs/sync-status.md` to reflect manual fetch
- New metrics surfaced (not yet in KG): consult-show-rate, TNPS-after-consult, expert-out-of-scope-rate, FY26 appt-within-30-days, ecosystem-arpu-dual-active

### 2026-04-21 (Evening Refresh)

**SAS + SQS season actuals pulled via pydatalake** — both metric nodes now have full weekly tables:
- `metrics/sqs.md`: 16-week trajectory (83.4%–87.8%, hit 85% target 8 of 16 weeks)
- `metrics/sas.md`: 9-week trajectory (59.7%–66.3%, never hit 80% target)

**5 new validated facts (VF-32 to VF-36):**
- VF-32: SAS never hit target in TY25 (structural gap, not weekly flag)
- VF-33: SQS stayed 83–88% band all season (stability signal)
- VF-34: SAS/SQS divergence is the EOS headline — service good, sales-motion gap
- VF-35: Scorecard table permission-gated; raw tables accessible
- VF-36: Unity Catalog 3-part prefix breaks queries — use 2-part instead

**6 new common errors (CE-13 to CE-18):**
- CE-13: Reading SAS gap as recent vs structural
- CE-14: Over-reading SQS weekly dips
- CE-15: `dlprd.` 3-part SQL prefix
- CE-16: Trying scorecard table first
- CE-17: Summing `ALL + cas + manual` in OB
- CE-18: Treating Inactive WIP as single campaign

**New analytical doc:** `analytical/ty25-eos-findings.md` — the 3 EOS narratives (quality, demand, outbound), TY26 watch list, permission topology, contributor credits.

### 2026-04-21 (Morning)

Added full SAS / SQS / Outbound coverage after EOS learnings session:
- Enriched `metrics/sas.md` with launch date, 5-marker breakdown, target history (80% → 75% on 4/1)
- Enriched `metrics/sqs.md` with launch date (1/9), 9-marker breakdown, target 85%
- New `metrics/outbound-campaign-performance.md` — 18 KPIs, single-credit attribution, TY25 campaign results
- New `program/outbound-campaigns.md` — tooling stack, major campaigns, stakeholders
- New `tables/ae-ob-campaign-reporting-dashboard.md` — schema + typical queries
- New `sql-patterns/sas-raw-query.md` — per-marker detail (<REDACTED> <REDACTED>'s canonical SQL)
- New `sql-patterns/sqs-raw-query.md` — per-marker detail (<REDACTED> <REDACTED>'s canonical SQL)
- Saved full OB build SQL locally at `sql-patterns/ae_ob_campaign_reporting_dashboard.sql` (1,104 lines)

Sources: #ae-concierge-eos-learnings (<REDACTED> <REDACTED> for SAS/SQS; <REDACTED> for OB tooling; <REDACTED> for OB data logic), #tmp-concierge-wip-outbound-plan, #concierge-outbound-abandoner-campaign.
