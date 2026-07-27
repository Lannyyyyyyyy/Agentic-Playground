# Superglue Setup — E3B FS Funnel Report Daily Refresh

> **Status: LIVE** — pipeline authored by <USER> 2026-07-10, running **daily at 9:00 AM PT**
> (24 min after Vinay's 8:36 launch-dash refresh). Health check: each run leaves a
> "superglue refresh e3b-fs-funnel" commit on the published report file.

Schedules `scripts/superglue_e3b_report_notebook.py` to rebuild and republish the
[E3B FS Customer Funnel](<REDACTED_INTERNAL_URL>)
daily, server-side — no laptop. Mirrors the working VCM pipeline pattern
(`Virtual Concierge Metrics Automation/setup/SUPERGLUE_SETUP.md` in <USER>-agentic-playground).

## Token — reuse or mint?

**The VCM token works as-is**: it's a classic GHE PAT with `repo` scope on your account,
and `repo` covers everything this job needs — *write* to `<USER>-agentic-playground`
(same repo VCM publishes to) and *read* the private `<USER>/BizTax-Agent`
(template + SQL are fetched at runtime). Base Parameters are per-pipeline anyway, so
pasting the same value is fine. Minting a second token (<REDACTED_INTERNAL_HOST>/settings/tokens
→ classic → `repo`) only buys smaller blast radius when you rotate one of them — nice to
have, not required.

## Steps (VCM-proven path — Base Parameters, NOT IDPS)

IDPS fetch does not work headlessly on the Superglue cluster (confirmed on the VCM
pipeline 2026-06-09). Base Parameters can only be set at pipeline **creation** time.

1. **Superglue → Author Pipeline → "Execute Databricks notebook (Python/PySpark/R)"**
   under **non clean data** (required — this job writes HTML to GitHub, not a clean table).
2. **Notebook URL** (master):
   `<REDACTED_INTERNAL_URL>
   (Superglue fetches the notebook from the Playground copy — BizTax-Agent is private and
   may not be fetchable by the SG app; the notebook itself then reads BizTax-Agent with
   your token, so SQL/template edits in the agent repo flow automatically.)
3. **Settings**
   - Job Name: `E3B_FS_Funnel_Report_Refresh`
<LINE REDACTED FOR PUBLIC CLONE>
   - Schedule: `36 9 * * *` (9:36 AM PT — after Vinay's 8:36 AM launch-dash refresh, so
     the two dashboards disagree by at most one booking-day of drift)
4. **Base Parameters** (exact lowercase key):
   - `github_token` = `<your classic PAT with repo scope>`
5. Run once manually; expect the final cell to print
   `published: …/reports/BizTax/e3b-fs-funnel/`.

## Invariants the notebook enforces

- `spark.sql.session.timeZone = America/Los_Angeles` (jobs clusters default to UTC;
  every DATE_FORMAT in q1–q7 assumes PT — without this, all dates shift).
- Template + q1–q7 fetched from `BizTax-Agent@master` at runtime → single source of truth.
- Publish is SHA-retried ×3 (409 race with any manual `refresh_e3b_report.py --push`).

## Keeping the Playground notebook copy in sync

Canonical notebook lives in `BizTax-Agent/scripts/`. After editing it, re-push the copy:

```bash
B64=$(base64 < scripts/superglue_e3b_report_notebook.py | tr -d '\n')
SHA=$(GH_HOST=<REDACTED_INTERNAL_HOST> gh api "repos/<USER>/<USER>-agentic-playground/contents/BizTax%20E3B%20Automation/scripts/superglue_e3b_report_notebook.py" --jq .sha)
GH_HOST=<REDACTED_INTERNAL_HOST> gh api -X PUT "repos/<USER>/<USER>-agentic-playground/contents/BizTax%20E3B%20Automation/scripts/superglue_e3b_report_notebook.py" \
  -f message="sync e3b superglue notebook" -f content="$B64" -f sha="$SHA"
```

(Only needed for notebook-logic changes; SQL/template changes need nothing.)
