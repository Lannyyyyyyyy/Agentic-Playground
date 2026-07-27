SELECT CAST(contact_start_ts AS DATE) AS reporting_date, transferred_to_queue AS destination, COUNT(DISTINCT cc_id) AS n_cc
FROM <REDACTED_TABLE>
WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%' AND transferred_flg=1 AND customer_handle_flg=1
  AND CAST(contact_start_ts AS DATE) >= DATE'2025-11-15' AND CAST(contact_start_ts AS DATE) < current_date()
GROUP BY CAST(contact_start_ts AS DATE), transferred_to_queue
