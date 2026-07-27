-- Enrich the validation cohort with QBI + long-term-gain fields from the richer
-- src_taxml_by_taxyear table (these are NOT in the curated agg_taxml_ytd).
--
-- Join logic:
--   1. Get the cohort's selected uuids from agg_taxml_ytd (one doc per auth_id/year).
--   2. From src_taxml_by_taxyear, keep only those uuids, deduped to the LATEST
--      version per uuid (most recent save = closest to filed state).
--   3. Return auth_id + tax_year + the extra fields, keyed for join back to our pull.
--
-- __AUTH_IDS__ is replaced at runtime with the cohort auth_id list.
WITH cohort_docs AS (
  SELECT auth_id, tax_year, uuid
  FROM <REDACTED_TABLE>
  WHERE tax_year IN (2024, 2025)
    AND auth_id IN (__AUTH_IDS__)
),
src_ranked AS (
  SELECT s.uuid, s.tax_year,
         s.sche1ws_qbi_allowable,
         s.sche1ws_qbi_deductions,
         s.fschd_net_lt_gain,
         ROW_NUMBER() OVER (PARTITION BY s.uuid ORDER BY s.version DESC) AS rn
  FROM <REDACTED_TABLE> s
  JOIN cohort_docs c ON s.uuid = c.uuid AND s.tax_year = c.tax_year
),
src_one AS (
  SELECT uuid, tax_year, sche1ws_qbi_allowable, sche1ws_qbi_deductions, fschd_net_lt_gain
  FROM src_ranked WHERE rn = 1
)
SELECT c.auth_id, c.tax_year,
       o.sche1ws_qbi_allowable  AS qbi_deduction,
       o.fschd_net_lt_gain      AS net_lt_gain
FROM cohort_docs c
JOIN src_one o ON c.uuid = o.uuid AND c.tax_year = o.tax_year
ORDER BY c.auth_id, c.tax_year
