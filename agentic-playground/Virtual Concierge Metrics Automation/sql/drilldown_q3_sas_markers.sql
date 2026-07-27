WITH conc_corpid AS (SELECT DISTINCT corp_id FROM <REDACTED_TABLE> WHERE current_row_ind='Y' AND access_rule IN ('CTG Concierge Agent Tier 1','CTG Alt Source Concierge Agent Tier 1','CTG Concierge Manager Manager')),
sas_base AS (SELECT DATE(cct.contact_start_ts) AS reporting_date, sas.open_ended_discovery_classification AS m_open_ended, sas.key_customer_info_classification AS m_key_info, sas.Emphasized_Value AS m_emph_value, sas.Clear_Next_Steps_Confirmed AS m_clear_next
  FROM <REDACTED_TABLE> sas
  INNER JOIN <REDACTED_TABLE> cct ON sas.Contact_id = cct.agent_source_key
  INNER JOIN conc_corpid el ON cct.agent_corp_id = el.corp_id
  WHERE sas.Sales_eligibility_flag='Eligible' AND DATE(cct.contact_start_ts) >= DATE'2025-11-15' AND DATE(cct.contact_start_ts) < current_date())
SELECT reporting_date, 'SAS' AS framework, marker, SUM(CASE WHEN val='1' THEN 1 ELSE 0 END) AS numer, COUNT(*) AS denom
FROM sas_base LATERAL VIEW stack(4,'open_ended_discovery',m_open_ended,'key_customer_info',m_key_info,'emphasized_value',m_emph_value,'clear_next_steps',m_clear_next) t AS marker, val
GROUP BY reporting_date, marker
