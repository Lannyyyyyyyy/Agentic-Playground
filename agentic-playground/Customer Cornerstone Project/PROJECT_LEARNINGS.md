# Customer Cornerstone — Project Learnings & FS-Focus Pivot

> **Date:** 2026-05-12
> **Status:** Scope decision after <REDACTED> session — narrowing the project to Full Service customers only.
> **Author:** <USER>

---

## TL;DR

After two customer sessions (<USER> pilot + <REDACTED>), four things are now clear enough to act on:

1. **Scope decision: focus on Full Service customers only.** <REDACTED> is a Desktop DIY user, not an FS user — keeping her vault as a contrast case, not as part of the core cohort. Going forward, all recruiting biases toward FS.
2. **The methodology works.** Two vaults, ~20 nodes total, 6 new vocabulary types from one session, and one methodological finding (PAM-blind to desktop) — strong returns per session.
3. **Data alone is structurally insufficient.** Both subjects had decisions invisible to data; <REDACTED>'s case showed the warehouse can misclassify the entire customer at the product level.
4. **The Cornerstone Lab thesis holds.** <REDACTED> is a 100% incremental conversion opportunity that the current CRM is missing — exactly the kind of customer the Lab's 2×2 was designed to identify.

---

## Why narrow to FS customers

### The original (implicit) scope: "all TurboTax customers"

The <USER> pilot used FS-with-expert; <REDACTED> was recruited as a demographic counterweight (older / different income / joint filer). The implicit assumption was that the methodology would extend to all customer types and the vocabulary would generalize.

### What the two sessions actually showed

| Dimension | <USER> | <REDACTED> |
|---|---|---|
| Product line | TurboTax Online + Full Service | TurboTax Desktop Home & Business |
| Channel breadth | 5 channels (auth, email, phone, chat, in-person) | 1 channel (desktop UI only) |
| Expert usage | High — explicit FS purchase | Zero — 7+ years DIY |
| Decisions per year | ~12 episodic | ~8 episodic |
| Vocabulary contributions | ~12 (carryover, mispriced_anchor, etc.) | ~10 (cost_pushback, liability_ceiling_anchor, etc.) |
| Substrate dependency | Heavy on CJDM + VOC + chat transcripts | Heavy on testimony alone — data sees almost nothing |

These are not variants of the same customer ontology. **They are two different ontologies sharing only the carryover-commitment trait.** Trying to unify them into one schema would either:
- Force the FS-specific vocabulary onto desktop users where it doesn't apply, or
- Dilute the FS-specific vocabulary so much it stops being useful for FS work.

### The case for FS-only

1. **FS is the strategic product.** It's the highest-revenue, highest-touch, highest-margin tier. Customer cornerstone work on FS is directly applicable to FSO offer optimization, expert routing, retention modeling, and pricing.
2. **FS customers have rich, multi-channel data.** Calls, chats, appointments, in-person sessions, CRM responsiveness — the substrate for cornerstone reconstruction is densest for FS. Desktop users like <REDACTED> have almost no data at all.
3. **FS counterfactuals are well-defined.** "Incremental FS conversions" only makes sense as a measurable outcome when the cohort is the population that *could* convert to FS. The Lab's 2×2 sharpens dramatically when the population is well-defined.
4. **Cross-FS variance is large enough to study.** Within FS, customers vary by: returning-FS vs new-FS, complex vs simple returns, expert-heavy vs minimal-touch, in-person vs remote, jointly-filed vs solo, refund vs balance-due. That's enough internal diversity to make the vocabulary robust without diluting it across product lines.

### What we keep from <REDACTED>

<REDACTED>'s vault becomes a **boundary case document** — preserved in the project as `sarah_ty25_vault.json` but **not part of the FS core cohort**. The valuable things from her session that transfer to FS work:

1. **Methodological finding: PAM-blind for desktop.** Any FS analysis should check whether the customer ALSO uses desktop — some FS customers may have desktop interactions in their history that PAM can't show.
2. **`expert_substitute` vocabulary type.** Even FS customers may use Google + ChatGPT during their journey. Need to look for this in FS sessions.
3. **`joint_filer_solo_decider` pattern.** Applies whether the product is FS or Desktop. Need to elicit it via process language, not filing status.
4. **`deduction_anxiety` and `control_preference` traits.** FS customers' decision to use FS partially reflects these traits — opposite direction from <REDACTED>'s, but same dimension. Useful to score FS customers on these too.
5. **The pre-call → in-call reconciliation discipline.** PAM pre-call data should always be verified in the call, never trusted as ground truth.

