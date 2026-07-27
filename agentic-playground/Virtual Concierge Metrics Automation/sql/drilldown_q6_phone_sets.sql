SELECT CAST(contact_start_ts AS DATE) AS reporting_date,
  CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END AS site,
  customer_phone
FROM <REDACTED_TABLE>
WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%'
  AND offered_flg=1 AND customer_handle_flg=1
  AND CAST(contact_start_ts AS DATE) >= DATE'2025-11-15'
  AND CAST(contact_start_ts AS DATE) <  current_date()
  AND concierge_type IN ('FH Concierge','Orlando Concierge','SD Concierge')
GROUP BY CAST(contact_start_ts AS DATE),
  CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END,
  customer_phone
