-- Exact distinct Customers Handled per preset window per site (FH/ORL/SD + Total).
-- Solves the cross-day repeat-caller double-count: COUNT(DISTINCT customer_phone) over the
-- whole window, NOT a sum of daily distincts. Windows are anchored to yesterday (< current_date()).
-- 'YTD' = calendar floor (Jan 1); 'TYTD' = full season floor 2025-11-15 (matches day_min).
WITH base AS (
  SELECT CAST(contact_start_ts AS DATE) AS d,
    CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END AS site0,
    customer_phone
  FROM <REDACTED_TABLE>
  WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%'
    AND offered_flg=1 AND customer_handle_flg=1
    AND CAST(contact_start_ts AS DATE) >= DATE'2025-11-15'
    AND CAST(contact_start_ts AS DATE) <  current_date()
),
exp AS (SELECT b.d, s.site, b.customer_phone FROM base b LATERAL VIEW explode(array(site0,'Total')) s AS site WHERE s.site IN ('FH','ORL','SD','Total')),
-- preset date floors, all relative to yesterday (= current_date()-1)
bounds AS (
  SELECT 'Yesterday'    AS preset, date_add(current_date(), -1) AS lo UNION ALL
  SELECT 'Last 7 Days',  date_add(current_date(), -7)  UNION ALL
  SELECT 'Last 30 Days', date_add(current_date(), -30) UNION ALL
  SELECT 'MTD',          trunc(date_add(current_date(), -1), 'MM') UNION ALL
  SELECT 'YTD',          DATE'2026-01-01' UNION ALL
  SELECT 'TYTD',         DATE'2025-11-15'
)
SELECT bo.preset, e.site, COUNT(DISTINCT e.customer_phone) AS handled_distinct
FROM exp e JOIN bounds bo ON e.d >= bo.lo
GROUP BY bo.preset, e.site
