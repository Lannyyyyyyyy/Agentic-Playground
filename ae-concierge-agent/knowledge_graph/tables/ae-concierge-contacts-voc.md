---
type: table
status: current
last_updated: 2026-04-10
sourced_from: Slack #ae-data-team, #cpcs-vocsuite-help, #ics-data-analytics, #activate-experts
links:
  - "[[ae-concierge-master-lh]]"
  - "[[ae-concierge-mece]]"
---

# VOC — Voice of Customer for Concierge

Two distinct VOC data sources: (1) **call summaries** from GenAI contact driver pipeline, and (2) **tNPS survey** responses.

---

## Table 1: Call Summary / Contact Driver VOC

`<REDACTED_TABLE>`

GenAI-generated call summaries + OIT (One Intuit Taxonomy) contact driver classification. This is the **paragraph-level call summary** for each contact — what the customer called about, what happened during the call.

### Key Columns

| Column | Type | Notes |
|--------|------|-------|
| `contact_id` | STRING | Join to `agent_source_key` in `rpt_cct_interactions` (legacy) or `aws_connect_id` in master_lh. **Future:** `agent_source_key` on `<REDACTED_TABLE>` — see [[rpt-contacts-center]] |
| `tax_year` | INT | |
| `bu_name` | STRING | Filter to `'cg'` for Consumer Group |
| `contact_start_ts` | TIMESTAMP | |
| `agent_corp_id` | STRING | |
| `oit_node1_name` | STRING | Level 1 contact driver (broadest) |
| `oit_node2_name` | STRING | Level 2 contact driver |
| `oit_node3_name` | STRING | Level 3 contact driver (most specific) |

### How to Build the Contact Driver Path
```sql
CASE
  WHEN oit_node2_name IS NULL THEN oit_node1_name
  WHEN oit_node3_name IS NULL THEN oit_node1_name || '->' || oit_node2_name
  ELSE oit_node1_name || '->' || oit_node2_name || '->' || oit_node3_name
END AS oit_node_tree_path
```

### Filter for Concierge
```sql
WHERE bu_name = 'cg'
  AND TO_DATE(FROM_UTC_TIMESTAMP(contact_start_ts, 'America/Los_Angeles')) >= DATE('2025-11-15')
  -- Join to concierge contacts via contact_id
```

### Notes
- Not all contacts have a GenAI summary — coverage varies by day
- The `oit_classified_flg` indicates whether the OIT model successfully classified the contact
- VOC Suite dashboard: <REDACTED_INTERNAL_URL>
- Summary generation tool: <REDACTED_INTERNAL_URL>
- Source code: <REDACTED_INTERNAL_URL> (TABLE_MANIFEST.md has all tables)
<LINE REDACTED FOR PUBLIC CLONE>

### Also Available: Call/Chat Transcripts
| Table | Purpose |
|-------|---------|
| `<REDACTED_TABLE>` | Full call/chat transcripts with agent metrics |
<LINE REDACTED FOR PUBLIC CLONE>

---

## Table 2: tNPS Survey VOC

`<REDACTED_TABLE>`

Pre-joined concierge contact × tNPS survey table. Built by <REDACTED> <REDACTED>. Refreshes daily. Contains structured survey scores + open-ended verbatims.

**GitHub source:** `CS-service-analytics/activate-expert-data-team` → `Concierge/concierge_contact_survey_level_detail.sql`

## Grain

One row per concierge contact. Survey columns are populated when a tNPS survey response exists for that contact; NULL otherwise.

## Key Survey Columns

| Column | Type | Notes |
|--------|------|-------|
| `src_survey_submission_id` | STRING | Links back to survey DM |
| `tnps_answer_raw_desc` | STRING | Raw numeric tNPS score (0-10) |
| `recommend_np_segment_desc` | STRING | `Promoter` / `Passive` / `Detractor` |
| `recommend_np_detractors_ind` | INT | 1 if detractor |
| `recommend_np_neutral_ind` | INT | 1 if passive |
| `recommend_np_promoters_ind` | INT | 1 if promoter |
| `tnps_numerator_nbr` | DECIMAL | For tNPS calculation |
| `tnps_denominator_nbr` | DECIMAL | For tNPS calculation |
| `issue_resolution_score` | DECIMAL | Issue resolution metric |
| `issue_resolution_numerator_nbr` | DECIMAL | |
| `issue_resolution_denominator_nbr` | DECIMAL | |
| `tnps_verbatim_str` | STRING | Open-ended tNPS feedback text |
| `issue_resolution_verbatim_str` | STRING | Issue resolution feedback text |
| `friction_response` | STRING | QID54: factors influencing decision to move forward or not |
| `open_text_response` | STRING | QID62: additional feedback |
| `response_submitted_ind` | INT | Whether survey was actually submitted |
| `converted_confidence_score_nbr` | DECIMAL | Confidence score |
| `confidence_score_nbr` | DECIMAL | Raw confidence score |

