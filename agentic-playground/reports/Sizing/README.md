# Sizing Studies

Interactive calculators and sizing models for product/feature business cases.

## Studies

### After-Hours Agentic Voice Concierge — Net Value Sizing (11x pilot)

Gate-by-gate revenue **and cost** calculator for the 11x agentic inbound voice pilot (PRD by <REDACTED>, June 2026). Models the after-hours dead-end call funnel — after-hours call → didn't complete in product → tax-related intent → consents after "this is AI" disclosure → books an appointment → completes an Assisted Start — then subtracts 11x's per-connected-call service cost to show **net value**. Built entirely from assumptions (PRD numbers not used directly) — the call pools are **reproduced** from the data, the **ARPC is blended from the cohort's own completed-SKU mix** (not a flat $199), and every gate carries its live data anchor or industry benchmark.

- **Live calculator:** [<REDACTED_INTERNAL_HOST>/pages/<USER>/<USER>-agentic-playground/reports/Sizing/afterhours-voice-concierge/](<REDACTED_INTERNAL_URL>)
- **Source files:** [afterhours-voice-concierge/](afterhours-voice-concierge/)
- **PRD:** [<REDACTED_GDOC_LINK>](<REDACTED_GDOC_LINK>)
- **Data anchored:** TY25 concierge actuals from `ae_concierge_mece` / `ae_concierge_master_lh` + the monetization master (Athena, pulled 2026-07-01). All PRD-asserted inputs recomputed: peak pool **30,600** (PRD said 30,575, 0.08% match), off-season pool **1,875** (Apr 17 → current day, vs the PRD's stale Jun 22 cutoff of 980), and blended **ARPC $148** from the completers' actual SKU mix (PRD said flat $199).
- **Peak mid-case:** **~$262K net value** on the peak window (revenue $340K − 11x cost $78K, 4.3× ROI). Range ~$5K (off-season mid) → ~$312K (peak, high ARPC). Deliberately far below the PRD's $2.07M illustration — the PRD skipped the incomplete/tax-intent/AI-consent/show-convert gates AND used a flat $199 FS ARPC; this model uses the blended $148 and all six gates.

#### Funnel structure

```
G1: After-hours (out-of-HOO) concierge calls — PEAK 30,600 / OFF-SEASON 1,875 (self-computed, off-season runs to current day)
  → G2: Didn't complete in product before calling (68.6% peak — measured)
  → G3: Tax-related / in-scope intent (~82% — complement of 15.3% Product Support, measured)
  → G4: Consents / continues after "this is AI" disclosure (70% mid — industry benchmark)
  → G5: Books an appointment (34.3% peak — measured after-hours appt rate)
  → G6: Completes an Assisted Start from the booking (55.6% peak — measured booking→start)

Revenue = G6 units × $148 blended ARPC (self-computed from cohort SKU mix)
Cost    = G4 connected calls × 11x per-connected-call rate (~$6.50 at 25%-volume tier)
Net     = Revenue − Cost
```

#### Seasonality toggle

A **peak / post-peak** switch re-anchors the three season-sensitive gates (G2, G5, G6) to that season's measured value — peak (Nov 17–Apr 16) vs off-season (Apr 17 → current day). Off-season is thin (1,875 calls) and shown for completeness; the case dollarizes on peak.

#### Adjustable assumptions

7 sliders with Low/Mid/High presets, each with a confidence badge and a rationale tooltip citing its data source:
1. G2 · Didn't complete in product — **High** (measured)
2. G3 · Tax-related / in-scope intent — **Medium** (no historical intent tag; anchored to Product-Support complement)
3. G4 · Consent after AI disclosure — **Low** (industry benchmark: inbound containment + IVR opt-out, tilted up for after-hours no-alternative)
4. G5 · Book an appointment — **Medium** (measured after-hours rate; AI-vs-human gap unknown pre-pilot)
5. G6 · Complete an Assisted Start from booking — **High** (measured)
6. Blended ARPC per completed unit — **Medium** (self-computed from cohort SKU mix; $148 mid, $130–$170 range)
7. 11x cost per connected call — **Medium** (11x tiered annual model: $6.50 → $4.50)

---

### RISA — FS Client Review Abandonment: Opportunity Sizing

Reveal-shock recovery calculator for the RISA (Return Insight Summary Agent) business case — sizes the **recoverable FS revenue + Customer Serving Time (CST) savings from explaining the year-over-year tax outcome at the reveal moment**. Born directly out of the Customer Cornerstone research: the #1 abandonment trigger at Client Review is reveal shock with no explanation. The runnable insight pipeline lives at the repo root in [`GED/`](../../GED); the pitch deck and journey blueprint live at [`GED-deck/`](../GED-deck/) and [`GED-journey/`](../GED-journey/).

- **Live calculator:** [<REDACTED_INTERNAL_HOST>/pages/<USER>/<USER>-agentic-playground/reports/Sizing/ged-fs-abandonment/](<REDACTED_INTERNAL_URL>)
- **Source files:** [ged-fs-abandonment/](ged-fs-abandonment/)
<LINE REDACTED FOR PUBLIC CLONE>
- **Mid-case:** **~$1.05M/yr** recoverable (range $301K – $3.2M depending on reach/persuasion assumptions), across two value streams: FS revenue recovered + CST dollars redeemed.

#### Model structure

```
45,940 TY25 Client Review abandoners
  ├─ WIP branch (paused, reachable in product)      ─┐
  └─ Detached branch (formally released, outreach)  ─┤→ explanation shown → behavior changed → completes FS
                                                      └→ value = FS revenue recovered + CST hours redeemed
```

Grounded actuals (reached-review counts, abandoner split, blended FS ARPC, CST hours per abandoner, interaction history) are locked; every recovery-rate gate is a toggleable assumption with Low/Mid/High presets.

---

### One-Click Chat Reply — TY25 CST Hours Saved (TTL FS, Jan 1 – Apr 16)

Dual-track sizing calculator for the Engagements Chat Response Agent + One-Click Chat Icon initiative. Combines PRD #1 (AI-Driven Engagements Prioritization) and PRD #2 (Engagements Chat Response Agent) into the integrated treatment that was measured in the 3rd Peak One-Click Chat Reply experiment (Oct 2025). Headline metric is **CST hours saved** (with $ savings and FTE-equivalent as secondary cards).

- **Live calculator:** [<REDACTED_INTERNAL_HOST>/pages/<USER>/<USER>-agentic-playground/reports/Sizing/one-click-chat-reply/](<REDACTED_INTERNAL_URL>)
- **Source files:** [one-click-chat-reply/](one-click-chat-reply/)
- **PRDs:** [PRD #1 Prioritization](<REDACTED_GDOC_LINK>) · [PRD #2 Chat Response Agent](<REDACTED_GDOC_LINK>) · [3rd Peak Readout](<REDACTED_GDOC_LINK>)
- **Data anchored:** TY25 PRD volume anchors (380K TTL FS engs/yr, 17 expert msgs/eng) + 3rd peak readout actuals (1.88 min CST reduction, 31% open, 21% display, 33.5% acceptance, 75% edit rate)

#### Dual-track approach

The calculator runs **two independent computation tracks** so you can compare what was sized vs what was measured:

- **Track A (Measured):** `eligible_engs × 1.88 min × cohort_lift × saturation`. Uses the post-peak-experiment CST reduction directly.
- **Track B (PRD original):** `eligible_engs × 17 messages × per_msg_savings × haircut`. Uses the PRD #2 sizing formula.

A "Track A vs B Gap" stat surfaces the convergence/divergence between the two methods. Convergence (<20% gap) = high confidence; divergence (>50%) = re-examine the larger track's assumptions.

#### Funnel structure

```
TTL FS Engagements (annual, 380K)
  → TY25 Jan–Apr Peak Volume (~78% share)
  → Eligible (chat-window first access, 75% mid)
  → One-Click Chat Opened (31% measured)
  → AI Response Displayed (21% measured)
  → AI Response Sent (33.5% acceptance, slider for scale-up)
  → Sent Without Edit (25% — quality signal)
```

#### Adjustable assumptions

7 sliders with Low/Mid/High presets:
1. TY25 Jan 1 – Apr 16 share of annual FS volume
2. Eligibility rate at full rollout
3. Cohort lift multiplier (3rd peak was 98% rehires)
4. Saturation factor (% of measured 1.88-min lift retained at scale)
5. AI acceptance rate at scale (PRD targets 33.5% → 70%+)
6. PRD-style haircut on per-message savings (Track B only)
7. PRD per-message CST savings in seconds (Track B only)

Each slider has a confidence rating (Low / Medium) and rationale tooltip citing PRD anchors or the 3rd peak readout.

#### Use case

Compare **what we sized** (Track B from PRD) → **what we measured** (Track A from 3rd peak) → **what actually happened in TY25 Jan–Apr** (plug in your post-peak measured value via the sliders). The convergence stat tells you which methodology to trust.

---

### Live Chat Concierge — Annual Revenue Lift Sizing

Gate-by-gate funnel calculator for the Live Chat Concierge PRD (March 22, 2026). Models the AIC + Human Concierge handshake on TOF/Storefront/Home: page visit → "Connect with an expert" tap → choose Chat → AIC engages → handoff trigger fires → HC engages within 30s → conversion (appt-booked, direct close in-chat, or abandonment recovery).

- **Live calculator:** [<REDACTED_INTERNAL_HOST>/pages/<USER>/<USER>-agentic-playground/reports/Sizing/livechat-concierge/](<REDACTED_INTERNAL_URL>)
- **Source files:** [livechat-concierge/](livechat-concierge/)
- **PRD:** [<REDACTED_GDOC_LINK>](<REDACTED_GDOC_LINK>)
- **Data anchored:** TY25 actuals from `ae_online_master`, `ae_concierge_master_lh`, `ae_appointments_daily_metrics_agg_kr_v2` (pulled 2026-04-28)
- **Mid-case:** ~$1.2M annual revenue lift (range $0.2M – $8.4M depending on gate assumptions)

#### Funnel structure

```
G1: Mobile Web visitors (TOF / Storefront / Home, 9.09M/yr)
  → G2: Tap "Connect with an expert"
  → G3: Choose "Chat with us" (vs Call / Text)
  → G4: AIC engages (first message sent in chat panel)
  → G5: HC handoff trigger fires (one of 6 PRD triggers:
         sales-stall, objection, upsell, anxiety, abandonment, complex tax)
  → G6: HC engages within 30s SLA

After G6, engaged users branch:
  Path A: HC → Appt booked → Show → Start → Complete
  Path B: HC → Direct close in-chat (auth link / FS upsell) → Start → Complete
  Path C: AIC engaged but no handoff → Abandonment trigger recovers → Appt → Complete
```

#### Adjustable assumptions
10 sliders with Low/Mid/High presets:
1. Gate 2: CTA tap rate (anchored to TY25 voice baseline)
2. Gate 3: Chat share-of-modal (vs SMS, voice)
3. Gate 4: AIC engage rate (open chat + first message)
4. Gate 5: AIC → HC handoff rate (aggregate of 6 PRD triggers)
5. Gate 6: HC handle rate (<30s SLA)
6. Appt share of engaged
7. Direct-close share of engaged
8. Show rate lift from chat-driven booking
9. Abandonment recovery rate (PRD trigger 5)
10. ARPC ($)

Each slider has a confidence rating (Low / Medium) and rationale tooltip citing TY25 anchors or industry benchmarks.

#### UX flow screenshots
Frames extracted from Jared Gase's April 29 Figma demo video. Three keepers in `screenshots/`:
- `g1-landing.png` — TurboTax storefront page
- `g2-connect.png` — Connect-with-expert bottom sheet (Call / Text / **Chat**)
- `g4-aic-chat.png` — AI Concierge chat panel with situation pills + "Talk to an expert" handoff CTA

---

### 2-Way SMS Concierge — Annual Revenue Lift Sizing

Gate-by-gate funnel calculator for the 2-way SMS Concierge PRD (March 2026). Models the inbound SMS funnel from page visit → "Connect with an expert" tap → SMS choice → message reply → concierge engagement → conversion (via appointment OR direct auth link).

- **Live calculator:** [<REDACTED_INTERNAL_HOST>/pages/<USER>/<USER>-agentic-playground/reports/Sizing/sms-concierge/](<REDACTED_INTERNAL_URL>)
- **Source files:** [sms-concierge/](sms-concierge/)
- **Data anchored:** TY25 actuals from `ae_online_master`, `ty25_ae_concierge_call_tof_master`, `ae_appointments_daily_metrics_agg_kr_v2` (pulled 2026-04-28)
- **Mid-case:** ~$2.5M annual revenue lift (range $0.4M – $11M depending on gate assumptions)

#### Funnel structure

```
G1: Mobile Web visitors (5 PRD surfaces, 9.09M/yr)
  → G2: Tap "Connect with an expert"
  → G3: Choose SMS (vs Call / Live Chat)
  → G4: Open Messages app & reply
  → G5: Concierge engages (anchored to TY25 inbound call handle rate)

After G5, engaged users branch:
  Path A: Book appointment → show → start → complete
  Path B: Use auth link directly → start → complete
  (Path C: Outbound SMS campaigns — separate funnel)
```

#### Adjustable assumptions
8 sliders with Low/Mid/High presets:
1. Gate 2: CTA tap rate
2. Gate 3: SMS share-of-modal
3. Gate 4: Open + reply rate
4. Appt share of engaged users
5. Direct auth share of engaged users
6. Show rate lift from SMS reminders
7. Outbound SMS volume
8. Outbound SMS conversion rate

Each slider has a confidence rating (Low / Medium) and rationale tooltip.

---

## Adding screenshots to the SMS calculator

The "How the SMS Funnel Works" section displays UX flow screenshots from the `screenshots/` folder. To show them, upload PNGs with these names to `reports/Sizing/sms-concierge/screenshots/`:

| File | Gate | What to capture |
|---|---|---|
| `g1-landing.png` | G1 | Landing page (mobile view) |
| `g2-connect.png` | G2 → G3 | Connect-with-expert modal showing Call/Text/Chat options |
| `g4a-phone.png` | G4 (form) | Phone entry + TCPA consent screen |
| `g4b-notification.png` | G4 (open) | SMS notification on phone |
| `g5-thread.png` | G5 | Active SMS thread between customer and concierge |

If a file is missing, a styled placeholder card appears instead — no errors, just a graceful fallback.

---

*To add a new sizing study, create a subfolder here with `index.html`, supporting assets, and update this README with a link. New sizing reports are scaffolded by the `interactive-sizing-calculator` skill (local: `~/.claude/skills/interactive-sizing-calculator/` · published: [CGDS Open Market](<REDACTED_INTERNAL_URL>) under `plugins/utilities/skills/`).*
