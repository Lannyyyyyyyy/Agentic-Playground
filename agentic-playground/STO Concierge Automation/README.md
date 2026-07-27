# STO Concierge Automation

Daily automation that queries Databricks and writes TY25 Concierge STO metrics to Google Sheets.

## What It Does

Runs every day at **9:00 AM PT** via a macOS launchd agent:

1. **Queries Databricks** — refreshes and pulls `ae_concierge_sto` for yesterday's `contact_date`
2. **Writes to Staging tab** — updates `Staging Area - LH + RC` cells `A4:P4` with 16 columns of data as integers
3. **Updates Assisted Growth tab** — copies `B11:B25` from staging into `Assisted Growth - Activate Experts` rows 179–193, inserting a new date column if needed

## Files

| File | Purpose |
|---|---|
| `scripts/run.py` | Main script — auth, query, write to Sheets |
| `requirements.txt` | Python dependencies |
| `setup/com.user.sto-daily.plist` | macOS launchd agent config (9am PT daily) |
| `.github/workflows/sto-daily.yml` | GitHub Actions workflow — **reference only**: it sits nested inside this project folder, so GitHub never registers it (workflows must live at the repo root), and Actions is disabled on this repo by org policy anyway. The `launchd` agent is the real runner. |

## Local Setup

```bash
# Install deps into a venv
python3 -m venv sto-env
source sto-env/bin/activate
pip install -r requirements.txt

# Authenticate Databricks CLI
databricks auth login --profile intuit-e2-<REDACTED_ID>-exploration-prd

# Install launchd agent (runs at 9am PT daily)
cp setup/com.user.sto-daily.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.user.sto-daily.plist

# Test manually
launchctl start com.user.sto-daily
```

## Auth

- **Google Sheets**: Service account credentials fetched from Intuit IDPS (`cgcs-gsheet-2`) and cached locally at `~/.config/sto-daily/service_account.json`. In CI, set `GOOGLE_SA_JSON` env var.
- **Databricks**: Uses `databricks auth token` via CLI profile. In CI, set `DATABRICKS_TOKEN` env var.

## Target Sheet

[TY25 STO Metrics](<REDACTED_GDOC_LINK>)
