---
type: table
status: current
last_updated: 2026-04-23
links:
  - "[[fs-experience-comparison]]"
  - "[[sto-attribution]]"
  - "[[fs-s2c-funnel-master]]"
---

# ae_pathway_attribution_master

`<REDACTED_TABLE>` — **owned by <REDACTED>**.

Program-level pathway attribution master. Aggregates starts / units / revenue across 4 pathways using **last-engaged-traffic** methodology — customers counted once per pathway (never double). This is the source for the STO scorecard's Section 3 (Direct Starts by Pathway) and the Tableau screenshot of FS Starts/Completes by pathway × New/Returning that execs see.

**Source SQL (<REDACTED>'s):** <REDACTED_INTERNAL_URL>

**Auth-level sibling:** `<REDACTED_TABLE>` — same attribution logic at auth_id grain. This is what `fs_s2c_funnel_master` joins to for its `ae_pathway_flg` column.

**Source SQL (auth-level):** <REDACTED_INTERNAL_URL>

**Materialization in cg-published-ustax:** <REDACTED_INTERNAL_URL>

## Relationship to fs_s2c_funnel_master (see VF-38)

Both `ae_pathway_attribution_master` (this table, aggregated) and `fs_s2c_funnel_master` (S2C dashboard source) derive pathway assignment from the **same auth-level source** (`ae_pathway_attribution_master_auth`). Attribution logic is identical. But they count different cohorts:

| | This table (<REDACTED>'s aggregate) | `fs_s2c_funnel_master` |
|---|---|---|
| Cohort scope | All PAM auths with `first_start_date` | FS-entitled auths only (`fs_combined_master` source) |
| TY25 Calls auths | 37,758 | 24,481 (strict subset) |
| Calls FS S2C | 63.7% | 57.7% |

Use this table when matching exec dashboards / STO scorecard §3. Use `fs_s2c_funnel_master` for cross-cohort AE vs Non-AE comparisons and FS lifecycle health.

## Calls filter caveat

<REDACTED>'s auth-level SQL filters Calls to `leg_queue = '<REDACTED_QUEUE>'` ONLY — NOT the wildcard `<REDACTED_QUEUE>%` (VF-18). Customers who only hit concierge-priority / concierge_biz queue variants are excluded from Calls pathway. Small but real cohort delta when reconciling against direct master_lh queries.

## Granularity

One row per `Pathway` × `reporting_date` × `Metric`.

## Key Columns

| Column | Type | Notes |
|---|---|---|
| `Pathway` | STRING | `Calls`, `Online`, `In-Store`, `Expert Sourced` |
| `reporting_date` | DATE | Daily |
| `tax_year` | INT | 2025 |
| `Metric` | STRING | See metric inventory below |
| `Value` | DECIMAL | Metric value |
| `start_app_type` | STRING | `Stationary Web`, `Mobile App`, `Mobile Web`, `None` |
| `tto_segment_rollup` | STRING | Segment detail |

## Pathway Values

| Pathway | Meaning |
|---|---|
| `Online` | AE Online funnel — last touch was AE Online page |
| `Calls` | AE Concierge — last touch was a call |
| `In-Store` | Physical storefront — last touch was in-store |
| `Expert Sourced` | Expert-referred customer |

## Metric Values

| Metric | Meaning |
|---|---|
| `Traffic` | All traffic (IVID/visitor level) |
| `Engaged Traffic` | Engaged traffic (past IVA / engaged with a page) — **use as ET2S denominator** |
| `Direct Starts` | Attributed starts |
| `Direct Units` | Attributed completes — **use as S2C numerator** |
| `Direct Revenue` | Attributed revenue |
| `Traffic Target`, `Engaged Traffic Target`, `Direct Starts Target`, `Direct Units Target`, `Direct Revenue Target` | Forecast targets — enable ITT calculations |

## Attribution Methodology

**Last-engaged-traffic dedup** — a customer whose last touch before starting was Online counts in Online, even if they called concierge earlier. This ensures **no double-counting** across pathways.

**Consequence:** "Calls" pathway totals are SMALLER than master_lh handled-customer counts, because master_lh captures ALL concierge interactions regardless of what happened next. The delta = customers who called concierge but then engaged Online / In-Store before starting.

## Standard Usage

```sql
SELECT
  Pathway,
  SUM(CASE WHEN Metric = 'Engaged Traffic' THEN Value ELSE 0 END) AS engaged_traffic,
  SUM(CASE WHEN Metric = 'Direct Starts'   THEN Value ELSE 0 END) AS direct_starts,
  SUM(CASE WHEN Metric = 'Direct Units'    THEN Value ELSE 0 END) AS direct_units,
  ROUND(100.0 * SUM(CASE WHEN Metric = 'Direct Starts' THEN Value END) /
    NULLIF(SUM(CASE WHEN Metric = 'Engaged Traffic' THEN Value END), 0), 1) AS et2s_pct,
  ROUND(100.0 * SUM(CASE WHEN Metric = 'Direct Units' THEN Value END) /
    NULLIF(SUM(CASE WHEN Metric = 'Direct Starts' THEN Value END), 0), 1)   AS s2c_pct
FROM <REDACTED_TABLE>
WHERE tax_year = 2025
  AND reporting_date BETWEEN DATE '<start>' AND DATE '<end>'
GROUP BY Pathway
```

## Caveats

1. **All-SKU, not FS-only** — no native SKU filter. For FS-specific analysis, use `fs-experience-comparison` Version 1 (cohort from master_lh + chat).
2. **Calls Pathway ≠ master_lh handled customers** — last-touch dedup shrinks the Calls cohort. For concierge-centric metrics, always use master_lh/STO.
3. **Expert Sourced S2C sometimes > 100%** — data quirk from referral completes falling outside the attribution window.

## Related Nodes

- [[fs-experience-comparison]] — V2 pattern (pathway-based)
- [[sto-attribution]] — STO scorecard background
- [[ae-concierge-sto]] — concierge-centric cumulative table (use for concierge KPIs, not this one)
