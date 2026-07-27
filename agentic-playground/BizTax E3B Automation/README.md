# BizTax E3B Automation

Daily refresh for the **E3B FS Customer Funnel** report — the interactive dashboard tracking
the Expert 365 for Business (E3B) Full Service launch (GA 2026-06-26).

**Live report:** <REDACTED_INTERNAL_URL>

Same pattern as `Virtual Concierge Metrics Automation/`: a Databricks notebook that Superglue
runs daily, publishing the self-contained HTML back to this repo via the GitHub API with a
`github_token` Base Parameter.

## Folder map

```
BizTax E3B Automation/
├── README.md                              ← this file
├── scripts/
│   └── superglue_e3b_report_notebook.py   ← the notebook Superglue runs daily
└── setup/
    └── SUPERGLUE_SETUP.md                 ← pipeline authoring steps (token, workgroup, schedule)
```

## How it differs from VCM (on purpose)

The notebook here is a thin runner: at runtime it fetches the **report template, the 8
extraction SQL files, and the curated VOC call summaries** from the private
`<USER>/BizTax-Agent` repo (master) using the same token, runs the queries on the cluster
(session timezone forced to America/Los_Angeles), splices the JSON, and publishes to
`reports/BizTax/e3b-fs-funnel/index.html` with SHA-retry. So:

- Edit SQL / template / summaries in **BizTax-Agent** → next scheduled run picks them up,
  no notebook redeploy.
- Only notebook-logic changes require re-syncing the copy here (command in SUPERGLUE_SETUP.md).

## Token

A classic GHE PAT with `repo` scope — the **same token the VCM pipeline uses works** (it
writes to this repo and can read BizTax-Agent; both are <USER>). Passed as Superglue Base
Parameter `github_token` (lowercase, set at pipeline creation).

## Suggested schedule

`36 9 * * *` (9:36 AM PT) — an hour after Vinay's launch-dash refresh (8:36 AM), so the two
dashboards stay within one booking-hour of each other. Full parity caveats are documented in
BizTax-Agent `knowledge/data/ref_e3b_fs_launch.md` (§Parity vs Vinay's launch dash).

## Manual refresh (laptop)

```bash
cd ~/Desktop/biztax-agent && python3 scripts/refresh_e3b_report.py --push
```

Owner: <USER> · Built with the BizTax Agent (<REDACTED_INTERNAL_HOST>/<USER>/BizTax-Agent)
