/* ================================================================
   CAMPAIGN KPI ATTRIBUTION LOGIC

   OVERVIEW
   This model measures outcomes attributable to outbound phone campaigns.
   Attribution is deterministic and single-credit.
   All outbound call sources (manual + CAS automated dialer) are unified into a single call-touch layer before attribution.

   ELIGIBLE OUTBOUND CALL (CORE DEFINITION)
   • Model uses ATTEMPT-based eligibility (not answered-only).
   • Manual calls (CCT):
       - offered_flg = 1
   • CAS (Connect & Sell) calls (Salesforce Task):
       - type = 'CAS Attempt'
       - If a later 'CAS Conversation' exists for the same lead,
         that attempt is marked as answered.
   • A call-touch is eligible for a campaign if:
       - call_ts >= campaign_start_ts
          --campaign_start_ts will by definition be the createddate except for November Turnaway and <REDACTED_CAMPAIGN> where it will be startdate since the audiences were worked prior to the createddate as recorded in SF
       - AND (campaign_end_ts IS NULL OR call_ts <= campaign_end_ts)

   CALL ATTRIBUTION (UNIFIED ACROSS MANUAL + CAS)
   • All call-touch events (manual + CAS) are combined into one table.
   • Each call-touch is attributed to exactly ONE campaign (single-touch).
   • If multiple campaigns are eligible, the call is credited to the most recent campaign_start_ts.
   • For CAS, attribution is lead_id-based.
   • For manual CCT, attribution is phone-based.
   • Driver = the call-touch that wins last-touch attribution.
   • Campaign totals represent the union of manual + CAS without duplication.
   • Campaign x call_source splits show which source drove the KPI, but totals remain single-credit and reconciled.
   • CAS Conversation rows are paired to the most recent CAS Attempt for the same lead.
   • If no prior attempt exists due to logging order inversion, we pair to the nearest attempt within 1 hour after the conversation. If later than 1 hour, it is not paired.
   • This resolves ~99% of sequencing mismatches while preserving deterministic attribution.

   APPOINTMENT ATTRIBUTION
   • Appointments are counted ONLY if created AFTER an eligible outbound call-touch.
   • Attribution uses last-touch logic:
       - appointment is credited to the campaign of the most recent
         eligible call where call_ts <= appt_created_ts.
   • No fallback to campaign assignment (call-touch required).

   FULL SERVICE WARM TRANSFER ATTRIBUTION
   • Warm transfers come from ae_concierge_master_lh and are outbound concierge call events.
   • Warm transfer itself is treated as the call-touch event.
   • Eligible if:
       - warm_transfer_ts >= campaign_start_ts
       - AND (campaign_end_ts IS NULL OR warm_transfer_ts <= campaign_end_ts)
   • Single-touch campaign attribution applies.
   • Warm transfers are reported at campaign level (not split by call_source).

   START & COMPLETE ATTRIBUTION (PAM)
   • Starts and completes are attributed independently.
   • An event is counted ONLY if it occurs AFTER an eligible outbound call-touch.
   • Attribution uses last-touch logic:
       - event credited to campaign of most recent eligible call
         where call_ts <= event_ts.
   • No fallback to campaign assignment (call-touch required).
   • A customer can be attributed as a complete but not a start
     (e.g., start occurred before campaign assignment but complete
     occurred after eligible outbound call-touch).

   FULL SERVICE (FS) METRICS
   • FS Starts: start_sku_rollup = 'FS'
   • FS Completes: completed_sku_rollup = 'FS'
   • FS metrics are subsets of total starts/completes.

   IMPORTANT NOTES / KNOWN LIMITATIONS
   • All metrics are single-credit and deterministic.
   • Leads, appointments, warm transfers, and auth_id-based events use distinct counts.
   • Phone is the linking key between leads, calls, warm transfers, and PAM events.

   ================================================================ */

DROP TABLE IF EXISTS <REDACTED_TABLE>;
CREATE TABLE <REDACTED_TABLE> as 

