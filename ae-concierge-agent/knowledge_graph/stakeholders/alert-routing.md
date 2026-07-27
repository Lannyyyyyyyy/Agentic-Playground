---
type: stakeholder
status: current
last_updated: 2026-04-13
---

# Alert Routing — Stakeholder Map

When a metric goes red, tag the relevant stakeholder in the Slack thread.

## Routing Rules

| Metric | Condition | Primary Owner | Slack ID | Escalation (if no response in 2h) |
|--------|-----------|---------------|----------|------------------------------------|
| Handled Customer ITT | < 85% | <USER> | `<@REDACTED_SLACK_ID>` | Search Slack for capacity planning lead |
| Handle Rate | < 90% | <USER> | `<@REDACTED_SLACK_ID>` | Search Slack for routing team lead |
| AHT | > 11 min | <USER> | `<@REDACTED_SLACK_ID>` | Search Slack for quality team lead |
| Expert Handoff Rate | > 10pts below 6d avg | <USER> | `<@REDACTED_SLACK_ID>` | Search Slack for concierge ops lead |
| Franchise Start ITT | < 85% | <USER> | `<@REDACTED_SLACK_ID>` | Search Slack for program lead |
| Franchise Complete ITT | < 85% | <USER> | `<@REDACTED_SLACK_ID>` | Search Slack for program lead |

## Dynamic Stakeholder Resolution

When a metric goes red and the routing table above points to a generic role (not a named person):

1. **Search Slack** using `slack_search_users` for the role title (e.g., "concierge capacity planning")
2. **Check recent channel activity** — look for who has been active in the relevant channel:
   - Handle Rate / AHT → check #ae-data-team, #cg-concierge-alerts
   - ITT / Volume → check #activate-experts-lead-gen-tt-concierge
   - Expert Handoff → check #ae-concierge-forum
3. **Fall back to <USER>** if no clear owner is found

## Escalation Tiers

| Tier | Trigger | Action |
|------|---------|--------|
| **Tier 1 — Flag** | Any yellow metric | Include in daily digest, no tag |
| **Tier 2 — Tag** | Any red metric | Tag primary owner in digest thread |
| **Tier 3 — Escalate** | Red metric for 2+ consecutive days | Tag primary owner + post in #cg-concierge-alerts |
| **Tier 4 — War Room** | 3+ red metrics simultaneously | Tag primary owner + post in #cg-concierge-alerts + #concierge-2nd-peak-mission-team-room |

## Alert Message Format

When tagging a stakeholder on a red alert:

```
:red_circle: **{Metric Name}** is red ({value} vs {threshold})

{1-2 sentence root cause if identifiable from the data}

cc {stakeholder_tag}
```

## How to Update

1. When you learn a stakeholder's Slack ID, update the table above
2. Use `slack_search_users` to find Slack IDs: search by name or email
3. After updating, commit the change and note it in the daily findings

## Channels Reference

| Channel | ID | Alert Use |
|---------|-----|-----------|
| #activate-experts-lead-gen-tt-concierge | <REDACTED_CHANNEL_ID> | Daily digest alerts (Tier 1-2) |
| #cg-concierge-alerts | <REDACTED_CHANNEL_ID> | Operational escalations (Tier 3) |
| #concierge-2nd-peak-mission-team-room | <REDACTED_CHANNEL_ID> | War room escalations (Tier 4) |
| #ae-concierge-forum | <REDACTED_CHANNEL_ID> | Public alerts + stakeholder visibility |
