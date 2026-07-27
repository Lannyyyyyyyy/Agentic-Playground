-- Detach Recommendation: Unresponsive WIP Cohort
-- Snapshot: 2026-04-09 | Count: 21,545
-- Criteria: New, PAUSED/Unresponsive, WC+GI, on hold since <= 4/2
-- Excludes: recent auth (>=4/1), extension, Retail/Ambassador/Physical experts,
--           unread chat, unanswered chat, future appointments
-- Day thresholds shift +1 per day: duration>=7, reauth>8 (as of 4/9)

WITH base AS (
  SELECT w.engagement_id, w.current_milestone_name, w.duration_since_last_status_change,
    DATEDIFF(current_date(), DATE(f.engagement_created_ts)) AS engagement_age_days,
    p.days_since_last_reauth, wm.expert_corp_id, f.combined_extension_flag,
    f.upcoming_wc_appointment_flag, f.upcoming_handoff_appointment_flag,
    f.last_appointment_datetime_sched, f.auth_id, tpa.expert_chat_unread_ind,
    CASE WHEN tpa.expert_last_chat_ts > tpa.fs_lastcustomerchatdate THEN 1 ELSE 0 END AS expert_chat_unanswered,
    ROW_NUMBER() OVER (PARTITION BY w.engagement_id ORDER BY wm.assignment_start_dt_pt DESC NULLS LAST) AS rn
  FROM <REDACTED_TABLE> w
  JOIN <REDACTED_TABLE> f
    ON w.engagement_id = f.engagement_id AND f.tax_year = 2025 AND f.most_recent_engagement = 1
  LEFT JOIN <REDACTED_TABLE> p ON w.engagement_id = p.engagement_id
  LEFT JOIN <REDACTED_TABLE> wm
    ON w.engagement_id = wm.engagement_id
    AND wm.date_snapshot_pt = (SELECT MAX(date_snapshot_pt) FROM <REDACTED_TABLE>)
  LEFT JOIN <REDACTED_TABLE> tpa
    ON w.engagement_id = tpa.engagement_id AND tpa.tax_year = 2025
  WHERE w.date_snapshot_pt = (SELECT MAX(date_snapshot_pt) FROM <REDACTED_TABLE>)
    AND w.engagement_status = 'PAUSED' AND w.status_reason = 'Unresponsive'
    AND w.current_milestone_name IN ('Welcome Call', 'Gathering Info')
    AND f.tto_segment_rollup = 'New'
),
deduped AS (SELECT * FROM base WHERE rn = 1),
expert_exclusion AS (
  SELECT DISTINCT corp_id FROM <REDACTED_TABLE>
  WHERE LOWER(business_segment) LIKE '%physical%'
     OR LOWER(business_segment) LIKE '%ambassador%'
     OR LOWER(business_segment) LIKE '%retail%'
)
SELECT b.engagement_id, b.auth_id, b.current_milestone_name,
  b.engagement_age_days, b.duration_since_last_status_change AS days_on_hold
FROM deduped b
LEFT JOIN expert_exclusion ex ON b.expert_corp_id = ex.corp_id
WHERE b.duration_since_last_status_change >= 7              -- on hold on or before 4/2 (as of 4/9)
  AND (b.days_since_last_reauth IS NULL OR b.days_since_last_reauth > 8)  -- no auth since 4/1 (as of 4/9)
  AND (b.combined_extension_flag IS NULL OR b.combined_extension_flag = 0)
  AND ex.corp_id IS NULL
  AND (b.upcoming_wc_appointment_flag IS NULL OR b.upcoming_wc_appointment_flag = 0)
  AND (b.upcoming_handoff_appointment_flag IS NULL OR b.upcoming_handoff_appointment_flag = 0)
  AND (b.last_appointment_datetime_sched IS NULL OR DATE(b.last_appointment_datetime_sched) < current_date())
  AND (b.expert_chat_unread_ind IS NULL OR b.expert_chat_unread_ind = 'False')
  AND b.expert_chat_unanswered = 0
ORDER BY b.engagement_age_days DESC