## Concierge Survey ID

**Qualtrics survey ID:** `SV_0B1LnyoBoxKvpEG`

This is the filter that isolates concierge tNPS surveys from all other care surveys.

## Upstream Survey Sources

The table joins from two upstream sources:

| Source | Schema | Questions | Join Key |
|--------|--------|-----------|----------|
<LINE REDACTED FOR PUBLIC CLONE>
| `rpt_survey_performance` | `care_rpt` (or `<REDACTED_TABLE>`) | Q4-Q5: friction (QID54), additional feedback (QID62) | `src_survey_submission_id` |

**Why two tables:** Questions 1-3 fit the standard tNPS survey structure and go to `rpt_survey_submission_tnps`. Questions 4-5 (friction + open text) don't fit the standard structure and go to `rpt_survey_performance`.

## Join to Concierge Tables

```sql
-- Option 1: Use <REDACTED>'s pre-joined table directly
SELECT * FROM <REDACTED_TABLE>
WHERE response_submitted_ind = 1  -- only contacts with survey responses

-- Option 2: Join survey to master_lh manually
SELECT m.*, s.*
FROM <REDACTED_TABLE> m
JOIN <REDACTED_TABLE> s
  ON m.aws_connect_id = s.contact_id
  AND s.src_survey_id = 'SV_0B1LnyoBoxKvpEG'
```

## Use Cases for the Agent

| Question | How to Use VOC |
|----------|---------------|
| "What's concierge tNPS?" | Compute from `tnps_numerator_nbr / tnps_denominator_nbr` or use `recommend_np_segment_desc` |
| "Why are customers unhappy?" | Filter to detractors, read `tnps_verbatim_str` and `friction_response` |
| "What friction are customers reporting?" | Read `friction_response` (QID54) |
| "tNPS by concierge type" | Join to master_lh on contact, group by `concierge_type` |
| "Compare VOC for handoff vs no-handoff" | Join to MECE, split by `funnel_stage` |
| "Sentiment analysis on verbatims" | Extract themes from `tnps_verbatim_str` + `open_text_response` |

## Related VOC Work

**<REDACTED>'s No Action VOC:** Separate LLM-based transcript summarization pipeline for the "No Action" cohort. Not tNPS — uses call transcripts. Produces daily theme analysis posted as Blob Bot messages in #activate-experts.

## <REDACTED>'s LLM-Based VOC Analysis

<REDACTED> runs ad-hoc LLM-powered transcript analysis for concierge contacts. Example output (from 3/19 IVR Press 2 analysis):

| Section | What It Extracts |
|---------|-----------------|
| Filing Status Distribution | NOT_FILED / FILED_COMPLETE / FILED_PARTIAL / AMBIGUOUS |
| Inferred Booking Driver | FILING_HELP_NEEDED / POST_FILING_QUESTION / PRODUCT_OR_BILLING / LIFE_EVENT_COMPLEXITY / AGENT_INFLUENCED |
| IVR Accuracy | Whether customer's IVR selection matched their actual need |
| Top Themes (not-filed) | Themes with prevalence %, sample contact IDs, actionable implications |
| Top Themes (filed-complete) | Same structure for post-filing contacts |

This uses call transcripts (not the structured survey), analyzed by LLM. Results posted to #activate-experts Slack channel. The Blob Bot also posts daily "No Action VOC" theme summaries.

## Which VOC Table to Use

| Question | Use This Table |
|----------|---------------|
| "What are customers calling about?" | `<REDACTED_TABLE>` (OIT contact drivers) |
| "Show me call summaries" | `<REDACTED_TABLE>` or transcript tables |
| "What's concierge tNPS?" | `<REDACTED_TABLE>` |
| "Why are customers unhappy?" | Both — tNPS verbatims + contact driver themes |
| "Do a VOC deep dive on Press 2 customers" | <REDACTED>'s LLM approach on transcript data |
| "Contact driver breakdown" | `<REDACTED_TABLE>` with OIT node tree |

## Related Nodes
- [[ae-concierge-master-lh]] — contact data (join on `aws_connect_id` = `contact_id`)
- [[ae-concierge-mece]] — funnel stage (for VOC by funnel stage analysis)
