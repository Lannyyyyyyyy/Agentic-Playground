---
type: metric
status: current
last_updated: 2026-04-21
source_of_truth: <REDACTED> <REDACTED> (2026-04-21, #ae-concierge-eos-learnings)
links:
  - "[[ae-concierge-scorecard]]"
  - "[[scorecard-pivot]]"
  - "[[sqs]]"
  - "[[sas-raw-query]]"
---

# SAS (Sales Adherence Score)

## Definition
AI-evaluated score measuring how consistently concierge agents follow the TurboTax sales process. Score is 0–100 (percent of eligible markers satisfied). AE-specific — not applicable to TTLA, PS, or FS.

Launched in the Concierge Scorecard Dashboard on **2026-02-23**.

## Eligibility
A call is SAS-eligible only if `Sales_eligibility_flag = 'Eligible'`. Non-eligible calls (e.g. pure service, tech support) do not contribute to SAS numerator or denominator.

## Five Sales Markers
Each marker has a classification, verbatim quotes from the transcript, and a chain-of-thought explanation. All five are weighted equally.

| # | Marker | Meaning |
|---|--------|---------|
| 1 | Open-Ended Discovery | Agent asked open questions to understand the customer's situation |
| 2 | Key Customer Info | Agent captured key tax situation details |
| 3 | Offer Mention | Agent surfaced the relevant offer (e.g. $150 FS) — **retired 2026-04-01** when offer ended |
| 4 | Emphasized Value | Agent connected the product to the customer's need |
| 5 | Clear Next Steps | Agent confirmed a next step with the customer |

## Target History
- **2026-02-23 → 2026-03-31:** Target **80%** (all 5 markers in play)
- **2026-04-01 → current:** Target **75%** (Offer Mention marker retired with $150 FS offer, so 4 active markers)

## Season Actuals (TY25, measured 2026-04-21)

Weekly SAS values from `cp_concierge_genai_sales_markers_data`, concierge-scoped, `Sales_eligibility_flag = 'Eligible'`:

| Week Start | SAS % | Eligible Calls |
|---|---:|---:|
| 2026-02-23 | 63.2% | 8,307 |
| 2026-03-02 | 64.6% | 8,722 |
| 2026-03-09 | 64.8% | 9,199 |
| 2026-03-16 | 64.4% | 8,518 |
| 2026-03-23 | **66.3%** (peak) | 8,596 |
| 2026-03-30 | 64.9% | 9,212 |
| 2026-04-06 | 63.2% | 11,694 |
| 2026-04-13 | 62.5% | 7,691 |
| 2026-04-20 | 59.7% (low, small sample) | 305 |

**Season summary:**
- Range: **59.7% – 66.3%** (excluding small-sample final week)
- Typical: **63–65%**
- **Target gap: ~15pp below 80% target (2/23–3/31), ~10pp below 75% target (4/1+)**
- **SAS did not hit target any week** in TY25
- Known gap drivers from #concierge-sales-enablement-workgroup (<REDACTED>, 2026-04-08):
  - Value positioning (agents list FS features instead of tying to customer need)
  - Explicit confirmation (agents not restating/aligning on customer need)

## Two Query Paths

### Path 1 — Scorecard pivot (fast, daily)
Source: `<REDACTED_TABLE>` (pre-aggregated)

| metric_name | role |
|-------------|------|
| `sas_numerator` | numerator |
| `sas_denominator` | denominator |

```sql
SELECT
  reporting_date,
  ROUND(100.0 * SUM(CASE WHEN metric_name = 'sas_numerator'   THEN metric_value END)
              / NULLIF(SUM(CASE WHEN metric_name = 'sas_denominator' THEN metric_value END), 0), 1) AS sas_pct
FROM <REDACTED_TABLE>
WHERE year_part = 2025          -- BIGINT, NOT '2025'
  AND reporting_date >= DATE '2026-02-23'
GROUP BY 1 ORDER BY 1
```

### Path 2 — Raw marker detail (granular, per-call)
Source: `<REDACTED_TABLE>` joined to CCT + expert lifecycle.

Use when you need:
- Per-marker breakdown (which of the 5 is weakest?)
- By-concierge or by-location analysis
- Verbatim or chain-of-thought drilldown

See [[sas-raw-query]] for <REDACTED>'s canonical SQL.

## Known Gaps (March 2026)
From #concierge-sales-enablement-workgroup (<REDACTED>, 2026-04-08):
- **Value positioning** — agents listing FS features instead of tying to customer need
- **Explicit confirmation** — agents not restating/aligning on customer need

Everboarding requests open for both gaps.

## Documentation Links
- [Concierge Sales Marker Insights](<REDACTED_GDOC_LINK>)

## Common Errors
- Using `year_part = '2025'` (string) → silently returns 0 rows. Must be unquoted BIGINT
- Summing metric_value directly — SAS is a ratio; always pivot + divide
- Querying before 2026-02-23 — no SAS data exists
- Forgetting to filter `Sales_eligibility_flag = 'Eligible'` when using raw table — inflates denominator
- Applying post-4/1 target (75%) to pre-4/1 data — use 80% for that window

## Related Nodes
- [[ae-concierge-scorecard]] — pre-aggregated scorecard table
- [[scorecard-pivot]] — pivot SQL pattern
- [[sas-raw-query]] — raw marker SQL
- [[sqs]] — sibling AE quality metric
- [[outbound-campaign-performance]] — OB has its own set of sales behaviors (different markers)
