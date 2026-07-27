---
type: program
status: current
last_updated: 2026-04-10
links:
  - "[[franchise-starts]]"
  - "[[concierge-comp-starts]]"
---

# Attribution Logic

## Franchise Starts (broader)
- `start_sku_rollup IS NOT NULL`
- `DATE(pam_start_date) >= DATE(contact_start_ts)` — start must be on or after contact
- Last concierge per `auth_id` per `reporting_date` — if multiple concierges touched the customer, last one gets credit

## Concierge Comp Starts (stricter)
- **FS:** TTLF SKU, no time restriction
- **DIWM:** TTL non-TTLF, within 2 days of contact
- CCT contacts from **2026-01-01** only (not earlier)
- Auth resolved via 4-source COALESCE: C360 phone → CCT → SMS → appointment