### What we set aside from <REDACTED>

- `habitual_repurchase` (desktop-specific)
- `pre_release_shadow_drafting` (desktop-specific)
- `liability_ceiling_anchor` (self-employed-specific — may be relevant for FS Self-Employed users)
- `receipt_curation_window` (self-employed-specific)
- `multi_session_completion` (desktop-specific; FS users have continuous-session pattern)

These remain in the v0.4 vocabulary as documented types, but they're flagged as "out-of-FS-scope" and don't drive any near-term FS modeling.

---

## What "FS customers only" means operationally

### Recruiting
- Future interview subjects must be **active FS customers** in TY24 or TY25, verified via `rpt_fs_tpa_attributes` or `ae_lead_master` BEFORE booking.
- Within FS, prioritize variance:
  - **Returning FS** (like <USER>) vs **First-time FS** (winback or new-FS-from-DIY)
  - **Heavy expert-channel** vs **minimal-channel FS** (do exist — completed FS with only chat, no calls)
  - **In-person FS** vs **remote-only FS**
  - **Complex returns** (investments, treaty, multi-state) vs **simple FS** (W-2 only chose FS for the ease)
  - **Refund vs balance-due** filers
- **Avoid** Desktop-product users, DIY-only users, and Live Assisted users for the *core* interviews. They can be invited as contrast cases later.

### Data sources
Core data substrate for FS customer cornerstones:
- `<REDACTED_TABLE>` (PAM) — auth/start/complete sequence
- `<REDACTED_TABLE>` — appointments and leads
- `<REDACTED_TABLE>` — concierge calls
- `<REDACTED_TABLE>` — chats with experts
- `rpt_voc_call_chat_transcript` — call transcripts
- `<REDACTED_TABLE>` — appointment details
- `rpt_fs_tpa_attributes` — FS journey milestones
- `<REDACTED_TABLE>` — CRM campaign delivery

Note: `<REDACTED_TABLE>` remains the email → auth_id resolver.

### Vault schema implications
- The `subject.<REDACTED_TABLE>` field should explicitly capture FS-vs-DIY history per tax year
- `context_refs` should always include the active FSO/FS offers for the tax year — this is the registry entity most relevant to FS customer decisions
- `incremental_under_baseline` is most useful for FS-touching nodes; it should be populated densely for `expert_engagement`, `pricing`, and `completion` phase nodes
- The Cornerstone Lab simulator can be re-scoped: the eligible population is FS-eligible customers (excludes returning-FS for the $150 offer specifically)

### Interview craft (transferred from <REDACTED> lessons)
- Always verify the product in Block 1 — don't assume the data label
- Get the personal-data items (email, account verification) done BEFORE the call
- Save offer disclosures for after the data collection (or skip)
- Probe driver-ordering when multiple drivers surface together

---

## Project findings summary (updated as of 2026-05-12)

