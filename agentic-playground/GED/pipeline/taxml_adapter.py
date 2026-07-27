#!/usr/bin/env python3
"""
TaxML XML -> engine-schema adapter.

The REAL ingestion format (production) is native TaxML: an outer XML envelope
(`TaxReturnWithEntityInfo`) whose <documentBody> contains an HTML-ESCAPED inner
XML document (`TaxReturns > USIndividualTaxReturn > <REDACTED_CHANNEL_ID>`) holding every
IRS form as an element. Each field looks like:

    <FORM>
      <FIELDTAG tpsType="dollar">
        <value computed="true">25356.</value>
      </FIELDTAG>
    </FORM>

This adapter:
  1. parses the outer envelope,
  2. unescapes + parses the inner tax-form XML,
  3. flattens every form/field/value into {FORM.FIELD: number},
  4. maps that to the flat field dict insight_engine.py already consumes
     (amount_total_tax, amount_total_income, filing_status, ...).

It produces the SAME schema the engine reads from agg_taxml_ytd, so the engine
needs no changes — this is a drop-in front-end for real TaxML files.

Field mapping prefers TaxML SEMANTIC tags (TOTTAX, W2WAGES, TOTPAY, ...) which are
more reliable than positional IRS line numbers (L16/L24 vary by build). Unmapped
fields are still available in the flattened dict for debugging / future mapping.

ON THE OFFICIAL MAPPING REPO (Tax-Content-Development-TY25/federal-us-indiv-TY25,
tke/mapping/.../resources): investigated as a field-name authority. Finding:
  * That repo maps the IRS MeF E-FILE schema (/Return/ReturnData/IRS1040/...) <-> TaxML
    `corecopy` codes. Our input is the upstream TaxML *calc* document (<REDACTED_CHANNEL_ID>) — a
    DIFFERENT layer — so the MeF mapping does not mechanically translate our tags.
  * Our `corecopy`-style tags (TOTTAX, HREFDUE, AGINOCHAR, ...) ARE defined in that repo's
    calc/form-definition files; this adapter's empirical tag choices match them and
    reconcile against filed totals (payments - tax == refund/owe), so they are trusted.
  * NIIT (F8960) and AMT (F6251) forms appear in the source but their value fields were
    EMPTY/zero in sampled returns — the computed amounts are not serialized there. So a
    residual on very high earners is un-extractable from this input format (not a mapping
    bug); the confidence flag flags/suppresses those cases. If the ingestion source ever
    becomes the MeF e-file XML, THAT repo's mapping becomes directly applicable.

<LINE REDACTED FOR PUBLIC CLONE>
flattened dict contains PII (names/SSN fields) — the engine ignores those, and
nothing here is written to a shared repo.

Usage:
  python3 taxml_adapter.py return.xml                 # print mapped engine row (JSON)
  python3 taxml_adapter.py ty24.xml ty25.xml --csv out.csv   # write engine-ready CSV
"""
from __future__ import annotations
import argparse, csv, html, json, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path


# ---- XML loading -------------------------------------------------------------
def _strip_ns(xml_text):
    """Remove namespace declarations and prefixes so .find() uses bare tags."""
    xml_text = re.sub(r'\sxmlns(:\w+)?="[^"]*"', '', xml_text)
    xml_text = re.sub(r'<(/?)\w+:', r'<\1', xml_text)
    return xml_text


def load_taxml(path):
    """Return (inner_root, document_info_dict) for a TaxML file."""
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    # outer doc info (tax year, save type, auth id)
    doc_info = {}
    m = re.search(r"<documentInformation>(.*?)</documentInformation>", raw, re.S)
    if m:
        for tag in ("taxYear", "saveType", "updatedByAuthId", "formSetId", "appSkuId"):
            t = re.search(rf"<{tag}>(.*?)</{tag}>", m.group(1))
            if t:
                doc_info[tag] = t.group(1).strip()
    # inner escaped tax-form XML inside documentBody
    body = re.search(r"<documentBody>(.*?)</documentBody>", raw, re.S)
    if not body:
        raise ValueError(f"{path}: no <documentBody> found — not a TaxML envelope?")
    inner = html.unescape(body.group(1))
    inner_root = ET.fromstring(_strip_ns(inner))
    return inner_root, doc_info


