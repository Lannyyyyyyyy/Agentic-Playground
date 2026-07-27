---
type: funnel
status: current
last_updated: 2026-04-10
links:
  - "[[expert-handoff-rate]]"
  - "[[ae-concierge-mece]]"
  - "[[start-status-logic]]"
---

# Denominator Rules

## Expert Handoff Rate Denominator
**Use: `funnel_customer_phone` from `ae_concierge_mece` where `detailed_start_status IN ('not started in TY25', 'not started before contact')`**

NEVER use:
- `customer_phone` from `ae_concierge_master_lh` — wrong table for handoff
- `customer_phone` from `ae_concierge_mece` — wrong column (use `funnel_customer_phone`)
- All handled customers regardless of start status — would include `started before contact`

## Why This Denominator
The expert handoff rate measures: "Of customers who hadn't started their return, what percentage did the concierge successfully hand off to an expert?" Including already-started customers would make the denominator larger without adding to the numerator, artificially deflating the rate.

## Handle Rate Denominator (different metric, different table)
For handle rate, the denominator is `offered_cc_id` from `ae_concierge_master_lh` with queue filter only. See [[handle-rate]].
