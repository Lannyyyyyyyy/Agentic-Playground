WITH ml_raw AS (
  SELECT CAST(contact_start_ts AS DATE) AS reporting_date,
    CASE concierge_type WHEN 'FH Concierge' THEN 'FH' WHEN 'Orlando Concierge' THEN 'ORL' WHEN 'SD Concierge' THEN 'SD' ELSE 'OTHER' END AS site0,
    cc_id, customer_phone, offered_flg, customer_handle_flg, transferred_flg, transferred_to_queue, appointment_booked_ind, handle_seconds_dur
  FROM <REDACTED_TABLE>
  WHERE leg_direction='INBOUND' AND LOWER(concierge_type) LIKE '%concierge%'
    AND CAST(contact_start_ts AS DATE) >= DATE'2025-11-15' AND CAST(contact_start_ts AS DATE) < current_date()),
ml AS (SELECT r.*, s.site FROM ml_raw r LATERAL VIEW explode(array(site0,'Total')) s AS site),
ml_agg AS (SELECT reporting_date, site,
    COUNT(DISTINCT CASE WHEN offered_flg=1 AND customer_handle_flg=1 THEN customer_phone END) AS handled_phone,
    COUNT(DISTINCT CASE WHEN customer_handle_flg=1 THEN cc_id END) AS handled_cc,
    COUNT(DISTINCT CASE WHEN customer_handle_flg=1 AND transferred_flg=1 THEN cc_id END) AS transfer_cc,
    COUNT(DISTINCT CASE WHEN appointment_booked_ind=1 THEN customer_phone END) AS appt_phone,
    COUNT(DISTINCT CASE WHEN transferred_flg=1 AND transferred_to_queue LIKE '%conc_warmtransfer%' THEN customer_phone END) AS fswarm_phone
  FROM ml WHERE site IN ('FH','ORL','SD','Total') GROUP BY reporting_date, site),
aht_cc AS (SELECT reporting_date, site0, cc_id, MAX(handle_seconds_dur) AS cc_handle_sec FROM ml_raw WHERE offered_flg=1 AND customer_handle_flg=1 GROUP BY reporting_date, site0, cc_id),
aht AS (SELECT a.reporting_date, s.site, a.cc_handle_sec FROM aht_cc a LATERAL VIEW explode(array(site0,'Total')) s AS site),
aht_agg AS (SELECT reporting_date, site, SUM(cc_handle_sec) AS aht_sec_sum, COUNT(*) AS aht_cc_cnt FROM aht WHERE site IN ('FH','ORL','SD','Total') GROUP BY reporting_date, site),
sc_raw AS (SELECT reporting_date, CASE concierge_location WHEN 'Farmington Hills' THEN 'FH' WHEN 'Orlando' THEN 'ORL' WHEN 'San Diego' THEN 'SD' ELSE 'OTHER' END AS site0, metric_name, TRY_CAST(metric_value AS DOUBLE) AS v
  FROM <REDACTED_TABLE> WHERE year_part=2025 AND metric_type='actual' AND calculation_type='expert_daily' AND reporting_date >= DATE'2025-11-15' AND reporting_date < current_date()),
sc_exp AS (SELECT r.reporting_date, s.site, r.metric_name, r.v FROM sc_raw r LATERAL VIEW explode(array(site0,'Total')) s AS site),
sc_agg AS (SELECT reporting_date, site,
    SUM(CASE WHEN metric_name='sqs_numerator' THEN v END) AS sqs_num, SUM(CASE WHEN metric_name='sqs_denominator' THEN v END) AS sqs_den,
    SUM(CASE WHEN metric_name='sas_numerator' THEN v END) AS sas_num, SUM(CASE WHEN metric_name='sas_denominator' THEN v END) AS sas_den,
    SUM(CASE WHEN metric_name='concierge_comp_starts' THEN v END) AS comp_starts, SUM(CASE WHEN metric_name='handled_customers' THEN v END) AS sc_handled,
    SUM(CASE WHEN metric_name='franchise_completes' THEN v END) AS fr_completes
  FROM sc_exp WHERE site IN ('FH','ORL','SD','Total') GROUP BY reporting_date, site),
tgt AS (SELECT fcst_date AS reporting_date, 'Total' AS site, SUM(TRY_CAST(franchise_start AS DOUBLE)) AS tgt_fr_start, SUM(TRY_CAST(franchise_complete AS DOUBLE)) AS tgt_fr_complete
  FROM <REDACTED_TABLE> WHERE fcst_date >= DATE'2025-11-15' AND fcst_date < current_date() GROUP BY fcst_date)
SELECT COALESCE(m.reporting_date,a.reporting_date,s.reporting_date,t.reporting_date) AS reporting_date,
  COALESCE(m.site,a.site,s.site,t.site) AS site,
  m.handled_phone, m.handled_cc, m.transfer_cc, m.appt_phone, m.fswarm_phone, a.aht_sec_sum, a.aht_cc_cnt,
  s.sqs_num, s.sqs_den, s.sas_num, s.sas_den, s.comp_starts, s.sc_handled, s.fr_completes, t.tgt_fr_start, t.tgt_fr_complete
FROM ml_agg m
FULL OUTER JOIN aht_agg a ON m.reporting_date=a.reporting_date AND m.site=a.site
FULL OUTER JOIN sc_agg s ON COALESCE(m.reporting_date,a.reporting_date)=s.reporting_date AND COALESCE(m.site,a.site)=s.site
FULL OUTER JOIN tgt t ON COALESCE(m.reporting_date,a.reporting_date,s.reporting_date)=t.reporting_date AND COALESCE(m.site,a.site,s.site)=t.site
