# Concierge KPI Automation

Daily automation that queries Databricks for AE Concierge program performance and posts a formatted KPI digest to Slack, with an AI-powered thread Q&A monitor.

## What It Does

### Daily Digest (9:00 AM PT weekdays)

1. **Queries Databricks** — pulls 7-day window from `ae_concierge_master_lh` (call funnel) and `ae_concierge_mece` (expert handoff rate)
2. **Pulls official ITT + targets** — joins `ae_concierge_sto` (season-cumulative + 7-day ITT) to `ae_concierge_target` (daily forecast targets)
3. **Computes metrics** — handled customers, handle rate, expert handoff rate, AHT, franchise starts/completes, season-aware ITT
4. **Applies thresholds** — green/yellow/red flags based on ITT, handle rate, AHT, and expert handoff trends
5. **Posts to Slack** — header message to channel, full digest as thread reply in `#activate-experts-lead-gen-tt-concierge`

### Thread Q&A Monitor (once daily, 9:15 AM PT)

Polls the daily digest thread for unanswered questions and auto-replies with data-backed answers. Classifies questions into categories (ITT/volume, AHT, handle rate, expert handoff) and runs targeted SQL queries. Tags `@<USER>` when it can't answer confidently.

> Cadence was reduced from every-15-minutes to **once daily at 9:15 AM PT** on 2026-06-23 to cut redundant poller runs; ad-hoc thread questions outside that window are handled by the AE Concierge agent on demand.

## Architecture

| Component | Where | Schedule | Auth |
|---|---|---|---|
| **Primary digest** | Databricks notebook | 9:00 AM PT Mon–Fri (manual schedule in UI) | Slack bot token in Databricks secrets |
| **Backup #1 digest** | GitHub Actions — root `.github/workflows/daily-kpi-digest.yml` | 9:05 AM PT daily (no-ops until credentials are configured) | `DATABRICKS_TOKEN` + `SLACK_BOT_TOKEN` via IDPS or repo vars (GH secrets banned by org policy) |
| **Backup #2 digest** | Claude Code scheduled task (`ae-concierge-daily-kpi`) | ~9:05 AM PT daily | Slack MCP + pydatalake |
| **Thread Q&A monitor** | Claude Code scheduled task (`concierge-kpi-thread-monitor`) | Once daily, 9:15 AM PT (was every 15 min until 2026-06-23) | Slack MCP + pydatalake |
| **Laptop wake** | macOS launchd (`caffeinate`) | 8:50 AM–5:30 PM PT weekdays | N/A |

Each digest sender checks the channel before posting (the script's `already_posted()` guard / the local task's pre-check), so whoever fires first wins and later senders skip — all three can stay armed without double-posting.

## Files

| File | Purpose |
|---|---|
| `scripts/daily_kpi_digest.py` | Standalone Python script (GitHub Actions reference) |
| `scripts/requirements.txt` | Python dependencies (`databricks-sql-connector`, `slack_sdk`) |
| `.github/workflows/daily-kpi-digest.yml` (**repo root**, not this folder) | GitHub Actions workflow — backup digest sender. Registered with Actions from the default branch; no-ops until repo secrets are set |

> `data/ty25_forecast_target.csv` was removed 2026-07-07 — daily targets now come from the `ae_concierge_target` table (same forecast, fresher, no local-file dependency).

### Databricks

| Path | Purpose |
|---|---|
| `/Users/<REDACTED_EMAIL>/concierge-kpi/daily_kpi_digest` | Notebook — primary daily digest sender (reference implementation for the 2026-07-07 ITT fix) |
| `/Users/<REDACTED_EMAIL>/concierge-kpi/<REDACTED_GDOC_ID>` | Pre-fix snapshot of the notebook (broken `handled / target_handled` ITT) |
| `concierge-kpi` scope → `slack-bot-token` | Slack bot token (Databricks secrets) |

### Claude Code (local)

| Path | Purpose |
|---|---|
| `~/.claude/scheduled-tasks/ae-concierge-daily-kpi/SKILL.md` | Fallback daily digest task |
| `~/.claude/scheduled-tasks/concierge-kpi-thread-monitor/SKILL.md` | Thread Q&A monitor |
| `~/.claude/concierge-digest-ts.txt` | Today's digest thread timestamp |
| `~/.claude/concierge-answered-ts.txt` | Already-answered question timestamps |
| `~/Library/LaunchAgents/com.concierge.wakeup.plist` | macOS caffeinate wake agent |

## Key Tables

| Table | Purpose |
|---|---|
| `<REDACTED_TABLE>` | Call funnel — handled, offered, AHT, franchise starts/completes. Its `target_*` columns are NEW-customer forecasts — never used as ITT denominators |
| `<REDACTED_TABLE>` | Expert handoff rate (MECE funnel with not-started-before-contact denominator) |
| `<REDACTED_TABLE>` | **Official ITT source** — season-cumulative + 7-day ITT for handled customers and franchise starts/completes |
| `<REDACTED_TABLE>` | Official daily forecast targets (NEW handled customers, franchise starts/completes), one row per `fcst_date` |

