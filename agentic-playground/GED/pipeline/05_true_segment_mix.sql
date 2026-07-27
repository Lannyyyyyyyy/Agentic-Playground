-- True segment proportions across ALL eligible FS customers (TY2024+TY2025 filed).
-- Uses the SAME stratum CASE logic as 06_stratified_sample.sql so the population
-- weights align with the validation strata. Output feeds population-weighted accuracy.
WITH fs_both AS (
  SELECT p25.auth_id
  FROM <REDACTED_TABLE> p25
  JOIN <REDACTED_TABLE> p24
    ON p25.auth_id = p24.auth_id
  WHERE p25.tax_year = 2025 AND p25.completed_sku_rollup = 'FS' AND p25.completed_flag = 1
    AND p24.tax_year = 2024 AND p24.completed_sku_rollup = 'FS' AND p24.completed_flag = 1
),
t25 AS (
  SELECT auth_id, amount_total_income inc, amount_capital_gain cg,
         amount_self_employment_tax se, amount_total_credits cred, amount_amt amt
  FROM <REDACTED_TABLE>
  WHERE tax_year = 2025 AND auth_id IS NOT NULL
    AND amount_total_income BETWEEN 1 AND 10000000
    AND ABS(amount_total_tax) < 5000000
),
t24 AS (
  SELECT auth_id FROM <REDACTED_TABLE>
  WHERE tax_year = 2024 AND auth_id IS NOT NULL AND amount_total_tax IS NOT NULL
),
labeled AS (
  SELECT
    CASE
      WHEN t25.amt > 0 AND t25.amt < 5e6 THEN 'amt'
      WHEN t25.se  > 1000 THEN 'self_employed'
      WHEN t25.cg  > 5000 THEN 'capital_gains'
      WHEN t25.inc >= 250000 THEN 'high_income'
      WHEN t25.cred > 500 THEN 'has_credits'
      WHEN t25.inc < 75000 THEN 'low_income_simple'
      ELSE 'mid_income_simple'
    END AS stratum
  FROM fs_both f
  JOIN t25 ON f.auth_id = t25.auth_id
  JOIN t24 ON f.auth_id = t24.auth_id
)
SELECT stratum, COUNT(*) AS n
FROM labeled
GROUP BY stratum
ORDER BY n DESC
