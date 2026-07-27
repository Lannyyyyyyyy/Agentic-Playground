# Knowledge Graph Health Report

Generated: 2026-07-20 (14:40 UTC) — weekly `ae-staleness-check`

> **Read this first — interpretation banner.**
> 62 of 64 Layer 2 nodes are flagged stale (>30 days), but this is **expected off-season behavior, not link rot or decay.** Nearly every node was last touched during EOS wind-down (2026-04-10 → 2026-04-27); the TY25 season closed in April, so stable domain knowledge (table schemas, funnel definitions, validated SQL facts, program structure) has simply not needed edits during the summer off-season. The 30-day threshold is deliberately generous (per the skill's own Notes). **Treat this list as "verify-if-touched," not "fix now."** The genuinely actionable items are the **INDEX.md drift** and the **orphan** in the Metadata section below — those are real and cheap to fix.
>
> **Change since last run (2026-07-13):** Picture is **stable — no drift week-over-week.** Same 62/64 stale, same 2 fresh nodes (the 2026-07-07 ITT-fix pair), same orphan (`virtual-concierge-metrics-book.md`), same INDEX drift (says 63, is 64), same 5 link issues in `ae-evergreen-strategy.md`. No nodes added or removed. Staleness ages simply advanced by 7 days. Archive: **0 files** eligible for deletion this week (last week 8 were flagged and have since been handled/aged — the current archive's oldest file is only 28 days old by mtime).

## Staleness (>30 days since last update)

62 of 64 nodes (cutoff: last update before 2026-06-20). Grouped by age cluster for readability. All values computed from the `last_updated` frontmatter value vs today (2026-07-20).

### Cluster A — EOS wind-down, 2026-04-10 (101 days) · 37 nodes

| Node | Domain | Last Updated | Days Stale |
|------|--------|-------------|------------|
| aht | metrics | 2026-04-10 | 101 |
| concierge-comp-starts | metrics | 2026-04-10 | 101 |
| expert-handoff-rate | metrics | 2026-04-10 | 101 |
| franchise-complete-itt | metrics | 2026-04-10 | 101 |
| franchise-start-itt | metrics | 2026-04-10 | 101 |
| handle-rate | metrics | 2026-04-10 | 101 |
| handled-customers | metrics | 2026-04-10 | 101 |
| ae-concierge-contacts-voc | tables | 2026-04-10 | 101 |
| ae-concierge-master-lh | tables | 2026-04-10 | 101 |
| ae-concierge-mece | tables | 2026-04-10 | 101 |
| ae-concierge-scorecard | tables | 2026-04-10 | 101 |
| ae-concierge-sto | tables | 2026-04-10 | 101 |
| ty25-forecast-target | tables | 2026-04-10 | 101 |
| aht-by-routing-profile | sql-patterns | 2026-04-10 | 101 |
| customer-list-pull | sql-patterns | 2026-04-10 | 101 |
| expert-handoff-by-type | sql-patterns | 2026-04-10 | 101 |
| expert-handoff-trend | sql-patterns | 2026-04-10 | 101 |
| mece-funnel-breakdown | sql-patterns | 2026-04-10 | 101 |
| scorecard-pivot | sql-patterns | 2026-04-10 | 101 |
| splunk-top-of-funnel | sql-patterns | 2026-04-10 | 101 |
| volume-breakdown-by-type | sql-patterns | 2026-04-10 | 101 |
| denominator-rules | funnel | 2026-04-10 | 101 |
| funnel-stages | funnel | 2026-04-10 | 101 |
| mece-overview | funnel | 2026-04-10 | 101 |
| start-status-logic | funnel | 2026-04-10 | 101 |
| dashboard-structure | analytical | 2026-04-10 | 101 |
| data-pipeline | analytical | 2026-04-10 | 101 |
| data-quality-quirks | analytical | 2026-04-10 | 101 |
| html-report-templates | analytical | 2026-04-10 | 101 |
| mece-pipeline | analytical | 2026-04-10 | 101 |
| attribution-logic | program | 2026-04-10 | 101 |
| concierge-team | program | 2026-04-10 | 101 |
| ivr-iva-flow | program | 2026-04-10 | 101 |
| sto-attribution | program | 2026-04-10 | 101 |
| store-types | program | 2026-04-10 | 101 |
| targets-and-pacing | program | 2026-04-10 | 101 |
| alert-routing | stakeholders | 2026-04-13 | 98 |

### Cluster B — EOS learnings sync, 2026-04-20/21 (90–91 days) · 19 nodes

| Node | Domain | Last Updated | Days Stale |
|------|--------|-------------|------------|
| et2s | metrics | 2026-04-20 | 91 |
| franchise-completes | metrics | 2026-04-20 | 91 |
| franchise-starts | metrics | 2026-04-20 | 91 |
| s2c | metrics | 2026-04-20 | 91 |
| cc-ty25-chat-conversions | tables | 2026-04-20 | 91 |
| franchise-period-cumulative | sql-patterns | 2026-04-20 | 91 |
| fs-experience-comparison | sql-patterns | 2026-04-20 | 91 |
| common-errors | analytical | 2026-04-20 | 91 |
| validated-facts | analytical | 2026-04-20 | 91 |
| daily-kpi-thresholds | thresholds | 2026-04-20 | 91 |
| outbound-campaign-performance | metrics | 2026-04-21 | 90 |
| sas | metrics | 2026-04-21 | 90 |
| sqs | metrics | 2026-04-21 | 90 |
| ae-ob-campaign-reporting-dashboard | tables | 2026-04-21 | 90 |
| fs-s2c-by-channel | sql-patterns | 2026-04-21 | 90 |
| sas-raw-query | sql-patterns | 2026-04-21 | 90 |
| sqs-raw-query | sql-patterns | 2026-04-21 | 90 |
| ty25-eos-findings | analytical | 2026-04-21 | 90 |
| outbound-campaigns | program | 2026-04-21 | 90 |

### Cluster C — Late-April / May / June updates (41–88 days) · 6 nodes

| Node | Domain | Last Updated | Days Stale |
|------|--------|-------------|------------|
| ae-pathway-attribution-master | tables | 2026-04-23 | 88 |
| fs-s2c-funnel-master | tables | 2026-04-23 | 88 |
| ae-evergreen-strategy | program | 2026-04-27 | 84 |
| program-overview | program | 2026-04-27 | 84 |
| rpt-contacts-center | tables | 2026-05-28 | 53 |
| virtual-concierge-metrics-book | sql-patterns | 2026-06-09 | 41 |

### Fresh (≤30 days) · 2 nodes

| Node | Domain | Last Updated | Days |
|------|--------|-------------|------|
| handled-customer-itt | metrics | 2026-07-07 | 13 |
| daily-kpi-digest | sql-patterns | 2026-07-07 | 13 |

_Both were touched during the 2026-07-07 ITT-definition redesign (`target_handled` semantics fix), which is why they're the only fresh nodes._

## Cross-Reference Issues

Total wiki-links scanned: 100+ across 64 files. Findings below. All 5 link issues are confined to a single file (`program/ae-evergreen-strategy.md`) and are unchanged from last week.

| Severity | File | Issue | Details |
|----------|------|-------|---------|
| [BROKEN] | program/ae-evergreen-strategy.md (L555) | Directory pointer used as node link | `[[../metrics/]]` is a folder path, not a node reference — cannot resolve. Should be prose text, not a wiki-link. |
| [BROKEN] | program/ae-evergreen-strategy.md (L556) | Directory pointer used as node link | `[[../sql-patterns/]]` — same issue as above. |
| [STYLE] | program/ae-evergreen-strategy.md (L566) | Path-prefixed link (target exists) | `[[../tables/ae-concierge-mece]]` — target node **exists** (`tables/ae-concierge-mece.md`); resolver expects a bare node name (`[[ae-concierge-mece]]`). Not true rot, but inconsistent with the graph's bare-name convention. |
| [STYLE] | program/ae-evergreen-strategy.md (L567) | Path-prefixed link (target exists) | `[[../tables/ae-ob-campaign-reporting-dashboard]]` — target exists; drop the `../tables/` prefix. |
| [STYLE] | program/ae-evergreen-strategy.md (L568) | Path-prefixed link (target exists) | `[[../tables/ae-concierge-contacts-voc]]` — target exists; drop the `../tables/` prefix. |

**One-way references:** 103 detected. This is **not flagged as a problem.** The graph is intentionally directional — metric nodes point up to their tables/patterns; tables don't always point back to every consumer. Per the skill, one-way is a warning-level signal, not an error; at this volume it reflects the graph's hub-and-spoke design (e.g., `ae-concierge-master-lh` is referenced by 12+ nodes but doesn't list them all as reciprocal links). No action recommended unless a specific bidirectional pair is expected. Full list omitted for brevity — available on request.

## Metadata Issues

| Severity | File | Issue |
|----------|------|-------|
| [WRN] | INDEX.md | **Tables count drift** — INDEX.md "Tables" section header and Graph Stats both say **10 nodes**, but there are **11** table `.md` files. Missing entry: `tables/rpt-contacts-center.md` (status `future-source-of-truth`, added 2026-05-28) is not listed in the Tables table. |
| [WRN] | INDEX.md | **Total count drift** — Graph Stats "Total" says **63**, actual Layer 2 `.md` node count is **64** (delta = the unlisted `rpt-contacts-center.md`). |
| [ORPHAN] | sql-patterns/virtual-concierge-metrics-book.md | Not referenced by any other Layer 2 file **and** not listed in INDEX.md's SQL Patterns section. It links out to 10 nodes, but nothing links in and INDEX doesn't index it. (Added 2026-06-09; validated against the "Virtual Concierge Metrics" sheet.) |

**No other metadata issues:** every file has valid YAML frontmatter, a `last_updated`, and a `type`. No placeholder timestamps (`T00:00:00Z`/`T12:00:00Z`) found. sql-patterns count is correct — INDEX lists 15 `.md` nodes + the `.sql` build script as a 16th reference row; the `.sql` is a build artifact, correctly not counted as a KG node.

## Summary

- **Nodes checked:** 64 Layer 2 `.md` nodes (across 8 domains)
- **Stale (>30d):** 62 nodes — **all expected off-season staleness**, clustered at the April EOS wind-down; not decay
- **Fresh (≤30d):** 2 nodes (both from the 2026-07-07 ITT redesign)
- **Broken references:** 2 (both directory-pointer wiki-links in `ae-evergreen-strategy.md`)
- **Style/path-prefixed references:** 3 (targets exist; convention mismatch in `ae-evergreen-strategy.md`)
- **One-way references:** 103 (informational — by-design directionality, no action)
- **Orphaned nodes:** 1 (`virtual-concierge-metrics-book.md`)
- **Metadata errors:** 0 errors, 3 warnings (2× INDEX drift, 1× orphan)
- **INDEX.md accurate:** **No** — Tables section undercounts by 1 (missing `rpt-contacts-center`); Total says 63 vs actual 64

## Recommended Actions

**Genuinely actionable (cheap, real — and unchanged since last week, so worth clearing):**
1. **Fix INDEX.md Tables section** — add a row for `tables/rpt-contacts-center.md` (status `future-source-of-truth`, ICS canonical contacts table, deprecates `rpt_cct_interactions` on Jul 31 2026). Update the "Tables (10 nodes)" header → **11 nodes**.
2. **Fix INDEX.md Graph Stats** — bump Tables from 10 → 11 and Total from 63 → 64.
3. **Resolve the orphan `virtual-concierge-metrics-book.md`** — it's a legitimate, recently-validated SQL pattern (Virtual Concierge Metrics book). Recommended: **add it to INDEX.md's SQL Patterns section** (this both de-orphans it and fixes discoverability). It already links out to 10 nodes; optionally add a reciprocal `[[virtual-concierge-metrics-book]]` link from `sql-patterns/scorecard-pivot.md` or `metrics/concierge-comp-starts.md`.
4. **Clean up the 2 broken links in `ae-evergreen-strategy.md`** (L555–556) — `[[../metrics/]]` and `[[../sql-patterns/]]` are folder pointers, not nodes. Convert to plain prose ("see the metrics/ and sql-patterns/ domains") — no wiki-link.
5. **Normalize the 3 path-prefixed links in `ae-evergreen-strategy.md`** (L566–568) — change `[[../tables/ae-concierge-mece]]` → `[[ae-concierge-mece]]`, etc. Targets exist; this just aligns with the bare-name convention so the resolver and future audits treat them cleanly.

> Items 1–5 have now recurred across two consecutive weekly runs (2026-07-13 and 2026-07-20) with no change. They are all low-risk edits to `INDEX.md` and one program node — a good candidate for a single small cleanup commit whenever a human next touches the KG.

**Staleness — verify only if touched (NOT bulk-refresh):**
6. The 62 stale nodes do **not** need dates bumped for the sake of it. Bumping `last_updated` without a real content change would defeat the signal. Verify freshness opportunistically as TY26 season prep begins — highest-value re-verification targets:
   - `thresholds/daily-kpi-thresholds.md` + `stakeholders/alert-routing.md` — confirm thresholds/owners still hold for TY26.
   - `program/ae-evergreen-strategy.md` + `program/program-overview.md` — the FY27 "Omnichannel Funnel" rename + Partnerships 5th-channel decision (already staged in `KG_PENDING_COMMITS.md`, 2026-07-13) applies here; folding it in will naturally refresh these.
   - `analytical/validated-facts.md` + `analytical/common-errors.md` — the season-open canon; re-read before TY26 first live queries.
   - `tables/rpt-contacts-center.md` — status `future-source-of-truth` with a **Jul 31 2026 deprecation** of `rpt_cct_interactions`. This one has a real clock — verify the migration status before end of July (≈11 days out).

**No action needed:**
7. **Archive cleanup:** 0 files. 41 archived files total; oldest was archived 2026-06-22 by mtime (28 days) — none past the 30-day deletion line.
