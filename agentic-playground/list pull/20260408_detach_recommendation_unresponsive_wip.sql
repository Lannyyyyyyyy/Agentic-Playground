-- =============================================================================
-- Detach Recommendation: Unresponsive WIP Cohort
-- Date: 2026-04-08
-- Final count: 22,145 engagements
-- =============================================================================
--
-- CRITERIA:
--   Include:
--     - New customers (tto_segment_rollup = 'New')
--     - Milestone: Welcome Call or Gathering Info
--     - Status: PAUSED, Reason: Unresponsive
--     - On hold since on or before 4/2 (duration_since_last_status_change >= 6)
--
--   Exclude:
--     - Last auth on or after 4/1 (days_since_last_reauth <= 7)
--     - Returning customer (already filtered to New only)
--     - Extension on file (FSM combined_extension_flag)
--     - Assigned to Retail Ambassadors or Physical Location Experts
--     - Engagements with unread chat (expert_chat_unread_ind = True)
--     - Engagements with unanswered chat (expert sent last message)
--     - Engagements with future appointments (FSM upcoming flags + last_appt_sched)
--
-- SIZING FUNNEL:
--   Base (New, PAUSED, Unresponsive, WC/GI):     42,800
--   + On hold on or before 4/2:                   36,102  (-6,698)
--   + Exclude last auth >= 4/1:                   29,197  (-6,905)
--   + Exclude extension on file:                  29,169  (-28)
--   + Exclude Retail/Ambassador/Physical experts:  27,628  (-1,541)
--   + Exclude future appointments:                27,627  (-1)
--   + Exclude unread chat:                        22,673  (-4,954)
--   + Exclude unanswered chat:                    22,145  (-528)
--
-- TABLES:
--   <REDACTED_TABLE>     -- WIP status, milestone, hold duration
--   <REDACTED_TABLE>        -- Customer segment, extension, appointments, auth_id
--   <REDACTED_TABLE>        -- days_since_last_reauth
--   <REDACTED_TABLE> -- expert_corp_id for expert join
--   <REDACTED_TABLE>                -- Expert business_segment (Retail/Physical/Ambassador)
--   <REDACTED_TABLE>                  -- expert_chat_unread_ind, chat timestamps
-- =============================================================================

WITH base AS (
  SELECT 
    w.engagement_id,
    w.current_milestone_name,
    w.duration_since_last_status_change,
    DATEDIFF(current_date(), DATE(f.engagement_created_ts)) AS engagement_age_days,
    p.days_since_last_reauth,
    wm.expert_corp_id,
    f.combined_extension_flag,
    f.upcoming_wc_appointment_flag,
    f.upcoming_handoff_appointment_flag,
    f.last_appointment_datetime_sched,
    f.auth_id,
    tpa.expert_chat_unread_ind,
    CASE 
      WHEN tpa.expert_last_chat_ts > tpa.fs_lastcustomerchatdate THEN 1 
      ELSE 0 
    END AS expert_chat_unanswered,
    ROW_NUMBER() OVER (
      PARTITION BY w.engagement_id 
      ORDER BY wm.assignment_start_dt_pt DESC NULLS LAST
    ) AS rn
  FROM <REDACTED_TABLE> w
  JOIN <REDACTED_TABLE> f
    ON w.engagement_id = f.engagement_id
    AND f.tax_year = 2025
    AND f.most_recent_engagement = 1
  LEFT JOIN <REDACTED_TABLE> p
    ON w.engagement_id = p.engagement_id
  LEFT JOIN <REDACTED_TABLE> wm
    ON w.engagement_id = wm.engagement_id
    AND wm.date_snapshot_pt = (
      SELECT MAX(date_snapshot_pt) 
      FROM <REDACTED_TABLE>
    )
  LEFT JOIN <REDACTED_TABLE> tpa
    ON w.engagement_id = tpa.engagement_id
    AND tpa.tax_year = 2025
  WHERE w.date_snapshot_pt = (
      SELECT MAX(date_snapshot_pt) 
      FROM <REDACTED_TABLE>
    )
    AND w.engagement_status = 'PAUSED'
    AND w.status_reason = 'Unresponsive'
    AND w.current_milestone_name IN ('Welcome Call', 'Gathering Info')
    AND f.tto_segment_rollup = 'New'
),

deduped AS (
  SELECT * FROM base WHERE rn = 1
),

expert_exclusion AS (
  SELECT DISTINCT corp_id
  FROM <REDACTED_TABLE>
  WHERE LOWER(business_segment) LIKE '%physical%'
     OR LOWER(business_segment) LIKE '%ambassador%'
     OR LOWER(business_segment) LIKE '%retail%'
)

SELECT 
  b.engagement_id,
  b.auth_id,
  b.current_milestone_name,
  b.engagement_age_days,
  b.duration_since_last_status_change AS days_on_hold
FROM deduped b
LEFT JOIN expert_exclusion ex 
  ON b.expert_corp_id = ex.corp_id
WHERE b.duration_since_last_status_change >= 6              -- on hold on or before 4/2
  AND (b.days_since_last_reauth IS NULL 
       OR b.days_since_last_reauth > 7)                     -- no auth since 4/1
  AND (b.combined_extension_flag IS NULL 
       OR b.combined_extension_flag = 0)                     -- no extension on file
  AND ex.corp_id IS NULL                                     -- not Retail/Ambassador/Physical expert
  AND (b.upcoming_wc_appointment_flag IS NULL 
       OR b.upcoming_wc_appointment_flag = 0)                -- no future WC appointment
  AND (b.upcoming_handoff_appointment_flag IS NULL 
       OR b.upcoming_handoff_appointment_flag = 0)           -- no future handoff appointment
  AND (b.last_appointment_datetime_sched IS NULL 
       OR DATE(b.last_appointment_datetime_sched) < current_date())  -- no future scheduled appt
  AND (b.expert_chat_unread_ind IS NULL 
       OR b.expert_chat_unread_ind = 'False')                -- no unread chat from expert
  AND b.expert_chat_unanswered = 0                           -- no unanswered chat from expert
ORDER BY b.engagement_age_days DESC