with
agents AS (
  SELECT DISTINCT
      corp_id,
      initcap(trim(element_at(split(agent_name, ','), 2)) || ' ' || trim(element_at(split(agent_name, ','), 1))) AS concierge_name,
      access_rule,
      CASE
        WHEN access_rule = 'CTG Alt Source Concierge Agent Tier 1' THEN 'SD Concierge'
        WHEN access_rule = 'CTG Concierge Agent Tier 1' THEN 'FH Concierge'
        ELSE access_rule
      END AS concierge_type
  FROM <REDACTED_TABLE>
  WHERE current_row_ind = 'Y'
    AND lower(access_rule) LIKE '%concierge%'
    AND lower(access_rule) LIKE '%ctg%'
),

-- CCT interactions (manual dialing)
cct AS (
  SELECT 
      tax_year,
      universal_id,
      agent_source_key AS aws_connect_id,
      cc_id,
      engagement_id,
      agent_corp_id,
      ag.concierge_name,
      ag.concierge_type,
      leg_queue,
      leg_direction,
      dnis AS intuit_phone, 
      ani AS customer_phone, 
      initiated_type,
      DATE(dt) AS dt,
      contact_start_ts,
      offered_flg,
      customer_handle_flg,
      agent_handle_flg,
      transferred_flg,
      transferred_to_queue,
      voicemail_flg,
      handle_seconds_dur,
      hold_seconds_dur,
      talk_seconds_dur,
      queue_seconds_dur,
      acw_seconds_dur
  FROM <REDACTED_TABLE> c
  LEFT JOIN agents ag ON c.agent_corp_id = ag.corp_id
  WHERE tax_year IN ('2025')
    AND c.initiated_type IN ('OUTBOUND PHONE','OUTBOUND VOICE')
    AND ag.concierge_type IS NOT NULL
),

-- Leads (lead x campaign assignment grain)
leads AS (
  SELECT       
      l.id                                   AS lead_id,
      DATE(l.createddate)                    AS lead_created_date,
      u.federationidentifier                 AS concierge_corp_id,
      l.status                               AS lead_status,
      l.leadsource,
      l.rating,
      l.disqualified_reason__c,
      l.preferred_communication_channel__c,
      l.filing_preferences__c,
      l.prior_year_tax_prep_method__c,
      l.description,
      l.campaign_ids__c,
<LINE REDACTED FOR PUBLIC CLONE>
      lcm.c_name,
      lcm.cm_id,
      lcm.cm_cdate,  --date the customer was assigned to the campaign
      lcm.startdate,
      lcm.enddate
  FROM <REDACTED_TABLE> l
  LEFT JOIN (
      SELECT
        l.id AS l_id,
        cm.id AS cm_id,
        cm.createddate AS cm_cdate,
        c.name AS c_name,
        c.startdate AS startdate,
        c.enddate AS enddate
      FROM <REDACTED_TABLE> l 
      LEFT JOIN <REDACTED_TABLE> cm ON l.id = cm.leadid
      LEFT JOIN <REDACTED_TABLE> c ON cm.campaignid = c.id 
        AND lower(c.channel__c) = 'list'
  ) lcm ON l.id = lcm.l_id
  LEFT JOIN <REDACTED_TABLE> u ON l.createdbyid = u.id
),

appts AS (
  SELECT
      lead_id                                AS appt_lead_id,
      appointment_id,
      created_at                             AS appt_created_date,
      current_schedule_ts                    AS appt_scheduled_date,
      booking_type,
      customer_auth_type,
      appt_location,
      appointment_handled_ind,
      appointment_missed_ind,
      appointment_future_ind,
      no_expert_action_ind,
      appointment_outcome,
      expert_auth_id,
      correct_customer_auth_id               AS customer_auth_id,
      appointment_rescheduled_ind
  FROM <REDACTED_TABLE>
  WHERE lead_id IS NOT NULL
    AND appointment_id IS NOT NULL
),