### From the <USER> pilot
1. Without testimony, the warehouse misrepresents customer decisions ~60% of the time
2. Intuit has 5 concurrent identity concepts that don't fully reconcile
3. Operational system records masquerade as customer decisions (the phantom appointment)
4. Identity stitching breaks on multi-phone customers (work-phone shadow)
5. Customer-expert phone transcripts contain decision moments that compress to 30 seconds (<USER>'s 8-min context load → 30-second commit)
6. Three-actor decisions: customer + expert + CRM, with no actor-of-record
7. The mispriced anchor: agent quoted FSO price to ineligible customer — <USER> absorbed the $59 delta silently

### From the <REDACTED> session
8. **The warehouse is product-specific, but the customer isn't.** PAM-only analyses systematically misclassify desktop-product users as low-engagement online prospects. A whole class of customers (desktop loyalists) is invisible to the online-product warehouse.
9. **Familiarity-stability is a retention feature for desktop power-users.** <REDACTED> explicitly cited "the process hasn't changed in several years" as a positive. **CORROBORATED by Fred ("the product is getting better... I just kind of set it and forget it").** This pattern is 2-of-3 vaults; appears to be Desktop-specific.
10. **ChatGPT/Google is the de-facto Intuit expert substitute for DIY users.** <REDACTED> uses cross-source LLM/search verification specifically because TurboTax's in-product explanations are "broad or vague." **CORROBORATED by Fred** ("I might use chat GPT... I would just like, oh, that's an idea. And now I'm going to verify it with something else"). Now confirmed across both Desktop-DIY subjects.
11. **Filing-jointly ≠ deciding-jointly.** Joint filers can have a solo-decider pattern. Joint-decision dependency must be elicited from process language ("we sat down together"), not from filing status ("yes, jointly").
12. **The FSO offer is failing to reach eligible customers in adjacent products.** <REDACTED> was eligible, had never heard of it, and is the exact target persona — but received zero CRM campaigns at her registered email.

### From the Fred session (new, 2026-05-13)
13. **FSO marketing misses Desktop H&B users systematically (not just <REDACTED>).** <REDACTED> and Fred — two unrelated Desktop H&B customers — both said they didn't know about the FSO $150 offer. This is a pattern across three independent data points (<REDACTED>'s zero CRM, Fred's "I must have missed that," <USER>'s zero campaigns for the offer). Action: FSO marketing channel-mix should be audited; a desktop-aware delivery vector (in-product banner during the activation key entry?) should be tested.
14. **Filing-completion date is conditional on refund-vs-balance-due for some filers.** Fred articulated this explicitly: "if I'm getting a refund, I will file right away. And then if I'm not, I might as well just wait." Most analytics treat completion date as a single decision; this is wrong for at least one segment. Implication: customers in balance-due states will systematically appear "later" than refund-state customers, even though their decision-making is equally early. This biases any "speed of filing" segmentation.
15. **`willingness_inelastic` is a distinct trait from price-inelasticity and eligibility-ineligibility.** Fred would not switch to FSO at $150 even though he's paying $250-$400 for desktop. All three traits produce zero-incremental-revenue in the Cornerstone Lab, but for different reasons. The Lab's filter logic needs to distinguish them: <USER> was the *eligibility* false-positive; <REDACTED> was the *awareness* false-positive (would convert if reached); Fred is the *willingness* false-positive (would not convert even if reached).
16. **Email-as-low-grade-anchor: emails can produce attributed cognition without producing measurable click events.** Fred credited the November "TurboTax is ready" email as his mid-January trigger, even though he never opened or clicked it. Click-attribution misses this entirely. This is the first piece of evidence that CRM "soft attribution" is real and measurable via testimony — even though analytics call it a "failure."
17. **Desktop users will use product-internal expert support for tactical questions but route tax-strategy questions to ChatGPT/Google.** Fred used TurboTax's click-to-callback for "where do I enter this furnace deduction" but routes "is this deduction even allowed" through ChatGPT. Two routes, two cognitive sub-modes — relevant for expert-service product strategy.

### From the first FS-abandoner session: <REDACTED> Blue (2026-05-14)
18. **The single highest-leverage moment in the entire FS journey is the refund-reveal message.** <REDACTED> abandoned FS the instant the expert delivered her refund number ($1,500 vs. her $3K-$4K+ expectation). The expert was technically correct — a second-tier review confirmed the number — but the customer mentally checked out the moment the number landed. **The technical-accuracy paradox:** in this case, perfect competence still produced abandonment. Currently the refund-reveal moment has no special product treatment. This is the most actionable single finding the project has produced.
19. **FS abandoners often report high satisfaction even after leaving.** <REDACTED>'s literal answer to "what could TurboTax have done differently to keep you?" was: "Nothing. They actually do— I actually really like TurboTax." NPS / CSAT surveys from FS abandoners will systematically over-report customer health. **Sentiment is decoupled from revenue for this cohort.** Retention modeling must rely on behavior, not survey signal.
20. **Bank-as-tax-channel is a structurally different competitor than product-vs-product.** <REDACTED> switched to Chime (her bank's free in-app tax prep) — not on price (FS at $250 vs Chime at $0 wasn't the trigger), but on the refund-amount discrepancy + the bank's trust transfer + the in-app promo timing. The competitive vector is *bank affiliation*, not *tax product features*. Intuit's FS product strategy does not currently compete on this terrain.
21. **`one_year_switch_not_defection` is a customer classification not currently in any retention taxonomy.** <REDACTED> explicitly said: "TurboTax will forever be my go-to to do my taxes unless [Chime] offers it again." She will return automatically if her competitor's offering disappears. This is fundamentally different from a true defector. The Cornerstone Lab needs a separate filter to distinguish these two types of churn — they have radically different winback economics.
22. **Family-network advisors (e.g., mom) are sometimes the trigger for substitute-path search.** <REDACTED> would not have sought a second opinion without her mom saying "that's a little low." Family decision-network actors are completely invisible to product analytics but appear as decision triggers in abandonment narratives. Worth flagging because retention-risk-scoring currently has no signal for "customer has trusted external advisor."

### From the 2nd-pass analysis on <REDACTED>'s two refunds (TT $1,500 vs Chime $2,400)

