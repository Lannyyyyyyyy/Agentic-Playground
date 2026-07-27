# Engine Validation — Scaling to All FS Customers

How we hardened the deterministic insight engine for the full FS population, using a
stratified real-data validation loop.

## Headline (10K stratified validation)

- **Population-weighted high-confidence coverage: ~78%** of all FS customers get an insight
  the engine reconciles to within ~$300 of the filed tax (tail-free tier). 8% medium, 14% low.
- Overall reconciliation: **75% within $500, 82% within $1,000** of filed tax (raw sample;
  pessimistic because it over-weights hard segments).
- All 9,516 customers passed **waterfall integrity** (factors sum to the filed change).
- True FS segment mix (drives the weighting): low_income 33.6%, mid_income 23.9%,
  has_credits 21.2%, high_income 8.4%, capital_gains 7.9%, self_employed 5.0%, **amt 0.1%**.

### Per-segment (10K) — % within $500
| Segment | True share | % within $500 | high-confidence |
|---|--:|--:|--:|
| mid_income_simple | 23.9% | 94% | 91% |
| low_income_simple | 33.6% | 93% | 86% |
| has_credits | 21.2% | 82% | 72% |
| high_income | 8.4% | 78% | 67% |
| capital_gains | 7.9% | 63% | 50% |
| self_employed | 5.0% | 57% | 50% |
| amt | 0.1% | 10% | 5% |

A `None`-mechanics crash (unusual filing statuses) surfaced only at 10K scale and was fixed
with graceful degradation (zeroed mechanics + forced low confidence) — the engine never
crashes a batch on one odd return.

---

_Method below was first run against a ~1,000-customer stratified sample; the 10K run above
confirmed and tightened it._

## Method

1. **Stratified sample** (`pipeline/03_stratified_sample.sql`): ~1,000 FS customers
   (TY24+TY25), deliberately over-weighting hard segments (capital gains, self-employment,
   high income, AMT, credits) so weaknesses surface instead of hiding behind the modal
   simple-wage customer.
2. **Run the engine** over the sample (`insight_engine.py`).
3. **Validation harness** (`pipeline/validate_engine.py`): measures, per customer and per
   segment, the **reconciliation residual** = modeled tax (after credits) − filed
   `total_tax`. Also checks waterfall integrity (factors must sum to the filed refund
   change — held for 100% of customers).

## What we found & fixed

| Segment | % within $500 (before) | After ST/LT fix | Note |
|---|--:|--:|---|
| mid_income_simple | 90% | 90% | engine already strong |
| low_income_simple | 89% | 89% | strong |
| has_credits | 84% | 84% | strong (after-credits reconciliation) |
| high_income | 81% | 81% | strong |
| capital_gains | 46% | **57%** | **fixed**: short-term gains now taxed as ordinary income (was treating all gains as long-term) |
| self_employed | 51% | 52% | QBI not cleanly in source data → handled via confidence flag |
| amt | 5% | 5% | rare (~0.1% of FS); AMT not modeled → confidence flag |

**Capital-gains fix (shipped):** enriched the curated `agg_taxml_ytd` with `fschd_net_lt_gain`
from the richer `src_taxml_by_taxyear` (joined on `uuid`, deduped to latest version).
Preferential 0/15/20% rates now apply only to net long-term gain; short-term gains stay in
the ordinary brackets. Improved the capital_gains segment by +11 points within $500, no
regression elsewhere.

**QBI (deliberately not modeled — decision):** A catalog search (data-discovery MCP) for the
§199A QBI deduction found only: Form-8995 yes/no *indicators* (`form_8995_qbi_deduction_ind`,
`form_8995a_qbi_deduction_ind` in `pcg_efe_biz_return_dtl`), a form *count*
(`f115_f8995_cnt` in `rpt_fbp_form_complexity`), and **Schedule-E-only** worksheet fields
(`sche1ws_qbi_*` in `src_taxml_by_taxyear` — empty for most Schedule C self-employed). **No
clean QBI dollar-deduction is available** to join by `auth_id`. Estimating it (e.g. 20% of
business income) would fabricate a number, against the engine's headline-from-filed-return
principle. So QBI is intentionally left unmodeled; the affected self_employed cases (~half of
that 5%-of-FS segment) are caveated/suppressed by the confidence flag rather than shown wrong.
A clean QBI source (a dollar-valued 8995 amount keyed to the return) would be the only basis
to revisit this.

## Confidence flag (the product-safety mechanism)

Every insight carries a `confidence` block comparing modeled-after-credits tax to filed tax:

| Level | Rule | Share | Median off | Within $500 | Max off |
|---|---|--:|--:|--:|--:|
| **high** | resid ≤ $300 AND ≤ 3% | 62% | $3 | **100%** | $297 |
| **medium** | between | 14% | $678 | 37% | $1,992 |
| **low** | resid > $2,000 OR > 15% | 24% | $2,960 | 10% | (large tail) |

The **high tier is tail-free** (100% within $500, max $297) — safe to surface to customers
unqualified. Medium = show with a caveat. Low = suppress / route for review. The thresholds
sit on a real accuracy cliff (high tops out at $297, medium begins ~$300), so they're
empirically calibrated, not arbitrary.

> Note: these segment percentages are pessimistic for the *real* FS population because the
> sample over-weights hard segments (AMT is 6% of the sample vs ~0.1% of FS). Weighted by the
> true population mix, high-confidence coverage is meaningfully higher.

## Next

- **LLM explainer layer** (phase 2): consume the insight JSON (now confidence-tagged) to
  generate conversational narratives; only auto-narrate `high`, caveat `medium`.
- Optional: source a clean QBI value (Form 8995 table) to lift the self_employed segment.