auth_mapping AS (
  SELECT DISTINCT
    accountid as auth_id,
    phonenumbers.primaryphonenumber as ani
  FROM <REDACTED_TABLE>
   where 1=1
        -- and profileStatus != 'INACTIVE' -- filter out inactive accounts (GDPR Deleted, Flagged as Fraud, Locked, etc.)
        and phonenumbers is not null
        and (productlastaccesseddate.turbotaxonline is not null
            or productlastaccesseddate.turbotaxdesktop is not null)
        and lastAccessedDate >= current_date() - INTERVAL 2 YEARS
),

pam AS (
  SELECT DISTINCT
      auth_id,
      pseudonym_id,
      start_sku_rollup,
      completed_sku_rollup,
      completed_flag,
      tto_segment_rollup,
      first_start_date     AS pam_start_date,
      first_completed_date AS pam_complete_date
  FROM <REDACTED_TABLE>
  WHERE tax_year IN ('2025')
),

-- Warm transfers (standalone call-touch source)
fs_warm_transfers_raw AS (
  SELECT DISTINCT
    to_timestamp(contact_start_ts) AS warm_transfer_ts,
    customer_phone                 AS phone
  FROM <REDACTED_TABLE>
  WHERE lower(concierge_type) LIKE '%concierge%'
    AND contact_start_ts >= '2025-11-15'
    AND transferred_flg = 1
    AND (
         leg_queue = '<REDACTED_QUEUE>'
      OR leg_queue = '<REDACTED_QUEUE>'
      OR leg_queue LIKE '<REDACTED_QUEUE>%'
    )
    AND transferred_to_queue IN (
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>'
    )
    AND agent_routing_profile IN (
      '<REDACTED_QUEUE>',
      '<REDACTED_QUEUE>'
    )
    AND handle_seconds_dur > 60
    AND leg_direction = 'OUTBOUND'
),

-- Canonical campaign membership
lead_campaign AS (
  SELECT
    l.lead_id,
    l.c_name AS campaign_name,
    l.sf_lead_cust_phone AS phone,
    --FOR <REDACTED_CAMPAIGN> and November TTO Turnaway, we need to use the campaign start date since the createddate was an after the fact backfill as these leads were already handled prior to being assigned to the campaign
    case when l.c_name IN ('<REDACTED_CAMPAIGN>', 'November TTO Turnaway') then to_timestamp(l.startdate) else to_timestamp(l.cm_cdate) END AS campaign_start_ts, --min date that we will use for call attribution for the lead 
    to_timestamp(l.enddate)   AS campaign_end_ts
  FROM leads l
  WHERE l.lead_id IS NOT NULL
    AND l.c_name IS NOT NULL
    AND l.sf_lead_cust_phone IS NOT NULL
    AND l.cm_cdate IS NOT NULL
),

lead_counts AS (
  SELECT
    campaign_name,
    COUNT(DISTINCT lead_id) AS lead_count
  FROM lead_campaign
  GROUP BY campaign_name
),

-- ============================================================
-- 1) UNIFIED CALL-TOUCH LAYER (manual + CAS)
-- ============================================================

-- Manual call-touch = CCT outbound attempts
calls_touch_manual AS (
  SELECT
    NULL AS lead_id,
    customer_phone AS phone,
    to_timestamp(contact_start_ts) AS call_ts,
    customer_handle_flg,
    'manual' AS call_source,
    CONCAT(customer_phone, '|', CAST(to_timestamp(contact_start_ts) AS STRING)) AS call_event_id
  FROM cct
  WHERE offered_flg = 1
    AND customer_phone IS NOT NULL
    AND contact_start_ts IS NOT NULL
),

-- CAS events from Salesforce task
cas_events_raw AS (
  SELECT
    t.id AS task_id,
    t.whoid AS lead_id,
    t.type AS task_type,
    to_timestamp(t.createddate) AS event_ts
  FROM <REDACTED_TABLE> t
  WHERE t.whoid IS NOT NULL
    AND t.type IN ('CAS Attempt','CAS Conversation')
    AND t.createddate IS NOT NULL
),

-- Attach phone from leads (required)
cas_events AS (
  SELECT
    r.task_id,
    r.lead_id,
    l.sf_lead_cust_phone AS phone,
    r.task_type,
    r.event_ts
  FROM cas_events_raw r
  JOIN leads l
    ON r.lead_id = l.lead_id
  WHERE l.sf_lead_cust_phone IS NOT NULL
),

