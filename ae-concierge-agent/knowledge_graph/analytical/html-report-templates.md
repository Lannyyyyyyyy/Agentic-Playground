---
type: analytical
status: current
last_updated: 2026-04-10
links:
  - "[[dashboard-structure]]"
---

# HTML Report Templates

Existing HTML reports in `<USER>-DLE-Playground/reports/` that serve as format templates for capability #5 (shareable HTML reports).

## Available Reports

| Report | Size | What It Shows |
|--------|------|---------------|
| `concierge-dashboard.html` | 4.9 MB | Full concierge dashboard — the primary template for AE agent HTML output |
| `ivr-prompt-completion-analysis.html` | 61 KB | IVR/IVA prompt selection analysis with completion rates |
| `ps-transfer-dashboard.html` | 12 KB | Product Support transfer breakdown |
| `fs-callback-analysis.html` | 34 KB | FS callback analysis |
| `detach-test-full-read.html` | 33 KB | Detach test experiment read |
| `bulk-unassign-viz.html` | 9 KB | Bulk unassign visualization |
| `reauth-viz.html` | 11 KB | Reauth visualization |

## Source Repo
`<REDACTED_INTERNAL_URL>

## Usage for the Agent

When generating HTML reports (capability #5):
1. Use `concierge-dashboard.html` as the primary format reference — self-contained, data tables + charts, shareable via Slack
2. Keep reports self-contained (inline CSS/JS, no external dependencies)
3. Include data refresh timestamp and source tables in the footer
4. Target file size: <100 KB for Slack-friendly sharing (the 4.9MB concierge dashboard is an outlier)
