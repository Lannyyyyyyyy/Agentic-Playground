---
type: table
status: current
last_updated: 2026-04-20
links:
  - "[[fs-experience-comparison]]"
---

# cc_ty25_chat_conversions

`<REDACTED_TABLE>`

TY25 chat conversion master — one row per chat contact (auth_id + first_contact_ts grain). Source for "regular FS chat" control cohort when comparing to AE Concierge.

## Key Columns

| Column | Type | Notes |
|---|---|---|
| `auth_id` | STRING | Customer auth ID (primary join key) |
| `dt` | DATE | Contact date (partition key) |
| `tax_year` | DECIMAL | Tax year (2025 for current) |
| `first_contact_ts` | TIMESTAMP | First chat contact — use as "contact_start" for attribution (analog to `contact_start_ts` in master_lh) |
| `second_contact_ts` | TIMESTAMP | Second chat contact if any |
| `interaction_skill_seg` | STRING | `TA`, `PS`, `TS` — skill segment |
| `primary_leg_queue` | STRING | Detailed queue — THIS is the FS narrowing column |
| `primary_initiated_type` | STRING | Chat initiation type |
| `contact_type` | STRING | `Personal Tax (FS)`, `Business Tax`, etc. |
| `start_sku` | STRING | Start SKU (if any) |
| `completed_sku` | STRING | Completed SKU |
| `completed_sku_rollup` | STRING | Completed SKU rollup (FS, DIY FREE, etc.) |
| `completed_flag` | BIGINT | 1 if complete |
| `total_started_chats` | INT | Chat sessions started |
| `total_conversions` | INT | Conversions attributed to the chat |

## FS-Scoped Queues (Narrow FS Chat)

Use `primary_leg_queue = '<REDACTED_QUEUE>'` as the narrow FS pre-start intent filter. This is the largest FS queue (~43K auths/season) and mirrors the "customer reaching out for FS help" shape of a concierge call.

Other FS queues exist but represent mid-flow states (credential transfer, abandonment, expert PLx) — **do not use for FS intake comparisons**.

| Queue | TY25 Auths | Usage |
|---|---:|---|
| `<REDACTED_QUEUE>` | 43,732 | **Pre-start FS intent — use for FS Chat control cohort** |
| `<REDACTED_QUEUE>` | 2,043 | Mid-flow credential transfer — exclude |
| `<REDACTED_QUEUE>` | 278 | Mid-flow transfer — exclude |
| `<REDACTED_QUEUE>` | 10 | Abandonment recovery — exclude |

## Interaction Skill Segments

| Value | Meaning |
|---|---|
| `TA` | Tax Advice (largest, 770K+ auths) |
| `PS` | Product Support (450K+ auths) |
| `TS` | Tax Support (155K+ auths) |

These are chat channels, not FS-specific — use `primary_leg_queue` for FS scoping, not `interaction_skill_seg`.

## Joining to PAM for Outcomes

To get FS starts/completes attributed to the chat, join to `<REDACTED_TABLE>` on auth_id and filter:
- `p.first_start_date >= CAST(cb.first_chat_ts AS DATE)` (attribution — start post-contact)
- `p.start_sku_rollup = 'FS'` (FS-scoped outcome)

Same attribution logic as VF-20 for concierge, just using `first_contact_ts` as the contact anchor.

## Caveats

1. **Multiple contacts per auth** — dedupe with `MIN(first_contact_ts) GROUP BY auth_id` when used as a cohort base.
2. **Auth overlap with call cohorts** — use `LEFT ANTI JOIN` against `ae_concierge_master_lh` auth_ids to get a pure "chat-only" control.
3. **No customer_phone** — this table uses `auth_id` as the primary identifier. The join key to master_lh for overlap detection is auth_id, not phone.

## Related Nodes

- [[fs-experience-comparison]] — SQL pattern that uses this table as the FS Chat control
- [[ae-concierge-master-lh]] — the AE Concierge analog