cas_attempts AS (
  SELECT
    task_id AS cas_attempt_id,
    lead_id,
    phone,
    event_ts AS call_ts
  FROM cas_events
  WHERE task_type = 'CAS Attempt'
),

cas_conversations AS (
  SELECT
    task_id AS cas_conversation_id,
    lead_id,
    phone,
    event_ts AS conversation_ts
  FROM cas_events
  WHERE task_type = 'CAS Conversation'
),

-- ------------------------------------------------------------
-- CAS Conversation -> Attempt pairing (two-pass)
-- Pass 1: most recent attempt BEFORE/AT conversation_ts
-- Pass 2: if none, earliest attempt AFTER conversation_ts within 1 hour
-- ------------------------------------------------------------

cas_pair_prior_candidates AS (
  SELECT
    c.cas_conversation_id,
    a.cas_attempt_id,
    ROW_NUMBER() OVER (
      PARTITION BY c.cas_conversation_id
      ORDER BY a.call_ts DESC, a.cas_attempt_id
    ) AS rn
  FROM cas_conversations c
  JOIN cas_attempts a
    ON c.lead_id = a.lead_id
   AND a.call_ts <= c.conversation_ts
),

cas_pair_prior AS (
  SELECT cas_conversation_id, cas_attempt_id
  FROM cas_pair_prior_candidates
  WHERE rn = 1
),

cas_pair_after_candidates AS (
  SELECT
    c.cas_conversation_id,
    a.cas_attempt_id,
    ROW_NUMBER() OVER (
      PARTITION BY c.cas_conversation_id
      ORDER BY a.call_ts ASC, a.cas_attempt_id
    ) AS rn
  FROM cas_conversations c
  JOIN cas_attempts a
    ON c.lead_id = a.lead_id
   AND a.call_ts > c.conversation_ts
   AND a.call_ts <= c.conversation_ts + INTERVAL 1 HOURS
),

cas_pair_after AS (
  SELECT cas_conversation_id, cas_attempt_id
  FROM cas_pair_after_candidates
  WHERE rn = 1
),

cas_pairs AS (
  -- Use prior attempt if available, else fallback to after-window attempt
  SELECT * FROM cas_pair_prior
  UNION ALL
  SELECT a.*
  FROM cas_pair_after a
  LEFT JOIN cas_pair_prior p
    ON a.cas_conversation_id = p.cas_conversation_id
  WHERE p.cas_conversation_id IS NULL
),

-- CAS call-touch = attempts only; answered flag if paired conversation exists
calls_touch_cas AS (
  SELECT
    a.lead_id,
    a.phone,
    a.call_ts,
    CASE WHEN p.cas_attempt_id IS NOT NULL THEN 1 ELSE 0 END AS customer_handle_flg,
    'cas' AS call_source,
    a.cas_attempt_id AS call_event_id
  FROM cas_attempts a
  LEFT JOIN cas_pairs p
    ON a.cas_attempt_id = p.cas_attempt_id
),

-- Unified call-touch
calls_touch_all AS (
  SELECT * FROM calls_touch_manual
  UNION ALL
  SELECT * FROM calls_touch_cas
),

-- ============================================================
-- 2) UNIFIED CALL -> CAMPAIGN ATTRIBUTION (single-touch)
--    IMPORTANT: CAS should attribute by lead_id membership when present
-- ============================================================

-- Candidate attribution for CAS (lead_id-based; prevents cross-lead contamination on shared phones)
call_campaign_candidates_cas AS (
  SELECT
    lc.campaign_name,
    lc.lead_id,
    c.phone,
    c.call_ts,
    c.customer_handle_flg,
    c.call_source,
    c.call_event_id,
    ROW_NUMBER() OVER (
      PARTITION BY c.call_event_id
      ORDER BY lc.campaign_start_ts DESC,
               COALESCE(lc.campaign_end_ts, to_timestamp('2999-12-31T00:00:00.000-08:00')) ASC,
               lc.campaign_name
    ) AS rn
  FROM calls_touch_all c
  JOIN lead_campaign lc
    ON c.lead_id IS NOT NULL
   AND c.lead_id = lc.lead_id
   AND c.call_ts >= lc.campaign_start_ts
   AND (lc.campaign_end_ts IS NULL OR c.call_ts <= lc.campaign_end_ts)
  WHERE c.call_source = 'cas'
),

