# Data Source Notes — FS Tax YoY Insights

<LINE REDACTED FOR PUBLIC CLONE>
within the tax product, US-only, never export real PII or commit real figures to a repo.**

## Tables

### `<REDACTED_TABLE>` — primary return-data source
- **Grain:** one selected TaxML document per `auth_id` per `tax_year` (CY/PY/P2Y), updated
  daily for consistent year-over-year comparison at the same day-of-season.
- **Already PAM-filtered** (only customers present in Product Analytics Master) and
  dedup-selected (document closest to first federal e-file accepted/attempted).
- ~191 curated columns parsed from the TaxML XML.
- **Partition:** `tax_year` (always filter on it).
- Preferred over the rawer `<REDACTED_TABLE>`, which contains all save types
  (including in-progress) with no PAM filter — many messy documents per person.

### `<REDACTED_TABLE>` (PAM) — customer / segment identity
- **Grain:** one row per `auth_id` + `tax_year`. Partition: `tax_year`.
- **Full Service identification:** `completed_sku_rollup = 'FS'` (+ `completed_flag = 1`
  for a filed return). "Assisted" (broader) = FS + DIWM BASIC + DIWM NON-BASIC + BIZ TAX PERSONAL.

### Join key
`auth_id` + `tax_year` links PAM ↔ `agg_taxml_ytd`, and links a customer's TY24 ↔ TY25 returns.

## Key columns used by the engine
See `02_pull_returns.sql.template` for the full list. Highlights:

| Concept | Column(s) |
|---|---|
| Identity / filing | `auth_id`, `tax_year`, `filing_status`, `num_dependents` |
| Income | `amount_total_income`, `amount_taxable_income`, `amount_salaries_and_wages`, `amount_capital_gain`, `amount_business_income`, ... |
| Deduction | `amount_total_deductions`; infer itemized when `num_scha > 0` |
| Tax + mechanics | `amount_total_tax`, `amount_self_employment_tax`, `amount_amt`, `amount_other_taxes` |
| Credits | `amount_total_credits` + per-credit columns (CTC, EITC, education, Saver's, foreign, PTC, ...) |
| Payments / outcome | `amount_total_payments`, `amount_estimated_tax`, `amount_refund` |

## Gotchas worth knowing

- **`agi` is IDPS-encrypted at rest.** It returns ciphertext like
  `IACI/CG-VERTICA/KEY_IDPS_...`, not a number, unless you hold decryption entitlement.
  The engine's parser treats non-numeric values as missing; use clear-text
  `amount_total_income` as a MAGI proxy for threshold tests (NIIT, Additional Medicare).
- **Sentinel/garbage values:** some numeric fields encode nulls as extreme values
  (e.g. ±1e18). Apply sanity bounds (`ABS(x) < 1e7`) when selecting cohorts; the engine
  filters anything `>= 1e9` as missing.
- **`amount_refund` is signed:** positive = refund, negative = balance due (owe).
- **No short-/long-term capital-gain split** and **no qualified-vs-ordinary dividend split**
  in this table — capital-gains tax is therefore approximate (the engine flags a likely
  short-term component when its reconstruction diverges materially from the filed tax).
- **No clean federal-withholding column:** withholding is derived as
  `amount_total_payments − amount_estimated_tax`.

## Execution backend
The runner uses `pydatalake` (SQL Warehouse, Athena fallback). The CLI auto-appends
`LIMIT`, which breaks `DESCRIBE`/`SHOW COLUMNS` and leading `--` comments — `run_sql.sh`
strips comment lines before sending. To introspect the wide schema, `SELECT * ... LIMIT 1`
and read the CSV header.
