#!/usr/bin/env python3
"""
Tax YoY Insights - HTML dashboard generator.

Renders a self-contained, interactive HTML dashboard from per-customer "insight"
JSON objects (the structured output of the YoY tax-insight engine). Vanilla
JS/SVG, no external dependencies - opens in any browser, hosts anywhere.

Inputs (configurable, see config.json):
  - config.json          : customer label mapping + display order + banner/footer
  - <insights_dir>/*.json: one insight object per customer

<LINE REDACTED FOR PUBLIC CLONE>
  * This script contains NO customer identifiers. The customer label mapping
    lives in config.json (keep real-customer configs out of source control).
  * The rendered HTML uses only labels from config.json (e.g. "Customer A"),
    never raw IDs. Real customer figures must never be committed; the included
    sample_insights/ are SYNTHETIC (fabricated) for demonstration only.

Security note on innerHTML: the page renders a single, trusted, build-time JSON
payload. Every string in that payload is HTML-escaped by esc() before embedding,
and there is NO runtime user input. So the templated innerHTML is not an XSS
vector. If you extend this to render user-supplied content, switch to
textContent or a sanitizer (e.g. DOMPurify).

Usage:
  python3 build_html.py                          # ./config.json + ./sample_insights
  python3 build_html.py --insights DIR --config FILE --out FILE.html
"""
from __future__ import annotations
import argparse
import json
import html as _html
from pathlib import Path

HERE = Path(__file__).resolve().parent


def esc(v):
    """Defensively HTML-escape all strings going into the baked JSON payload."""
    if isinstance(v, str):
        return _html.escape(v, quote=False)
    if isinstance(v, dict):
        return {k: esc(x) for k, x in v.items()}
    if isinstance(v, list):
        return [esc(x) for x in v]
    return v


def build_payload(config, insights_dir):
    """Assemble the render payload from config + insight JSON files."""
    cards = []
    for entry in config["customers"]:
        key = entry["id"]
        path = insights_dir / f"{key}.json"
        if not path.exists():
            print(f"  warn: missing insight file {path}, skipping")
            continue
        d = json.loads(path.read_text())
        cards.append({
            "letter": entry["letter"],
            "title": entry["title"],
            "blurb": entry.get("blurb", ""),
            "headline": d["headline"],
            "o24": d["outcome"]["2024"], "o25": d["outcome"]["2025"],
            "change": d["outcome"]["change"],
            "life": d.get("life_events", {}),
            "filing": d.get("filing_status", {}),
            "income": d["income"],
            "deduction": d["deduction"],
            "credits": d["credits_applied"],
            "factors": d["what_changed"]["factors"],
            "mechanics": d["tax_mechanics"],
            "law": d["law_context"],
        })
    return esc(cards)


