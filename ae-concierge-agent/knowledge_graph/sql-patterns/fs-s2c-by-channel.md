---
type: sql-pattern
status: current
last_updated: 2026-04-21
links:
  - "[[s2c]]"
  - "[[fs-experience-comparison]]"
  - "[[ae-concierge-master-lh]]"
---

# FS S2C by Marketing Channel — AE Concierge vs AE Online

Decomposes aggregate FS S2C by marketing channel to test whether concierge's high S2C is a **treatment effect** (concierge adds value) vs a **selection effect** (concierge just gets higher-intent customers).

## Query A — AE Concierge FS S2C by channel

Uses `channel` field in `ae_concierge_master_lh` with VF-20 attribution.

```sql
SELECT
  COALESCE(channel, 'NULL/Unknown') AS channel,
  COUNT(DISTINCT customer_phone) AS handled_customers,
  COUNT(DISTINCT CASE
    WHEN start_sku_rollup = 'FS'
     AND pam_start_date >= CAST(contact_start_ts AS DATE)
    THEN auth_id END) AS fs_starts,
  COUNT(DISTINCT CASE
    WHEN completed_sku_rollup = 'FS'
     AND completed_flag = 1
     AND pam_complete_date >= CAST(contact_start_ts AS DATE)
     AND pam_start_date >= CAST(contact_start_ts AS DATE)
    THEN auth_id END) AS fs_completes,
  ROUND(100.0 *
    COUNT(DISTINCT CASE
      WHEN completed_sku_rollup = 'FS'
       AND completed_flag = 1
       AND pam_complete_date >= CAST(contact_start_ts AS DATE)
       AND pam_start_date >= CAST(contact_start_ts AS DATE)
      THEN auth_id END) /
    NULLIF(COUNT(DISTINCT CASE
      WHEN start_sku_rollup = 'FS'
       AND pam_start_date >= CAST(contact_start_ts AS DATE)
      THEN auth_id END), 0), 1) AS fs_s2c_pct
FROM <REDACTED_TABLE>
WHERE CAST(contact_start_ts AS DATE) BETWEEN DATE '<start>' AND DATE '<end>'
  AND offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND'
  AND (leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
  AND concierge_type IN ('FH Concierge','Orlando Concierge','SD Concierge','Promoted Concierge')
GROUP BY channel
ORDER BY fs_starts DESC
```

## Query B — AE Online FS S2C by channel_group

Uses the AE Marketing Analytics summary table. Already pre-aggregated.

```sql
SELECT
  COALESCE(channel_group, 'NULL/Unknown') AS channel_group,
  SUM(CASE WHEN start_sku_rollup = 'FS' THEN start_raw_cy ELSE 0 END) AS fs_starts,
  SUM(CASE WHEN completed_sku_rollup = 'FS' THEN complete_raw_cy ELSE 0 END) AS fs_completes,
  ROUND(100.0 *
    SUM(CASE WHEN completed_sku_rollup = 'FS' THEN complete_raw_cy ELSE 0 END) /
    NULLIF(SUM(CASE WHEN start_sku_rollup = 'FS' THEN start_raw_cy ELSE 0 END), 0), 1) AS fs_s2c_pct
FROM <REDACTED_TABLE>
WHERE reporting_date BETWEEN DATE '<start>' AND DATE '<end>'
GROUP BY channel_group
ORDER BY fs_starts DESC
```

## Query C — Non-AE by New/Returning (channel proxy)

`fs_s2c_funnel_master` does NOT have a channel field. The closest intent-proxy for Non-AE is `tto_segment_rollup` (New vs Returning) and `start_app_type`.

```sql
WITH per_auth AS (
  SELECT auth_id,
    MAX(ae_or_not_flg) AS ae_or_not_flg,
    MAX(tto_segment_rollup) AS tto_segment_rollup,
    MAX(start_app_type) AS start_app_type,
    MAX(completed_fs_flag) AS completed_fs_flag
  FROM <REDACTED_TABLE>
  WHERE fs_entitlement_date BETWEEN DATE '<start>' AND DATE '<end>'
  GROUP BY auth_id
)
SELECT tto_segment_rollup, start_app_type,
  COUNT(DISTINCT auth_id) AS auths,
  SUM(completed_fs_flag) AS fs_completes,
  ROUND(100.0 * SUM(completed_fs_flag) / NULLIF(COUNT(DISTINCT auth_id), 0), 1) AS s2c_fs_pct
FROM per_auth
WHERE ae_or_not_flg = 'Non-AE'
GROUP BY tto_segment_rollup, start_app_type
```

### True Non-AE-by-channel is a future build