# ---- flatten -----------------------------------------------------------------
def _num(text):
    """Parse a TaxML numeric string ('12345.', '-6789.') to float, else None."""
    if text is None:
        return None
    s = text.strip().rstrip(".").replace(",", "")
    if s in ("", "-"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def flatten_forms(inner_root):
    """
    Flatten USIndividualTaxReturn/<REDACTED_CHANNEL_ID> into {FORM.FIELD: value}.
    value is the numeric <value> if parseable, else the raw text. Last-wins on
    duplicate FORM.FIELD keys (later forms override; rare).
    """
    flat = {}
    us1040 = inner_root.find(".//<REDACTED_CHANNEL_ID>")
    if us1040 is None:
        # some returns nest differently; fall back to whole tree
        us1040 = inner_root
    for form in us1040:
        fname = form.tag
        for field in form:
            ftag = field.tag
            vel = field.find("value")
            if vel is not None:
                num = _num(vel.text)
                flat[f"{fname}.{ftag}"] = num if num is not None else (vel.text or "").strip()
            elif (field.text or "").strip():
                flat[f"{fname}.{ftag}"] = field.text.strip()
    return flat


# ---- filing status -----------------------------------------------------------
# F1040 FS box: 1=Single 2=MFJ 3=MFS 4=HoH 5=QW (TaxML FS box convention)
_FS_MAP = {"1": "Single", "2": "MarriedFilingJointly", "3": "MarriedFilingSeparately",
           "4": "HeadOfHousehold", "5": "QualifyingWidower"}

def _filing_status(flat):
    fs = flat.get("F1040.FS")
    if isinstance(fs, float):
        fs = str(int(fs))
    return _FS_MAP.get(str(fs).strip(), "Single")


# ---- mapping to engine schema -----------------------------------------------
def first(flat, *keys):
    """Return the first present, non-None value among FORM.FIELD keys."""
    for k in keys:
        v = flat.get(k)
        if isinstance(v, (int, float)):
            return float(v)
    return None

def refund_signed(flat):
    """
    Engine convention: amount_refund > 0 = refund, < 0 = owe.
    TaxML: HREFDUE is negative when owing; HBALDUE is the positive owed amount.
    Prefer HREFDUE (already signed correctly for refunds); fall back to -HBALDUE.
    """
    href = first(flat, "F1040.HREFDUE")
    if href is not None:
        return href
    hbal = first(flat, "F1040.HBALDUE")
    if hbal is not None:
        return -abs(hbal)
    # last resort: total payments - total tax
    pay = first(flat, "F1040.TOTPAY", "F1040.L65")
    tax = first(flat, "F1040.TOTTAX", "F1040.L57")
    if pay is not None and tax is not None:
        return pay - tax
    return None


def to_engine_row(flat, doc_info):
    """Map the flattened TaxML field set to the engine's flat input schema."""
    fs = _filing_status(flat)
    wages = first(flat, "F1040.W2WAGES", "F1040.L1A")
    qualdiv = first(flat, "F1040.QUALDIVS")
    # Total income: TaxML semantic AGINOCHAR (== 1040 total income). NOTE: do NOT use
    # bare L9 — in this build L9 carries dividends, not total income. Verified by
    # reconciliation (TOTPAY - TOTTAX == HREFDUE).
    total_income = first(flat, "F1040.AGINOCHAR", "F1040.L22")
    std = first(flat, "F1040.STDDED")
    # Taxable income: L39/HL39 (after deduction). Derive only as last resort.
    taxable = first(flat, "F1040.L39", "F1040.HL39")
    if taxable is None and total_income is not None and std is not None:
        taxable = max(total_income - std, 0.0)
    sch_c = first(flat, "F1040.HSCHCTP")               # Schedule C profit (self-employment)
    # Capital gain: only a dedicated cap-gain line; this build has no clean one in F1040,
    # so leave None unless Schedule D net gain is present (engine handles None gracefully).
    cap_gain = first(flat, "F1040.CAPGAIN", "FSCHD.L16", "SCHD.L16")

    row = {
        "auth_id": doc_info.get("updatedByAuthId", "UNKNOWN"),
        "tax_year": doc_info.get("taxYear", ""),
        "filing_status": fs,
        "resident_state": flat.get("F1040.ST", ""),
        "num_dependents": int(first(flat, "F1040.HDEPDEXEMPTIONS") or 0),
        "amount_total_income": total_income,
        "agi": None,  # AGI field is IDPS-handled / not reliably tagged; engine uses total_income as MAGI proxy
        "amount_taxable_income": taxable,
        "amount_salaries_and_wages": wages,
        "amount_taxable_interest": first(flat, "F1040.L2B"),
        "amount_ordinary_dividends": first(flat, "F1040.L3B"),
        "amount_capital_gain": cap_gain,
        "amount_business_income": sch_c,
        "amount_total_deductions": first(flat, "F1040.STDDED", "F1040.L12"),
        "num_scha": 1 if first(flat, "FSCHA.L17", "SCHA.L29") else 0,
        "amount_total_tax": first(flat, "F1040.TOTTAX", "F1040.L57"),
        # SE tax = the Schedule-2 "other taxes" block (SCH4/TOTHTX/L57J are all the
        # SAME roll-up value in this build). Map it ONCE to SE tax; leave
        # amount_other_taxes None so the engine doesn't double-count the same dollars.
        "amount_self_employment_tax": first(flat, "F1040.SCH4", "F1040.TOTHTX"),
        "amount_other_taxes": None,
        "amount_total_credits": first(flat, "F1040.L21", "F1040.TOTCRED"),
        "amount_child_tax_credit": first(flat, "F1040.L19"),
        "amount_eitc": first(flat, "F1040.L27"),
        "amount_education_credit": first(flat, "F8863.L19"),
        "amount_retirement_savings_credit": first(flat, "F8880.L12"),
        "amount_foreign_tax_credit": first(flat, "F1040S3.L1"),
        "premium_tax_credit": first(flat, "F8962.L24"),
        "amount_total_payments": first(flat, "F1040.TOTPAY", "F1040.L65"),
        "amount_estimated_tax": first(flat, "F1040.L26"),
        "amount_refund": refund_signed(flat),
        "net_lt_gain": first(flat, "FSCHD.L15", "SCHD.L15"),  # net long-term gain if Sch D present
    }
    return row


def parse_return(path):
    inner, doc_info = load_taxml(path)
    flat = flatten_forms(inner)
    return to_engine_row(flat, doc_info), flat


# ---- engine CSV column order (matches sample_data / pull template) ----------
ENGINE_COLUMNS = [
    "auth_id", "tax_year", "filing_status", "resident_state", "num_dependents",
    "amount_total_income", "agi", "amount_taxable_income", "amount_salaries_and_wages",
    "amount_taxable_interest", "amount_ordinary_dividends", "amount_capital_gain",
    "amount_business_income", "amount_total_deductions", "num_scha",
    "amount_total_tax", "amount_self_employment_tax", "amount_other_taxes",
    "amount_total_credits", "amount_child_tax_credit", "amount_eitc",
    "amount_education_credit", "amount_retirement_savings_credit",
    "amount_foreign_tax_credit", "premium_tax_credit",
    "amount_total_payments", "amount_estimated_tax", "amount_refund", "net_lt_gain",
]


def write_engine_csv(paths, out_csv):
    rows = []
    for p in paths:
        row, _ = parse_return(p)
        rows.append(row)
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ENGINE_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in ENGINE_COLUMNS})
    return rows


def main():
    ap = argparse.ArgumentParser(description="Parse TaxML XML -> engine-ready row(s).")
    ap.add_argument("files", nargs="+", help="TaxML XML file(s) (the .json exports).")
    ap.add_argument("--csv", help="Write engine-ready CSV to this path.")
    ap.add_argument("--flat", action="store_true", help="Also dump the full flattened field dict.")
    args = ap.parse_args()

    if args.csv:
        rows = write_engine_csv(args.files, args.csv)
        print(f"wrote {args.csv}  ({len(rows)} returns)")
        for r in rows:
            print(f"  {r['tax_year']}: tax={r['amount_total_tax']} refund={r['amount_refund']} "
                  f"income={r['amount_total_income']} fs={r['filing_status']}")
        return
    for p in args.files:
        row, flat = parse_return(p)
        print(f"=== {p} ===")
        print(json.dumps(row, indent=2))
        if args.flat:
            print(f"--- {len(flat)} flattened fields ---")
            print(json.dumps({k: v for k, v in sorted(flat.items())}, indent=1, default=str))


if __name__ == "__main__":
    main()
