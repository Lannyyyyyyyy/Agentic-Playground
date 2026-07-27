---
name: ae-insight-logger
description: Log automated insights and findings from daily KPI digests and thread Q&A to a structured audit trail
---

After each daily KPI digest, thread Q&A response, or deep dive analysis, log the finding for audit and pattern detection.

## When This Fires

- **After daily KPI digest:** Log all threshold flags (green/yellow/red) and root cause triggers
- **After thread Q&A:** Log the question, classification, SQL pattern used, and answer summary
- **After deep dive:** Log the analysis type, key finding, and any new validated facts discovered
- **After alert:** Log the alert, who was tagged, and the resolution (if known)

## Step 1: Determine Log Entry Type

| Type | Trigger | Fields |
|------|---------|--------|
| `kpi_digest` | Daily digest posted | date, metrics (with flags), root causes, data freshness |
| `thread_qa` | Thread question answered | date, question, category, sql_pattern, answer_summary |
| `deep_dive` | Deep dive completed | date, topic, tier, key_finding, sql_used, report_path |
| `alert` | Red metric detected | date, metric, value, threshold, stakeholder_tagged, channel |

## Step 2: Write to Log File

Append to `knowledge_graph/context/findings/insight_log.jsonl` (JSON Lines format — one JSON object per line):

```jsonl
{"type":"kpi_digest","date":"2026-04-13","metrics":{"handled_itt":"92%","handle_rate":"96%","aht":"9.8 min","handoff_rate":"42%"},"flags":{"handled_itt":"yellow","handle_rate":"green","aht":"green","handoff_rate":"green"},"root_causes":["Offered volume 12% below 7d avg"],"data_through":"2026-04-12"}
{"type":"thread_qa","date":"2026-04-13","question":"Why is AHT high today?","category":"aht","sql_pattern":"aht-by-routing-profile.md","answer":"AHT elevated due to SD Concierge routing profile averaging 14.2 min (vs 9.8 overall)"}
{"type":"alert","date":"2026-04-13","metric":"handled_customer_itt","value":"82%","threshold":"85%","flag":"red","stakeholder":"<@REDACTED_SLACK_ID>","channel":"<REDACTED_CHANNEL_ID>"}
```

## Step 3: Weekly Pattern Detection

On Monday mornings (during the staleness check), scan the last 7 days of `insight_log.jsonl` for patterns:

1. **Recurring alerts:** Same metric flagged red 3+ days in the last 7 → escalate
2. **Frequent questions:** Same question category asked 5+ times → suggest adding to daily digest
3. **New validated facts:** If a thread Q&A response revealed a pattern not in `validated-facts.md` → stage for promotion via `KG_PENDING_COMMITS.md`

## Notes

- The JSONL format enables easy grep/jq analysis: `cat insight_log.jsonl | jq 'select(.type == "alert")'`
- This file is Layer 3 (auto-written, no approval needed)
- Keep entries concise — one line per event, no multi-line formatting
- The log does NOT expire like other Layer 3 files — it accumulates. Archive entries older than 30 days to `archive/insights/`
