---
type: program
status: current
last_updated: 2026-04-10
sourced_from: Slack #activate-experts-lead-gen-tt-concierge, #ae-data-team, #cg-launched, #cg-cs-redzone-us-intuit-ops
links:
  - "[[splunk-top-of-funnel]]"
  - "[[data-pipeline]]"
  - "[[concierge-team]]"
  - "[[handle-rate]]"
---

# IVR/IVA Flow — Pre-Queue Customer Journey

## What Happens Before a Customer Reaches the Concierge Queue

When a customer calls an AE phone number, they hit an IVA (Interactive Voice Assistant) flow in AWS Connect BEFORE reaching any concierge queue. The IVA determines routing. Customers who drop during IVA are NOT in `master_lh`.

## IVA Flow Evolution (Timeline)

### V1: Aug 2025 — Remove All Automated Messaging
**Launched:** 2025-08-08 (#cg-launched)
- Removed all automated IVA messaging (was >40 seconds with 2 required customer actions)
- Replaced with one human-recorded message
- Customer lands in queue within **10 seconds** (including 6-second message)
- Prior flow saw >50% call drop within 30 seconds
- Source: <REDACTED> launch post

### V2: Dec 2025 — Add Prompt Selection (Press 1 / Press 2)
**Launched:** 2025-12-10 (#activate-experts-lead-gen-tt-concierge, <REDACTED>)

**Prompt (original):**
> "Thanks for calling TurboTax. To start your taxes or learn more about TurboTax Experts, press 1. For help with an existing account or other inquiries, press 2."

**Routing:**
- **Press 1** → Concierge queue (starting taxes / learning about experts)
- **Press 2** → Product Support queue (account issues)

Smoke tested in prod by <REDACTED> — both options routing to correct queues.

### V3: Jan 2026 — New Retail/Flagship Queue
**Launched:** 2026-01-17–20 (#cg-cs-redzone-us-intuit-ops, #ae-data-team)

Created specialized queue for retail/flagship store calls:
- **New queue:** `<REDACTED_QUEUE>`
- **New routing profile:** `<REDACTED_QUEUE>`
- **New calltype:** `<REDACTED_GDOC_ID>`
- **Whisper:** "Retail or Flagship Customer"
- **Phone numbers:** Costa Mesa <REDACTED_PHONE>, SoHo <REDACTED_PHONE>, Chicago <REDACTED_PHONE>
- Overflow to general concierge population for SLA delivery
- Key people: <REDACTED>, <REDACTED>, David Coder, <REDACTED>, <REDACTED>, <REDACTED>

### V3.1: Jan 2026 — Second Queue Addition
**Launched:** 2026-01-26 (<USER>'s #ae-data-team post)

Queue filter update:
- From: `leg_queue = '<REDACTED_QUEUE>'`
- To: `leg_queue in ('<REDACTED_QUEUE>', '<REDACTED_QUEUE>')`
- Routing profile: added `<REDACTED_QUEUE>`

### V3.2: Feb 2026 — Wildcard Queue Pattern
**Launched:** 2026-02-05 (<USER>'s #ae-data-team post)

Another queue adjustment (concierge queue variants launched):
- From: `leg_queue in ('<REDACTED_QUEUE>', '<REDACTED_QUEUE>')`
- To: `(leg_queue = '<REDACTED_QUEUE>' OR leg_queue LIKE '<REDACTED_QUEUE>%')`
- New warm transfer queues added: `<REDACTED_QUEUE>`, `<REDACTED_QUEUE>`

### V4: Mar 2026 — IVA Prompt Update + BizTax Routing
**Launched:** 2026-03-10–12 (#activate-experts-lead-gen-tt-concierge, <REDACTED>)

**BizTax routing (3/10):**
- Dedicated BizTax phone: 1 <REDACTED_PHONE>
- New queue: `<REDACTED_QUEUE>`
- New routing profile: `<REDACTED_QUEUE>`
- Only calls to this specific number route to BizTax concierges

**Updated IVA prompt (3/12, for store/office numbers):**
> "Thanks for calling TurboTax. Press 1 to start your taxes or learn about your filing options. Press 2 for technical support or if you have questions after filing your return."

**Routing (updated):**
- **Press 1** → No change (main concierge queue OR specialized retail/flagship queue)
- **Press 2** → **Kept routing to concierge** (not PS) — decision held after <USER>'s data analysis showed 30% of Press 2 customers still booking appointments

## IVA Prompt Selection Data (March 2026, from Splunk)

### All Inbound Contacts (pre-queue)
| Selection | % of All Contacts |
|-----------|:-----------------:|
| Press 1 | 28% |
| Press 2 | 41% |
| Timeout (no press) | 30% |
| Press something else | 1% |

### Handled Customers Only (post-queue)
| Selection | % of Handled | Volume |
|-----------|:------------:|-------:|
| Selected 1 | 46% | ~9,000 |
| Selected 2 | 54% | ~11,000 |

### Key Finding: Press 2 Customers Still Convert
Of the ~11K handled customers who pressed 2:
- 29% scheduled an appointment
- 7% got an FS warm transfer
- This is why routing Press 2 to PS was held — significant conversion potential

### Decision (3/16): Hold Press 2 Routing to Concierge
<REDACTED> confirmed: "We are going to hold off on changing the routing for option 2 from concierge to Product Support."
- ~2K customers selected option 2 over the weekend
- ~30% (~600) booked appointments — higher than expected
- <REDACTED> + <USER> working on customer sentiment analysis to understand this cohort's intent

## Call Types in AWS Connect

| Call Type | Purpose | Status |
|-----------|---------|--------|
| `CG_US_EXPERT_PROFILE_PON` | Main call type — majority of numbers | Active |
| `<REDACTED_GDOC_ID>` | Retail/Flagship specialized queue | Active (Jan 2026) |
| `CG_US_EXPERT_PROFILE_CONSULT` | Leftover from off-season consult test | Legacy |
| `CG_US_EXPERT_PROFILE_TEST` | Internal prod testing <REDACTED_PHONE>) | Test only |

## Queue Architecture — TWO ERAS

### Before April 10, 2026 (3/12 – 4/9)

```
Customer calls AE number
  │
  ▼
IVA Prompt: "Press 1 to start taxes / Press 2 for tech support"
  │
  ├── Press 1 ──────────────────────┐
  │                                  │
  │   Is it a retail/flagship #?     │
  │   ├── Yes → <REDACTED_QUEUE> (priority RP)
  │   └── No  → <REDACTED_QUEUE> (main queue)
  │                                  │
  ├── Press 2 ──────────────────────┤ (routed to concierge, NOT PS)
  │   └── Same routing as Press 1    │
  │                                  │
  ├── Timeout (no press) ───────────┤
  │   └── Routed to concierge       │
  │                                  │
  └── BizTax number <REDACTED_PHONE>) ─┘
      └── <REDACTED_QUEUE> (dedicated BizTax queue)
```

### After April 10, 2026 (current)

```
Customer calls AE number
  │
  ▼
IVA Prompt: "Press 1 to start taxes / Press 2 for tech support"
  │
  ├── Press 1 ──────────────────────┐
  │                                  │
  │   Is it a retail/flagship #?     │
  │   ├── Yes → <REDACTED_QUEUE> (priority RP)
  │   └── No  → <REDACTED_QUEUE> (main queue)
  │                                  │
  ├── Press 2 ──────────────────────→ PRODUCT SUPPORT (no longer concierge)
  │                                  │
  ├── Timeout (no press) ───────────┤
  │   └── Routed to concierge       │
  │                                  │
  └── BizTax number <REDACTED_PHONE>) ─┘
      └── <REDACTED_QUEUE> (dedicated BizTax queue)
```

**Change rationale (<REDACTED>, 4/10/2026):**
- Call volume surged +44% WoW (2,813 vs 1,958)
- Prioritize high-intent Press 1 callers
- HMS (callback) enabled as backup
- High-intent mis-routed customers can call back and select 1

**Impact on data:** Starting 4/10, concierge handled customer volume will drop because Press 2 customers (~43% of handled volume in 3/12-4/9 period) no longer reach concierge queues. ITT targets may need adjustment.

**Overflow:** All specialized queues overflow to general concierge population for SLA delivery.

## Splunk Query for Top-of-Funnel
```
index=aws_connect_prd AWSContactTraceRecordFormatVersion Attributes.intuCustomerPromptSelection=* InitiationMethod=INBOUND
| dedup ContactId
```

See [[splunk-top-of-funnel]] for full details.

## Excluded DNIS Numbers
3 numbers excluded from inbound in master_lh SQL:
- `<REDACTED_PHONE>`
- `<REDACTED_PHONE>`
- `<REDACTED_PHONE>`

## Key People (IVA/Routing)

| Person | Role |
|--------|------|
| <REDACTED> | IVA flow owner / routing decisions |
| <REDACTED> | VEP — AWS Connect implementation |
| <REDACTED> | Call management / routing configuration |
| <REDACTED> | IVA / CUP routing |
| <REDACTED> | Expert Ops Strategy — queue creation |
| David Coder | RTO — queue + routing profile creation |
| <USER> | Data analysis on IVA prompt selection impact |

## Volume Impact Events

### LSA Budget Pause (2026-03-11)
- $20M reallocated from LSA to core campaigns
- LSA accounted for ~24% of all offered calls TYTD (30,781 / 129,897)
- **Primary driver** of call volume decline in March

### SEO/GEO Visibility Degradation (2026-03-12)
- Performance issues on storefront and expert pages since start of season
- 4-6 week recovery timeline
- Medium impact on call volume

### Audio Quality & Call Drop-offs (ongoing)
- Audio quality issues during concierge-to-expert handoffs
- VEP remediation: enhanced audio, voicemail detection, Operata monitoring
- Low-medium impact

### SD Concierge Outbound Shift (2026-04)
- SD Concierge showing 0 inbound offered calls as of ~3/31
- All doing outbound now (confirmed by <USER> in Slack 4/7)
- FH Concierge and Orlando Concierge carrying full inbound load

## Concierge V3.5 Enhancements (2026-03-24)
Deployed to 400+ concierges:
- In-person appointment booking by expert (search by location)
- Appointment intent capture & routing
- Re-send email/SMS confirmations
- Lead capture & de-duplication (Salesforce + IEP sync)

## Related Nodes
- [[splunk-top-of-funnel]] — Splunk query for pre-queue data
- [[data-pipeline]] — how calls flow into master_lh
- [[concierge-team]] — agent types and queues
- [[handle-rate]] — affected by IVA routing decisions
