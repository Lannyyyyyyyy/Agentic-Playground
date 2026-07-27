# GED — FS Tax Year-over-Year Insights Agent

A prototype agent that explains, in plain language, **why a customer's refund or balance
due changed from one tax year to the next** — decomposing the change into income,
withholding, credits, deductions, and itemized tax mechanics (regular-bracket tax,
capital-gains tax, self-employment tax, Additional Medicare Tax, NIIT), every factor
quantified and **summing exactly to the filed result**. Grounded in the customer's filed
TaxML and in IRS inflation-adjustment parameters.

This folder is a **complete, runnable pipeline**. It ships with **synthetic sample data**
so you can run the whole chain end-to-end without any real customer data.

```
  cohort select -> pull returns -> insight engine -> insight JSON -> LLM explainer -> narrative
  (PAM + TaxML)    (TY24 + TY25)   (compute+enrich)  (+confidence)   (Opus 4.6,       (FS surface)
                                                                      grounded+verified)
```

**Layers:**
1. **TaxML adapter** (`taxml_adapter.py`) — ingests **native TaxML XML** (the real
   production format: an outer envelope whose `<documentBody>` holds an HTML-escaped inner
   tax-form XML). Flattens every form/field/value and maps to the engine's flat schema.
   This is the real ingestion front-end — `./run_pipeline.sh ingest ty24.xml ty25.xml`.
2. **Deterministic engine** (`insight_engine.py`) — computes exact, reconciled tax figures
   and a fully-attributed driver waterfall. Carries a **confidence flag** (high/medium/low)
   per customer. Validated on a 10K stratified sample (~78% of FS get high-confidence).
3. **LLM explainer** (`explain_insight.py`) — rephrases the grounded JSON into warm prose
   via Opus 4.6, **gated by confidence** (narrate high, caveat medium, suppress low) and
   **number-verified** (any dollar figure not in the source JSON is rejected → safe
   template). The engine owns the numbers; the model only owns the words.

> **Ingestion:** the production input is TaxML XML per return. `taxml_adapter.py` prefers
> TaxML *semantic* field tags (`TOTTAX`, `W2WAGES`, `TOTPAY`, `HREFDUE`, `STDDED`, ...) over
> positional IRS line numbers (which vary by TaxML build). Returns for the same person across
> years share `updatedByAuthId`, which pairs them. Verified end-to-end on real TY24/TY25
> returns (waterfall reconciled to the filed figures); synthetic fixtures in `sample_data/`.

<LINE REDACTED FOR PUBLIC CLONE>

This pipeline reads **real customer tax-return data**. Rules:
- **In-product use only**, **US-based access**, no export of real PII.
- **Never commit real data or figures.** `.gitignore` excludes `cohort_auth_ids.txt`,
  `data/`, and `output/`. Only synthetic samples + sanitized code live here.
- `auth_id`s are pseudonymous internal keys (not SSNs/names). The HTML dashboard relabels
  customers as "Customer A/B/C…" via `config.json`, never raw IDs.

## Quick start (synthetic — no real data)

```bash
./run_pipeline.sh demo      # synthetic CSV -> engine -> dashboard.html
open dashboard.html
```

## Real run (against the data lake)

Requires `pydatalake` (or adapt `pipeline/run_sql.sh` to your SQL backend) + access to
`<REDACTED_TABLE>` and `<REDACTED_TABLE>`.

```bash
# 1. Review a candidate cohort (diverse archetypes). Copy the auth_ids you want.
./run_pipeline.sh select

# 2. Put chosen auth_ids (one per line) in cohort_auth_ids.txt  (gitignored)
echo "123...\n456..." > cohort_auth_ids.txt

# 3. Pull TY2024 + TY2025 detail  -> data/returns.csv  (gitignored)
./run_pipeline.sh pull

# 4. Build insight JSON + markdown reports  -> output/  (gitignored)
./run_pipeline.sh insights

# 5. Validate accuracy by segment (+ population-weighted coverage)
./run_pipeline.sh validate

# 6. Generate conversational narratives (offline mock; or live Opus 4.6)
./run_pipeline.sh explain
#   live: EXPLAINER_BACKEND=llm LLM_BASE_URL=<gateway> ./run_pipeline.sh explain

# (optional) Render the demo dashboard  -> dashboard.html
./run_pipeline.sh dashboard
```

