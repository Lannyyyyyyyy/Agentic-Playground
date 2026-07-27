---
name: red-alert-insight-log
enabled: true
event: bash
action: warn
conditions:
  - field: command
    operator: regex_match
    pattern: pydatalake\s+query.*ae_concierge
---

**Insight Logging Reminder**

If this query is part of a daily KPI digest, thread Q&A, or deep dive:
- Log the finding to `knowledge_graph/context/findings/insight_log.jsonl` using the ae-insight-logger skill
- Include: type, date, metrics/flags, answer summary
- For red alerts: also log the stakeholder tagged and the channel