### Methodology failure — discovered 2026-05-14, the project's most uncomfortable finding

24. **Analyst hallucinations can fabricate customer-cornerstone facts that propagate as if true until a customer flags them.** On 2026-05-14, the pilot subject (<USER>) flagged that his actually-paid amount was ~$105 (FSO $150 promotion with 30% Intuit employee discount), not the **$209** claimed throughout this project. PAM `total_revenue` confirms $105 exactly. The Mar 11 call transcript never mentioned $209 anywhere. **The $209 number, its `transaction_record` source citation, and the entire `mispriced_anchor` narrative built around it were fabricated by the analyst during Round 1 vault construction and propagated across 7 files for 5 days before being caught.**

    What this means for the project methodology:
    - **The "without testimony, the warehouse misrepresents ~60%" finding has a companion failure mode:** without ground-truth data checks, analyst reconstructions can *invent* decisions that look like settled fact. Testimony alone is insufficient; data alone is insufficient; AND analyst inference without verification can corrupt both.
    - **The `mispriced_anchor` decision-vocabulary type is now invalidated for <USER>** (its only supporting example in the project). Whether the pattern is real for any customer is now an open question. May need to be retracted from v0.6 vocabulary entirely unless re-grounded.
    - **Cross-vault references compound risk.** Fred's synthesis, <REDACTED>'s synthesis, <REDACTED>'s synthesis, and the fs_abandoners README all cited the $209 figure as a benchmark for comparison. One fabricated number in the pilot vault became four downstream fabrications.
    - **Inspector content in the cornerstone-vault.html visualization carried the fabrication to a user-facing surface.** The phrase "transaction_record: $209 charged 2026-03-13" was rendered to anyone clicking n_11 on the page. Public-facing visualizations need stricter source verification than analytical documents.

    **Mitigation now standard practice:**
    - Every vault node citing a `transaction_record` evidence source MUST be verified against PAM `total_revenue` or comparable structured source BEFORE the vault is committed
    - The "second pass first" discipline (developed during <REDACTED>'s chat-transcript discovery) is now extended: do a ground-truth data pull on every monetary claim before publication
    - Audit trail kept in `data/vaults/CORRECTIONS_LOG.md` — every factual retraction logged with what was wrong, what's true, how the fabrication happened, and what's preserved vs. retracted
    - Re-pull PAM ground-truth for <REDACTED>, Fred, <REDACTED>, and <REDACTED> as a backstop — verify their monetary claims weren't similarly fabricated

    **The honest meta-finding:** This is the kind of failure mode that justifies the Customer Cornerstone methodology in the first place. The project exists because the warehouse alone misrepresents customers; testimony alone misrepresents customers; **and now we have evidence that analyst syntheses can misrepresent customers too**. The mitigation is the same in all three cases: cross-source verification before publication.

---

### From the 2nd-pass analysis on <REDACTED>'s two refunds (TT $1,500 vs Chime $2,400)

### From the 2-vault FS-abandoner cohort (<REDACTED> + <REDACTED>, 2026-05-15)

27. **`outcome_violates_expectation` is THE trigger for FS abandonment — and it works on BOTH sides of the refund/owe line.** <REDACTED> abandoned on a $1,500 refund (expected $3-4K+); <REDACTED> abandoned on a tax-owed amount roughly 2x his prior years. **Two different valences, same trigger archetype.** The vocabulary should treat refund-side and owe-side as sub-types of a single trigger.

28. **The `<REDACTED_QUEUE>` (abandonment-risk routing queue) catches abandoners — both <REDACTED> and <REDACTED> were routed through it.** 2-vault confirmation. Intuit's system pre-flags abandonment risk correctly. **The system's prediction is good. The intervention assigned to those customers is not saving them.** Worth flagging to the FS retention team: what differentiates this queue from the standard pooled queue, and is that differentiation producing measurable retention lift?

29. **`expert_chat_unread_ind = True` is a measurable abandonment signal.** 2-vault confirmation — both <REDACTED> and <REDACTED>'s FS journey records show this flag at abandonment. The flag could potentially be wired into a real-time retention-intervention pipeline ("customer has been silent for N days with an unread expert message" → trigger outreach).

30. **`competence_signal_failure` mechanism varies but trigger is universal across FS abandoners.** <REDACTED>'s was new-hire-reciting-just-learned-answers. <REDACTED>'s was perceived-AI-tone-inconsistency. Both produced the same retention failure. **The product implication: it's not about expert training quality OR AI deployment specifically — it's about expert TONE CONSISTENCY across messages, especially in the high-stakes follow-up after outcome delivery.**

31. **`expert_perceived_as_AI` is a new failure mode for sophisticated customers.** <REDACTED> is a tech professional who uses AI daily; he detected (or perceived detecting) tone signatures and concluded AI involvement. The TRUE cause (real expert giving bad responses vs. actual AI chatbot) doesn't matter — the trust failure is identical. **As AI adoption inside customer service grows, this failure mode will grow with it.** First documented case in the project; worth tracking in future vaults.

32. **Substitute paths cluster into 2 archetypes for FS abandoners:**
    - **Bank-integration (<REDACTED> → Chime)** — discovered competitively; free; bank trust transfer; high friction for Intuit to compete on directly
    - **Pre-existing CPA (<REDACTED> → his long-time CPA)** — 1-email-away; multi-year relationship; near-zero friction substitute
    Both are externally-invisible to Intuit's data world. **Customers with pre-existing CPA relationships have the lowest switching cost away from FS** — they should be flagged as the highest-attrition-risk archetype in the abandonment-risk queue.

33. **`loyalty_after_abandonment` is the FS-abandoner archetype's defining post-decision trait.** 2-vault confirmed — both <REDACTED> and <REDACTED> stayed brand-positive after walking. *"TurboTax will forever be my go-to"* (<REDACTED>) and *"I do like Intuit overall as a company"* (<REDACTED>). **Sentiment-revenue decoupling is structural.** NPS / CSAT surveys of FS abandoners systematically over-report customer health. Retention modeling should rely on behavior signals (engagement decay, doc-upload status, chat-message-unread-state) rather than satisfaction signals.

34. **`one_year_switch_not_defection` is the dominant FS-abandoner future-intent pattern.** Both <REDACTED> and <REDACTED> stated they'd try TT/DIY again in TY26. <REDACTED> was conditional on competitor pricing (Chime); <REDACTED> was unconditional ("I'll keep trying"). **The Lab's 2×2 needs to formally distinguish these from true defectors — they have radically different winback economics.**

35. **The Correctness–Satisfaction Inversion may apply ASYMMETRICALLY.** For <REDACTED>, the TT calculation was QRT-confirmed correct, making the Chime substitute likely an over-claim → Inversion supported. For <REDACTED>, TT had NO QRT review; his CPA has multi-year context (NY+CA tax rate similarity, known income history) that TT may have lacked. **The Inversion is a hypothesis to investigate, not a confirmed pattern, for <REDACTED>.** The 2-vault evidence so far: 1 case where the Inversion likely applies, 1 case where direction is uncertain. Worth flagging that the methodology shouldn't be over-generalized.

---

### Backstop audit results — 2026-05-14

26. **Backstop PAM verification covers all 4 vaults; reveals 1 additional moderate correction.** Following the $209 fabrication, all four vaults were audited against PAM ground truth. Findings:
    - **<REDACTED>'s vault is the cleanest** — all PAM-verifiable claims match. The pattern: <REDACTED> had a **pre-call snapshot doc** written from PAM BEFORE the synthesis. Procedural discipline paid off.
    - **<USER>'s vault has the most errors** — built narrative-first without pre-snapshot. Beyond the $209 fabrication, **a second discrepancy was found: the "Mar 13 in-person FS session" framing**. PAM `first_completed_date = 2026-03-23` (not Mar 13); FS journey says Mar 13 was `fs_firstwelcomecallhandleddate` (i.e., the welcome call, not the in-person session). The actual filing happened Mar 23. This may or may not be a fabrication — depends on whether <USER> actually had an in-person session at all. Flagged for user confirmation, not yet retracted.
    - **<REDACTED>'s vault has 1 trivial 11-second timestamp drift; otherwise clean.** The $1,500 vs $2,400 Chime finding (#25) holds.
    - **<REDACTED>'s pre-snapshot has 1 over-confident inference:** I interpreted `taxprep_method_description = "Somebody filed for me"` as evidence of an off-platform CPA filing TY24. PAM backstop reveals <USER> ALSO has this string for a year when an FS expert filed for him — meaning the phrase doesn't reliably distinguish off-platform from in-platform-FS. Inference softened.
    
    **The pattern is methodological:** pre-snapshot discipline = clean vault; narrative-first = fabrication risk. <USER>'s vault, built without a pre-snapshot at the start of the project, accumulated the most undetected errors.
    
    **`mispriced_anchor` formally retracted from project vocabulary** (see `data/decision_vocabulary_v0.3.json` retracted_vocab_types array). Replacement: `pricing_anchored_ceiling` (already in v0.3) captures the real <USER> pricing finding — customer interprets promo price as upper bound.

---

### From the 2nd-pass analysis on <REDACTED>'s two refunds (TT $1,500 vs Chime $2,400)

25. **The Correctness–Satisfaction Inversion: abandonment doesn't always mean the abandoner found a better answer.** <REDACTED> abandoned the technically-correct TT refund ($1,500, confirmed by senior QRT expert review of CTC + EIC + Saver's Credit math) for a $2,400 Chime refund that almost certainly contains a $900 EIC over-claim. **The customer's intuitive heuristic — "this feels wrong, get a second opinion" — worked AGAINST her** because the original answer was rule-correct, just disappointing. The substitute that "felt right" likely produced a deferred IRS liability. This is a structural pattern, not a <REDACTED> quirk:
    - Customer satisfaction and answer correctness can be *inverted* — the satisfying answer can be the wrong one
    - Free DIY software has historically over-credited EIC at higher rates than expert-prepared returns (lighter qualifying-child verification flows)
    - The IRS audits ~3% of EIC claims annually with multi-year lookback; over-claims surface 2-3 years downstream as clawback letters with interest + 25% accuracy penalty
    - **The Cornerstone Lab's 2×2 needs a fifth quadrant:** customers who abandoned and got a worse *long-term* outcome they don't know about yet
    - **Retention framing for FS:** "FS gives you the right refund, not the biggest one — the biggest one is sometimes wrong." This is a *protective* framing for the expert role that current product positioning doesn't use.
    - **Methodology implication:** Post-hoc 2-3 year follow-up with FS abandoners who switched to free DIY substitutes is high-value research — the audit-outcome data would close the loop on whether the substitute path was actually correct