## Layout

```
run_pipeline.sh            orchestrator (select|pull|insights|validate|explain|dashboard|demo)
build_html.py              insight JSON -> self-contained HTML dashboard (demo viewer)
config.json                customer labels + display order + banner/footer
requirements.txt           deps for the LIVE explainer backend (core pipeline is stdlib-only)

pipeline/
  run_sql.sh               pydatalake runner (--limit 0 = no cap; handles CLI quirks)
  01_select_cohort.sql     diverse-archetype cohort picker (no IDs hardcoded)
  02_pull_returns.sql.template   full TY24/TY25 detail pull (__AUTH_IDS__ placeholder)
  03_stratified_sample.sql       stratified validation sampler (over-weights hard segments)
  04_enrich_qbi_ltgain.sql       net_lt_gain enrichment from richer src table (uuid join)
  05_true_segment_mix.sql        true FS segment proportions (for population weighting)
  taxml_adapter.py         INGESTION: native TaxML XML -> engine-ready CSV (semantic-tag map)
  insight_engine.py        DETERMINISTIC engine: compute + enrich + confidence flag
  validate_engine.py       reconciliation harness: per-segment accuracy + pop weighting
  explain_insight.py       LLM explainer: grounded + confidence-gated + number-verified

reference/
  tax_law_reference.json   TY2024/TY2025 IRS parameters (machine-readable)
  TAX_LAW_NOTES.md         how law params drive the decomposition
  SCHEMA_NOTES.md          data sources, keys, gotchas (encrypted AGI, sentinels, ...)
  VALIDATION.md            10K validation results + confidence calibration

sample_data/
  make_sample.py           generates the synthetic returns CSV (built from dicts)
  returns_sample.csv       3 synthetic customers (new dependent / investment / self-employment)

sample_insights/           synthetic insight JSON (also usable directly by build_html.py)
```

## The insight JSON contract

The engine emits one JSON object per customer — the **agent-input contract**. The
`what_changed.factors` form a waterfall whose `impact_on_refund` values sum exactly to
`actual_refund_change`; `tax_mechanics` itemizes the tax into named components so the
breakdown is explainable rather than a black box. See `sample_insights/*.json` for the
full shape, and `reference/TAX_LAW_NOTES.md` for the decomposition method.

## Design principles

- **Headline numbers always come from the filed return** (`amount_total_tax`,
  `amount_refund`) — the explanation never contradicts what was filed.
- **Every dollar of the YoY change is attributed** to a named, plain-language cause; the
  residual shrinks to QBI/AMT/rounding and is labeled honestly.
- **Lead with what happened**, dollar as supporting evidence.
- **Templated narrative** (not LLM) for reproducibility — but the JSON is built to feed an
  LLM layer for conversational explanations and follow-up Q&A.

## Known limitations

- TaxML lacks the short-/long-term capital-gain split and qualified-dividend split →
  capital-gains tax is approximate (flagged when reconstruction diverges).
- QBI and AMT are not computed explicitly (absorbed into a labeled residual).
- HoH/MFS bracket tables + LTCG breakpoints in the law reference are standard published
  figures; re-verify against the cited IRS Rev. Procs. before production use.

## Extending it (roadmap)

- **Expert actions:** join FS expert/engagement tables on `auth_id`; add an
  `expert_actions` block ("your expert moved you to itemized, saving $X").
- **Customer–expert calls & chats:** attach summarized interaction context to ground
  *why* a life event happened.
- **LLM agent layer:** consume the insight JSON to generate conversational narratives and
  answer follow-ups.