-- Candidate attribution for MANUAL (phone-based)
call_campaign_candidates_manual AS (
  SELECT
    lc.campaign_name,
    lc.lead_id,
    c.phone,
    c.call_ts,
    c.customer_handle_flg,
    c.call_source,
    c.call_event_id,
    ROW_NUMBER() OVER (
      PARTITION BY c.call_event_id
      ORDER BY lc.campaign_start_ts DESC,
               COALESCE(lc.campaign_end_ts, to_timestamp('2999-12-31T00:00:00.000-08:00')) ASC,
               lc.campaign_name
    ) AS rn
  FROM calls_touch_all c
  JOIN lead_campaign lc
    ON c.call_source = 'manual'
   AND c.phone = lc.phone
   AND c.call_ts >= lc.campaign_start_ts
   AND (lc.campaign_end_ts IS NULL OR c.call_ts <= lc.campaign_end_ts)
),

calls_attributed AS (
  SELECT
    campaign_name,
    lead_id,
    phone,
    call_ts,
    customer_handle_flg,
    call_source,
    call_event_id
  FROM call_campaign_candidates_cas
  WHERE rn = 1
  UNION ALL
  SELECT
    campaign_name,
    lead_id,
    phone,
    call_ts,
    customer_handle_flg,
    call_source,
    call_event_id
  FROM call_campaign_candidates_manual
  WHERE rn = 1
),

first_call_per_lead AS (
  SELECT
    campaign_name,
    call_source,
    lead_id,
    MIN(call_ts) AS first_call_ts
  FROM calls_attributed
  GROUP BY campaign_name, call_source, lead_id
),   

-- ============================================================
-- 4) APPOINTMENTS (call-touch required; last-touch campaign + source)
-- ============================================================

appts_base AS (
  SELECT DISTINCT
    a.appt_lead_id,
    a.appointment_id,
    to_timestamp(a.appt_created_date)    AS appt_created_ts,
    to_timestamp(a.appt_scheduled_date)  AS appt_scheduled_ts,
    a.booking_type,                      
    a.customer_auth_type,
    a.appt_location,
    a.appointment_outcome,
    a.appointment_handled_ind,
    a.appointment_missed_ind,
    a.appointment_future_ind,
    a.no_expert_action_ind,
    a.appointment_rescheduled_ind
  FROM appts a
  WHERE a.appt_created_date IS NOT NULL
),

appts_with_phone AS (
  SELECT
    ab.*,
    l.sf_lead_cust_phone AS phone
  FROM appts_base ab
  JOIN leads l
    ON ab.appt_lead_id = l.lead_id
  WHERE l.sf_lead_cust_phone IS NOT NULL
),

appt_touch_lead_candidates AS (
  SELECT
    awp.appointment_id,
    awp.appt_lead_id,
    awp.phone,
    awp.appt_created_ts,
    awp.booking_type,       
    awp.appt_location,  
    awp.customer_auth_type, 
    awp.appointment_outcome,    
    ca.campaign_name,
    ca.call_source,
    ca.call_ts,
    awp.appointment_handled_ind,
    awp.appointment_missed_ind,
    awp.appointment_future_ind,
    awp.no_expert_action_ind,
    awp.appointment_rescheduled_ind,
    ROW_NUMBER() OVER (
      PARTITION BY awp.appointment_id
      ORDER BY ca.call_ts DESC, ca.campaign_name
    ) AS rn
  FROM appts_with_phone awp
  JOIN calls_attributed ca
    ON awp.appt_lead_id = ca.lead_id
   AND awp.phone = ca.phone
   AND ca.call_ts <= awp.appt_created_ts
),

