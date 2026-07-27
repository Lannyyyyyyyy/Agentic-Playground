-- Stratified ~1,000 FS validation sample (TY2024 + TY2025, complete TaxML).
-- Over-samples HARD segments (gains, self-employment, high income, credits) so the
-- engine's weaknesses surface; a pure-random draw would be dominated by simple
-- wage+standard-deduction returns and hide edge-case failures.
--
-- Strategy: assign each eligible TY2025 FS customer to a stratum, then take up to
-- N per stratum via ROW_NUMBER (ordered by a hash for pseudo-randomness within cell).
WITH fs_both AS (
  SELECT p25.auth_id
  FROM <REDACTED_TABLE> p25
  JOIN <REDACTED_TABLE> p24
    ON p25.auth_id = p24.auth_id
  WHERE p25.tax_year = 2025 AND p25.completed_sku_rollup = 'FS' AND p25.completed_flag = 1
    AND p24.tax_year = 2024 AND p24.completed_sku_rollup = 'FS' AND p24.completed_flag = 1
),
t25 AS (
  SELECT auth_id, filing_status, amount_total_income inc,
         amount_total_tax tax, amount_capital_gain cg, amount_self_employment_tax se,
         amount_total_credits cred, amount_amt amt
  FROM <REDACTED_TABLE>
  WHERE tax_year = 2025 AND auth_id IS NOT NULL
    AND amount_total_income BETWEEN 1 AND 10000000
    AND ABS(amount_total_tax) < 5000000
),
-- require complete TY24 TaxML too (engine needs both years)
t24 AS (
  SELECT auth_id FROM <REDACTED_TABLE>
  WHERE tax_year = 2024 AND auth_id IS NOT NULL AND amount_total_tax IS NOT NULL
),
labeled AS (
  SELECT f.auth_id, t25.filing_status, t25.inc,
    CASE
      WHEN t25.amt > 0 AND t25.amt < 5e6 THEN 'amt'                      -- rarest: grab first
      WHEN t25.se  > 1000 THEN 'self_employed'
      WHEN t25.cg  > 5000 THEN 'capital_gains'
      WHEN t25.inc >= 250000 THEN 'high_income'
      WHEN t25.cred > 500 THEN 'has_credits'
      WHEN t25.inc < 75000 THEN 'low_income_simple'
      ELSE 'mid_income_simple'
    END AS stratum,
    ABS(HASH(f.auth_id)) % 1000000 AS h
  FROM fs_both f
  JOIN t25 ON f.auth_id = t25.auth_id
  JOIN t24 ON f.auth_id = t24.auth_id
),
ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY stratum ORDER BY h) AS rn
  FROM labeled
)
SELECT auth_id, stratum
FROM ranked
WHERE (stratum = 'amt'               AND rn <= 60)
   OR (stratum = 'self_employed'     AND rn <= 180)
   OR (stratum = 'capital_gains'     AND rn <= 180)
   OR (stratum = 'high_income'       AND rn <= 150)
   OR (stratum = 'has_credits'       AND rn <= 180)
   OR (stratum = 'mid_income_simple' AND rn <= 150)
   OR (stratum = 'low_income_simple' AND rn <= 100)
ORDER BY stratum, rn
