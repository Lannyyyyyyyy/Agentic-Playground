---
type: table
status: current
last_updated: 2026-04-23
links:
  - "[[fs-experience-comparison]]"
  - "[[s2c]]"
  - "[[ae-pathway-attribution-master]]"
---

# fs_s2c_funnel_master

`<REDACTED_TABLE>`

**The authoritative source for FS S2C comparison across AE vs Non-AE and across AE pathways.** This is the backing table for the [TY25 FS S2C Funnel Performance](<REDACTED_INTERNAL_URL>) Tableau dashboard.

**Grain:** FS-entitled auths × (multiple rows per auth for funnel steps). **Always dedupe to one row per auth** using `MAX()` on flags before aggregating.

**Source SQL:** <REDACTED_INTERNAL_URL>

## Attribution Chain (important — see VF-38)

Pathway assignment (`ae_pathway_flg`) is NOT computed locally in this table. It's a **lookup from <REDACTED>'s `ae_pathway_attribution_master_auth`** via LEFT JOIN on `auth_id`. So:
- The attribution LOGIC is identical to <REDACTED>'s table (last-engaged-traffic before first start)
- But the **cohort scope differs** — this table is restricted to FS-entitled auths (`fs_combined_master` source), while <REDACTED>'s aggregate table counts all PAM auths with a `first_start_date`

**This is why Calls FS S2C differs: 57.7% here vs 63.7% in <REDACTED>'s table.** Same pathway assignment per auth, different denominator scope. See VF-38 for full decomposition.

## Key Columns

| Column | Type | Notes |
|---|---|---|
| `auth_id` | BIGINT | Customer identifier |
| `fs_entitlement_date` | DATE | When customer became FS-entitled — **use as primary date filter** |
| `tto_segment_rollup` | STRING | Segment |
| `start_app_type` | STRING | App type at start |
| `handled_flag` | INT | 1 if customer was handled by an expert |
| `completed_flag` | INT | 1 if customer completed ANY SKU |
| `completed_fs_flag` | INT | 1 if customer completed FS specifically — **use for FS S2C** |
| `wip_flag` | INT | 1 if work-in-progress (started but not completed) |
| `ae_or_not_flg` | STRING | `AE` or `Non-AE` — top-level cohort split |
| `ae_pathway_flg` | STRING | For AE: `Calls`, `Online`, `In-Store`, `Expert Sourced`. For Non-AE: blank/None |
| `ae_appt_flg` | STRING | `pre` / `post` / None — appt timing indicator |
| `ae_appt_transfer_flg` | STRING | `appt`, `fs warm transfer`, or None — concierge mechanic that led to conversion |
| `non_ae_appt_flg` | STRING | `1:1`, `pooled`, None — non-AE appt type |
| `non_ae_route_flg` | STRING | `abr`, `other`, `connect now`, None — non-AE routing |

## Cohort Definitions

### AE vs Non-AE (top-level comparison)
- **AE:** Customer touched an AE channel (Calls, Online, In-Store, Expert Sourced) at some point before/during FS entitlement.
- **Non-AE:** FS-entitled customers with no AE touch — self-serve / direct.

### AE Pathways (within AE)
Uses last-touch attribution aligned with `ae_pathway_attribution_master`:
- **Calls** = AE Concierge
- **Online** = AE Online funnel
- **In-Store** = Physical storefront
- **Expert Sourced** = Referral

### Concierge Mechanics (within Calls)
Subdividable by `ae_appt_transfer_flg`:
- `appt` → customer scheduled an appointment (highest-S2C mechanic)
- `fs warm transfer` → handed off mid-call to an FS expert
- None → called concierge but no formal outcome

## Canonical S2C Comparison Query

```sql
WITH per_auth AS (
  SELECT
    auth_id,
    MAX(ae_or_not_flg)         AS ae_or_not_flg,
    MAX(ae_pathway_flg)        AS ae_pathway_flg,
    MAX(ae_appt_transfer_flg)  AS ae_appt_transfer_flg,
    MAX(completed_fs_flag)     AS completed_fs_flag,
    MAX(completed_flag)        AS completed_flag,
    MAX(wip_flag)              AS wip_flag
  FROM <REDACTED_TABLE>
  WHERE fs_entitlement_date BETWEEN DATE '<start>' AND DATE '<end>'
  GROUP BY auth_id
)
SELECT
  ae_or_not_flg,
  ae_pathway_flg,
  COUNT(DISTINCT auth_id) AS fs_entitled_auths,
  SUM(completed_fs_flag)  AS fs_completes,
  SUM(completed_flag)     AS any_completes,
  SUM(wip_flag)           AS wip,
  ROUND(100.0 * SUM(completed_fs_flag) / NULLIF(COUNT(DISTINCT auth_id), 0), 1) AS s2c_fs_pct
FROM per_auth
GROUP BY ae_or_not_flg, ae_pathway_flg
ORDER BY ae_or_not_flg, fs_entitled_auths DESC
```

## TY25 Season Results (2025-11-15 → 2026-04-16)

| Cohort | FS-Entitled | FS Completes | S2C (FS) | S2C (any) |
|---|---:|---:|---:|---:|
| AE — Calls (Concierge) | 22,236 | 12,839 | **57.7%** | 63.2% |
| AE — Online | 82,595 | 44,730 | **54.2%** | 64.9% |
| AE — Expert Sourced | 4,476 | 2,928 | 65.4% | 70.3% |
| AE — In-Store | 1,153 | 823 | 71.4% | 74.2% |
| Non-AE | 2,320,778 | 626,748 | **27.0%** | 54.5% |

### Calls subdivided by mechanic
| ae_appt_transfer_flg | Auths | FS Completes | S2C (FS) |
|---|---:|---:|---:|
| appt (scheduled) | 14,235 | 9,183 | **64.5%** |
| fs warm transfer | 3,556 | 1,659 | 46.7% |
| None | 4,445 | 1,997 | 44.9% |

## Caveats

1. **MULTI-ROW per auth** — never SUM flags without first deduping via `MAX() GROUP BY auth_id`. Raw SUMs are 200-500x inflated.
2. **fs_entitlement_date, not contact_start_ts** — this is FS-funnel-centric. A customer may have called concierge long before or after their FS entitlement date; the table anchors on FS entitlement.
3. **Denominator grain is different from master_lh** — 22,236 AE-Calls auths here ≠ 141,941 handled concierge customers. The funnel table counts only FS-entitled auths; master_lh counts all concierge contacts regardless of FS entitlement.
4. **Non-AE cohort is ~2.3M** — vastly larger than AE. Expected — most FS-entitled customers don't touch AE.
5. **Dashboard cross-check:** Numbers should match the Tableau dashboard linked above. If not, check that `fs_entitlement_date` filter matches the dashboard's date window.

## Use When

S2C comparisons across AE vs Non-AE or across AE pathways. This is the **canonical dashboard-aligned source** — do not recompute S2C from master_lh + pathway tables separately for comparisons (use `fs-experience-comparison.md` V1 only when you need narrow chat as an additional cohort not in this table).

## Related Nodes

- [[s2c]] — metric definition (target 53%)
- [[fs-experience-comparison]] — SQL pattern with this table as V3 comparison source
- [[ae-pathway-attribution-master]] — companion table (ET2S source, all-SKU)