### Methodology meta-finding (updated for 3 vaults)
**N-vault evidence pattern.** When a vocabulary type appears in N vaults, our confidence in it scales superlinearly:
- 1-vault: hypothesis only
- 2-vault: candidate pattern (probably real, may be subgroup-specific)
- 3-vault: robust pattern (treat as reliable across customer archetypes)

**4-vault confirmed (most reliable patterns in the project):**
- `carryover_commitment` — <USER> (3 yrs FS), <REDACTED> (7+ yrs Desktop), Fred (15+ yrs Desktop), <REDACTED> (FS loyalist even after abandoning)
- `post_completion_quiet` — All four confirm; even <REDACTED> (who switched products) showed post-Chime-filing quiet

**2-of-3 confirmed (Desktop/DIY-specific subgroup pattern):**
- `expert_substitute` (ChatGPT/Google verification) — <REDACTED> + Fred, NOT <USER>
- `multi_session_completion` — <REDACTED> + Fred, NOT <USER> (continuous-session FS)
- `deduction_anxiety` (at varying intensities) — <REDACTED> (5/5), Fred (2/5), <USER> (not applicable)
- `familiarity_stability_as_feature` — <REDACTED> + Fred

**1-of-3 (still customer-specific):**
- `mispriced_anchor` (<USER> only)
- `liability_ceiling_anchor` (<REDACTED> only — self-employment-specific)
- `pre_irs_open_setup` (Fred only — extreme-planner-specific)
- `refund_conditioned_submission_timing` (Fred only — needs another planner-archetype to corroborate)
- `willingness_inelastic` (Fred only — but is the project's first clean articulation of the FS-resistance archetype, so noteworthy)

---

## What's next

### Near-term (2 weeks)
1. ~~**Fred Ramos session**~~ — DONE 2026-05-13. Fred turned out to be Desktop H&B (not FS); vault preserved as second boundary case, contributing 7 new vocab types and 3-vault confirmation of `carryover_commitment` + `post_completion_quiet`.
2. ✅ **FS-Abandoner cohort sourced (2026-05-14).** Externally-conducted IDIs by other teams in 2026 are being shared. **This is the unblock for the FS recruiting urgency** — FS abandoners are a higher-leverage cohort than completed FS customers because they include the discrete abandonment moment, which is the single most decision-relevant event for retention modeling. New cohort folder is `data/fs_abandoners/`. See `data/fs_abandoners/README.md` for cohort framework and pending items.
3. **Bump decision vocabulary to v0.5** with all <REDACTED> + Fred contributions. Tag each entry with its evidence-count (1-of-3, 2-of-3, 3-of-3).

### Medium-term (1 month)
4. **Build a 4-vault FS cohort** — but with a new composition: <USER> (completed FS) + 2-3 FS-abandoners (late-stage drop-off, externally-conducted IDI source) + 1 first-time FS (winback or new-FS-from-DIY, ideally <USER>-conducted to maintain methodological control). The FS-abandoner cohort is more leverage-dense than a 4-completed-FS cohort because it includes the discrete abandonment moment.
5. **Update Cornerstone Lab to FS-only population.** The simulator's eligible population becomes FS-eligible customers; the 2×2 sharpens. **FS-abandoners populate the `FS · non-FS` (cannibalization risk) quadrant** — the most decision-relevant quadrant for FSO product strategy.
6. **Document the desktop-PAM blind spot in ARCHITECTURE.md** as a v0.1 known issue.
7. **Document the externally-conducted IDI methodology in ARCHITECTURE.md.** Different from <USER>-conducted 25-min sessions in: (a) interviewer is not the analyst, (b) question structure follows a formal IDI guide rather than evolved per-subject, (c) data substrate richer (typically 60-90 min vs 22 min), (d) provenance of insights needs careful attribution.

### Longer-term (3+ months)
7. **Cross-customer pattern detection.** With 4+ FS vaults, look for shared edge patterns (e.g., does the "8-min context load" trait reliably predict expert engagement depth across FS customers?).
8. **Productionize the methodology.** When 4-vault patterns hold, document a repeatable "build an FS customer cornerstone in 30 minutes" workflow for analyst use.

---

## Open questions to resolve before the next FS session

1. **Recruiting source.** Where do FS customer interview subjects come from? Need a pipeline. Options: VOC opt-in lists, post-FS-completion follow-up email, paid customer research.
<LINE REDACTED FOR PUBLIC CLONE>
3. **What's the minimum viable cohort size for the Cornerstone Lab to produce defensible counterfactuals?** Right now, with 1 FS vault (<USER>) plus <REDACTED>-as-contrast, the Lab uses analyst-prior sensitivities. Probably need 4-8 FS vaults before the math is grounded in observed variance.

---

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-05-12 | Narrow scope to FS customers only | After 2 sessions, the vocabulary fragments by product line; FS is strategically highest-value and has the densest data substrate |
| 2026-05-12 | Keep <REDACTED>'s vault as boundary case, not core cohort | Her ontology is genuinely different; preserving the artifact preserves the methodological finding without polluting the FS cohort |
| 2026-05-12 | Update Fred's question sheet with <REDACTED>-learnings | Specific interviewer-craft improvements: verify product early, no mid-session personal data, no offer pitches mid-session, probe driver ordering |
| 2026-05-13 | Keep Fred's vault as second boundary case | Fred is Desktop H&B with no FS history; per the FS-only scope decision, he's preserved as the `willingness_inelastic` archetype but not part of the core FS cohort |
| 2026-05-13 | Add `cohort_status` field to vault schema | Vault JSON now distinguishes `core_fs` from `boundary_case_not_core_fs`. Allows the Cornerstone Lab to filter by cohort programmatically. |
| 2026-05-13 | Add 7 new vocabulary types from Fred | `pre_irs_open_setup`, `refund_conditioned_submission_timing`, `product_internal_expert_use`, `willingness_inelastic`, `income_first_expense_later`, `consistency_anchoring`, `email_as_low_grade_anchor` |
| 2026-05-13 | Graduate `carryover_commitment` and `post_completion_quiet` to "reliable" status | 3-vault confirmation. First two vocab types to clear the 3-vault evidence threshold. |
| 2026-05-14 | Add FS-Abandoner cohort to the project | Externally-conducted IDIs of FS customers who reached late milestones but didn't file with FS. Most-decision-relevant cohort yet — they include the discrete abandonment moment, which is the single most predictive event for retention modeling. Folder structure staged in `data/fs_abandoners/`. |
| 2026-05-14 | Add `cohort_status` value `core_fs_abandoner` to vault schema | Three values now: `core_fs` (completed FS, <USER>-conducted), `core_fs_abandoner` (FS abandonment, externally-conducted), `boundary_case_not_core_fs` (Desktop/DIY contrast). Lets Lab filter by cohort. |
| 2026-05-14 | Built <REDACTED> vault — first `core_fs_abandoner` | 13 nodes, 14 edges, 16 new vocab types. The refund-reveal moment (n_07) is the highest-leverage trigger surfaced anywhere in the project. |
| 2026-05-14 | Five findings added (18-22) | The refund-reveal trigger, sentiment-revenue decoupling, bank-as-tax-channel competition, `one_year_switch_not_defection` archetype, and family-network-advisor invisibility. |
| 2026-05-19 | Built <REDACTED> vault — third `core_fs_abandoner` | 13 nodes, 13 edges, 14 new vocab types. Verification-gate trigger (payment-before-review) independently confirmed in expert-internal chat. Best 3-source data triangulation in the project. |

---

### From the 3-vault FS-abandoner cohort (<REDACTED> + <REDACTED> + <REDACTED>, 2026-05-19)

28. **The "Client Review milestone abandonment" pattern is now 3-vault confirmed — AND multi-trigger.** All three FS abandoners reached the same FS journey milestone (`fs_currentmilestone = Client Review`), all three were routed through the same abandonment-risk queue (`<REDACTED_QUEUE>`), and all three have unread expert messages in the system. **But each abandoned for a different reason:**
    - **<REDACTED>** — `refund_amount_violates_expectation` ($1,500 vs $3-4K+ expected, refund-side)
    - **<REDACTED>** — `tax_owed_violates_expectation` (~2x his usual, owe-side) + `tone_inconsistency_breaks_trust`
    - **<REDACTED>** — `payment_before_review_protocol` (the verification gate)
    
    **The pattern conclusion:** Client Review is THE high-attrition milestone, and abandonment trigger is multi-modal. A single retention intervention won't fix all three. **The FS retention team needs three distinct interventions, not one.**

29. **Intuit's at-risk routing identifies FS abandoners correctly but the intervention doesn't retain them.** All 3 FS abandoners were routed through `<REDACTED_QUEUE>`. Welcome calls in this queue range from 12 min (<REDACTED>) to 67 min (<REDACTED>) to 41.5 min (<REDACTED>) — much longer than the standard ~3-minute pooled welcome calls. **The routing is sensitive (catches risk) but the retention treatment isn't specific (doesn't fix the underlying trigger).** Possible explanations:
    - The queue extends conversation time but doesn't differentiate by trigger type
    - The agents in this queue may have inconsistent training (<REDACTED>'s was a new-hire; <REDACTED>'s was reassigned)
    - The treatment may be designed for one trigger (refund disappointment) and fail for others (verification, owe-side)
    
    **Actionable:** the queue routing log + abandonment-trigger taxonomy could power a trigger-aware intervention layer. <REDACTED>'s verification gate, for example, has a clear product-level fix (pre-payment preview).

