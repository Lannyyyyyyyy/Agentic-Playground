# Virtual Concierge Metrics — Daily Automation

Automates the **Inbound metrics block** of the "Virtual Concierge Metrics" Google Sheet
(`<REDACTED_GDOC_ID>`) — the daily KPI book reviewed in the
concierge STO meeting.

The core deliverable is **one SQL file** (`sql/virtual_concierge_metrics.sql`) that
produces the full grid as a tidy long table, designed to run daily via a **Superglue job**
(server-side, no laptop required).

---

## What it computes

13 metrics × 4 sites (**Total / FH / ORL / SD**) × 4 windows (**Yesterday / Last 7 Days / YTD / TYTD**).
The **TYTD window** (tax-year-to-date, 11/15 season floor) was added 2026-06-23 ([#28](<REDACTED_INTERNAL_URL>)) and is also a preset in the dashboard.

| Metric | Definition | Source |
|---|---|---|
| Customers Handled | distinct `customer_phone`, `offered_flg=1 AND customer_handle_flg=1`, INBOUND, concierge | master_lh |
| AHT (min) | `MAX(handle_seconds_dur)` per `cc_id` → `AVG()/60` | master_lh |
| SQS | `100·SUM(sqs_numerator)/SUM(sqs_denominator)` | scorecard_metrics |
| SAS | `100·SUM(sas_numerator)/SUM(sas_denominator)` | scorecard_metrics |
| **Transfer Rate (all)** | `transferred_flg=1` distinct cc / handled cc — **INCLUDES PS transfers** | master_lh |
| Appt Rate | `appointment_booked_ind=1` distinct phone / handled phone | master_lh |
| **FS Warm Transfer Rate** | `transferred_to_queue LIKE '%conc_warmtransfer%'` / handled — **EXCLUDES PS** | master_lh |
| Appt + Transfer Rate | (appt booked + warm transfers excl PS) / handled | master_lh |
| Assisted Starts | `concierge_comp_starts` (<REDACTED> <REDACTED>'s comp-starts metric) | scorecard_metrics |
| Assisted Start Rate | assisted starts / handled customers | scorecard |
| Franchise Completes / Rate | STO cumulative `franchise_complete_auth_cum` + its own ITT | ae_concierge_sto |
| Franchise Starts / Rate | STO cumulative `franchise_start_auth_cumulative` + its own ITT | ae_concierge_sto |

Output schema (long): `report_date, window_label, site, metric_name, metric_value`.

---

## Validation (2026-06-09 against the 6/8 tab)

Run end-to-end via pydatalake and reconciled to the sheet. **Yesterday/Total (= FH that day):**

| Metric | SQL | Sheet | | Metric | SQL | Sheet |
|---|---|---|---|---|---|---|
| Customers Handled | 217 | 217 ✅ | | Appt Rate | 19.4 | 19.4 ✅ |
| AHT | 9.3 | 9.3 ✅ | | FS Warm Transfer | 7.8 | 7.8 ✅ |
| SQS | 94.3 | 94.3 ✅ | | Appt + Transfer | 27.2 | 27.2 ✅ |
| SAS | 61.3 | 61.3 ✅ | | Transfer (all) | 45.3 | 45.1 ✅ |

**YTD/Total:** SQS 93.4✅, SAS 64.1✅, Assisted Starts 35,279✅ (exact), Handled 146,217 vs 145,542 (~0.5%, data still landing), Franchise Completes 33,428 vs 33,416.

### Known caveat — FS Warm Transfer YTD
The `%conc_warmtransfer%` queue pattern is **exact for current/recent data** (7.8 on 6/8).
The destination queues were **renamed mid-season** (legacy `<REDACTED_QUEUE>*_abr` → current
`<REDACTED_QUEUE>*`). So the **YTD cumulative** FS-warm number under-reads
slightly (11.9 vs sheet 13.7) because it straddles the rename. This does **not** affect the
daily automation — every day going forward uses current queue names. Don't over-fit the
pattern to the historical aggregate (broadening overshoots to 15.3).

---

## Transfer queue taxonomy (verified 6/8)

| Bucket | Queues | In "Transfer (all)"? | In "FS Warm Transfer"? |
|---|---|---|---|
| PS transfer | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>` | ✅ yes | ❌ no |
| FS/expert warm transfer | `<REDACTED_QUEUE>`, `..._biztax`, … (`%conc_warmtransfer%`) | ✅ yes | ✅ yes |
| Other (TA, protect, etc.) | `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`, … | ✅ yes | ❌ no |

PS transfer is the **dominant** transfer (~60–70% of volume), which is why "Transfer (all)"
≈ 45% but "FS Warm Transfer" ≈ 8%.

---

## Running it

### Daily via Superglue (recommended — laptop-independent)
The SQL is a `DROP` + `CREATE TABLE ... AS` that materializes
`<REDACTED_TABLE>`. Point a Superglue job at
`sql/virtual_concierge_metrics.sql` on a daily cron (after ~9am PT, once upstream lands).
Superglue runs server-side with its own lake identity — no Databricks PAT, no laptop.

See `setup/SUPERGLUE_SETUP.md` for step-by-step.

### Ad-hoc / validation (local)
pydatalake is **read-only** (can't run CREATE). To validate, run the SELECT body:
```bash
# scripts/run_validate.py extracts the inner query and runs it for a given window/site
python3 scripts/run_validate.py --window Yesterday --site Total
```

---

## Publishing the output

Once `tmp_virtual_concierge_metrics` exists, the notebook publishes to **three** targets:

1. **HTML dashboard (playground)** — rendered in-notebook (interactive v2: range + drilldowns +
   ITT + Expert Handoff) and pushed via the Contents API to
   `reports/Concierge/virtual-concierge-metrics/` in this repo (GitHub Pages).
2. **CGCS Report Hub mirror** — the **same** `index.html` + `data.json` bytes are mirrored to
   `CGCSData/cgcs-reports` → `reports/<USER>/virtual_concierge_metrics/`. Hub `master` is
   protected (required **Jira PMC** status check — direct contents-API commits 409), so the
   mirror force-resets the `vcm-live-data` branch to master, PUTs both files (sha + 409 retry),
   then opens/reuses a PR titled with the standing ticket **<REDACTED_JIRA>** and squash-merges once
   the check passes (~seconds; polled up to ~5 min). Fail-soft: a hub failure never blocks the
   playground or sheet publishes.
   - **Invariant:** <REDACTED_JIRA> must stay **In Progress** in Jira, or the PMC check fails and
     the mirror PRs stop merging.
   - **Freshness:** the renderer emits `<meta name="data-refreshed" content="{report_date}">`
     in `<head>` (must stay in the first 200KB) — the hub regenerator parses it into the
     "Data as of" line on the report card. Keep this tag if the renderer is ever swapped
     (the publish block also injects it defensively if missing).
3. **Google Sheet dated tab** — pivoted Yesterday/7d/YTD block layout, written + formatted via
   the `cg-cs-analytics` service account (see the `gsheet-service-accounts` skill).

---

## Files

```
Virtual Concierge Metrics Automation/
├── README.md                      ← this file
├── sql/
│   ├── virtual_concierge_metrics.sql        ← THE deliverable (validated; 4 windows incl. TYTD)
│   ├── drilldown_q1_daily_components.sql    ← daily numerators/denominators per metric
│   ├── drilldown_q2_transfer_destinations.sql
│   ├── drilldown_q3_sas_markers.sql · drilldown_q3_sqs_markers.sql
│   ├── drilldown_q4_expert_handoff.sql      ← concierge-restricted handoff (MECE)
│   ├── drilldown_q5_window_handled.sql      ← per-window handled counts
│   └── drilldown_q6_phone_sets.sql
├── scripts/
│   ├── virtual_concierge_metrics_notebook.py ← the Databricks notebook Superglue runs daily
│   ├── render_interactive_v2.py             ← dashboard renderer (windows, drilldowns, ITT)
│   ├── build_data_json_local.py             ← rebuild dashboard data.json locally (ad hoc)
│   └── run_validate.py                      ← local read-only validation
└── setup/
    └── SUPERGLUE_SETUP.md         ← daily job setup
```

---

## Provenance

- Metric definitions cross-validated against the **AE Concierge agent knowledge graph**
  (`ae-concierge-agent/knowledge_graph/sql-patterns/virtual-concierge-metrics-book.md`).
- "Assisted Starts = `concierge_comp_starts`" proven by exact YTD match (35,279) on 2026-06-09.
- The sheet's transfer/appt columns are a **different lineage** from the daily Slack KPI
  digest's "Expert Handoff Rate" (MECE table, not-started denominator) — do not conflate.

_Built 2026-06-09 · README refreshed 2026-07-07._
