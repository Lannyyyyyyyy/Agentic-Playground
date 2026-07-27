---
name: list-pull
description: Build targeted customer lists for CRM outreach or WIP management — interactive criteria selection, cohort sizing, field selection, holdout assignment, and CSV export. Uses Data Discovery MCP (DDE) when table/column/grain is unclear or outside the documented reference. Use when the user asks to pull a list, build a cohort, create a targeting list, segment customers for outreach, pull WIP customers, or generate a CRM list.
---

# List Pull

Build targeted customer lists through an interactive, step-by-step workflow. Handles CRM outreach lists, WIP management lists, and custom targeting cohorts.

## When to use

- User asks to pull a list, build a cohort, or create a targeting list
- User needs to segment customers for CRM outreach or WIP management
- User asks for a holdout/test split on a customer list

## When NOT to use

- User wants CRM campaign performance analysis (use `tt-crm-campaign-performance`)
- User wants test read / experiment results (use `test-read`)
- User is asking about CRM domain concepts without needing a list (use `tt-crm-domain-knowledge`)

---

## Data Tables Reference

Understand these tables BEFORE building any query. Use the table resolution order described below.

### Data Discovery MCP (DDE) — table and column intelligence

Use **Data Discovery MCP** tools to ground list-pull SQL in catalog metadata when the skill’s static reference is insufficient or you need validation.

**Call DDE when any of these apply:**