30. **Customer-facing chat is systematically missing from the warehouse; expert-internal consultations are not.** 3-vault confirmation (<REDACTED>, <REDACTED>, <REDACTED>) that `<REDACTED_TABLE>` captures **expert-back-office coordination** but not customer-facing chat. The asymmetry creates a methodological gap: we can see how experts coordinate but not how customers express the moments of disengagement. The <REDACTED> case is particularly striking — his expert's chat with the senior is the most detailed evidence of his verification-gate trigger, and it's a conversation HE WAS NEVER PART OF. **For customer cornerstone projects, the project should request access to the FS product DB chat content — currently only product analytics see it.**

31. **CRM `cid_master` undercounts FSO email delivery by an unknown but non-trivial amount.** 5-vault confirmation (<USER>, <REDACTED>, Fred, <REDACTED>, <REDACTED>): `cid_master` returns 0 rows for every email queried, yet customers describe receiving emails ("around January I was getting these emails"). The warehouse table either misses transactional email or only captures specific campaign types. **Any FSO marketing analytics built on `cid_master` is undercounting.**

32. **The `one_year_switch_not_defection` archetype is now 2-of-3 confirmed AND has a product-level fix pattern.** <REDACTED> would return to TT if Chime stops offering free tax prep; <REDACTED> would return if FS adds pre-payment preview. **Both abandoners describe specific, product-implementable conditions for return.** This makes them the highest-ROI winback targets — winback marketing can credibly say "we fixed the thing." This is fundamentally different from a "we're sorry, here's a discount" winback, which doesn't address the cause.

33. **The verification-gate finding is the cleanest data-triangulated finding in the project.** <REDACTED>'s "payment-before-review" abandonment trigger is confirmed by:
    - **Testimony:** <REDACTED>'s own verbatim quote
    - **FS journey data:** Client Review milestone reached, fs_engagementstatus REVOKED
    - **Independent operational data:** Senior expert's verbatim guidance to <REDACTED>'s expert ("Step 1 is where they pay Step 3 is review") + named case summary
    
    Three independent sources, same conclusion. **This is the project's gold-standard finding example** — any future finding aspiring to high-leverage status should aim for similar triangulation.