To get Non-AE by marketing channel, would need to join `<REDACTED_TABLE>` to a marketing attribution table (e.g., `marketing_session_analytics_master` or similar) to get last-touch channel per auth. PAM itself has no channel field, and the AE marketing tables (`ty25_ae_agg_marketing_analytics`, `ty25_ae_ama_summary_dash`) only include AE-tied events — Non-AE customers are absent. Plumbing this is deferred pipework.

## TY25 Season Results (11/15 → 4/16)

### AE Concierge by channel
| Channel | Handled | FS Starts | FS Completes | FS S2C |
|---|---:|---:|---:|---:|
| GBP | 59,043 | 14,800 | 10,064 | **68.0%** |
| Yelp | 5,637 | 1,245 | 823 | **66.1%** |
| Store Directory | 3,047 | 883 | 587 | 66.5% |
| Storefront | 28,617 | 7,074 | 4,659 | 65.9% |
| Profile | 4,229 | 1,189 | 763 | 64.2% |
| Unknown | 16,637 | 2,888 | 1,779 | 61.6% |
| LSA | 31,853 | 5,755 | 3,341 | **58.1%** |
| CLP (PPC) | 13,730 | 1,558 | 900 | 57.8% |
| CLP (DM) | 643 | 152 | 88 | 57.9% |
| Organic LP | 1,203 | 249 | 136 | 54.6% |
| Store Launch Event | 1,903 | 463 | 247 | 53.3% |
| GAB | 673 | 168 | 61 | 36.3% |
| Test | 225 | 95 | 23 | 24.2% |
| CLP (CRM) | 224 | 42 | 10 | **23.8%** ⚠️ |
| **Aggregate** | **141,912** | **28,592** | **18,795** | **65.7%** |

### AE Online by channel_group
| Channel | FS Starts | FS Completes | FS S2C |
|---|---:|---:|---:|
| Paid Search - Brand | 6,318 | 3,484 | 55.1% |
| Organic Search | 7,835 | 4,040 | 51.6% |
| CRM | 38,993 | 18,879 | 48.4% |
| Non-Campaign | 2,999 | 1,587 | 52.9% |
| Digital Media | 1,808 | 521 | 28.8% |
| Paid Search - Generic | 18,392 | 4,788 | 26.0% |
| Other | 537 | 310 | 57.7% |

### Non-AE baseline
| Segment | Auths | FS S2C |
|---|---:|---:|
| Returning | 1,051,434 | 39.3% |
| New | 1,269,106 | 16.9% |
| **Overall** | **2,320,778** | **27.0%** |

## Key Findings

1. **Concierge adds real value in almost every channel** — the lowest material concierge channel (LSA at 58%) still beats Non-AE Returning (39%) by 19 pts. Not just selection.
2. **Channel intent DOES matter even for AE Online** — 26% (Paid Search Generic) to 55% (Paid Brand) range. But AE Online best (55%) is lower than concierge best (68%).
3. **Biggest concierge lift happens on low-quality channels** — Concierge CLP-PPC (58%) beats Online Paid Search Generic (26%) by 32 pts. Concierge helps most where online self-serve struggles.
4. **CLP (CRM) concierge is broken** — 24% S2C vs 48% for AE Online CRM. The only channel where concierge underperforms online. Only 224 customers but worth investigating — routing/targeting issue likely.
5. **Aggregate reconciliation** — master_lh-grain aggregate S2C = 65.7% (this analysis); `fs_s2c_funnel_master`-grain = 57.7%. The difference is denominator:
   - master_lh: denom = FS starts post-contact
   - fs_s2c_funnel_master: denom = FS-entitled auths (stricter — includes FS-entitled who never started)

## Caveats

1. **Different S2C denominators** between master_lh (65.7% agg) and `fs_s2c_funnel_master` (57.7%). Channel analysis uses master_lh grain. Report both numbers when comparing to earlier work.
2. **Non-AE by channel unavailable** — use New/Returning segmentation as proxy.
3. **Channel taxonomies differ** between concierge (channel: LSA, GBP, Storefront...) and AE Online (channel_group: Paid Search - Brand, CRM, Organic Search...). They overlap imperfectly — LSA ≈ Paid Search - Brand, GBP ≈ Organic/Non-Campaign, CLP (PPC) ≈ Paid Search - Generic, CLP (CRM) ≈ CRM.
4. **Tiny cohorts** — channels <300 auths (GAB, Test, CLP CRM, CLP DM) have noisy S2C; flag as directional only.

## Use When

"is concierge a selection effect", "per-channel S2C", "treatment vs selection effect", "why is concierge S2C so high", "concierge by marketing channel", "channel intent analysis", "concierge vs online by channel"