- The user names a **domain, segment, or data source** not covered in [Critical Field Mappings](#critical-field-mappings) or [WIP & Criteria Tables](#wip--criteria-tables-resolution-order) (e.g., new mart, experiment attributes, cross-product joins).
- You need to confirm **fully qualified table names**, **column spellings**, **grain**, or **descriptions** before writing filters or joins.
- You want **prior SQL patterns** for similar pulls (`searchQueries`).
- Multiple catalog candidates exist and you need to **disambiguate** which table is authoritative for the criterion.

**Skip DDE when** criteria map cleanly to the documented tables and fields in this skill — avoid extra latency.

**Workflow integration:**

1. For a **multi-step DDE session** (several searches in one list-pull), call **`logUserQuery`** once up front with the **exact user text** and query type `DATA_DISCOVERY` or `SCHEMA_EXPLORATION` so downstream DDE calls correlate.
2. **`searchTables`** — discover or validate tables; use natural language `query`. **Facets:** do **not** apply facets unless the user explicitly asks; default to empty facets: `{"condition": "AND", "criterion": []}`. If the user wants curated/production filters, offer facet options and apply only after they confirm (per DDE facet rules).
3. **`searchAttributes`** — find columns by meaning (e.g., “appointment scheduled”, “offer eligibility”) when the table is known or partially known.
4. **`searchQueries`** — find how others have queried or joined entities for list-like use cases.
5. **`getDataBundles`** + **`generateSqlFromDataBundles`** — when **table names are unknown**; pass rich **`context`** (e.g., role: data analyst; product: TurboTax Full Service; use case: WIP CRM list; tax year: TY2025; grain: engagement_id) so bundles and generated SQL stay on-mission.
6. **`generateSql` / `generateSqlFromBundleResult`** — optional NL→SQL helpers **after** table names are settled; always **reconcile** output with this skill’s joins (e.g., `fs_combined_master`, `most_recent_engagement = 1`, latest WIP snapshot) before running in pydatalake.

**Prerequisite:** `data-discovery-mcp` and `intuit-remote-mcp-proxy` must be connected (proxy on `localhost:8098`). If tools error or time out, run **`mcp-data-discovery`** Diagnose mode.

**After DDE:** Merge catalog findings into the pull plan, then execute queries via **pydatalake** (see [Implementation Notes](#implementation-notes)). DDE does not replace the **latest-engagement**, **WIP outreach (`completed_flg = 0`)**, or **dedup** rules in this skill.

### Identity & Field SOT

| Table | Use for | Key fields |
|-------|---------|------------|
| `<REDACTED_TABLE>` | **FS customers** — identity mapping + FS-specific fields | `auth_id`, `pseudonym_id` (pid), `engagement_id` (eng_id), `most_recent_engagement` |
| `<REDACTED_TABLE>` | **All customers** (not just FS) — use when list scope is broader than FS | `auth_id`, `pseudonym_id`, `engagement_id` |

**Default tax year:** Always TY2025 (current) unless the user specifies otherwise.

### CRITICAL: Deduplication — Always Default to Latest

When duplicates exist in any dimension, **always default to the latest record** based on relevant date fields. This applies everywhere — not just engagements.

**Common deduplication scenarios:**

| Scenario | Dedup logic |
|----------|-------------|
| Multiple engagements per customer | Filter to `most_recent_engagement = 1` via `fs_combined_master` |
| Multiple experts assigned to an engagement | Use the expert with the latest assignment date (e.g., `ROW_NUMBER() OVER (PARTITION BY engagement_id ORDER BY lifecycle_start_date DESC) = 1` or the relevant assignment timestamp) |
| Multiple contacts per engagement | Use the latest contact by `contact_start_ts` or equivalent |
| Multiple snapshots of WIP data | Use the latest snapshot: `date_snapshot_pt = (SELECT MAX(date_snapshot_pt) ...)` |

**Implementation pattern** — use `ROW_NUMBER()` windowed dedup:

```sql
WITH deduped AS (
  SELECT *,
    ROW_NUMBER() OVER (
      PARTITION BY engagement_id
      ORDER BY <relevant_date_field> DESC
    ) AS rn
  FROM <table>
)
SELECT * FROM deduped WHERE rn = 1
```

Always explain the dedup logic to the user so they understand why the count may differ from a raw join.

### CRITICAL: Latest Engagement Filter

**Always filter to the latest engagement** to avoid counting the same customer multiple times (e.g., customers who started over get a new engagement). Apply this join in every sizing and pull query:

```sql
JOIN <REDACTED_TABLE> f
  ON w.engagement_id = f.engagement_id
  AND f.tax_year = 2025
  AND f.most_recent_engagement = 1
```

Never skip this filter. Without it, population counts will be inflated by stale engagements.

### WIP & Criteria Tables (resolution order)

Try tables in this order — use the first one that has the fields you need:

| Priority | Table | What it has |
|----------|-------|-------------|
| 1 (primary) | `<REDACTED_TABLE>` | All FS WIP customers, latest daily snapshot. Richest field set for WIP analysis — includes **`current_milestone_name`** and **`current_milestone_rollup`** (see **Milestone Reference**). |
| 2 | `<REDACTED_TABLE>` | FS WIP master — additional WIP management fields |
| 3 | `<REDACTED_TABLE>` | FS combined — broad FS customer attributes |
| 4 | `<REDACTED_TABLE>` | WIP priority scoring, intent buckets, assignment status, reauth/doc/appt signals |

### CRITICAL: Prefer Existing Fields Over Manual Proxies

When the user describes a criterion (e.g., "unresponsive", "dormant", "high intent", "doc ready"), **always check whether a field in the table already encodes that concept** before constructing manual proxy logic from raw signals. Tables like `fs_wip_detail_daily` contain pre-computed status and flag columns that are the source of truth.

**Rules:**
1. **Search first** — scan `status_reason`, flag columns, and bucket columns for values that match the user's intent before building `CASE WHEN` logic from raw activity signals.
2. **Be inclusive** — if the user says "unresponsive", match ALL values that contain that concept, not just the exact string. For example, `status_reason` has both `'Unresponsive'` and `'DORMANT|unresponsive'` — use `LIKE '%nresponsive%'` or `IN ('Unresponsive', 'DORMANT|unresponsive')` to capture both.
3. **Show what you matched** — always tell the user which values you're including so they can confirm or adjust.

### Critical Field Mappings

| User says | Field / logic | Table(s) |
|-----------|--------------|----------|
| "WIP customers" | **Start with `wip_flag = 1`** from `fs_wip_detail_daily`, then **apply `completed_flg = 0` based on use case**: **For outreach/CRM** (nudge emails, call lists, re-engagement campaigns): **always add `completed_flg = 0`** — you don't want to contact customers who already paid and tell them to file. **For analytical sizing** (total outstanding work, capacity planning, WIP volume reporting): use `wip_flag = 1` alone — the broader ~350K population correctly includes ~30K paid-but-still-working customers. **Always ask the user** if the list is for outreach or analysis when ambiguous. If the user mentions FSM's WIP definition, note that FSM uses `completed_flg = 0` which matches the outreach definition. | `fs_wip_detail_daily` |
| "unresponsive" | **Use `status_reason`** — match inclusively: `status_reason IN ('Unresponsive', 'DORMANT\|unresponsive')` or `LOWER(status_reason) LIKE '%unresponsive%'`. Do NOT manually reconstruct "unresponsive" from raw activity signals (reauth, docs, contacts) when this field exists. | `fs_wip_detail_daily` |
| "dormant" | **Use `status_reason`** — match inclusively: `LOWER(status_reason) LIKE '%dormant%'` (captures `DORMANT\|unresponsive`, `DORMANT\|docs_not_provided`, `DORMANT\|need_py_amend`). | `fs_wip_detail_daily` |
| "high/low intent" | See **Priority Buckets Reference** below. **Column names differ by table:** `priority_buckets` in `cr_fs_wip_priority`; `engagement_priority_buckets` (4-level) and `engagement_priority_buckets_rollup` (3-level) in `fs_wip_detail_daily`. | `cr_fs_wip_priority`, `fs_wip_detail_daily` |
| "assigned/unassigned" | `engagement_assignment_status` (values: `ASSIGNED`, `UNASSIGNED`, `COMPLETED`, blank) in `cr_fs_wip_priority`; `assignment_status` (values: `assigned`, `unassigned`) in `fs_wip_detail_daily` | `cr_fs_wip_priority`, `fs_wip_detail_daily` |
| "SKU" / "current SKU" | `recent_sku` (latest SKU the customer is in) | `fs_wip_detail_daily` |
| "FS entitlements" | Both FS starts AND FS upgrades | Derived from start/entitlement fields |
| "starts" | `start_sku` | `fs_combined_master` or `product_analytics_master` |
| "new or returning" | `tto_segment_rollup` | `fs_combined_master` or `product_analytics_master` |
| "offer qualified" / "$150 offer" | **Primary:** `offer_eligible_flag` from `fs_wip_detail_daily`. **Fallback** (if engagement not in WIP table): All FS customers EXCEPT returning who completed FS last year (`prior_year_completed_sku_rollup != 'FS'`) | `fs_wip_detail_daily` → fallback: `fs_combined_master` |
| "milestone" / "funnel stage" / "where they are in FS" | **`current_milestone_name`** (granular) and **`current_milestone_rollup`** (bucketed funnel). Use **rollup** for broad segments; use **name** for precise stage filters. Chronological order for the main FS path — see **Milestone Reference**. Other engagement types may expose additional names (e.g. `Review`); run `SELECT DISTINCT current_milestone_name` on latest snapshot if values are ambiguous. | `fs_wip_detail_daily` |

### Milestone Reference (`fs_wip_detail_daily`)

For WIP list pulls, the two milestone fields to use are:

| Field | Use |
|-------|-----|
| `current_milestone_name` | Exact workflow stage (filter with `IN (...)`, equality, or a `CASE` order for "at or before stage X"). |
| `current_milestone_rollup` | Pre-bucketed funnel: `Early Funnel`, `Preparing Return`, `Evaluation`, `Client Review or Later`, `Other Milestone` — good for executive-style cuts without maintaining raw name lists. |

**Chronological order (main FS path)** — left to right is earlier → later in the return lifecycle. Use this when interpreting funnel position or building ordered `CASE` expressions:

1. `Client Assigned`
2. `Welcome Call`
3. `Gathering Info`
4. `Preparing Return`
5. `Evaluation` *(users may say "eval")*
6. `Client Review`
7. `Filing`

**Rollup vs name:** Rollup does not map 1:1 to a single milestone (e.g. `Early Funnel` spans multiple early names). Prefer **`current_milestone_name`** when the user names specific stages; prefer **`current_milestone_rollup`** when they want coarse groups aligned to FSM-style reporting.

### Priority Buckets Reference

Priority buckets classify each FS WIP engagement into an intent tier using a **composite of three signals**: model-predicted completion likelihood, document upload progress, and reauth recency.

#### Four-level buckets (`engagement_priority_buckets` / `priority_buckets`)

| Bucket | Model Score | Doc Upload | Reauth Recency |
|--------|-------------|------------|----------------|
| `1. Very High` | Very high likelihood to complete | >90% required docs uploaded | ReAuth'd in the last **1 week** |
| `2. High` | High likelihood to complete | >50% required docs AND ≥2 docs uploaded | ReAuth'd in the last **2 weeks** |
| `3. Medium` | Medium likelihood to complete | Up to 50% docs uploaded | ReAuth'd in the last **3 weeks** |
| `4. Low` | Very low likelihood to complete | Never uploaded docs | Stale WIP — no ReAuth in **3+ weeks** |

In `fs_wip_detail_daily`, engagements without enough signal are labeled `n/a` and roll up to the Low tier.

#### Three-level rollup (`engagement_priority_buckets_rollup`)

| Rollup | Maps from |
|--------|-----------|
| `1. High / Very High` | `1. Very High` + `2. High` |
| `2. Medium` | `3. Medium` |
| `3. Low` | `4. Low` + `n/a` |

#### Column name cheat sheet

| Table | 4-level column | 3-level rollup column |
|-------|---------------|----------------------|
| `<REDACTED_TABLE>` | `engagement_priority_buckets` | `engagement_priority_buckets_rollup` |
| `<REDACTED_TABLE>` | `priority_buckets` | *(not available — 4-level only)* |

**When to use which level:**
- Use the **4-level** column when the user asks for fine-grained intent tiers (e.g., "Very High only" or "High only").
- Use the **3-level rollup** for simpler high/med/low segmentation or when matching FSM's reporting view.

### Status Reason Reference (`status_reason` in `fs_wip_detail_daily`)

`status_reason` is a pre-computed classification of the WIP engagement's current state. **Always prefer this field** over manually reconstructing status from raw activity signals.

| Value | What it means |
|-------|--------------|
| `Unresponsive` | Customer has not responded or engaged recently |
| `DORMANT\|unresponsive` | Dormant engagement, unresponsive sub-reason |
| `DORMANT\|docs_not_provided` | Dormant engagement, docs not provided |
| `DORMANT\|need_py_amend` | Dormant engagement, prior-year amendment needed |
| `NO_REASON` | No specific status reason assigned |
| `Documents` | Waiting on document activity |
| `Pending Checkout (Review/Pay)` | Customer is in review/pay stage |
| `Scheduled Appt` | Customer has an upcoming appointment |
| `Question` | Customer has an open question |
| `E-File Rejected` | E-file was rejected |
| `Prior Year Amendment Needed` | Needs prior-year amendment before proceeding |
| `On Extension` | Filed for extension |
| `Technical Issue/Bug` | Blocked by a technical issue |
| `Forms Availability` | Waiting for tax forms |
| `REVOKED` | Engagement revoked |
| *(blank)* | No reason recorded |

**Inclusive matching examples:**
- User says "unresponsive" → `LOWER(status_reason) LIKE '%unresponsive%'` (captures both `Unresponsive` and `DORMANT|unresponsive`)
- User says "dormant" → `LOWER(status_reason) LIKE '%dormant%'` (captures all three `DORMANT|*` variants)
- User says "stuck on docs" → `status_reason IN ('Documents', 'DORMANT|docs_not_provided')`

### Contact Center Tables

Use these tables when the list involves contacts, call/chat interactions, or queue data.

| Table | Use for | Key join field |
|-------|---------|----------------|
| `<REDACTED_TABLE>` | **Handled contacts** — contacts that were connected to an agent. Use when contacts are already handled. | `agent_source_key` = ContactId |
| `<REDACTED_TABLE>` | **All contacts including pre-connect** — contacts before they get connected. Use when contacts were queued but may not have been handled (e.g., flushed from queue, abandoned). | `source_key_cc_map` = ContactId |

**ContactId mapping:** The ContactId (UUID format) from routing/queue systems maps to:
- `agent_source_key` in `rpt_cct_interactions`
- `source_key_cc_map` in `dw_cc_standardized`

Both tables have `engagement_id` (CTO engagement ID, `cto:` prefixed) which joins to `<REDACTED_TABLE>` for FS customers.

**Partition filter:** Both tables are partitioned by date. Always filter by partition (`dt` for rpt_cct_interactions, `startdt_part` for dw_cc_standardized) to avoid full table scans.

### Engagement & Expert Assignment Tables (non-FS)

For engagements that are not in `fs_wip_detail_daily` or `fs_combined_master` (e.g., triage, desktop TA):

| Table | Use for |
|-------|---------|
| `<REDACTED_TABLE>` | Non-FS engagement details — use when engagement_ids are not found in FS tables |
| `<REDACTED_TABLE>` | Expert assignment to engagements — use when you need to know which expert was assigned |

### Expert Data

When the list requires expert information (expert names, segments, locations), use:

| Table | Use for | Key fields |
|-------|---------|------------|
| `<REDACTED_TABLE>` | **Expert roster and lifecycle** — expert names, segments, statuses, locations | `expert_auth_id`, `corp_id`, `corp_login`, `agent_name`, `email_addr`, `expert_segment`, `agent_status`, `wd_location`, `business_segment`, `lifecycle_start_date`, `lifecycle_end_date`, `dim_employee_key` |

**Joining experts to engagements:** Use `<REDACTED_TABLE>` to get the expert assigned to an engagement, then join to `dw_expert_lifecycle` on `corp_id` or `expert_auth_id` for expert attributes.

**Dedup rule:** If multiple experts are assigned to the same engagement, **always pick the latest expert** based on the assignment date. Use `ROW_NUMBER()` partitioned by `engagement_id` and ordered by the assignment timestamp descending.

### Customer Activity Signals

When running criteria and sizing, **always consider these activity signals** — they indicate whether a customer is still engaged or has gone cold. Include breakdowns by these signals in sizing output.

| Signal | Field(s) | Table | Notes |
|--------|----------|-------|-------|
| Latest reauth | `days_since_last_reauth` | `cr_fs_wip_priority` | Number of days since last reauth. NULL = no reauth data (treat as never reauthed). |
| Doc upload | `num_docs_uploaded`, `latest_doc_upload_ts`, `pct_docs_uploaded`, `doc_ready_80_flag`, `doc_ready_100_flag` | `fs_wip_detail_daily` (flags), `fs_combined_master` (timestamps, counts) | Use `num_docs_uploaded = 0` for "zero docs uploaded". |
| Appointment booked | `appointments_booked`, `last_appointment_datetime_sched`, `scheduled_appt_flag`, `scheduled_appt_date` | `fs_combined_master` (booked counts/dates), `cr_fs_wip_priority` (scheduled flag/date) | |
| Appointment handled | `appointments_handled_total`, `last_appointment_datetime_handled` | `fs_combined_master` | |
| Chat sent | `chat_flag`, `handled_flag` (with channel context) | `fs_combined_master` | `chat_flag = 1` means customer had a chat interaction. |
| Phone call made | `phone_flag`, `handled_flag` (with channel context) | `fs_combined_master` | `phone_flag = 1` means customer had a phone interaction. |
| Any handled interaction | `handled_flag`, `handled_interaction_count`, `latest_handled_start_ts` | `fs_combined_master` | Covers all contact types. |

**In every sizing query**, include conditional counts for these signals so the user can see how active the population is. Example:

```sql
COUNT(DISTINCT CASE WHEN f.num_docs_uploaded = 0 THEN w.engagement_id END) AS zero_docs,
COUNT(DISTINCT CASE WHEN f.appointments_booked > 0 THEN w.engagement_id END) AS has_appt_booked,
COUNT(DISTINCT CASE WHEN f.handled_flag = 1 THEN w.engagement_id END) AS has_contact,
COUNT(DISTINCT CASE WHEN f.chat_flag = 1 THEN w.engagement_id END) AS has_chat,
COUNT(DISTINCT CASE WHEN f.phone_flag = 1 THEN w.engagement_id END) AS has_phone,
COUNT(DISTINCT CASE WHEN p.days_since_last_reauth IS NOT NULL THEN w.engagement_id END) AS has_reauth_data
```

---

## Workflow

Follow these steps in order. Do NOT skip steps. Always confirm with the user before advancing.

---

### Step 1 — Purpose

Ask the user:

> **What is the purpose of this list pull?**
> 1. **CRM outreach** — targeting customers for email, push, or in-product messaging
> 2. **WIP management** — identifying and managing work-in-progress customers
> 3. **Other** — describe your use case

Then ask:

> **Do you already have specific criteria in mind?**
> - **Yes** → proceed to [Step 2](#step-2--criteria-gathering)
> - **No / Not sure** → proceed to [Step 1.5](#step-15--guided-criteria-discovery)

---

### Step 1.5 — Guided Criteria Discovery

If the user does not have criteria in mind, guide them:

1. Ask the user to **describe their use case** in plain language. Examples:
   - "I want to reach customers who started but haven't completed"
   - "I want to nudge high-intent WIP customers"
   - "I want to target customers who uploaded docs but haven't booked an appointment"

2. Based on the description, **translate into concrete criteria** using the field mappings above. If the use case implies **tables or columns not documented** in this skill, run **DDE** first ([Data Discovery MCP](#<REDACTED_GDOC_ID>)) to resolve FQNs and attributes, then **run sizing queries** against the primary WIP table (or the DDE-validated primary table). **Always join to `fs_combined_master` with `most_recent_engagement = 1`** when the list is FS-scoped:

```sql
SELECT
    w.engagement_priority_buckets_rollup,
    COUNT(DISTINCT w.engagement_id) AS customer_count
FROM <REDACTED_TABLE> w
JOIN <REDACTED_TABLE> f
  ON w.engagement_id = f.engagement_id
  AND f.tax_year = 2025
  AND f.most_recent_engagement = 1
WHERE w.date_snapshot_pt = (SELECT MAX(date_snapshot_pt) FROM <REDACTED_TABLE>)
  AND w.wip_flag = 1
  AND w.completed_flg = 0  -- exclude paid customers (standard for outreach lists)
GROUP BY 1
ORDER BY customer_count DESC
```

3. Present suggested cohorts with sizing:

   | Cohort | Criteria | Estimated Size |
   |--------|----------|---------------|
   | All FS WIP (outreach) | `wip_flag=1 AND completed_flg=0` (default for outreach — excludes paid) | _from query_ |
   | All FS WIP (analytical) | `wip_flag=1` (includes paid-but-still-working, ~30K more) | _from query_ |
   | High-intent WIP | `wip_flag=1 AND completed_flg=0` + `engagement_priority_buckets_rollup = '1. High / Very High'` | _from query_ |
   | Recently active WIP | `wip_flag=1 AND completed_flg=0` + had activity in last 7 days | _from query_ |

4. **Iterate** — ask the user to confirm, adjust, or add criteria until finalized.

5. Once finalized → proceed to [Step 4](#step-4--field-selection).

---

### Step 2 — Criteria Gathering

Gather criteria in two passes:

#### Pass 1: General filters (apply to all)

Ask about broad filters first:

| Filter | Field / logic | Default | How to ask |
|--------|--------------|---------|------------|
| WIP for outreach | `wip_flag = 1 AND completed_flg = 0` (excludes paid customers) | **Yes — default for list pulls** | "This is for outreach, so we'll exclude customers who already paid." |
| WIP for analysis | `wip_flag = 1` (includes ~30K paid-but-still-working) | Only if analytical use case | "Is this for analysis/sizing rather than outreach? If so, we'll include paid customers with outstanding work." |
| Tax year | `tax_year` | 2025 | "Which tax year? (default: TY2025)" |
| Product scope | FS only vs all products | FS for WIP | "FS customers only, or broader?" |
| New vs returning | `tto_segment_rollup` | Both | "New customers, returning, or both?" |
| SKU | `recent_sku` | No filter | "Any SKU restrictions?" |

#### Pass 2: Specific cohorting criteria

After general filters, ask about segmentation:

| Criteria | Field / logic | How to ask |
|----------|--------------|------------|
| Intent | `engagement_priority_buckets` (Very High / High / Medium / Low) or `engagement_priority_buckets_rollup` (High+Very High / Medium / Low). See **Priority Buckets Reference**. | "Filter by intent? (e.g., Very High only, High + Very High, etc.)" |
| Milestone / funnel stage | `current_milestone_name` and/or `current_milestone_rollup`. See **Milestone Reference** for chronological order and rollup meaning. | "Filter by milestone? (e.g., Preparing Return only, or Client Review or Later rollup)" |
| Assigned / Unassigned | `assignment_status` (`assigned` / `unassigned`) in `fs_wip_detail_daily` | "Filter by assignment status? (e.g., unassigned only)" |
| Recent activity | Activity signals: reauth, doc upload, appointment booked/completed, chat messages, phone calls | "Filter by recent activity? (e.g., active in last 7 days)" |
| Start SKU | `start_sku` | "Filter by start SKU?" |
| FS entitlements | FS starts + FS upgrades combined | "Filter to FS entitlements?" |
| Offer qualified ($150) | **Primary:** `offer_eligible_flag = 1` from `fs_wip_detail_daily`. **Fallback:** FS entitlement AND NOT (returning + `prior_year_completed_sku_rollup = 'FS'`) | "Filter to $150 offer qualified?" |
| Prior year behavior | PY filing method fields | "Filter by prior year filing method?" |

Present each criterion with a brief explanation and let the user pick.

Once criteria are confirmed → proceed to [Step 3](#step-3--sizing).

---

### Step 3 — Sizing

Before pulling the full list, run a sizing query. **Always apply the latest engagement filter** (see above).

**Build the sizing query** using the table resolution order. Start with `<REDACTED_TABLE>` and join to other tables only if needed for specific fields.

**Always show TWO things:**

#### 1. Incremental filter funnel

For every cohort, show how each filter narrows the population step by step. This helps the user validate that each criterion is behaving as expected.

**Use a markdown table** so the output is easy to copy-paste into Slack or Google Docs:

| Filter | Count | % of Total |
|--------|------:|----------:|
| All WIP (latest eng) | 323,245 | 100.0% |
| + Offer eligible | 280,759 | 86.9% |
| + 0 docs uploaded | 102,727 | 31.8% |
| + Started on or before 3/23 | 91,942 | 28.4% |
| + Has reauth data & no reauth since 3/24 | 70,777 | 21.9% |

Build this by running a single query with conditional counts:

```sql
SELECT
    COUNT(DISTINCT w.engagement_id) AS total_wip_latest,
    COUNT(DISTINCT CASE WHEN <filter1> THEN w.engagement_id END) AS plus_filter1,
    COUNT(DISTINCT CASE WHEN <filter1> AND <filter2> THEN w.engagement_id END) AS plus_filter2
    -- ... stack each filter cumulatively
FROM ...
```

#### 2. Cohort summary with overlap

| Cohort | Count |
|--------|------:|
| Cohort 1 (Low Propensity) | 46,878 |
| Cohort 2 (Offer Qualified) | 70,777 |
| Overlap (in both) | 18,511 |
| **Union (deduplicated)** | **99,144** |

Ask the user: **"Does this sizing look right? Should we adjust any criteria before pulling?"**

- If adjustments needed → go back to Step 2 or 1.5
- If confirmed → proceed to [Step 4](#step-4--field-selection)

---

### Step 4 — Field Selection

**Always include these fields in every list pull (non-negotiable):**
- `engagement_id`
- `pseudonym_id`
- `auth_id`

Source these identity fields from:
- `<REDACTED_TABLE>` (columns: `auth_id`, `pid`, `eng_id`) — for FS-scoped lists
- `<REDACTED_TABLE>` — for lists broader than FS

Ask the user: **"What additional fields do you want included in the list?"**

Suggest common additions based on purpose:

| Purpose | Commonly requested fields |
|---------|--------------------------|
| CRM outreach | `current_milestone_name`, `current_milestone_rollup`, `tto_segment_rollup`, `recent_sku`, `start_sku`, `engagement_priority_buckets`, `engagement_priority_buckets_rollup`, `assignment_status`, channel preference, last contact date |
| WIP management | **`current_milestone_name`**, **`current_milestone_rollup`** (default for stage context), plus `engagement_priority_buckets`, `engagement_priority_buckets_rollup`, `assignment_status`, `recent_sku`, doc readiness, last activity date, appointment status, days since last activity |
| Offer qualified | Above + offer eligibility flag (FS entitlement AND NOT PY FS returning completer) |

Let the user pick from suggestions or specify custom fields. Map requested fields to the correct source table using the table resolution order.

Once fields are confirmed → proceed to [Step 5](#step-5--holdout-assignment).

---

### Step 5 — Holdout Assignment

Ask the user:

> **Do you need a holdout group?**
> - **Yes** → "What holdout percentage?" (default suggestion: 10%)
> - **No** → skip to [Step 6](#step-6--export)

If holdout is needed:

1. Add a column `assignment` with values `test` or `holdout`
2. Use deterministic random assignment seeded by `engagement_id` for reproducibility:

```python
import hashlib

def assign_group(engagement_id, holdout_pct=0.10, seed="list_pull"):
    hash_val = int(hashlib.md5(f"{seed}_{engagement_id}".encode()).hexdigest(), 16)
    return "holdout" if (hash_val % 10000) / 10000 < holdout_pct else "test"
```

3. Show the user the split:

```
Holdout Assignment
─────────────────────────────────
Total:    XXX,XXX
Test:     XXX,XXX  (XX.X%)
Holdout:  XX,XXX   (XX.X%)
─────────────────────────────────
```

4. Produce **three DataFrames** (all with identical columns plus `assignment`):
   - `df_all` — full population
   - `df_test` — test group only (`assignment == 'test'`)
   - `df_holdout` — holdout group only (`assignment == 'holdout'`)

Proceed to [Step 6](#step-6--export).

---

### Step 6 — Export

Ask the user:

> **Where should the CSV files be saved?**
> - Default: `~/Desktop/list_pulls/` (create directory if needed)
> - Or specify a custom path

Generate file names with a timestamp:

```
{purpose}_{YYYYMMDD_HHMMSS}_all.csv
{purpose}_{YYYYMMDD_HHMMSS}_test.csv
{purpose}_{YYYYMMDD_HHMMSS}_holdout.csv
```

Example: `crm_outreach_20260401_143022_all.csv`

**Export steps:**
1. Create the output directory if it doesn't exist
2. Write all three CSV files (or just the `_all` file if no holdout)
3. Print a summary:

```
List pull complete!
─────────────────────────────────
Purpose:    CRM outreach
Criteria:   WIP, high intent, TY25
Total rows: XXX,XXX
Holdout:    10% (XX,XXX rows)

Files saved:
  ~/Desktop/list_pulls/crm_outreach_20260401_143022_all.csv
  ~/Desktop/list_pulls/crm_outreach_20260401_143022_test.csv
  ~/Desktop/list_pulls/crm_outreach_20260401_143022_holdout.csv
─────────────────────────────────
```

---

### Step 7 — Share SQL

After the export is complete, **always show the user the final SQL query** used to pull the list. This lets them review the logic, rerun it independently, or adapt it for future pulls.

Format the SQL in a code block with a brief explanation:

> **Here's the SQL used for this list pull** — you can rerun it directly in Databricks or pydatalake to reproduce the results:

```sql
-- [paste the final SELECT query here, including all joins, filters, and dedup logic]
```

If the query was built in multiple parts (e.g., sizing CTE + final pull), show the **final combined query** that produces the exported data. Include any `ROW_NUMBER()` dedup windows, holdout assignment logic (if applicable), and all filter conditions so the SQL is self-contained and reproducible.

---

## Implementation Notes

- **Data Discovery MCP:** Use DDE to resolve unfamiliar tables, columns, and example queries before writing list-pull SQL; follow [Data Discovery MCP](#<REDACTED_GDOC_ID>). Keep DDE exploration out of the final exported CSV — it is for **design-time** validation only.
- **Always prefer pydatalake** for query execution. Only fall back to Databricks MCP if pydatalake is unavailable or explicitly requested by the user.
- Use the `pydatalake` skill for query execution setup and troubleshooting
- Sizing queries run BEFORE full data pulls to avoid unnecessary large queries
- Holdout assignment must be deterministic (hash-based) so re-runs produce the same split
- Always confirm criteria and sizing with the user before pulling full data
- Default tax year is always TY2025 unless user specifies otherwise
- WIP definition is **use-case dependent**:
  - **Outreach / CRM lists (default for this skill):** `wip_flag = 1 AND completed_flg = 0` — you don't want to email someone who already paid telling them to file. This matches FSM's definition (~320K).
  - **Analytical sizing / capacity planning:** `wip_flag = 1` alone — includes ~30K paid-but-still-working customers (~350K total). Use this when the question is about total outstanding work volume, not about who to contact.
  - Since this skill is primarily used for list pulls and outreach, **default to including `completed_flg = 0`** and only drop it if the user confirms the list is for analysis, not outreach.
