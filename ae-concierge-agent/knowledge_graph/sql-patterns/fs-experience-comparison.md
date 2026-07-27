---
type: sql-pattern
status: current
last_updated: 2026-04-20
links:
  - "[[s2c]]"
  - "[[et2s]]"
  - "[[fs-s2c-funnel-master]]"
  - "[[ae-concierge-master-lh]]"
  - "[[ae-pathway-attribution-master]]"
  - "[[cc-ty25-chat-conversions]]"
  - "[[attribution-logic]]"
---

# FS Experience Comparison — AE Concierge vs Regular FS

Methodologies for comparing AE Concierge against a "regular FS experience" control.

## Use the dashboard-backed source for S2C

**S2C comparison → always use `fs_s2c_funnel_master`** (backing table for the [TY25 FS S2C Funnel Performance](<REDACTED_INTERNAL_URL>) Tableau dashboard). This is the canonical cross-cohort FS S2C source.

## ET2S comparison — METHODOLOGY TBD

*The ET2S comparison methodology across AE Concierge vs Non-AE vs pathways is still being defined. Leave blank until the program owner finalizes the definition. Do NOT substitute ad-hoc ET2S calculations.*

When the user asks for ET2S comparison:
> "ET2S comparison methodology is still being defined by the program owner. I can report AE Concierge season ET2S (38% vs 25% target, ITT 152) but the cross-cohort comparison isn't yet defined. Want me to flag it when it's updated?"

---

## Version A (Canonical) — S2C via `fs_s2c_funnel_master`

Aligned with the Tableau dashboard. Always dedupe to auth_id first.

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
  COUNT(DISTINCT auth_id)  AS fs_entitled_auths,
  SUM(completed_fs_flag)   AS fs_completes,
  SUM(completed_flag)      AS any_completes,
  SUM(wip_flag)            AS wip,
  ROUND(100.0 * SUM(completed_fs_flag) / NULLIF(COUNT(DISTINCT auth_id), 0), 1) AS s2c_fs_pct,
  ROUND(100.0 * SUM(completed_flag)    / NULLIF(COUNT(DISTINCT auth_id), 0), 1) AS s2c_any_pct
FROM per_auth
GROUP BY ae_or_not_flg, ae_pathway_flg
ORDER BY ae_or_not_flg, fs_entitled_auths DESC
```

### Optional: Subdivide AE Calls by concierge mechanic

```sql
-- Replace the GROUP BY with (ae_pathway_flg, ae_appt_transfer_flg)
-- and filter: WHERE ae_or_not_flg = 'AE' AND ae_pathway_flg = 'Calls'
```

### TY25 Season Results (11/15 → 4/16)

| Cohort | FS-Entitled | FS Completes | S2C (FS) | vs 53% target (ITT) |
|---|---:|---:|---:|---:|
| AE — Calls (Concierge) | 22,236 | 12,839 | **57.7%** | 109 |
| AE — Online | 82,595 | 44,730 | 54.2% | 102 |
| AE — Expert Sourced | 4,476 | 2,928 | 65.4% | 123 |
| AE — In-Store | 1,153 | 823 | 71.4% | 135 |
| Non-AE | 2,320,778 | 626,748 | **27.0%** | 51 |

Calls breakdown by mechanic: appt 64.5%, fs warm transfer 46.7%, none 44.9%.

---

## Version B (Supplemental) — Narrow FS Chat cohort

Use when the user wants to compare against **FS Chat specifically** as a non-call control (not covered in `fs_s2c_funnel_master`).

Narrow chat = `cc_ty25_chat_conversions` filtered to `primary_leg_queue = '<REDACTED_QUEUE>'` (pre-start FS intent, ~43K auths/season). See VF-25 for rationale.

```sql
WITH all_call_auths AS (
  SELECT DISTINCT auth_id FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) BETWEEN DATE '<start>' AND DATE '<end>'
    AND offered_flg = 1 AND customer_handle_flg = 1 AND leg_direction = 'INBOUND'
    AND auth_id IS NOT NULL
),
chat_base AS (
  SELECT c.auth_id, MIN(c.first_contact_ts) AS first_chat_ts
  FROM <REDACTED_TABLE> c
  LEFT ANTI JOIN all_call_auths a ON a.auth_id = c.auth_id
  WHERE c.dt BETWEEN DATE '<start>' AND DATE '<end>'
    AND c.primary_leg_queue = '<REDACTED_QUEUE>'
    AND c.auth_id IS NOT NULL
  GROUP BY c.auth_id
)
SELECT
  COUNT(DISTINCT cb.auth_id) AS handled,
  SUM(CASE WHEN p.first_start_date >= CAST(cb.first_chat_ts AS DATE)
             AND p.start_sku_rollup = 'FS' THEN 1 ELSE 0 END) AS fs_starts,
  SUM(CASE WHEN p.first_completed_date >= CAST(cb.first_chat_ts AS DATE)
             AND p.first_start_date >= CAST(cb.first_chat_ts AS DATE)
             AND p.completed_sku_rollup = 'FS' THEN 1 ELSE 0 END) AS fs_completes
FROM chat_base cb
LEFT JOIN <REDACTED_TABLE> p ON p.auth_id = cb.auth_id AND p.tax_year = 2025
```

### TY25 Season — FS Chat (shopping, non-call)
| Metric | Value |
|---|---:|
| Handled | 43,245 |
| FS Starts | 31,903 |
| FS Completes | 8,174 |
| S2C (FS) | **25.6%** |

Roughly matches the Non-AE S2C from Version A (27.0%) — chat customers behave more like non-AE than AE on completion.

---

## Version C (Deprecated) — Pathway Attribution Master

**Do not use for S2C comparison** — superseded by Version A which is dashboard-aligned and FS-specific. `ae_pathway_attribution_master` is all-SKU and uses last-touch on engaged traffic, producing different cohort counts. Kept documented in [[ae-pathway-attribution-master]] for ET2S work (once definition is finalized) and for program-level all-SKU views.

---

## When to Use Which Version

| Question | Version | Why |
|---|---|---|
| S2C: Concierge vs Online vs Non-AE | **A (canonical)** | Dashboard-aligned, FS-specific, cohorts deduplicated |
| S2C: Concierge vs FS Chat | B (supplemental) | Chat not in S2C funnel master; needs narrow chat cohort |
| S2C: Within Concierge (appt vs warm transfer vs none) | A with mechanic filter | Subdivide by `ae_appt_transfer_flg` |
| ET2S comparison | **Blocked — pending definition** | Do not substitute ad-hoc calcs |
| Program-level all-SKU pathway view | C (pathway) | STO-scorecard compatible — not FS-specific |

## Known Gotchas

1. **fs_s2c_funnel_master is multi-row per auth** — always `MAX() GROUP BY auth_id` first (see VF-27).
2. **fs_entitlement_date, not contact date** — this table anchors on FS entitlement, not on when the customer called. Do not filter on contact_start_ts.
3. **Denom grain differs from master_lh** — 22,236 AE Calls auths here ≠ 141,941 handled concierge customers. Different denominators, different questions.
4. **TPA is not an FS channel** (VF-24) — even if you can isolate it in master_lh, don't include it as a comparison cohort.
5. **Narrow chat only** — use `<REDACTED_QUEUE>` (VF-25), never broader FS chat queues.

## Use When

"compare concierge vs non-AE", "concierge vs online S2C", "FS S2C across channels", "dashboard S2C comparison", "is concierge worth it", "regular FS vs AE Concierge", "S2C by pathway", "appt vs warm transfer conversion"
