---
name: sql-result-validation
enabled: true
event: bash
action: warn
conditions:
  - field: command
    operator: regex_match
    pattern: pydatalake\s+query
---

**SQL Result Validation Reminder**

Before presenting these results, verify against the validated facts in `knowledge_graph/analytical/validated-facts.md`:

- **AHT check:** If AHT > 15 min, likely missing the MAX-per-cc_id dedup CTE (VF-1)
- **Handle rate check:** If handle rate > 100%, likely has a concierge_type filter that shouldn't be there (VF-2)
- **Expert handoff check:** Verify data came from `ae_concierge_mece`, not `master_lh` (VF-3)
- **Empty results check:** If 0 rows returned, check for `year_part = '2025'` (string) instead of `year_part = 2025` (BIGINT) in scorecard queries (VF-5)
- **Date check:** Verify query includes `>= DATE '2025-11-15'` for master_lh (VF-6)
- **Row count check:** If exactly 100 rows, verify `--limit 0` was passed to pydatalake (silent truncation)
