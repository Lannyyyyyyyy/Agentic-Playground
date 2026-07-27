---
name: ai-disclosure-check
enabled: true
event: all
action: warn
conditions:
  - field: command
    operator: contains
    pattern: slack_send_message
---

**AI Disclosure Required**

Before sending this Slack message, verify it includes:
- **Opening:** `_<USER>'s Claude AI assistant responding:_`
- **Sign-off:** `*Sent using* <@<REDACTED_CHANNEL_ID>|Claude>`
- **Third person for <USER>:** "<USER>'s analysis shows..." not "My analysis shows..."

Also verify the External Communications HARD GATE: show the full draft to the user and wait for explicit approval before sending.