# ----------------------------------------------------------------------------
# HTML template. Data injected at __DATA__ is trusted + build-time + escaped.
# ----------------------------------------------------------------------------
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Tax Insights - Year-over-Year Refund Explainer</title>
<style>
  :root{
    --bg:#f4f6fb; --card:#ffffff; --ink:#1a2233; --muted:#5b6781;
    --line:#e4e8f1; --pos:#1a8f5a; --posbg:#e7f6ee; --neg:#c23b52; --negbg:#fdecef;
    --accent:#2f5fe0; --chip:#eef2fb;
    --shadow:0 1px 3px rgba(20,30,60,.06),0 8px 24px rgba(20,30,60,.06);
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
       background:var(--bg);color:var(--ink);line-height:1.55;-webkit-font-smoothing:antialiased}
  header{padding:34px 28px 18px;max-width:1080px;margin:0 auto}
  h1{font-size:26px;margin:0 0 6px;letter-spacing:-.3px}
  .sub{color:var(--muted);font-size:14.5px;max-width:760px}
  .wrap{max-width:1080px;margin:0 auto;padding:0 28px 60px}
  .tabs{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0 24px}
  .tab{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;
       cursor:pointer;min-width:150px;flex:1 1 150px;transition:.15s;box-shadow:var(--shadow)}
  .tab:hover{transform:translateY(-2px)}
  .tab.active{border-color:var(--accent);box-shadow:0 0 0 2px rgba(47,95,224,.15),var(--shadow)}
  .tab .lt{display:inline-flex;width:24px;height:24px;border-radius:7px;background:var(--accent);color:#fff;
           font-weight:700;font-size:13px;align-items:center;justify-content:center;margin-bottom:7px}
  .tab .tt{font-weight:650;font-size:13.5px;line-height:1.3}
  .tab .sw{font-size:12px;margin-top:6px;font-weight:600}
  .panel{display:none;animation:fade .25s ease}
  .panel.active{display:block}
  @keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
  .card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:24px 26px;
        margin-bottom:18px;box-shadow:var(--shadow)}
  .hl{font-size:17px;font-weight:600;margin:0}
  .hero{display:flex;gap:26px;flex-wrap:wrap;align-items:center;margin-top:14px}
  .bigswing{font-size:30px;font-weight:750;letter-spacing:-.5px}
  .yo{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
  .yo .box{background:var(--chip);border-radius:12px;padding:10px 16px;min-width:120px}
  .yo .box .yr{font-size:12px;color:var(--muted);font-weight:600}
  .yo .box .amt{font-size:19px;font-weight:700}
  .arrow{font-size:22px;color:var(--muted)}
  .life{margin-top:14px;background:#fff7e8;border:1px solid #f3e2bd;border-radius:12px;padding:10px 14px;font-size:14px}
  .sec-title{font-size:13px;text-transform:uppercase;letter-spacing:.6px;color:var(--muted);
             font-weight:700;margin:0 0 14px}
  .factor{display:flex;gap:14px;padding:14px 0;border-bottom:1px solid var(--line)}
  .factor:last-child{border-bottom:none}
  .rank{flex:none;width:26px;height:26px;border-radius:8px;background:var(--ink);color:#fff;font-weight:700;
        font-size:13px;display:flex;align-items:center;justify-content:center}
  .factor .body{flex:1}
  .factor .wh{font-weight:650;font-size:15px;margin:0 0 3px}
  .factor .dt{color:var(--muted);font-size:13.5px;margin:0}
  .impact{flex:none;text-align:right;min-width:96px;font-weight:750;font-size:15px}
  .impact .lab{display:block;font-size:11px;font-weight:600;color:var(--muted);margin-top:2px}
  .pos{color:var(--pos)} .neg{color:var(--neg)}
  .bar{height:8px;border-radius:5px;margin-top:8px;background:var(--line);overflow:hidden}
  .bar > span{display:block;height:100%}
  .total{display:flex;justify-content:space-between;align-items:center;margin-top:16px;padding-top:16px;
         border-top:2px solid var(--ink);font-weight:700;font-size:16px}
  table{width:100%;border-collapse:collapse;font-size:14px;margin-top:4px}
  th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line)}
  th{font-size:12px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)}
  td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
  tr.tot td{font-weight:700;border-top:2px solid var(--ink);border-bottom:none}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
  @media(max-width:720px){.grid2{grid-template-columns:1fr}}
  .chip{display:inline-block;background:var(--chip);border-radius:999px;padding:4px 11px;font-size:13px;
        margin:3px 5px 3px 0;font-weight:550}
  .note{font-size:12.5px;color:var(--muted);margin-top:10px;font-style:italic}
  ul.law{margin:6px 0 0;padding-left:18px}
  ul.law li{margin-bottom:7px;font-size:13.7px;color:#42506b}
  footer{max-width:1080px;margin:0 auto;padding:8px 28px 50px;color:var(--muted);font-size:12px}
  .pill{font-size:11px;font-weight:700;padding:2px 9px;border-radius:999px;text-transform:uppercase;letter-spacing:.4px}
  .pill.refund{background:var(--posbg);color:var(--pos)} .pill.owe{background:var(--negbg);color:var(--neg)}
  .banner{max-width:1080px;margin:0 auto}
  .banner .b{background:#eef2fb;border:1px solid #d4ddf5;border-radius:12px;padding:10px 14px;font-size:13px;color:#42506b;margin:0 28px}
</style>
</head>
<body>
<header>
  <h1>Why did my refund change? - Year-over-Year Tax Insights</h1>
  <div class="sub">An AI agent reads a customer's filed returns and explains, in plain language, exactly what moved
   their refund or balance due year over year - every factor quantified, summing to the filed result.</div>
</header>
<div class="banner"><div class="b">__BANNER__</div></div>
<div class="wrap">
  <div class="tabs" id="tabs"></div>
  <div id="panels"></div>
</div>
<footer>__FOOTER__</footer>
<script id="data" type="application/json">__DATA__</script>
<script>
// Data is trusted, build-time JSON parsed here. No runtime user input is
// rendered; string values were HTML-escaped at build time (see esc() in build_html.py).
const DATA = JSON.parse(document.getElementById('data').textContent);
const m = x => (x<0?'-$':'$') + Math.abs(Math.round(x)).toLocaleString();

function outcomePill(o){
  const cls = o.label==='refund'?'refund':'owe';
  const txt = o.label==='refund'?'Refund':'Owed';
  return '<span class="pill '+cls+'">'+txt+'</span>';
}
function factorRow(f, i, maxAbs){
  const pos = f.impact_on_refund >= 0;
  const w = Math.max(4, Math.round(Math.abs(f.impact_on_refund)/maxAbs*100));
  return '<div class="factor"><div class="rank">'+(i+1)+'</div>'+
    '<div class="body"><p class="wh">'+f.what_happened+'</p>'+
    '<p class="dt">'+f.detail+'</p>'+
    '<div class="bar"><span style="width:'+w+'%;background:'+(pos?'var(--pos)':'var(--neg)')+'"></span></div></div>'+
    '<div class="impact '+(pos?'pos':'neg')+'">'+(pos?'+':'−')+m(Math.abs(f.impact_on_refund))+
    '<span class="lab">'+(pos?'helped':'reduced')+' refund</span></div></div>';
}
function mechRows(mech){
  const rows = [
    ['Income tax (regular brackets)','ordinary_income_tax'],
    ['Capital gains tax','capital_gains_tax'],
    ['Self-employment tax','self_employment_tax'],
    ['Additional Medicare Tax','additional_medicare_tax'],
    ['Net Investment Income Tax','niit'],
    ['Other taxes','other_taxes'],
  ];
  let out='';
  for(const r of rows){
    const a=mech['2024'][r[1]]||0, b=mech['2025'][r[1]]||0;
    if(a||b) out+='<tr><td>'+r[0]+'</td><td class="num">'+m(a)+'</td><td class="num">'+m(b)+'</td></tr>';
  }
  const t=mech.total_tax;
  out+='<tr class="tot"><td>Total tax (as filed)</td><td class="num">'+m(t['2024'])+'</td><td class="num">'+m(t['2025'])+'</td></tr>';
  return out;
}
function creditChips(cr){
  const c=cr['2025'];
  if(!c || !Object.keys(c).length) return '<span class="dt" style="color:var(--muted)">No credits claimed in 2025.</span>';
  return Object.keys(c).map(k=>'<span class="chip">'+k+': '+m(c[k])+'</span>').join('');
}
function panel(d, idx){
  const maxAbs = Math.max.apply(null, d.factors.map(f=>Math.abs(f.impact_on_refund)).concat([1]));
  const lifeBits=[];
  if(d.life.added_dependents) lifeBits.push('added <b>'+d.life.added_dependents+' dependent(s)</b>');
  if(d.life.lost_dependents) lifeBits.push('<b>'+d.life.lost_dependents+' fewer dependent(s)</b>');
  if(d.life.filing_status_change) lifeBits.push('filing status changed (<b>'+d.life.filing_status_change+'</b>)');
  const lifeHtml = lifeBits.length ? '<div class="life">&#128270; <b>Life changes we noticed:</b> '+lifeBits.join(', and ')+'.</div>':'';
  const chg=d.change, pos=chg>=0;
  return '<div class="panel'+(idx===0?' active':'')+'" id="panel-'+idx+'">'+
    '<div class="card"><p class="hl">'+d.headline+'</p>'+
      '<div class="hero"><div class="yo">'+
        '<div class="box"><div class="yr">2024 '+outcomePill(d.o24)+'</div><div class="amt">'+m(Math.abs(d.o24.amount))+'</div></div>'+
        '<div class="arrow">&rarr;</div>'+
        '<div class="box"><div class="yr">2025 '+outcomePill(d.o25)+'</div><div class="amt">'+m(Math.abs(d.o25.amount))+'</div></div>'+
      '</div>'+
      '<div style="margin-left:auto;text-align:right"><div class="sec-title" style="margin:0 0 2px">Net change</div>'+
        '<div class="bigswing '+(pos?'pos':'neg')+'">'+(pos?'+':'−')+m(Math.abs(chg))+'</div></div>'+
      '</div>'+lifeHtml+'</div>'+
    '<div class="card"><p class="sec-title">What happened - biggest to smallest</p>'+
      d.factors.map((f,i)=>factorRow(f,i,maxAbs)).join('')+
      '<div class="total"><span>Net change in your bottom line</span><span class="'+(pos?'pos':'neg')+'">'+(pos?'+':'−')+m(Math.abs(chg))+'</span></div>'+
      '<div class="note">These factors sum exactly to the filed result.</div></div>'+
    '<div class="grid2">'+
      '<div class="card"><p class="sec-title">Income</p><table>'+
        '<tr><td>Total income</td><td class="num">'+m(d.income.total['2024'])+'</td><td class="num">'+m(d.income.total['2025'])+'</td></tr>'+
        '<tr><td>Taxable income</td><td class="num">'+m(d.income.taxable['2024'])+'</td><td class="num">'+m(d.income.taxable['2025'])+'</td></tr>'+
        '</table><p class="sec-title" style="margin-top:18px">Deduction</p><p class="dt">'+d.deduction.explanation+'</p></div>'+
      '<div class="card"><p class="sec-title">Credits applied (2025)</p><div>'+creditChips(d.credits)+'</div>'+
        '<p class="dt" style="margin-top:10px">'+d.credits.explanation+'</p></div>'+
    '</div>'+
    '<div class="card"><p class="sec-title">How your tax is built</p>'+
      '<table><thead><tr><th>Tax piece</th><th class="num">2024</th><th class="num">2025</th></tr></thead>'+
      '<tbody>'+mechRows(d.mechanics)+'</tbody></table>'+
      '<div class="note">These pieces reconstruct the tax to explain it; small differences from the filed total come from the QBI deduction, AMT, and IRS worksheet rounding.</div></div>'+
    '<div class="card"><p class="sec-title">Tax-law context (2024 to 2025)</p>'+
      '<ul class="law">'+d.law.map(n=>'<li>'+n+'</li>').join('')+'</ul></div>'+
  '</div>';
}
const tabs=document.getElementById('tabs'), panels=document.getElementById('panels');
DATA.forEach(function(d,i){
  const chg=d.change, pos=chg>=0;
  const t=document.createElement('div');
  t.className='tab'+(i===0?' active':'');
  t.innerHTML='<span class="lt">'+d.letter+'</span><div class="tt">'+d.title+'</div>'+
    '<div class="sw '+(pos?'pos':'neg')+'">'+(pos?'+':'−')+m(Math.abs(chg))+'</div>';
  t.onclick=function(){
    var ts=document.querySelectorAll('.tab'); for(var j=0;j<ts.length;j++) ts[j].classList.remove('active');
    var ps=document.querySelectorAll('.panel'); for(var k=0;k<ps.length;k++) ps[k].classList.remove('active');
    t.classList.add('active');
    document.getElementById('panel-'+i).classList.add('active');
    window.scrollTo({top:0,behavior:'smooth'});
  };
  tabs.appendChild(t);
});
panels.innerHTML=DATA.map(function(d,i){return panel(d,i);}).join('');
</script>
</body>
</html>"""


def main():
    ap = argparse.ArgumentParser(description="Build the tax YoY insights HTML dashboard.")
    ap.add_argument("--config", default=str(HERE / "config.json"))
    ap.add_argument("--insights", default=str(HERE / "sample_insights"))
    ap.add_argument("--out", default=str(HERE / "dashboard.html"))
    args = ap.parse_args()

    config = json.loads(Path(args.config).read_text())
    payload = build_payload(config, Path(args.insights))
    banner = config.get("banner", "Illustrative, pseudonymized examples for demonstration.")
    footer = config.get("footer", "Tax YoY Insight Agent - prototype.")

    out_html = (HTML
                .replace("__DATA__", json.dumps(payload))
                .replace("__BANNER__", _html.escape(banner, quote=False))
                .replace("__FOOTER__", _html.escape(footer, quote=False)))
    Path(args.out).write_text(out_html)
    print(f"wrote {args.out}  ({len(out_html):,} bytes, {len(payload)} customers)")


if __name__ == "__main__":
    main()
