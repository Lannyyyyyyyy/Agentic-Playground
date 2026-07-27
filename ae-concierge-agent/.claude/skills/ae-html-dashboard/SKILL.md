---
name: ae-html-dashboard
description: Generate self-contained HTML dashboards from AE Concierge KPI data — shareable via Slack, no server required
---

Generate a self-contained HTML dashboard from the AE Concierge agent's KPI data. The output is a single `.html` file with inline CSS/JS that can be shared via Slack or opened in any browser.

## When to Use

- After a daily KPI digest — generate a visual dashboard version
- For deep dives — create shareable analysis reports
- When stakeholders ask for "a dashboard" or "a visual summary"
- For weekly/monthly rollups

## Step 1: Determine Dashboard Type

| Type | Trigger | Data Source |
|------|---------|-------------|
| **Daily KPI** | "daily dashboard", "KPI dashboard" | `sql-patterns/daily-kpi-digest.md` (Query A + A2) |
| **Funnel** | "funnel dashboard", "show the funnel" | `sql-patterns/mece-funnel-breakdown.md` |
| **Trend** | "trend dashboard", "7-day view" | `sql-patterns/daily-kpi-digest.md` (7-day window) |
| **Deep Dive** | "RCA dashboard", "analysis report" | Custom SQL from the deep dive |
| **Scorecard** | "scorecard dashboard", "SAS/SQS view" | `sql-patterns/scorecard-pivot.md` |

## Step 2: Pull Data

Run the appropriate SQL pattern(s) using pydatalake:

```bash
export PATH="$PATH:$HOME/.local/bin"
pydatalake query "<SQL from the pattern file>" --format json --limit 0
```

Parse the JSON output into the data structure needed for the dashboard.

## Step 3: Generate HTML

Use the manifest-driven framework from the html-data-dashboard skill. Structure:

```
output/
  ae-dashboard-YYYY-MM-DD.html     # The dashboard file
  ae-dashboard-YYYY-MM-DD.json     # Raw data snapshot (for reproducibility)
```

### HTML Template Structure

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AE Concierge Dashboard — {DATE}</title>
  <style>
    /* Inline all CSS — no external dependencies */
    :root {
      --green: #22c55e; --yellow: #eab308; --red: #ef4444;
      --bg: #f8fafc; --card-bg: #ffffff; --text: #1e293b;
      --border: #e2e8f0; --accent: #3b82f6;
    }
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 20px; }
    .dashboard { max-width: 1200px; margin: 0 auto; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }
    .kpi-card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 8px; padding: 16px; }
    .kpi-card .label { font-size: 12px; text-transform: uppercase; color: #64748b; }
    .kpi-card .value { font-size: 28px; font-weight: 700; margin: 4px 0; }
    .kpi-card .delta { font-size: 13px; }
    .flag-green { border-left: 4px solid var(--green); }
    .flag-yellow { border-left: 4px solid var(--yellow); }
    .flag-red { border-left: 4px solid var(--red); }
    table { width: 100%; border-collapse: collapse; background: var(--card-bg); border-radius: 8px; overflow: hidden; }
    th, td { padding: 10px 14px; text-align: right; border-bottom: 1px solid var(--border); }
    th { background: #f1f5f9; text-align: right; font-size: 12px; text-transform: uppercase; }
    td:first-child, th:first-child { text-align: left; }
    .section { margin-bottom: 32px; }
    .section h2 { font-size: 16px; margin-bottom: 12px; }
    .footer { font-size: 11px; color: #94a3b8; text-align: center; margin-top: 40px; }
    canvas { max-width: 100%; }
  </style>
</head>
<body>
<div class="dashboard">
  <div class="header">
    <div>
      <h1 style="margin:0;font-size:22px;">AE Concierge Dashboard</h1>
      <p style="margin:4px 0 0;color:#64748b;font-size:13px;">Generated {DATETIME} PT | Data through {YESTERDAY}</p>
    </div>
    <div style="font-size:12px;color:#94a3b8;">Source: ae_concierge_master_lh, ae_concierge_mece</div>
  </div>

  <!-- KPI Summary Cards -->
  <div class="kpi-grid">
    <!-- One card per metric: Handled Customers, Handle Rate, AHT, Expert Handoff, Franchise Starts, Franchise Completes -->
    <!-- Apply flag-green/yellow/red class based on thresholds from daily-kpi-thresholds.md -->
  </div>

  <!-- 7-Day Trend Table -->
  <div class="section">
    <h2>7-Day Trend</h2>
    <table>
      <thead><tr><th>Date</th><th>Handled</th><th>ITT</th><th>Handle Rate</th><th>AHT (min)</th><th>Handoff Rate</th></tr></thead>
      <tbody><!-- Populate from Query A + A2 data --></tbody>
    </table>
  </div>

  <!-- Optional: Chart.js trend chart (inline the library for self-containment) -->

  <div class="footer">
    AE Concierge Data Agent | <USER> | Data from Databricks SQL Warehouse<br>
    Tables: <REDACTED_TABLE>, <REDACTED_TABLE>
  </div>
</div>
</body>
</html>
```

### Design Rules

1. **Self-contained:** All CSS/JS inline. No external CDNs, no fetch calls. Must work offline.
2. **Target size:** <100 KB for Slack-friendly sharing. If Chart.js is included, use the minified UMD build (~70KB).
3. **Threshold flags:** Apply the color classes (`flag-green`, `flag-yellow`, `flag-red`) based on `thresholds/daily-kpi-thresholds.md` rules.
4. **Number formatting:** Use comma separators (1,234). Percentages to 1 decimal (43.2%).
5. **Responsive:** The grid layout adapts to mobile. Test at 375px width.
6. **Data timestamp:** Always show when the data was pulled and through what date.

## Step 4: Save and Share

1. Write the HTML file to `output/ae-dashboard-YYYY-MM-DD.html`
2. Write the raw JSON data to `output/ae-dashboard-YYYY-MM-DD.json`
3. Report the file paths and size

If the user wants to share via Slack:
- Offer to post a summary message with the key metrics inline
- Attach or link to the HTML file (if hosted via GitHub Pages or shared drive)

## Step 5: Existing Report Templates

Consult `knowledge_graph/analytical/html-report-templates.md` for format references. The primary template is `concierge-dashboard.html` (4.9 MB) in the <USER>-DLE-Playground repo. Use it as a visual reference but keep the agent's output under 100 KB.

## Notes

- This skill is an alternative to Slack-only reporting — stakeholders can self-serve by opening the HTML file
- Dashboard can be regenerated at any time: "regenerate today's dashboard"
- For historical dashboards, adjust the SQL date range and regenerate
- The JSON data snapshot enables reproducibility — re-render the dashboard without re-querying
