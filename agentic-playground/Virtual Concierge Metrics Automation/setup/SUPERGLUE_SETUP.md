# Superglue Setup — Virtual Concierge Metrics Daily Refresh

Schedules `scripts/virtual_concierge_metrics_notebook.py` to run daily, server-side,
**without your laptop**. Superglue runs the notebook on Databricks with its own lake identity.

---

## ⭐ RECOMMENDED: Re-author with Base Parameters

IDPS fetch does NOT work headlessly on the Superglue cluster (no browser SSO / no cached
file — confirmed via failed rerun 2026-06-09). The reliable path is **Base Parameters**, which
can only be set at pipeline-creation time. Since the existing pipeline can't edit params,
**delete and re-author it**. The notebook needs no changes — `_resolve()` reads the env-var
params first (Superglue delivers Base Params as lowercase env vars), falling back to IDPS.

### Step 0 — Prep secrets
- **GHE PAT:** mint a FRESH classic token at <REDACTED_INTERNAL_URL> scope
  `repo`. Revoke any previously-exposed token.
- **SA key (base64):** `cat /tmp/gsheet_sa_b64.txt | pbcopy` (regenerate via
  `base64 -i ~/.config/sto-daily/service_account.json | tr -d '\n'`). This is the
  `<REDACTED_EMAIL>` account — already shared on the target sheet.

### Step 1 — Delete the old pipeline
Current pipeline → `...` menu → **Delete pipeline**.

### Step 2 — Author Pipeline
Superglue → **Author Pipeline** → **"Execute Databricks notebook (Python/PySpark/R)"** under
**non clean data** (REQUIRED — writes Sheet/HTML, not a clean table output).

### Step 3 — Notebook URL (on `master`)
```
<REDACTED_INTERNAL_URL>
```

### Step 4 — Settings
- **Job Name:** `Concierge_Metrics_Automation`
<LINE REDACTED FOR PUBLIC CLONE>
- **Schedule:** `30 8 * * *` (8:30am PT)

### Step 5 — Base Parameters (⚠️ keys must be EXACTLY these lowercase names)
| Key | Value |
|---|---|
| `github_token` | the fresh `ghp_…` PAT |
| `gsheet_sa_json` | the base64 SA key |

Set only `gsheet_sa_json` for sheet-only (dashboard skips, fail-soft).

### Step 6 — Run once to test
Manual run → log should show `Wrote Google Sheet tab: …`, `Formatted tab …`,
`Pushed dashboard + data…`.

---

## Prerequisites

1. **Notebook on GHE `master`** — push `scripts/virtual_concierge_metrics_notebook.py` to a
   GitHub Enterprise repo on the **`master`** branch (Superglue reads `master`, not `main`).
   This repo (`<USER>/<USER>-agentic-playground`) defaults to `master` already. ✅
2. **Workgroup membership** — you must belong to a Superglue workgroup ("CG Data Innovation"
   or "CG Analytics"). You already use Superglue for other jobs, so this is set.
3. **Secrets via IDPS (NOT Superglue Base Params).** Superglue does NOT allow editing Base
   Parameters on an existing pipeline (the `...` menu only has Transfer/Delete). So the
   notebook fetches secrets from **Intuit IDPS** at runtime — same pattern as the STO
   automation's `run.py`. Endpoint `<REDACTED_INTERNAL_HOST>`, asset `<REDACTED_ID>`.
   Two secrets:
   - **`cgcs-gsheet-2`** (EXISTING) — the `<REDACTED_EMAIL>`
     Google service-account JSON. Already used by STO; nothing to create. Just confirm the
     target sheet (`<REDACTED_GDOC_ID>`) is shared with that
     service-account email as **Editor**.
   - **`cgcs-github-pat`** (CREATE THIS) — a GHE classic PAT with `repo` scope, for the
     dashboard push. See "Creating the GitHub PAT in IDPS" below.

## Pipeline (already created)