## Metrics

- **Handled Customers** — distinct `customer_phone` where offered + handled + inbound + concierge queues
- **Handle Rate** — `handled_cc_id / offered_cc_id` (queue filter only, no concierge_type filter)
- **AHT** — CTE with `MAX(handle_seconds_dur)` per `cc_id` (deduplicates multi-leg rows), then `AVG()`
- **Expert Handoff Rate** — from MECE table: customers reaching expert handoff stages / handled not-started customers
- **ITT (season-aware, fixed 2026-07-07)** — sourced exclusively from `ae_concierge_sto` + `ae_concierge_target`. Season mode: `in_season = daily tgt_new_handled >= 100`. In-season: daily ITT = day-over-day delta of `cumulative_actuals` ÷ daily target, plus STO `itt_7d`. Off-season: season-cumulative ITT only (daily targets wind down to ~3–25/day while actuals run ~10x higher, so daily/7d ratios are meaningless). **Never** `handled_customer / target_handled` — that denominator is a NEW-customer forecast and the mismatch produced 1,867%-style ITT
- **Franchise Starts/Completes** — 7-day volumes from master table; yesterday's daily volumes are STO cumulative deltas, with daily targets from `ae_concierge_target`

## Slack Channel

- **Channel:** `#activate-experts-lead-gen-tt-concierge` (`<REDACTED_CHANNEL_ID>`)
- **Bot:** AE Concierge KPI Bot (Slack app, invited to channel)
- **Thread pattern:** header in channel → full digest as thread reply → Q&A in same thread

## Setup

### Databricks Notebook (primary)

Already deployed. To re-schedule if needed:
1. Open notebook at `/Users/<REDACTED_EMAIL>/concierge-kpi/daily_kpi_digest`
2. Attach to cluster `<REDACTED_GDOC_ID>`
3. Schedule: weekdays at 9:00 AM, timezone America/Los_Angeles

### GitHub Actions digest (server-side backup)

The workflow lives at the **repo root** (`.github/workflows/daily-kpi-digest.yml`). GitHub does not register workflows nested inside project subfolders — it sat unregistered in `Concierge KPI Automation/.github/` from 2026-04-08 to 2026-06-11 for exactly this reason and never ran once.

**Step 0 — Actions is disabled on this repo by org policy** (`GET /actions/permissions` → `enabled: false`; repo-admin PUT to enable is silently overridden). Until an org admin enables Actions for this repo — or the workflow moves to an org repo that has Actions — the schedule below will not fire at all. The workflow is kept registered and validation-clean so it activates the moment that toggle flips.

It fires daily at 16:05 UTC (9:05 AM PDT) and **no-ops with a warning until both credentials are configured**.

**Credential constraint:** Intuit's GHE pre-receive validation (`NoGitHubSecretsRule`) rejects any workflow using `${{ secrets.* }}` — this is the "org cluster policy" that blocked this workflow in April 2026. Two activation options:

- **Option A — IDPS (sanctioned, durable):** onboard the repo to IDPS and fetch both tokens at runtime via the Intuit IDPS GitHub Action, exporting them as `DATABRICKS_TOKEN` / `SLACK_BOT_TOKEN` env vars for the digest step. Requires IDPS namespace/policy setup.
- **Option B — repository variables (quick, plaintext):** `vars.*` passes validation but values are readable by anyone with repo read access. Acceptable at most for the channel-scoped Slack bot token; do **NOT** put a Databricks PAT here.

```bash
# Option B example (Slack token only — same xoxb- token already stored in
# Databricks secrets: databricks secrets get-secret concierge-kpi slack-bot-token)
GH_HOST=<REDACTED_INTERNAL_HOST> gh variable set SLACK_BOT_TOKEN --repo <USER>/<USER>-agentic-playground
GH_HOST=<REDACTED_INTERNAL_HOST> gh variable set DATABRICKS_TOKEN --repo <USER>/<USER>-agentic-playground  # see warning above
```

Smoke test after configuring credentials (safe to run any time — the script's `already_posted()` guard skips if today's digest is already in the channel):

```bash
GH_HOST=<REDACTED_INTERNAL_HOST> gh workflow run daily-kpi-digest.yml --repo <USER>/<USER>-agentic-playground
GH_HOST=<REDACTED_INTERNAL_HOST> gh run watch --repo <USER>/<USER>-agentic-playground
```

### Claude Code (fallback + Q&A)

Already configured. Requires:
- Claude Code running on laptop
- `pydatalake` installed (`~/.local/bin/pydatalake`)
- Laptop plugged in (caffeinate handles wake)

### Slack Bot Token Rotation

The bot token (`xoxb-...`) is stored in Databricks secrets scope `concierge-kpi`, key `slack-bot-token`. Slack bot tokens don't expire unless the app is reinstalled. If you need to rotate:
```bash
databricks secrets put-secret concierge-kpi slack-bot-token --string-value "xoxb-NEW-TOKEN" --profile pydatalake
```
