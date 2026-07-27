# Sign-ups — how the schedule works

The AI Hump Day sign-up list lives in **`signups/signups.json`** as the single source of truth. Every Wednesday slot gets one entry. The dashboard's Sign-ups segment, the standalone `signups/index.html` calendar, and any future Slack automation all read from this same file.

## File shape

```json
{
  "schema_version": 1,
  "signups": [
    {
      "session_number": 1,
      "date": "2026-05-13",
      "presenter": "<USER>",
      "ldap": "<USER>",
      "role": "Senior Data Scientist · CG Data Innovation",
      "topic": "CGCS Report Hub — and the /publish-report skill",
      "status": "scheduled",
      "signup_date": "2026-05-11",
      "slack_thread": null,
      "recap_link": null
    }
  ]
}
```

## Statuses

| Status | Meaning |
|---|---|
| `scheduled` | Confirmed presenter, on the books |
| `tentative` | Interested but not locked in yet |
| `presented` | Already happened — kept for history |
| `open` | Slot exists but no volunteer yet |
| `canceled` | Pulled out, slot was reopened |

## CLI workflow

A small Python script handles the common operations so you don't hand-edit JSON.

```bash
# See the full list
python3 scripts/manage_signups.py list

# See only future sessions (today onwards)
python3 scripts/manage_signups.py next

# Claim a slot for a presenter
python3 scripts/manage_signups.py claim 2026-05-20 \
  --presenter "<REDACTED>" \
  --ldap janani \
  --topic "Concierge launch retro" \
  --role "Director · CGCS CX Analytics"

# Cancel a slot (reset to open)
python3 scripts/manage_signups.py cancel 2026-05-20

# Mark a slot as presented after the meeting
python3 scripts/manage_signups.py done 2026-05-13 \
  --recap https://example.com/recap

# Extend the calendar with 4 more open slots
python3 scripts/manage_signups.py extend 4
```

You can also reference a slot by `session_number` instead of `date`:
```bash
python3 scripts/manage_signups.py claim 2 --presenter ... --ldap ... --topic ...
```

## Three ways teammates can sign up

1. **🎤 emoji react** in `#ai-hump-day` to the Tuesday signup post → <USER> adds them via the CLI
2. **Open a PR** editing `signups.json` directly → review + merge
3. **DM <USER>** or post in the channel → <USER> adds them

## Where it surfaces

| Surface | What it shows |
|---|---|
| **Dashboard → Sign-ups segment** | Next 3 upcoming slots (mix of scheduled + open) |
| **`signups/index.html`** | Full calendar split into Upcoming and Past, colored by status |
| **Past Sessions** | Pulls "presented" entries to build the per-week archive cards |

## Weekly cadence

| Day | Action |
|---|---|
| **Tuesday** | Post the signup template to `#ai-hump-day`. Check for 🎤 reactions. Run `claim` for any new commitments. |
| **Wednesday before 12:00** | Run `manage_signups.py next` to confirm presenter. Update `dashboard/data.json` shareout block from the entry. |
| **Wednesday after 12:30** | Run `manage_signups.py done <date>` with an optional `--recap` link. Run `archive_session.py`. Publish. |
| **End of month** | Run `manage_signups.py extend 4` to keep 4+ weeks of open slots in the pipeline. |

## Why JSON in the repo (Option B)

We considered three storage options:
- **A. Google Sheet** — collaborative editing, but adds an auth layer
- **B. `signups.json` in the repo** ← *what we picked*
- **C. Slack canvas** — native to the channel but not machine-readable

Option B wins on simplicity:
- Zero auth, zero infra — every CGCS contributor already has GitHub
- Git history = audit log for free
- Dashboard reads it with a single `fetch()` call, no API keys
- Easy to migrate to a Sheet later if the team grows beyond 20+ presenters

The cost: non-technical folks can't self-serve as easily. We mitigate via the CLI (`manage_signups.py`) and the Slack 🎤-react flow.