The pipeline `Concierge_Metrics_Automation` already exists (NON CLEAN DATA, Daily 08:30 AM,
<LINE REDACTED FOR PUBLIC CLONE>
— the only remaining step is making the GitHub PAT available in IDPS, then rerunning.

## Creating the GitHub PAT in IDPS (`cgcs-github-pat`)

1. **Mint a GHE PAT:** <REDACTED_INTERNAL_HOST> → Settings → Developer settings → Personal access
   tokens → **Generate (classic)**, scope **`repo`**. Copy the `ghp_…` value.
   ⚠️ Never paste the token into chat, a notebook, or a committed file — it goes only into IDPS.
2. **Store it in IDPS** under the SAME asset as the SA key (`<REDACTED_ID>`), key name
   **`cgcs-github-pat`**, value = the raw `ghp_…` token. (Use the IDPS UI/CLI you used to set
   up `cgcs-gsheet-2`, or ask whoever provisioned that asset.)
3. The notebook fetches it at runtime via `_idps_secret("cgcs-github-pat")` — no Base Param,
   no code change.

> **Don't want to set up the PAT in IDPS?** The job still auto-refreshes the **Google Sheet**
> (SA key already in IDPS). The dashboard push simply skips (fail-soft) until the PAT exists.
> You can also override either secret for a local/CI run via env vars `github_token` /
> `gsheet_sa_json` (base64) — see the notebook's `_resolve()`.

## Run / verify

- **Rerun** the pipeline (the green **Rerun** button on the pipeline page), or wait for 8:30am.
- Confirm: `<REDACTED_TABLE>` rebuilds, a dated tab appears in the
  sheet (formatted), and the dashboard updates at
  `<REDACTED_INTERNAL_URL>
- The run log should print `Wrote Google Sheet tab: …` + `Formatted tab …` and
  `Pushed dashboard + data…` (instead of "skipping" / "IDPS fetch failed").

## What the notebook produces (as of 2026-06-10)

The daily run now generates the **full interactive dashboard** — not the old static 3-window
table. Two output surfaces, two data paths:

1. **GitHub Pages dashboard** (`reports/Concierge/virtual-concierge-metrics/`) — built from
   **daily atomic components** so the browser pools any date range client-side (viewers need no
   data access). Features: preset windows + single-day picker + custom date-range filter, 3
   drilldowns (Transfer destinations / SAS 4-marker / SQS 9-marker), an **ITT toggle**
   (SQS/SAS shown as index-to-target, 100 = on-target, date-aware SAS target), and the
   **Expert Handoff** metric (concierge-restricted MECE — matches the KPI digest, not Aili's
   funnel-wide). Powered by 5 component queries (`Q1_COMPONENTS`…`Q4_HANDOFF`) →
   `build_dashboard_payload()` → `render_interactive()`.
2. **Google Sheet dated tab** — still the fixed 3-window block layout, built from the summary
   table via `METRICS_SQL` → `grid`/`payload`. (Sheet path = manual until a server-side SA
   credential exists; see "Secret delivery" above.)

The component queries are kept in sync with `sql/drilldown_q1_daily_components.sql`,
`q2_transfer_destinations.sql`, `q3_sas_markers.sql`, `q3_sqs_markers.sql`,
`q4_expert_handoff.sql`. The dashboard renderer mirrors `scripts/render_interactive_v2.py`.
**Verified 2026-06-10:** notebook-built payload matched the live data.json with zero real
differences (12,267 exact + 1,413 float-repr-noise values).

## Notes

- **Lake auth is handled by Superglue** — the notebook's `spark.sql()` runs on the Superglue
  Databricks cluster, which has lake access. No Databricks PAT needed from you. This is the
  whole reason Superglue solves the "laptop closed" requirement that blocked a GitHub-Actions
  approach.
- **Keeping SQL in sync:** the summary table SQL is `sql/virtual_concierge_metrics.sql`
  (inlined as `METRICS_SQL`, feeds the Sheet). The dashboard's 5 component queries are inlined
  as `Q1_COMPONENTS`…`Q4_HANDOFF` (kept in sync with `sql/drilldown_q*.sql`). If you edit any
  SQL, re-paste it into the matching notebook constant.
- **Cost:** 6 daily queries (1 summary + 5 component) + 2 API pushes. Still negligible.
