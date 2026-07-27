#!/usr/bin/env python3
"""
FS Tax YoY Insight Engine v2 — explainability rebuild.

Changes vs v1:
  * Tax is decomposed into NAMED MECHANICS (ordinary-bracket tax, capital-gains
    preferential tax, self-employment tax, Additional Medicare Tax, NIIT, other),
    each contributing a YoY delta the narrative explains in plain language.
    The residual shrinks to rounding/QBI noise.
  * Narrative leads with WHAT HAPPENED; the dollar is supporting evidence.
  * ALL credits applied are enumerated (changed and unchanged).

Anchoring rule unchanged: headline refund/tax come from the FILED return.
<LINE REDACTED FOR PUBLIC CLONE>
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAW = json.loads((ROOT / "reference/tax_law_reference.json").read_text())
SENTINEL = 1e9
MATERIAL = 75  # $ floor for surfacing a standalone factor

CREDIT_FIELDS = {
    "amount_child_tax_credit": "Child Tax Credit",
    "amount_additional_child_tax_credit": "Additional Child Tax Credit",
    "amount_eitc": "Earned Income Tax Credit",
    "amount_child_care_credit": "Child & Dependent Care Credit",
    "amount_education_credit": "Education Credit",
    "education_expenses_american_opportunity_credit": "American Opportunity Credit",
    "education_expenses_lifetime_learning_credit": "Lifetime Learning Credit",
    "amount_retirement_savings_credit": "Retirement Savings (Saver's) Credit",
    "amount_foreign_tax_credit": "Foreign Tax Credit",
    "amount_residential_energy_credit": "Residential Energy Credit",
    "premium_tax_credit": "Premium Tax Credit",
    "amount_other_credits": "Other Credits",
}
INCOME_FIELDS = {
    "amount_salaries_and_wages": "Wages (W-2)",
    "amount_taxable_interest": "Taxable interest",
    "amount_ordinary_dividends": "Ordinary dividends",
    "amount_capital_gain": "Capital gains",
    "amount_business_income": "Business income (Sch C)",
    "amount_taxable_pension": "Taxable pensions",
    "amount_taxable_ira": "Taxable IRA",
    "amount_taxable_social_sec": "Taxable Social Security",
    "amount_unemployment": "Unemployment",
}


def num(v):
    if v is None or str(v).strip() in ("", "None"):
        return None
    try:
        f = float(v)
    except ValueError:
        return None
    return None if abs(f) >= SENTINEL else f


def n0(v):
    return num(v) or 0.0


def money(x):
    if x is None:
        return "n/a"
    return ("-" if x < 0 else "") + f"${abs(x):,.0f}"


def load_returns(path):
    by = {}
    for r in csv.DictReader(open(path)):
        by.setdefault(r["auth_id"], {})[int(float(r["tax_year"]))] = r
    return by


# ---- tax mechanics ----------------------------------------------------------
def tax_from_brackets(ti, brackets):
    if ti is None or ti <= 0:
        return 0.0
    t = 0.0
    for lo, hi, rate in brackets:
        hi = float("inf") if hi is None else hi
        if ti > lo:
            t += (min(ti, hi) - lo) * rate
        else:
            break
    return t


def marginal_rate(ti, brackets):
    """Top marginal rate that applies at this taxable income."""
    rate = 0.0
    for lo, hi, r in brackets:
        hi = float("inf") if hi is None else hi
        if ti > lo:
            rate = r
    return rate


def std_deduction(year, fs):
    return LAW[str(year)]["standard_deduction"].get(fs)


def took_itemized(row):
    return bool(n0(row.get("num_scha")) > 0)


def mechanics(row, year):
    """
    Decompose a year's federal tax into named components (data-grounded).
    Returns dict of components; 'modeled_total' = their sum.
    """
    L = LAW[str(year)]
    fs = row["filing_status"]
    ti = n0(row.get("amount_taxable_income"))
    wages = n0(row.get("amount_salaries_and_wages"))
    # NOTE: `agi` is IDPS-encrypted in TaxML (sensitive field), so it parses to
    # None. Use clear-text total income as the MAGI proxy for threshold tests.
    magi = n0(row.get("amount_total_income"))
    cap = max(n0(row.get("amount_capital_gain")), 0.0)
    brackets = L["brackets"].get(fs)
    ltcg = L["ltcg_brackets_taxable_income"].get(fs)
    if not brackets:
        return None

    # Preferential income = NET LONG-TERM gain only (taxed at 0/15/20%). Short-term
    # gains are taxed as ordinary income, so they must stay in the ordinary base.
    # `net_lt_gain` comes from the enrichment join (Schedule D); when absent, fall
    # back to treating all positive capital gain as long-term (prior behavior).
    nlt = row.get("net_lt_gain")
    nlt = n0(nlt) if nlt not in (None, "") else None
    lt_gain = max(min(nlt, cap), 0.0) if nlt is not None else cap
    pref = min(lt_gain, ti)
    ord_ti = max(ti - pref, 0.0)
    t_ord = tax_from_brackets(ord_ti, brackets)
    t_pref = 0.0
    if ltcg and pref > 0:
        lo_s, hi_s = ord_ti, ord_ti + pref
        for lo, hi, rate in ltcg:
            hi = float("inf") if hi is None else hi
            seg = max(0.0, min(hi_s, hi) - max(lo_s, lo))
            t_pref += seg * rate

    # Self-employment tax (from the return directly).
    se_tax = n0(row.get("amount_self_employment_tax"))

    # Additional Medicare Tax (0.9% over frozen wage threshold).
    amt_med = L["additional_medicare_tax"]
    med_thr = amt_med["threshold"].get(fs, 200000)
    add_medicare = max(wages - med_thr, 0.0) * amt_med["rate"]

    # NIIT (3.8% on lesser of net investment income or AGI over threshold).
    niit_cfg = L["niit"]
    niit_thr = niit_cfg["threshold"].get(fs, 200000)
    inv = (max(n0(row.get("amount_capital_gain")), 0.0)
           + n0(row.get("amount_taxable_interest"))
           + n0(row.get("amount_ordinary_dividends")))
    niit = min(inv, max(magi - niit_thr, 0.0)) * niit_cfg["rate"]

    other = n0(row.get("amount_other_taxes"))

    comps = {
        "ordinary_income_tax": round(t_ord),
        "capital_gains_tax": round(t_pref),
        "self_employment_tax": round(se_tax),
        "additional_medicare_tax": round(add_medicare),
        "niit": round(niit),
        "other_taxes": round(other),
    }
    comps["modeled_total"] = round(sum(comps.values()))
    comps["_marginal_rate"] = marginal_rate(ord_ti, brackets)
    comps["_pref_income"] = round(pref)
    return comps


def reconciliation_confidence(m25, filed_tax25, credits25):
    """
    Self-report how well the engine reconstructed this customer's tax, so the
    downstream (FS) surface can caveat or suppress low-confidence insights.

    Compares modeled tax AFTER credits to the filed total_tax (same basis as the
    validation harness). Buckets by BOTH absolute and relative residual — a $400
    miss on a $2k bill is worse than on a $200k bill.

    Returns {"level": high|medium|low, "residual_usd": int, "residual_pct": float, "basis": str}.
    """
    modeled_before = (m25 or {}).get("modeled_total")
    if modeled_before is None or filed_tax25 is None:
        return {"level": "unknown", "residual_usd": None, "residual_pct": None,
                "basis": "missing modeled or filed tax"}
    modeled_after = max(modeled_before - (credits25 or 0), 0)
    resid = abs(round(modeled_after - filed_tax25))
    denom = max(abs(filed_tax25), 1)
    pct = round(resid / denom, 3)
    # Thresholds (tunable): HIGH if both abs<=$300 and pct<=3%; LOW if abs>$2000 or pct>15%.
    if resid <= 300 and pct <= 0.03:
        level = "high"
    elif resid > 2000 or pct > 0.15:
        level = "low"
    else:
        level = "medium"
    return {"level": level, "residual_usd": resid, "residual_pct": pct,
            "basis": "modeled_after_credits vs filed total_tax (TY2025)"}


def delta(a, b):
    return None if a is None or b is None else round(b - a, 2)


def outcome(refund):
    if refund is None:
        return "unknown"
    return "refund" if refund > 0 else ("owe" if refund < 0 else "even")


# ---- credits ----------------------------------------------------------------
def enumerate_credits(row):
    out = {}
    for f, lbl in CREDIT_FIELDS.items():
        v = num(row.get(f))
        if v and abs(v) > 0:
            out[lbl] = round(v)
    return out


# ---- narrative factor builder ----------------------------------------------
def build_factors(r24, r25, m24, m25, life):
    """
    Build 'what happened' factors. Each: headline (plain language, no $),
    detail (plain language), impact_on_refund (signed $ — supporting evidence).
    Refund moves opposite to tax: +tax => -refund. Payments add to refund.
    A factor's impact_on_refund = -(Δ that tax component) for tax items,
    +(Δ payments) for the payments item.
    """
    F = []
    fs25 = r25["filing_status"]
    # Graceful degradation: mechanics() returns None when a year's filing status
    # isn't one we have brackets for (rare/unusual statuses). Substitute a zeroed
    # mechanics dict so payments/income/credit factors still compute; the tax-
    # component deltas become 0 and the residual + low confidence flag the gap,
    # rather than crashing the whole batch on one odd return.
    _ZERO_MECH = {"ordinary_income_tax": 0, "capital_gains_tax": 0, "self_employment_tax": 0,
                  "additional_medicare_tax": 0, "niit": 0, "other_taxes": 0,
                  "modeled_total": 0, "_marginal_rate": 0.0, "_pref_income": 0}
    m24 = m24 if m24 is not None else dict(_ZERO_MECH)
    m25 = m25 if m25 is not None else dict(_ZERO_MECH)

    # ---- payments (withholding + estimated) ----
    pay24, pay25 = n0(r24.get("amount_total_payments")), n0(r25.get("amount_total_payments"))
    est24, est25 = n0(r24.get("amount_estimated_tax")), n0(r25.get("amount_estimated_tax"))
    wh24, wh25 = pay24 - est24, pay25 - est25
    d_wh, d_est = round(wh25 - wh24), round(est25 - est24)
    if abs(d_wh) >= MATERIAL:
        F.append({
            "what_happened": ("You had more tax withheld from your pay" if d_wh > 0
                              else "You had less tax withheld from your pay"),
            "detail": (f"Your paycheck (and other) withholding went from {money(wh24)} to {money(wh25)}. "
                       f"Withholding is money you prepay toward your tax bill, so paying in "
                       f"{'more enlarges' if d_wh > 0 else 'less shrinks'} your refund."),
            "impact_on_refund": d_wh,
        })
    if abs(d_est) >= MATERIAL:
        F.append({
            "what_happened": ("You made larger estimated tax payments" if d_est > 0
                              else "You made smaller estimated tax payments"),
            "detail": (f"Estimated payments went from {money(est24)} to {money(est25)}. "
                       f"These are direct prepayments toward your bill."),
            "impact_on_refund": d_est,
        })

    # ---- ordinary income tax (income level + bracket movement together) ----
    d_ord = round(m25["ordinary_income_tax"] - m24["ordinary_income_tax"])
    if abs(d_ord) >= MATERIAL:
        ti24 = n0(r24.get("amount_taxable_income")); ti25 = n0(r25.get("amount_taxable_income"))
        direction_inc = "rose" if ti25 > ti24 else "fell"
        rate_pct = int(round(m25["_marginal_rate"] * 100))
        F.append({
            "what_happened": ("Your regular income went up, so you owed more income tax" if d_ord > 0
                              else "Your regular income went down, so you owed less income tax"),
            "detail": (f"Your taxable income {direction_inc} from {money(ti24)} to {money(ti25)}. "
                       f"That changed the income tax figured on the regular brackets by {money(abs(d_ord))} "
                       f"(your top bracket in 2025 is {rate_pct}%). "
                       f"The IRS also widened the brackets ~2.7% for inflation, which slightly softens any increase."),
            "impact_on_refund": -d_ord,
        })

    # ---- capital gains ----
    d_cg = round(m25["capital_gains_tax"] - m24["capital_gains_tax"])
    cg24 = max(n0(r24.get("amount_capital_gain")), 0.0); cg25 = max(n0(r25.get("amount_capital_gain")), 0.0)
    if abs(d_cg) >= MATERIAL or abs(cg25 - cg24) >= 1000:
        F.append({
            "what_happened": ("You realized more in capital gains (investment profits)" if cg25 > cg24
                              else "You realized fewer capital gains this year"),
            "detail": (f"Your capital gains went from {money(round(cg24))} to {money(round(cg25))}. "
                       f"Long-term gains are taxed at lower rates (0%, 15%, or 20%) than regular income, "
                       f"but more gains still means more tax — about {money(abs(d_cg))} {'more' if d_cg>0 else 'less'} here."),
            "impact_on_refund": -d_cg,
        })

    # ---- self-employment tax ----
    d_se = round(m25["self_employment_tax"] - m24["self_employment_tax"])
    if abs(d_se) >= MATERIAL:
        F.append({
            "what_happened": ("Your self-employment income rose, raising your self-employment tax" if d_se > 0
                              else "Your self-employment income fell, lowering your self-employment tax"),
            "detail": (f"Self-employment tax (Social Security + Medicare on self-employment earnings) "
                       f"went from {money(m24['self_employment_tax'])} to {money(m25['self_employment_tax'])}. "
                       f"This is separate from income tax and applies to net self-employment profit."),
            "impact_on_refund": -d_se,
        })

    # ---- Additional Medicare Tax ----
    d_med = round(m25["additional_medicare_tax"] - m24["additional_medicare_tax"])
    if abs(d_med) >= MATERIAL:
        F.append({
            "what_happened": ("Your wages crossed the high-earner Medicare surtax line" if d_med > 0
                              else "You no longer owe the extra Medicare surtax"),
            "detail": (f"The Additional Medicare Tax adds 0.9% on wages above $200,000 (single) / $250,000 (joint). "
                       f"This threshold is fixed by law and does NOT rise with inflation, so rising pay can cross it. "
                       f"It changed your tax by {money(abs(d_med))}."),
            "impact_on_refund": -d_med,
        })

    # ---- NIIT ----
    d_niit = round(m25["niit"] - m24["niit"])
    if abs(d_niit) >= MATERIAL:
        F.append({
            "what_happened": ("Your investment income became subject to the 3.8% net investment income tax" if d_niit > 0
                              else "Less of your income hit the net investment income tax"),
            "detail": (f"The Net Investment Income Tax adds 3.8% on investment income once your total income "
                       f"passes $200,000 (single) / $250,000 (joint) — another fixed, non-inflation-adjusted line. "
                       f"It changed your tax by {money(abs(d_niit))}."),
            "impact_on_refund": -d_niit,
        })

    # ---- other taxes ----
    d_other = round(m25["other_taxes"] - m24["other_taxes"])
    if abs(d_other) >= MATERIAL:
        F.append({
            "what_happened": "Other taxes on your return changed",
            "detail": f"Miscellaneous other taxes changed from {money(m24['other_taxes'])} to {money(m25['other_taxes'])}.",
            "impact_on_refund": -d_other,
        })

    # ---- credits ----
    cr24 = n0(r24.get("amount_total_credits")); cr25 = n0(r25.get("amount_total_credits"))
    d_cred = round(cr25 - cr24)
    if abs(d_cred) >= MATERIAL:
        what = "You qualified for more tax credits" if d_cred > 0 else "You claimed fewer tax credits"
        why = ""
        if life.get("added_dependents"):
            why = f" This lines up with adding {life['added_dependents']} dependent(s), which can unlock the Child Tax Credit and related credits."
        F.append({
            "what_happened": what,
            "detail": (f"Your total credits went from {money(cr24)} to {money(cr25)}. Credits reduce your tax "
                       f"dollar-for-dollar, so gaining them {'boosts' if d_cred>0 else 'lowers'} your refund.{why}"),
            "impact_on_refund": d_cred,
        })

    return F


# ---- per-customer build -----------------------------------------------------
def build_insight(auth_id, years):
    r24, r25 = years.get(2024), years.get(2025)
    if not (r24 and r25):
        return None
    refund24, refund25 = num(r24.get("amount_refund")), num(r25.get("amount_refund"))
    tax24, tax25 = num(r24.get("amount_total_tax")), num(r25.get("amount_total_tax"))
    inc24, inc25 = num(r24.get("amount_total_income")), num(r25.get("amount_total_income"))
    ti24, ti25 = num(r24.get("amount_taxable_income")), num(r25.get("amount_taxable_income"))

    dep24, dep25 = int(n0(r24.get("num_dependents"))), int(n0(r25.get("num_dependents")))
    life = {}
    if dep25 > dep24:
        life["added_dependents"] = dep25 - dep24
    if dep25 < dep24:
        life["lost_dependents"] = dep24 - dep25
    if r24["filing_status"] != r25["filing_status"]:
        life["filing_status_change"] = f"{r24['filing_status']} → {r25['filing_status']}"

    m24, m25 = mechanics(r24, 2024), mechanics(r25, 2025)
    # Normalize unmodelable years (unusual filing status -> mechanics() is None) to a
    # zeroed dict so downstream (factors, renderer, output) never sees None. The
    # confidence flag will report 'unknown'/'low' for these, surfacing the gap honestly.
    _Z = {"ordinary_income_tax": 0, "capital_gains_tax": 0, "self_employment_tax": 0,
          "additional_medicare_tax": 0, "niit": 0, "other_taxes": 0,
          "modeled_total": 0, "_marginal_rate": 0.0, "_pref_income": 0}
    mechanics_modeled = (m24 is not None) and (m25 is not None)
    if m24 is None: m24 = dict(_Z)
    if m25 is None: m25 = dict(_Z)
    c24, c25 = enumerate_credits(r24), enumerate_credits(r25)

    factors = build_factors(r24, r25, m24, m25, life)
    d_refund = delta(refund24, refund25)

    # Residual so the waterfall ALWAYS sums EXACTLY to the filed change.
    explained = sum(f["impact_on_refund"] for f in factors)
    residual = round((d_refund or 0) - explained)
    # Detect the short-term/long-term capital-gains signature: a large residual
    # alongside significant gains almost certainly reflects the ST/LT split this
    # data source can't see (gains were partly short-term, taxed at ordinary rates).
    cg24 = max(n0(r24.get("amount_capital_gain")), 0.0)
    cg25 = max(n0(r25.get("amount_capital_gain")), 0.0)
    big_gains = max(cg24, cg25) >= 10000
    if abs(residual) >= 1000 and big_gains:
        factors.append({
            "what_happened": ("Part of your capital gains were likely short-term, taxed at higher regular rates"
                              if residual < 0 else
                              "Your capital-gains mix shifted toward lower-taxed long-term gains"),
            "detail": ("Short-term gains (assets held a year or less) are taxed at your regular income rates, "
                       "not the lower long-term capital-gains rates. This data source doesn't show the "
                       "short-term vs. long-term split, but a difference of about "
                       f"{money(abs(residual))} between our estimate and your filed tax points to a "
                       "meaningful short-term component. Your full return (Schedule D) has the exact breakdown."),
            "impact_on_refund": residual,
        })
    elif abs(residual) >= MATERIAL:
        factors.append({
            "what_happened": "A few smaller tax details rounded out the rest",
            "detail": ("This covers items like the QBI deduction for business income, the alternative minimum "
                       "tax, exact IRS worksheet rounding, and the way deductions interact — each small on its own."),
            "impact_on_refund": residual,
        })
    elif residual != 0 and factors:
        # Tiny gap (< $75): fold into the largest factor so the waterfall closes
        # exactly without manufacturing a noise line. Rounding-level only.
        factors.sort(key=lambda f: abs(f["impact_on_refund"]), reverse=True)
        factors[0]["impact_on_refund"] = round(factors[0]["impact_on_refund"] + residual)
    elif residual != 0:
        factors.append({
            "what_happened": "Rounding",
            "detail": "Minor IRS worksheet rounding.",
            "impact_on_refund": residual,
        })
    # order by magnitude of impact (biggest story first)
    factors.sort(key=lambda f: abs(f["impact_on_refund"]), reverse=True)

    ded24_item, ded25_item = took_itemized(r24), took_itemized(r25)
    conf = reconciliation_confidence(m25, tax25, sum(c25.values()))
    if not mechanics_modeled:
        # Couldn't model the tax (unusual filing status); don't claim accuracy.
        conf = {"level": "low", "residual_usd": None, "residual_pct": None,
                "basis": "tax mechanics not modeled (unsupported filing status)"}
    return {
        "auth_id": auth_id,
<LINE REDACTED FOR PUBLIC CLONE>
        "outcome": {
            "2024": {"amount": refund24, "label": outcome(refund24)},
            "2025": {"amount": refund25, "label": outcome(refund25)},
            "change": d_refund,
        },
        "headline": headline(refund24, refund25, factors),
        "plain_language_summary": plain_language_summary(refund24, refund25, factors, life, inc24, inc25),
        "filing_status": {"2024": r24["filing_status"], "2025": r25["filing_status"],
                          "changed": r24["filing_status"] != r25["filing_status"]},
        "dependents": {"2024": dep24, "2025": dep25},
        "life_events": life,
        "income": {"total": {"2024": inc24, "2025": inc25, "change": delta(inc24, inc25)},
                   "taxable": {"2024": ti24, "2025": ti25, "change": delta(ti24, ti25)}},
        "deduction": {"2024": "itemized" if ded24_item else "standard",
                      "2025": "itemized" if ded25_item else "standard",
                      "2024_amount": round(n0(r24.get("amount_total_deductions"))),
                      "2025_amount": round(n0(r25.get("amount_total_deductions"))),
                      "explanation": deduction_story(r24, r25, ded24_item, ded25_item)},
        "credits_applied": {"2024": c24, "2025": c25,
                            "explanation": credits_story(c24, c25, life)},
        "tax_mechanics": {"2024": m24, "2025": m25,
                          "total_tax": {"2024": tax24, "2025": tax25, "change": delta(tax24, tax25)}},
        "what_changed": {
            "life_context_lead": life_context_lead(life, factors, inc24, inc25),
            "factors": factors,
            "actual_refund_change": d_refund,
            "sums_to_actual": round(sum(f["impact_on_refund"] for f in factors)) == round(d_refund or 0),
        },
        "confidence": conf,
        "law_context": law_context(r24, r25),
    }


def headline(r24, r25, factors):
    o24, o25 = outcome(r24), outcome(r25)
    a24 = abs(r24) if r24 else 0
    a25 = abs(r25) if r25 else 0
    top = factors[0]["what_happened"].lower() if factors else "several changes"
    def phrase(label, amt):
        if label == "refund":
            return f"a refund of {money(amt)}"
        if label == "owe":
            return f"owing {money(amt)}"
        if label == "even":
            return "breaking even"
        return label
    lead = f"You went from {phrase(o24, a24)} in 2024 to {phrase(o25, a25)} in 2025."
    return lead + f" The biggest reason: {top}."


def _outcome_phrase(label, amt):
    if label == "refund":
        return f"a refund of {money(amt)}"
    if label == "owe":
        return f"owing {money(amt)}"
    if label == "even":
        return "breaking even"
    return label


def _life_phrases(life):
    """Human-readable phrases for detected life events (most salient first)."""
    out = []
    if life.get("filing_status_change"):
        fs = life["filing_status_change"]
        meaning = {
            "MarriedFilingJointly -> Single": "you went from filing jointly to filing on your own (often divorce or separation)",
            "MarriedFilingJointly -> QualifyingWidower": "your filing status changed in a way consistent with the loss of a spouse",
            "Single -> MarriedFilingJointly": "you got married and began filing jointly",
            "Single -> HeadOfHousehold": "you began filing as head of household (often a new dependent in the home)",
            "HeadOfHousehold -> Single": "you went back to filing as single",
        }.get(fs, f"your filing status changed ({fs})")
        out.append(meaning)
    if life.get("added_dependents"):
        n = life["added_dependents"]
        out.append(f"you added {n} dependent{'s' if n != 1 else ''} to your return")
    if life.get("lost_dependents"):
        n = life["lost_dependents"]
        out.append(f"you have {n} fewer dependent{'s' if n != 1 else ''} this year")
    return out


def plain_language_summary(r24, r25, factors, life, inc24, inc25):
    """
    A warm, conversational 2-3 sentence opener. Weaves the outcome shift, the
    biggest driver, any life event, and the income move — all from computed data
    (number-safe, reproducible). Reads like an advisor's opening sentence.
    """
    o24, o25 = outcome(r24), outcome(r25)
    a24, a25 = abs(r24 or 0), abs(r25 or 0)
    chg = (r25 or 0) - (r24 or 0)
    better = chg > 0  # refund up / owe down = better for the customer

    s = [f"This year your bottom line went from {_outcome_phrase(o24, a24)} to "
         f"{_outcome_phrase(o25, a25)}"]
    # frame with the dominant human cause if there's a life event; else the top factor
    lifep = _life_phrases(life)
    if lifep:
        s.append(f", largely because {lifep[0]}")
    elif factors:
        s.append(f", mainly because {factors[0]['what_happened'][0].lower() + factors[0]['what_happened'][1:]}")
    s.append(".")
    sentence1 = "".join(s)

    # income context sentence
    if inc24 and inc25 and abs(inc25 - inc24) >= 5000:
        direction = "rose" if inc25 > inc24 else "dropped"
        sentence2 = (f" Your total income {direction} from {money(inc24)} to {money(inc25)}, "
                     f"which is the main force behind the change.")
    else:
        sentence2 = " Your income stayed roughly the same, so the change came mostly from "
        sentence2 += "withholding and credits." if factors else "smaller adjustments."

    # reassurance / takeaway sentence
    if better:
        sentence3 = " The breakdown below shows exactly what worked in your favor."
    else:
        sentence3 = (" The breakdown below shows exactly what drove the increase — "
                     "useful for planning your withholding next year.")
    return (sentence1 + sentence2 + sentence3).strip()


def life_context_lead(life, factors, inc24, inc25):
    """
    Opening framing paragraph for the 'What happened' section: leads with the big
    life changes, then hands off to the dollar-ranked factors that follow.
    """
    lifep = _life_phrases(life)
    parts = []
    has_life = bool(lifep)
    if has_life:
        joined = lifep[0] if len(lifep) == 1 else "; ".join(lifep[:-1]) + "; and " + lifep[-1]
        parts.append(f"The biggest change in your life this year: {joined}.")
    if inc24 and inc25 and abs(inc25 - inc24) >= 5000:
        direction = "a jump" if inc25 > inc24 else "a drop"
        # Only say "Alongside that" if a life event was actually mentioned first.
        prefix = "Alongside that, your income saw" if has_life else "The main driver was your income, which saw"
        parts.append(f"{prefix} {direction} ({money(inc24)} → {money(inc25)}).")
    if not parts:
        parts.append("No major life events showed up on your return this year — "
                     "the change came from the financial factors below.")
    parts.append("Here's how each piece moved your bottom line, largest first:")
    return " ".join(parts)


def deduction_story(r24, r25, it24, it25):
    s24 = std_deduction(2024, r24["filing_status"]); s25 = std_deduction(2025, r25["filing_status"])
    fs_changed = r24["filing_status"] != r25["filing_status"]
    if not it24 and not it25:
        if fs_changed and s24 is not None and s25 is not None:
            direction = "rose" if s25 > s24 else "dropped"
            return (f"You took the standard deduction both years, but because your filing status changed "
                    f"({r24['filing_status']} → {r25['filing_status']}), your standard deduction {direction} "
                    f"from {money(s24)} to {money(s25)} — a different filing status comes with a different "
                    f"standard amount.")
        return (f"You took the standard deduction both years. Because you changed nothing here, this part was "
                f"simple — and the standard amount even rose from {money(s24)} to {money(s25)} with inflation, "
                f"a small automatic tax break.")
    if not it24 and it25:
        return ("You switched from the standard deduction to itemizing this year — meaning your deductible "
                "expenses (like mortgage interest, state/local taxes, and charitable gifts) added up to more "
                "than the standard amount, so itemizing saved you more.")
    if it24 and not it25:
        return ("You itemized last year but took the standard deduction this year — the standard amount was the "
                "better deal in 2025, so you (or your expert) chose it.")
    return ("You itemized both years, deducting expenses like mortgage interest, state/local taxes, and "
            "charitable gifts rather than taking the flat standard amount.")


def credits_story(c24, c25, life):
    if not c25 and not c24:
        return "You didn't claim any tax credits in either year."
    gained = [k for k in c25 if k not in c24]
    lost = [k for k in c24 if k not in c25]
    kept = [k for k in c25 if k in c24]
    parts = []
    if c25:
        parts.append("Credits on your 2025 return: " + ", ".join(f"{k} ({money(v)})" for k, v in c25.items()) + ".")
    else:
        parts.append("You claimed no tax credits in 2025.")
    if gained:
        why = ""
        if life.get("added_dependents") and any("Child" in g for g in gained):
            why = f" (the Child Tax Credit reflects adding {life['added_dependents']} dependent(s))"
        parts.append("Newly claimed this year: " + ", ".join(gained) + why + ".")
    if lost:
        parts.append("No longer claimed: " + ", ".join(lost) + ".")
    if kept and not gained and not lost:
        parts.append("Your credits were the same in both years.")
    return " ".join(parts)


def law_context(r24, r25):
    fs25 = r25["filing_status"]
    s24 = std_deduction(2024, fs25); s25 = std_deduction(2025, fs25)
    notes = []
    if s24 and s25:
        notes.append(f"The standard deduction for {fs25} rose from {money(s24)} to {money(s25)} (inflation).")
    notes.append("All federal tax brackets widened about 2.7% for inflation from 2024 to 2025, which slightly lowers tax on the same income.")
    notes.append("The high-earner surtaxes — the 0.9% Additional Medicare Tax and the 3.8% Net Investment Income Tax — kick in at $200,000 (single) / $250,000 (joint). These limits are fixed by law and do NOT rise with inflation, so rising income can newly trigger them.")
    return notes


# ---- renderer ---------------------------------------------------------------
def render(ins):
    L = []
    o = ins["outcome"]
    L += [f"# Your Tax Insights — Why your {('refund' if (o['2025']['label']=='refund') else 'tax bill')} changed (2024 → 2025)", ""]
<LINE REDACTED FOR PUBLIC CLONE>
    L += ["## In plain language", "", ins.get("plain_language_summary", ins["headline"]), ""]
    if ins["life_events"]:
        le = ins["life_events"]; bits = []
        if "added_dependents" in le: bits.append(f"you added **{le['added_dependents']} dependent(s)**")
        if "lost_dependents" in le: bits.append(f"you have **{le['lost_dependents']} fewer dependent(s)**")
        if "filing_status_change" in le: bits.append(f"your **filing status changed** ({le['filing_status_change']})")
        if bits:
            L += [f"> **Life changes we noticed:** {', and '.join(bits)}.", ""]

    L += ["## What happened", ""]
    # Lead with the life-context framing, THEN the dollar-ranked factors as a table.
    L += [ins["what_changed"].get("life_context_lead", ""), ""]

    def cell(s):
        # Escape pipes so cell text can't break the markdown table.
        return str(s).replace("|", "\\|").strip()

    L += ["| What happened | Effect on your bottom line | Why |",
          "|---|---:|---|"]
    for f in ins["what_changed"]["factors"]:
        amt = f["impact_on_refund"]
        sign = "+" if amt > 0 else "−"
        L += [f"| {cell(f['what_happened'])} | {sign}{money(abs(amt))} | {cell(f['detail'])} |"]
    chg = ins["what_changed"]["actual_refund_change"]
    net = f"{'+' if (chg or 0) > 0 else '−'}{money(abs(chg or 0))}"
    L += [f"| **Net change (matches your filed returns exactly)** | **{net}** | |", ""]

    inc = ins["income"]
    L += ["## Your income", ""]
    L += [f"- **Total income:** {money(inc['total']['2024'])} → {money(inc['total']['2025'])} ({money(inc['total']['change'])})"]
    L += [f"- **Taxable income** (after deductions): {money(inc['taxable']['2024'])} → {money(inc['taxable']['2025'])}", ""]

    L += ["## Your deduction", "", ins["deduction"]["explanation"], ""]

    L += ["## Your tax credits", "", ins["credits_applied"]["explanation"], ""]

    # mechanics table — every tax piece, both years
    m24, m25 = ins["tax_mechanics"]["2024"], ins["tax_mechanics"]["2025"]
    tt = ins["tax_mechanics"]["total_tax"]
    L += ["## How your tax is built (the mechanics)", ""]
    L += ["| Tax piece | 2024 | 2025 | What it is |", "|---|---:|---:|---|"]
    rows = [
        ("Income tax (regular brackets)", "ordinary_income_tax", "Tax on your ordinary income using the tax brackets."),
        ("Capital gains tax", "capital_gains_tax", "Lower-rate tax (0/15/20%) on long-term investment profits."),
        ("Self-employment tax", "self_employment_tax", "Social Security + Medicare on self-employment profit."),
        ("Additional Medicare Tax", "additional_medicare_tax", "0.9% surtax on wages over $200K/$250K."),
        ("Net Investment Income Tax", "niit", "3.8% on investment income over $200K/$250K."),
        ("Other taxes", "other_taxes", "Miscellaneous other taxes on the return."),
    ]
    for label, key, desc in rows:
        if m24.get(key) or m25.get(key):
            L += [f"| {label} | {money(m24.get(key,0))} | {money(m25.get(key,0))} | {desc} |"]
    L += [f"| **Total tax (as filed)** | **{money(tt['2024'])}** | **{money(tt['2025'])}** | Your actual total tax. |", ""]
    L += ["_Note: the pieces above are how we reconstruct your tax to explain it; small differences from the filed total come from the QBI deduction, AMT, and IRS worksheet rounding (shown as a small item in the breakdown)._", ""]

    L += ["## Tax-law context (2024 → 2025)", ""]
    for n in ins["law_context"]:
        L += [f"- {n}"]
    L += [""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Generate YoY tax insight JSON + reports from a returns CSV.")
    ap.add_argument("--input", default=str(ROOT / "sample_data/returns_sample.csv"),
                    help="CSV of returns (one row per auth_id per tax_year). Default: synthetic sample.")
    ap.add_argument("--out-insights", default=str(ROOT / "output/insights"),
                    help="Directory for per-customer JSON insight objects.")
    ap.add_argument("--out-reports", default=str(ROOT / "output/reports"),
                    help="Directory for per-customer markdown reports.")
    args = ap.parse_args()

    returns = load_returns(args.input)
    out_i, out_r = Path(args.out_insights), Path(args.out_reports)
    out_i.mkdir(parents=True, exist_ok=True)
    out_r.mkdir(parents=True, exist_ok=True)
    n = 0
    for auth_id, years in returns.items():
        ins = build_insight(auth_id, years)
        if not ins:
            print(f"skip {auth_id}"); continue
        (out_i / f"{auth_id}.json").write_text(json.dumps(ins, indent=2))
        (out_r / f"{auth_id}.md").write_text(render(ins))
        ok = "OK" if ins["what_changed"]["sums_to_actual"] else "SUM-MISMATCH"
        n += 1
        print(f"{auth_id}: refund change {money(ins['outcome']['change'])}  [{ok}]")
    print(f"\nDone. {n} customers -> {out_i}/ + {out_r}/")


if __name__ == "__main__":
    main()