appts_attributed_lead AS (
  SELECT *
  FROM appt_touch_lead_candidates
  WHERE rn = 1
),

appt_touch_phone_candidates AS (
  SELECT
    awp.appointment_id,
    awp.appt_lead_id,
    awp.phone,
    awp.appt_created_ts,
    awp.booking_type,       
    awp.appt_location,  
    awp.customer_auth_type,
    awp.appointment_outcome,  
    ca.campaign_name,
    ca.call_source,
    ca.call_ts,
    awp.appointment_handled_ind,
    awp.appointment_missed_ind,
    awp.appointment_future_ind,
    awp.no_expert_action_ind,
    awp.appointment_rescheduled_ind,
    ROW_NUMBER() OVER (
      PARTITION BY awp.appointment_id
      ORDER BY ca.call_ts DESC, ca.campaign_name
    ) AS rn
  FROM appts_with_phone awp
  JOIN calls_attributed ca
    ON awp.phone = ca.phone
   AND ca.call_ts <= awp.appt_created_ts
),

appts_attributed_phone AS (
  SELECT *
  FROM appt_touch_phone_candidates
  WHERE rn = 1
),

appts_attributed AS (
  SELECT * FROM appt_touch_lead_candidates WHERE rn = 1
  UNION ALL
  SELECT p.* FROM appt_touch_phone_candidates p
  LEFT JOIN (SELECT appointment_id FROM appt_touch_lead_candidates WHERE rn = 1) l
    ON p.appointment_id = l.appointment_id
  WHERE l.appointment_id IS NULL
),

-- ============================================================
-- 5) STARTS / COMPLETES (PAM) (call-touch required; last-touch campaign + source)
-- ============================================================

auth_map_dedup AS (
  SELECT DISTINCT
    auth_id,
    ani AS phone
  FROM auth_mapping
  WHERE auth_id IS NOT NULL
    AND ani IS NOT NULL
),

pam_events AS (
  SELECT
    p.auth_id,
    to_timestamp(p.pam_start_date)    AS start_ts,
    to_timestamp(p.pam_complete_date) AS complete_ts,
    p.start_sku_rollup,
    p.completed_sku_rollup,
    CASE WHEN p.start_sku_rollup = 'FS' THEN 1 ELSE 0 END AS fs_start_flag,
    CASE WHEN p.completed_sku_rollup = 'FS' THEN 1 ELSE 0 END AS fs_complete_flag
  FROM pam p
  WHERE p.auth_id IS NOT NULL
),

pam_with_phone AS (
  SELECT
    pe.*,
    am.phone
  FROM pam_events pe
  LEFT JOIN auth_map_dedup am
    ON pe.auth_id = am.auth_id
),

start_touch_candidates AS (
  SELECT
    pwp.auth_id,
    pwp.start_ts,
    pwp.fs_start_flag,
    ca.campaign_name,
    ca.call_source,
    ca.call_ts,
    ROW_NUMBER() OVER (
      PARTITION BY pwp.auth_id
      ORDER BY ca.call_ts DESC, ca.campaign_name
    ) AS rn
  FROM pam_with_phone pwp
  JOIN calls_attributed ca
    ON pwp.phone = ca.phone
   AND pwp.start_ts IS NOT NULL
   AND ca.call_ts <= pwp.start_ts
),

starts_attributed AS (
  SELECT
    auth_id,
    start_ts,
    campaign_name,
    call_source,
    fs_start_flag
  FROM start_touch_candidates
  WHERE rn = 1
),

complete_touch_candidates AS (
  SELECT
    pwp.auth_id,
    pwp.complete_ts,
    pwp.fs_complete_flag,
    ca.campaign_name,
    ca.call_source,
    ca.call_ts,
    ROW_NUMBER() OVER (
      PARTITION BY pwp.auth_id
      ORDER BY ca.call_ts DESC, ca.campaign_name
    ) AS rn
  FROM pam_with_phone pwp
  JOIN calls_attributed ca
    ON pwp.phone = ca.phone
   AND pwp.complete_ts IS NOT NULL
   AND ca.call_ts <= pwp.complete_ts
),

