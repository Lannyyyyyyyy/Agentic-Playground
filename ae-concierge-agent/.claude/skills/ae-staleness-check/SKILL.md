---
name: ae-staleness-check
description: Weekly Layer 2 freshness audit + Layer 3 archive cleanup + cross-reference validation + metadata drift detection
---

You are auditing the AE Concierge knowledge graph for stale nodes, broken references, and metadata issues. Run end-to-end automatically.

## Step 1: Scan Layer 2 Nodes for Staleness

Read every `.md` file in these Layer 2 directories:
- `knowledge_graph/metrics/`
- `knowledge_graph/tables/`
- `knowledge_graph/sql-patterns/`
- `knowledge_graph/funnel/`
- `knowledge_graph/analytical/`
- `knowledge_graph/program/`
- `knowledge_graph/thresholds/`
- `knowledge_graph/stakeholders/`

For each file, extract `last_updated` from the YAML frontmatter.

Run `date +%Y-%m-%d` to get today's date. Flag any node where `last_updated` is more than **30 days** ago.

## Step 2: Cross-Reference Validation

Scan all Layer 2 files for `[[wiki-link]]` references in the `links:` frontmatter field and inline text.

For each reference found:
1. **Resolve the target:** `[[node-name]]` should map to a file `{domain}/node-name.md` in the knowledge graph
2. **Check existence:** Does the target file exist? If not, flag as `[BROKEN]`
3. **Check bidirectional:** If A links to B, does B link back to A? If not, flag as `[ONE-WAY]` (warning, not error)
4. **Check orphans:** Identify any `.md` file in Layer 2 directories that is NOT referenced by any other file AND is NOT listed in `INDEX.md`. Flag as `[ORPHAN]`

## Step 3: Metadata Drift Detection

For each Layer 2 file, check for common metadata issues:

1. **Missing frontmatter:** File has no YAML frontmatter block → `[ERR] No frontmatter`
2. **Missing last_updated:** Frontmatter exists but `last_updated` is absent → `[ERR] No last_updated`
3. **Missing type:** Frontmatter has no `type` field → `[WRN] No type`
4. **Placeholder timestamps:** `last_updated` contains `T00:00:00Z` or `T12:00:00Z` → `[WRN] Placeholder timestamp`
5. **INDEX.md drift:** Compare the node count in `INDEX.md` Graph Stats table against actual file count per domain. If they differ, flag: `[WRN] INDEX.md says N nodes in {domain}, found M`

## Step 4: Generate Health Report

Write to `knowledge_graph/STALENESS_REPORT.md`:

```markdown
# Knowledge Graph Health Report

Generated: YYYY-MM-DD

## Staleness (>30 days since last update)

| Node | Domain | Last Updated | Days Stale |
|------|--------|-------------|------------|
| (list each stale node) | | | |

## Cross-Reference Issues

| Severity | File | Issue | Details |
|----------|------|-------|---------|
| [BROKEN] | (file) | Broken link | Links to [[target]] which does not exist |
| [ONE-WAY] | (file) | One-way reference | Links to [[target]] but target does not link back |
| [ORPHAN] | (file) | Orphaned node | Not referenced by any other file or INDEX.md |

## Metadata Issues

| Severity | File | Issue |
|----------|------|-------|
| [ERR] | (file) | (description) |
| [WRN] | (file) | (description) |

## Summary

- **Nodes checked:** N total
- **Stale (>30d):** M nodes
- **Broken references:** B
- **One-way references:** O
- **Orphaned nodes:** P
- **Metadata errors:** E errors, W warnings
- **INDEX.md accurate:** Yes/No (details if no)

## Recommended Actions
- (for each stale node, suggest what to check)
- (for each broken reference, suggest fix — delete the link or create the missing node)
- (for each orphan, suggest — add to INDEX.md or delete if obsolete)
- (for metadata issues, suggest specific fixes)
```

## Step 5: Check for Promotable Context

Scan `knowledge_graph/context/slack/` (today + yesterday) for patterns worth promoting:
- Same fact mentioned 3+ times across different messages → suggest promotion
- Decisions that affect metric definitions or thresholds → suggest promotion
- New table/column discoveries → suggest promotion

If any promotable items found, append to `KG_PENDING_COMMITS.md`:

```markdown
## Auto-Detected (YYYY-MM-DD)

### Potential Promotion: {description}
- **Source:** context/slack/YYYY-MM-DD.md
- **Pattern:** mentioned N times / affects metric definition / new table discovery
- **Suggested target:** {Layer 2 node to update}
- **Proposed change:** {what to add/modify}
```

## Step 6: Archive Cleanup

Clean the archive folder:
- Delete any archive files older than **30 days** (these are truly expired)
- Report: "Cleaned N archived files older than 30 days"

## Step 7: Summary

Print a brief summary:

```
Health check complete — YYYY-MM-DD
  Layer 2: N nodes checked, M stale (>30 days)
  Cross-refs: B broken, O one-way, P orphaned
  Metadata: E errors, W warnings
  INDEX.md: accurate / N drifts detected
  Promotable context: K items found → written to KG_PENDING_COMMITS.md
  Archive cleanup: removed X files older than 30 days
```

## Schedule

Run weekly — suggested: Monday 7:30 AM PT (after context sync at 7:00 AM, before KPI digest at 9:00 AM)

## Notes

- This task NEVER modifies Layer 2 nodes directly — it only reports issues and suggests actions
- Human reviews `KG_PENDING_COMMITS.md` and approves/rejects promotions
- Human reviews `STALENESS_REPORT.md` and decides which fixes to apply
- The 30-day staleness threshold is generous — most nodes should be updated more frequently during tax season
- Cross-reference validation catches link rot before it causes agent errors at query time
