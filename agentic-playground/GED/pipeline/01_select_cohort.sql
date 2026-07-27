-- Select a diverse cohort of Full Service customers (TY2024 + TY2025) for YoY insights.
-- Picks distinct archetypes (new dependent, marriage, income bump, switched-to-itemizing,
-- self-employment change, capital gains) with realistic magnitudes. No customer IDs hardcoded.
--
-- Output: pseudonymous auth_id + high-level signals (for cohort review before pulling detail).
-- Tune the income band / swing thresholds for your population.
WITH fs_both AS (
  SELECT p25.auth_id
  FROM <REDACTED_TABLE> p25
  JOIN <REDACTED_TABLE> p24
    ON p25.auth_id = p24.auth_id
  WHERE p25.tax_year = 2025 AND p25.completed_sku_rollup = 'FS' AND p25.completed_flag = 1
    AND p24.tax_year = 2024 AND p24.completed_sku_rollup = 'FS' AND p24.completed_flag = 1
),
y25 AS (
  SELECT auth_id, filing_status fs25, num_dependents dep25,
         amount_total_income inc25, amount_taxable_income ti25,
         amount_total_tax tax25, amount_refund r25, amount_total_credits cred25,
         amount_capital_gain cg25, amount_self_employment_tax se25, num_scha scha25
  FROM <REDACTED_TABLE>
  WHERE tax_year = 2025 AND auth_id IS NOT NULL
    AND amount_total_income BETWEEN 40000 AND 400000
    AND ABS(amount_total_tax) < 400000 AND ABS(amount_refund) < 200000
    AND ABS(COALESCE(amount_estimated_tax,0)) < 5000          -- exclude big estimated-payment filers
),
y24 AS (
  SELECT auth_id, filing_status fs24, num_dependents dep24,
         amount_total_income inc24, amount_taxable_income ti24,
         amount_total_tax tax24, amount_refund r24, amount_total_credits cred24,
         amount_capital_gain cg24, amount_self_employment_tax se24, num_scha scha24
  FROM <REDACTED_TABLE>
  WHERE tax_year = 2024 AND auth_id IS NOT NULL
    AND amount_total_income BETWEEN 40000 AND 400000
    AND ABS(amount_total_tax) < 400000 AND ABS(amount_refund) < 200000
    AND ABS(COALESCE(amount_estimated_tax,0)) < 5000
),
j AS (
  SELECT f.auth_id, fs24, fs25, dep24, dep25, inc24, inc25, tax24, tax25, r24, r25,
         COALESCE(cg24,0) cg24, COALESCE(cg25,0) cg25, COALESCE(se24,0) se24, COALESCE(se25,0) se25,
         COALESCE(scha24,0) scha24, COALESCE(scha25,0) scha25,
         (r25 - r24) AS d_refund, (inc25 - inc24) AS d_inc
  FROM fs_both f
  JOIN y25 ON f.auth_id = y25.auth_id
  JOIN y24 ON f.auth_id = y24.auth_id
  WHERE inc25 BETWEEN inc24 * 0.6 AND inc24 * 1.8        -- believable YoY income move
    AND ABS(r25 - r24) BETWEEN 500 AND 25000              -- meaningful but not wild
),
scored AS (
  SELECT *,
    CASE
      WHEN dep25 > dep24 THEN 'A_new_dependent'
      WHEN fs24 = 'Single' AND fs25 = 'MarriedFilingJointly' THEN 'B_got_married'
      WHEN scha24 = 0 AND scha25 > 0 THEN 'C_switched_to_itemizing'
      WHEN d_inc >= 15000 AND inc25 BETWEEN 100000 AND 250000 THEN 'D_income_bump_bracket'
      WHEN se25 > 1000 AND ABS(se25 - se24) >= 1000 THEN 'E_self_employment_change'
      WHEN cg25 > 2000 AND inc25 > 150000 THEN 'F_capital_gains_higher_earner'
      ELSE 'Z_other'
    END AS archetype
  FROM j
),
ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY archetype ORDER BY ABS(d_refund) DESC) rn
  FROM scored WHERE archetype <> 'Z_other'
)
SELECT auth_id, archetype, fs24, fs25, dep24, dep25, inc24, inc25, tax24, tax25, r24, r25
FROM ranked WHERE rn = 1
ORDER BY archetype
LIMIT 6