completes_attributed AS (
  SELECT
    auth_id,
    complete_ts,
    campaign_name,
    call_source,
    fs_complete_flag
  FROM complete_touch_candidates
  WHERE rn = 1
),

-- ============================================================
-- 6) WARM TRANSFERS (campaign-level only; not split by call_source)
-- ============================================================

warm_transfer_campaign_candidates AS (
  SELECT
    lc.campaign_name,
    lc.lead_id,
    wt.phone,
    wt.warm_transfer_ts,
    ROW_NUMBER() OVER (
      PARTITION BY wt.phone, wt.warm_transfer_ts
      ORDER BY lc.campaign_start_ts DESC,
               COALESCE(lc.campaign_end_ts, to_timestamp('2999-12-31T00:00:00.000-08:00')) ASC,
               lc.campaign_name
    ) AS rn
  FROM fs_warm_transfers_raw wt
  JOIN lead_campaign lc
    ON wt.phone = lc.phone
   AND wt.warm_transfer_ts >= lc.campaign_start_ts
   AND (lc.campaign_end_ts IS NULL OR wt.warm_transfer_ts <= lc.campaign_end_ts)
),

warm_transfers_attributed AS (
  SELECT
    campaign_name,
    phone,
    warm_transfer_ts,
    lead_id
  FROM warm_transfer_campaign_candidates
  WHERE rn = 1
),

warm_transfer_kpis AS (
  SELECT
    campaign_name,
    COUNT(*) AS warm_transfers_distinct,
    COUNT(DISTINCT phone) AS warm_transfer_phones_distinct
  FROM warm_transfers_attributed
  GROUP BY campaign_name
),


-- ============================================================
-- 0) Lead Count (daily by campaign assignment timestamp)
--    call_source = 'ALL' because assignment is not call-source-specific
-- ============================================================
lead_count_daily AS (
  SELECT
    CAST(lc.campaign_start_ts AS DATE) AS reporting_date,
    'Lead Count' AS metric,
    '2025' AS tax_year,
    lc.campaign_name,
    'ALL' AS call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT lc.lead_id) AS value
  FROM lead_campaign lc
  GROUP BY 1,2,3,4,5,6,7,8,9
),

-- ============================================================
-- 1) Call KPIs (daily by call_ts) - by call_source
-- ============================================================
calls_made_daily AS (
  SELECT
    CAST(call_ts AS DATE) AS reporting_date,
    'Calls Made' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(*) AS value
  FROM calls_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

calls_answered_daily AS (
  SELECT
    CAST(call_ts AS DATE) AS reporting_date,
    'Calls Answered' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    SUM(CASE WHEN customer_handle_flg = 1 THEN 1 ELSE 0 END) AS value
  FROM calls_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

leads_called_daily AS (
  SELECT
    CAST(call_ts AS DATE) AS reporting_date,
    'Leads Called' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT lead_id) AS value
  FROM calls_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

leads_called_first_time_daily AS (
  SELECT
    DATE(first_call_ts) AS reporting_date,
    'Leads Called (First-Time)' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT lead_id) AS value
  FROM first_call_per_lead
  GROUP BY DATE(first_call_ts), campaign_name, call_source
) ,  

leads_answered_daily AS (
  SELECT
    CAST(call_ts AS DATE) AS reporting_date,
    'Leads Answered' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT CASE WHEN customer_handle_flg = 1 THEN lead_id END) AS value
  FROM calls_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

-- ============================================================
-- 2) Appointment KPIs (daily by appt_created_ts) - by call_source
--    IMPORTANT: appts_attributed must include the 4 dim fields
-- ============================================================
appts_total_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'Total Appointments Booked' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT appointment_id) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

appts_leads_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'Leads w/ Appointments Booked' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT appt_lead_id) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

appts_handled_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'Handled Appointments' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT CASE WHEN appointment_handled_ind = 1 THEN appointment_id END) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

appts_missed_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'Missed Appointments' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT CASE WHEN appointment_missed_ind = 1 THEN appointment_id END) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

