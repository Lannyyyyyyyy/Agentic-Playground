WITH ch AS (
  SELECT DISTINCT CAST(contact_start_ts AS DATE) AS dt, customer_phone
  FROM <REDACTED_TABLE>
  WHERE CAST(contact_start_ts AS DATE) >= DATE '2025-11-15' AND CAST(contact_start_ts AS DATE) < current_date()
    AND offered_flg=1 AND customer_handle_flg=1 AND leg_direction='INBOUND'
    AND (leg_queue='<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')
    AND concierge_type IN ('SD Concierge','FH Concierge','Orlando Concierge','Promoted Concierge')
)
SELECT CAST(m.contact_start_ts AS DATE) AS reporting_date,
  COUNT(DISTINCT CASE WHEN m.detailed_start_status IN ('not started in TY25','not started before contact')
     AND m.funnel_stage IN ('appt sched','fs warm transfer','diwm warm transfer','pyr warm transfer','biztax warm transfer')
     THEN m.funnel_customer_phone END) AS handoff_num,
  COUNT(DISTINCT CASE WHEN m.detailed_start_status IN ('not started in TY25','not started before contact')
     THEN m.funnel_customer_phone END) AS handoff_den
FROM <REDACTED_TABLE> m
INNER JOIN ch c ON CAST(m.contact_start_ts AS DATE)=c.dt AND m.funnel_customer_phone=c.customer_phone
WHERE CAST(m.contact_start_ts AS DATE) >= DATE '2025-11-15' AND CAST(m.contact_start_ts AS DATE) < current_date()
GROUP BY CAST(m.contact_start_ts AS DATE)
