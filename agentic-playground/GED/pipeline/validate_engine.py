#!/usr/bin/env python3
"""
Engine validation harness — the "training" instrument for the deterministic engine.

Measures how well insight_engine reconstructs each return's tax, broken down by
customer segment, so we can see exactly where the engine is accurate and where it
has large residuals (= missing tax mechanics to add).

Three metrics per customer/year:
  1. reconciliation residual = modeled_total - filed total_tax
  2. waterfall integrity     = sum(factors) == actual_refund_change (must hold)
  3. segment rollup          = residual distribution per stratum

Inputs:
  --insights DIR      per-customer insight JSON (engine output)
  --strata FILE       CSV with columns auth_id,stratum (the sample labels)
  --out FILE          write the markdown diagnostic report (default: stdout)

<LINE REDACTED FOR PUBLIC CLONE>
beyond aggregate stats and anonymized worst-case auth_ids.
"""
from __future__ import annotations
import argparse, csv, json, statistics as stats
from pathlib import Path


def load_strata(path):
    if not path or not Path(path).exists():
        return {}
    out = {}
    for r in csv.DictReader(open(path)):
        out[r["auth_id"]] = r.get("stratum", "all")
    return out


def pct(xs, p):
    if not xs:
        return 0.0
    xs = sorted(xs)
    k = (len(xs) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def collect(insights_dir, strata):
    """Return per-customer records: stratum, residual_25, abs_residual_25, integrity_ok, filed_tax_25."""
    recs = []
    for f in sorted(Path(insights_dir).glob("*.json")):
        d = json.loads(f.read_text())
        auth = d.get("auth_id", f.stem)
        m = d.get("tax_mechanics", {})
        filed25 = (m.get("total_tax", {}) or {}).get("2025")
        modeled_before = (m.get("2025", {}) or {}).get("modeled_total")
        # Reconcile AFTER credits: filed total_tax is net of credits, so subtract
        # the customer's 2025 credits from the modeled (pre-credit) mechanics total.
        # Floor at 0 — nonrefundable credits can't push tax below zero.
        credits25 = sum((d.get("credits_applied", {}).get("2025", {}) or {}).values())
        modeled25 = None
        if modeled_before is not None:
            modeled25 = round(max(modeled_before - credits25, 0))
        resid25 = None
        if filed25 is not None and modeled25 is not None:
            resid25 = round(modeled25 - filed25)
        wc = d.get("what_changed", {})
        factors = wc.get("factors", [])
        fsum = round(sum(fac.get("impact_on_refund", 0) for fac in factors))
        actual = round(wc.get("actual_refund_change", 0) or 0)
        recs.append({
            "auth_id": auth,
            "stratum": strata.get(auth, "all"),
            "filed_tax_25": filed25,
            "modeled_25": modeled25,
            "residual_25": resid25,
            "abs_residual_25": abs(resid25) if resid25 is not None else None,
            "integrity_ok": fsum == actual,
            "factor_sum": fsum,
            "actual_change": actual,
            "confidence": (d.get("confidence", {}) or {}).get("level", "unknown"),
        })
    return recs


def segment_table(recs):
    """Group by stratum; compute residual stats. Returns list of rows."""
    by = {}
    for r in recs:
        by.setdefault(r["stratum"], []).append(r)
    rows = []
    for stratum, group in sorted(by.items()):
        resids = [r["abs_residual_25"] for r in group if r["abs_residual_25"] is not None]
        n = len(group)
        within_500 = sum(1 for x in resids if x <= 500)
        within_1k = sum(1 for x in resids if x <= 1000)
        rows.append({
            "stratum": stratum,
            "n": n,
            "median_abs_resid": round(stats.median(resids)) if resids else None,
            "p90_abs_resid": round(pct(resids, 90)) if resids else None,
            "max_abs_resid": round(max(resids)) if resids else None,
            "pct_within_500": round(100 * within_500 / n) if n else 0,
            "pct_within_1k": round(100 * within_1k / n) if n else 0,
        })
    return rows


def money(x):
    if x is None:
        return "n/a"
    return ("-$" if x < 0 else "$") + f"{abs(x):,.0f}"


def render_report(recs):
    L = []
    total = len(recs)
    integrity_fails = [r for r in recs if not r["integrity_ok"]]
    resids = [r["abs_residual_25"] for r in recs if r["abs_residual_25"] is not None]

    L += ["# Engine Validation Report", ""]
    L += [f"Customers evaluated: **{total}**", ""]

    # 1. Waterfall integrity (must be 100%)
    L += ["## 1. Waterfall integrity", ""]
    if integrity_fails:
        L += [f"⚠️ **{len(integrity_fails)} customers** have factors that don't sum to the actual refund change (BUG):"]
        for r in integrity_fails[:10]:
            L += [f"- `{r['auth_id']}`: factors={money(r['factor_sum'])} vs actual={money(r['actual_change'])}"]
    else:
        L += ["✅ All customers' factor waterfalls sum exactly to the filed refund change."]
    L += [""]

    # 2. Overall reconciliation
    L += ["## 2. Reconciliation accuracy (modeled tax vs filed tax, TY2025)", ""]
    if resids:
        within_500 = sum(1 for x in resids if x <= 500)
        within_1k = sum(1 for x in resids if x <= 1000)
        L += [f"- Median absolute residual: **{money(round(stats.median(resids)))}**"]
        L += [f"- p90 absolute residual: **{money(round(pct(resids,90)))}**"]
        L += [f"- Max absolute residual: **{money(round(max(resids)))}**"]
        L += [f"- Within $500 of filed tax: **{round(100*within_500/len(resids))}%**"]
        L += [f"- Within $1,000 of filed tax: **{round(100*within_1k/len(resids))}%**"]
    L += [""]

    # 3. Segment breakdown — the training signal
    L += ["## 3. Accuracy by segment (where to improve)", ""]
    L += ["| Segment | N | Median resid | p90 resid | Max resid | % within $500 | % within $1k |",
          "|---|--:|--:|--:|--:|--:|--:|"]
    for row in segment_table(recs):
        L += [f"| {row['stratum']} | {row['n']} | {money(row['median_abs_resid'])} | "
              f"{money(row['p90_abs_resid'])} | {money(row['max_abs_resid'])} | "
              f"{row['pct_within_500']}% | {row['pct_within_1k']}% |"]
    L += [""]

    # 4. Worst cases (candidates for digging into missing mechanics)
    ranked = sorted([r for r in recs if r["abs_residual_25"] is not None],
                    key=lambda r: r["abs_residual_25"], reverse=True)
    L += ["## 4. Largest residuals (missing-mechanic candidates)", ""]
    L += ["| auth_id | Segment | Filed tax | Modeled | Residual |", "|---|---|--:|--:|--:|"]
    for r in ranked[:15]:
        L += [f"| `{r['auth_id']}` | {r['stratum']} | {money(r['filed_tax_25'])} | "
              f"{money(r['modeled_25'])} | {money(r['residual_25'])} |"]
    L += [""]
    return "\n".join(L)


def weighted_section(recs, weights_path):
    """
    Population-weighted confidence coverage. The stratified sample over-represents
    hard segments, so raw confidence % is pessimistic. Reweight each segment's
    confidence mix by its TRUE share (weights CSV: stratum,n) to estimate coverage
    over the real FS population.
    """
    import csv as _csv
    if not weights_path or not Path(weights_path).exists():
        return ""
    true_n = {r["stratum"]: int(r["n"]) for r in _csv.DictReader(open(weights_path))}
    true_tot = sum(true_n.values())
    # per-segment confidence shares from the sample
    from collections import defaultdict, Counter
    seg_conf = defaultdict(Counter)
    for r in recs:
        seg_conf[r["stratum"]][r["confidence"]] += 1
    L = ["## 5. Population-weighted confidence coverage", "",
         "_Sample confidence mix reweighted by each segment's true share of all FS customers._", "",
         "| Segment | True share | high | medium | low |", "|---|--:|--:|--:|--:|"]
    wtd = Counter()
    for seg in sorted(seg_conf, key=lambda s: -true_n.get(s, 0)):
        c = seg_conf[seg]; n = sum(c.values())
        share = true_n.get(seg, 0) / true_tot if true_tot else 0
        hi, md, lo = c["high"]/n, c["medium"]/n, c["low"]/n
        wtd["high"] += share * hi; wtd["medium"] += share * md; wtd["low"] += share * lo
        L += [f"| {seg} | {share*100:.1f}% | {hi*100:.0f}% | {md*100:.0f}% | {lo*100:.0f}% |"]
    L += [f"| **Population-weighted** | 100% | **{wtd['high']*100:.0f}%** | "
          f"**{wtd['medium']*100:.0f}%** | **{wtd['low']*100:.0f}%** |", ""]
    L += [f"**Estimated high-confidence coverage across all FS customers: ~{wtd['high']*100:.0f}%** "
          f"(vs. raw sample {100*sum(1 for r in recs if r['confidence']=='high')//max(len(recs),1)}% which over-weights hard segments).", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Validate the insight engine's reconciliation accuracy.")
    ap.add_argument("--insights", required=True, help="Directory of engine insight JSON.")
    ap.add_argument("--strata", default="", help="CSV with auth_id,stratum (sample labels).")
    ap.add_argument("--weights", default="", help="CSV with stratum,n (true population mix) for weighting.")
    ap.add_argument("--out", default="", help="Write markdown report here (default: stdout).")
    args = ap.parse_args()

    strata = load_strata(args.strata)
    recs = collect(args.insights, strata)
    report = render_report(recs)
    ws = weighted_section(recs, args.weights)
    if ws:
        report += "\n" + ws
    if args.out:
        Path(args.out).write_text(report)
        print(f"wrote {args.out}  ({len(recs)} customers)")
    else:
        print(report)


if __name__ == "__main__":
    main()