appts_future_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'Future Appointments' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT CASE WHEN appointment_future_ind = 1 THEN appointment_id END) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

appts_no_action_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'No Outcome Recorded Appointments (In Person)' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT CASE WHEN no_expert_action_ind = 1 THEN appointment_id END) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

appts_rescheduled_daily AS (
  SELECT
    CAST(appt_created_ts AS DATE) AS reporting_date,
    'Rescheduled Appointments' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    booking_type,
    customer_auth_type,
    appt_location,
    appointment_outcome,
    COUNT(DISTINCT CASE WHEN appointment_rescheduled_ind = 1 THEN appointment_id END) AS value
  FROM appts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

-- ============================================================
-- 3) Starts / Completes (daily by PAM event timestamp) - by call_source
--    Starts and completes are separate metrics; FS are separate metrics
-- ============================================================
starts_daily AS (
  SELECT
    CAST(start_ts AS DATE) AS reporting_date,
    'Franchise Starts' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT auth_id) AS value
  FROM starts_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

fs_starts_daily AS (
  SELECT
    CAST(start_ts AS DATE) AS reporting_date,
    'FS Starts' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT auth_id) AS value
  FROM starts_attributed
  WHERE fs_start_flag = 1
  GROUP BY 1,2,3,4,5,6,7,8,9
),

completes_daily AS (
  SELECT
    CAST(complete_ts AS DATE) AS reporting_date,
    'Franchise Completes' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT auth_id) AS value
  FROM completes_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

fs_completes_daily AS (
  SELECT
    CAST(complete_ts AS DATE) AS reporting_date,
    'FS Completes' AS metric,
    '2025' AS tax_year,
    campaign_name,
    call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT auth_id) AS value
  FROM completes_attributed
  WHERE fs_complete_flag = 1
  GROUP BY 1,2,3,4,5,6,7,8,9
),

-- ============================================================
-- 4) Warm Transfers (daily by warm_transfer_ts)
--    Not split by call_source (call_source = 'ALL')
-- ============================================================
warm_transfers_daily AS (
  SELECT
    CAST(warm_transfer_ts AS DATE) AS reporting_date,
    'Warm Transfers' AS metric,
    '2025' AS tax_year,
    campaign_name,
    'ALL' AS call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(*) AS value
  FROM warm_transfers_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
),

warm_transfer_phones_daily AS (
  SELECT
    CAST(warm_transfer_ts AS DATE) AS reporting_date,
    'Warm Transfer Phones' AS metric,
    '2025' AS tax_year,
    campaign_name,
    'ALL' AS call_source,
    CAST(NULL AS STRING) AS booking_type,
    CAST(NULL AS STRING) AS customer_auth_type,
    CAST(NULL AS STRING) AS appt_location,
    CAST(NULL AS STRING) AS appointment_outcome,
    COUNT(DISTINCT phone) AS value
  FROM warm_transfers_attributed
  GROUP BY 1,2,3,4,5,6,7,8,9
)

-- ============================================================
-- FINAL UNION ALL (long fact)
-- ============================================================
SELECT * FROM lead_count_daily
UNION ALL SELECT * FROM calls_made_daily
UNION ALL SELECT * FROM calls_answered_daily
UNION ALL SELECT * FROM leads_called_daily
UNION ALL SELECT * FROM leads_answered_daily
UNION ALL SELECT * FROM appts_total_daily
UNION ALL SELECT * FROM appts_leads_daily
UNION ALL SELECT * FROM appts_handled_daily
UNION ALL SELECT * FROM appts_missed_daily
UNION ALL SELECT * FROM appts_future_daily
UNION ALL SELECT * FROM appts_no_action_daily
UNION ALL SELECT * FROM appts_rescheduled_daily
UNION ALL SELECT * FROM starts_daily
UNION ALL SELECT * FROM fs_starts_daily
UNION ALL SELECT * FROM completes_daily
UNION ALL SELECT * FROM fs_completes_daily
UNION ALL SELECT * FROM warm_transfers_daily
UNION ALL SELECT * FROM warm_transfer_phones_daily
;
