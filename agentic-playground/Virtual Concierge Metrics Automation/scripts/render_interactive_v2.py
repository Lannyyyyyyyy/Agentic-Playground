#!/usr/bin/env python3
"""Build the interactive VCM dashboard v2: preset/day/RANGE selection + 3 drilldown panels.
All recompute is client-side over baked-in daily components — no data access needed by viewers."""
import json, datetime as dt


def render_interactive(p):
    data_js = json.dumps(p, separators=(",", ":"))
    gu = dt.datetime.strptime(p["generated_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        pt_str = gu.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%b %-d, %Y %-I:%M %p PT")
    except Exception:
        pt_str = (gu - dt.timedelta(hours=7)).strftime("%b %d, %Y %I:%M %p PT")
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Virtual Concierge Metrics</title>
<style>
:root{{--ink:#1a1a2e;--mut:#6b7280;--line:#e5e7eb;--accent:#2563eb;--dark:#2c3e50;--band:#f3f6fb}}
*{{box-sizing:border-box}}
body{{margin:0;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:#f3f4f6}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px}}
h1{{font-size:21px;margin:0 0 2px}}
.sub{{color:var(--mut);font-size:12.5px;margin-bottom:16px}} .sub b{{color:var(--ink)}}
.controls{{display:flex;gap:18px;align-items:flex-end;flex-wrap:wrap;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:8px}}
.ctl label{{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);margin-bottom:5px;font-weight:600}}
.presets{{display:flex;gap:6px;flex-wrap:wrap}}
.presets button{{border:1px solid var(--line);background:#fff;color:var(--ink);padding:6px 12px;border-radius:7px;cursor:pointer;font-size:13px;font-weight:500}}
.presets button:hover{{background:var(--band)}}
.presets button.active{{background:var(--accent);color:#fff;border-color:var(--accent)}}
input[type=date]{{border:1px solid var(--line);border-radius:7px;padding:6px 9px;font:inherit;color:var(--ink)}}
.rng{{display:flex;gap:6px;align-items:center}}
.go{{border:1px solid var(--accent);background:var(--accent);color:#fff;padding:6px 12px;border-radius:7px;cursor:pointer;font-size:13px}}
.viewing{{font-size:13px;color:var(--mut);margin:14px 0 16px}} .viewing b{{color:var(--accent);font-size:15px}}
.legend{{font-size:12px;color:var(--mut);display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-bottom:14px}}
.legend span{{display:inline-flex;align-items:center;gap:5px}} .chip{{width:12px;height:12px;border-radius:3px;display:inline-block}}
.scroll{{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:10px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:8px 11px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}}
thead th{{background:var(--dark);color:#fff;font-size:11px;text-transform:uppercase;letter-spacing:.03em;font-weight:600;position:sticky;top:0}}
thead th:first-child{{text-align:left}}
th.site{{text-align:left;font-weight:600;position:sticky;left:0;background:#fff}}
tbody tr:nth-child(even) td,tbody tr:nth-child(even) th.site{{background:var(--band)}}
td.g{{background:#c7eaca!important}} td.y{{background:#fff2b3!important}} td.r{{background:#f5cccc!important}}
tr.tgt td,tr.tgt th{{background:#eef0f2!important;color:var(--mut);font-style:italic;border-top:2px solid var(--line)}}
.approx{{color:#b45309}}
details{{background:#fff;border:1px solid var(--line);border-radius:10px;margin-top:12px}}
summary{{cursor:pointer;padding:12px 16px;font-weight:600;font-size:14px;color:var(--dark)}}
summary:hover{{background:var(--band)}}
.dd{{padding:0 16px 14px}}
.bar{{height:18px;background:var(--accent);border-radius:3px;display:inline-block;vertical-align:middle}}
.foot{{color:var(--mut);font-size:12px;margin-top:18px;line-height:1.6}} .foot b{{color:var(--ink)}}
.mini{{width:100%;border-collapse:collapse}} .mini td,.mini th{{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right}} .mini th:first-child,.mini td:first-child{{text-align:left}}
.benchwrap{{margin-top:14px;display:flex;gap:14px;align-items:stretch;flex-wrap:wrap}}
.benchcard{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;max-width:520px;flex:0 1 460px}}
.inscard{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;flex:1 1 380px;min-width:340px}}
.istitle{{font-weight:700;font-size:14px;color:var(--dark);margin-bottom:8px}}
.ilist{{margin:0 0 8px;padding-left:18px;font-size:13px;line-height:1.6;color:var(--ink)}}
.ilist li{{margin-bottom:5px}}
.ilist .up{{color:#15803d;font-weight:600}} .ilist .down{{color:#b91c1c;font-weight:600}}
.bctitle{{font-weight:700;font-size:14px;color:var(--dark);margin-bottom:8px}}
.bench{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
.bench th,.bench td{{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;font-size:13px}}
.bench th:first-child,.bench td:first-child{{text-align:left}}
.bench thead th{{font-size:11px;text-transform:uppercase;letter-spacing:.03em;color:var(--mut);font-weight:600}}
.bench .ittg{{color:#15803d;font-weight:700}} .bench .ittr{{color:#b91c1c;font-weight:700}}
.bcnote{{color:var(--mut);font-size:11.5px;margin-top:9px;line-height:1.5}}
.trendwrap{{margin-top:14px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.trendhead{{display:flex;align-items:center;gap:10px;margin-bottom:6px;flex-wrap:wrap}}
.trendtitle{{font-weight:700;font-size:14px;color:var(--dark)}} .trendsub{{color:var(--mut);font-size:12px}}
.trendsel{{border:1px solid var(--line);border-radius:7px;padding:5px 9px;font:inherit;font-size:13px;color:var(--ink);background:#fff;cursor:pointer}}
.trendlegend{{font-size:12px;color:var(--mut);display:flex;gap:16px;flex-wrap:wrap;margin-top:8px}}
.trendlegend span{{display:inline-flex;align-items:center;gap:5px}}
.sw{{width:12px;height:12px;border-radius:3px;display:inline-block}}
#trend_chart{{position:relative}}
#trend_chart svg{{display:block;width:100%;height:auto}}
.tdot{{cursor:default}} .tgrid{{stroke:#eef0f2;stroke-width:1}} .taxis{{fill:var(--mut);font-size:10px}}
.ttip{{position:absolute;pointer-events:none;background:#1f2937;color:#fff;border-radius:8px;padding:8px 11px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.28);display:none;z-index:10;min-width:160px;max-width:280px}}
.ttip .tt-title{{font-weight:700;margin-bottom:4px;color:#e5e7eb}}
.ttip .tt-row{{display:flex;align-items:center;gap:7px;line-height:1.55}}
.ttip .tt-row .sw{{width:9px;height:9px;border-radius:2px;flex:none}}
.ttip .tt-val{{margin-left:auto;font-variant-numeric:tabular-nums;font-weight:600;padding-left:10px}}
</style></head><body><div class=wrap>
<h1>Virtual Concierge Metrics</h1>
<div class=sub>Interactive — preset window, a specific day, or a custom date range. Data through <b id=anchor></b>.</div>

<div class=controls>
  <div class=ctl><label>Window</label><div class=presets id=presets></div></div>
  <div class=ctl><label>Or pick a day</label><input type=date id=daypick></div>
  <div class=ctl><label>Or a date range</label>
    <div class=rng><input type=date id=rstart> <span style="color:#9ca3af">to</span> <input type=date id=rend> <button class=go id=rgo>Apply</button></div>
  </div>
  <div class=ctl><label>Value mode</label>
    <label style="font-weight:400;font-size:13px;display:flex;align-items:center;gap:6px;cursor:pointer;text-transform:none;letter-spacing:0">
      <input type=checkbox id=ittToggle> Show SQS / SAS / Expert Handoff as ITT (index to target, 100 = on-target)</label>
  </div>
</div>

<div class=viewing id=viewing></div>

<div class=legend>Color vs target:
<span><i class="chip" style="background:#c7eaca"></i>&ge; target</span>
<span><i class="chip" style="background:#fff2b3"></i>95&ndash;99%</span>
<span><i class="chip" style="background:#f5cccc"></i>&lt; 95%</span>
<span style="color:#9ca3af">(AHT inverted; colored: AHT, SQS, SAS, Appt+Transfer, Assisted Start Rate)</span>
</div>

<div class=scroll><table id=tbl></table></div>

<!-- VC vs ITT Benchmarks card + Key Insights (both mirror the current selection) -->
<div class=benchwrap>
<div class=benchcard>
  <div class=bctitle id=bc_title>VC vs ITT Benchmarks</div>
  <table class=bench id=bench></table>
  <div class=bcnote>ITT Benchmark = actual ÷ target × 100 (100 = on-target). SAS target is date-aware (80 before 4/1, 75 after). Expert Handoff (concierge-restricted) has no published target.</div>
</div>
<div class=inscard>
  <div class=istitle id=ins_title>Key Insights</div>
  <ul class=ilist id=ins_list></ul>
  <div class=bcnote>Auto-generated from the selected range — recomputed on every selection (targets, prior-period deltas, marker drivers, transfer mix).</div>
</div>
</div>

<!-- Full-season trend (1/1/2026 → latest): pick any metric, daily/weekly/monthly -->
<div class=trendwrap>
  <div class=trendhead>
    <span class=trendtitle>Trend</span>
    <select id=trend_metric class=trendsel></select>
    <select id=trend_gran class=trendsel>
      <option value=daily>Daily</option>
      <option value=weekly>Weekly</option>
      <option value=monthly>Monthly</option>
    </select>
    <select id=trend_site class=trendsel></select>
    <span class=trendsub id=trend_sub></span>
  </div>
  <div id=trend_chart></div>
  <div class=trendlegend id=trend_legend></div>
</div>

<!-- Drilldowns -->
<details id=dd_transfer><summary>▸ Transfer destinations (breakdown of where transfers went)</summary><div class=dd id=dd_transfer_body></div></details>
<details id=dd_sas><summary>▸ SAS — individual sales marker scores</summary><div class=dd id=dd_sas_body></div></details>
<details id=dd_sqs><summary>▸ SQS — individual service-quality marker scores</summary><div class=dd id=dd_sqs_body></div></details>

<div class=foot>
<b>Franchise Starts</b> = concierge comp starts (same as Assisted Starts). Franchise rates are program-total only.
<b>Transfer Rate (all)</b> includes PS transfers; <b>FS Warm Transfer</b> excludes PS. ORL (Orlando) closed — hidden when the selection has no ORL data.<br>
Rates are pooled exactly from daily numerator/denominator over the selection; <b>Customers Handled</b> is an exact distinct-caller count for any range (repeat callers deduped across days). Refreshed <b id=refresh></b> &nbsp;·&nbsp; Contact: <b><USER></b> &nbsp;·&nbsp; Auto-generated daily via Superglue.
</div>

<script>
const D = {data_js};
const PT_REFRESH = {json.dumps(pt_str)};
const TGT_DIR = {{"AHT":"lo","SQS":"hi","SAS":"hi","Appt + Transfer Rate":"hi","Assisted Start Rate":"hi"}};
const COUNTS = new Set(["Customers Handled","Assisted Starts","Franchise Starts","Franchise Completes"]);
document.getElementById('anchor').textContent = D.report_date;
document.getElementById('refresh').textContent = PT_REFRESH;

// ---------- date helpers ----------
function daysInRange(start,end){{ return D.days.filter(d=> d>=start && d<=end); }}
function rangeForPreset(label){{
  const max=D.day_max, maxD=new Date(max+'T00:00:00');
  const iso=d=>d.toISOString().slice(0,10);
  if(label==='Yesterday') return [max,max];
  if(label==='Last 7 Days'){{ const s=new Date(maxD); s.setDate(s.getDate()-6); return [iso(s),max]; }}
  if(label==='Last 30 Days'){{ const s=new Date(maxD); s.setDate(s.getDate()-29); return [iso(s),max]; }}
  if(label==='MTD'){{ return [max.slice(0,8)+'01', max]; }}
  if(label==='YTD'){{ return ['2026-01-01', max]; }}                 // calendar year-to-date (Jan 1)
  if(label==='TYTD'){{ return [D.day_min, max]; }}                   // tax-year-to-date (season floor = day_min, 2025-11-15)
  return [max,max];
}}

// ---------- ITT helpers (Index-to-Target = actual/target*100; 100 = on target) ----------
// SAS target is date-aware (80 pre-2026-04-01, 75 after). Weight target by each day's SAS
// denominator so a span crossing the switch blends correctly.
function sasTargetWeighted(dates){{
  let wsum=0, dsum=0;
  dates.forEach(d=>{{ const c=(D.components[d]||{{}})['Total']; if(!c||!c.sas_den) return;
    const tgt = d < D.itt.sas_switch_date ? D.itt.sas_target_pre : D.itt.sas_target_post;
    wsum += tgt*c.sas_den; dsum += c.sas_den; }});
  return dsum>0 ? wsum/dsum : D.itt.sas_target_post;
}}
function ittTarget(metric, dates){{
  if(metric==='SQS') return D.itt.sqs_target;
  if(metric==='SAS') return sasTargetWeighted(dates);
  return null;
}}

// ---------- shared breakdown helpers (used by the trend chart AND Key Insights) ----------
// pretty label for marker / queue names (acronyms kept uppercase)
const ACR={{"Ps":"PS","Fs":"FS","Er":"ER","Ta":"TA","Cx":"CX","Diwm":"DIWM","Pyr":"PYR","Abr":"ABR","Ny":"NY","Se":"SE","Py":"PY"}};
const pretty=s=>s.replace(/^queue-prefix_/,'').replace(/_/g,' ').replace(/\\b\\w/g,c=>c.toUpperCase())
  .split(' ').map(w=>ACR[w]||w).join(' ');
// pooled marker score / destination share over a set of days. Markers + transfer destinations
// are program-total grain (their queries have no site column) — Total-only by design.
const markerVal=(fw,mk,dates)=>{{ let n=0,dn=0; dates.forEach(d=>{{ const m=(D.markers[fw][d]||{{}})[mk]; if(m){{ n+=m[0]||0; dn+=m[1]||0; }} }}); return dn>0? 100*n/dn : null; }};
const destVal=(dest,dates)=>{{ let n=0,h=0; dates.forEach(d=>{{ const t=D.transfers[d]; if(t&&t[dest]!=null) n+=t[dest]; const c=(D.components[d]||{{}})['Total']; if(c&&c.handled_cc) h+=c.handled_cc; }}); return h>0? 100*n/h : null; }};
const transferDests=()=>{{ const tot={{}}; let h=0;
  D.days.forEach(d=>{{ const t=D.transfers[d]; if(t) for(const k in t) tot[k]=(tot[k]||0)+(t[k]||0);
    const c=(D.components[d]||{{}})['Total']; if(c&&c.handled_cc) h+=c.handled_cc; }});
  return Object.keys(tot).filter(k=>k!=='null' && h>0 && tot[k]/h>=0.02).sort((a,b)=>tot[b]-tot[a]).slice(0,8); }};

// ---------- EXACT distinct Customers Handled over any date range, for one site ----------
// Unions the baked per-day phone-id sets (D.phone_sets[date][site]) so repeat callers across
// days are deduped exactly — true COUNT(DISTINCT) for ANY selection (presets AND custom ranges).
// 'Total' is the union across FH/ORL/SD (one global id space, so a customer who hits two sites
// the same day counts once). Returns null if no phone data exists for the selection.
function exactHandled(dates, site){{
  if(!D.phone_sets) return null;
  const set=new Set(); let saw=false;
  dates.forEach(d=>{{
    const day=D.phone_sets[d]; if(!day) return;
    if(site==='Total'){{ for(const s in day){{ saw=true; const a=day[s]; for(let i=0;i<a.length;i++) set.add(a[i]); }} }}
    else if(day[site]){{ saw=true; const a=day[site]; for(let i=0;i<a.length;i++) set.add(a[i]); }}
  }});
  return saw ? set.size : null;
}}

// ---------- pool main-grid metrics over a set of days, for one site ----------
function poolSite(dates, site){{
  let hcc=0,tcc=0,appt=0,fsw=0,asec=0,acc=0, sqn=0,sqd=0,san=0,sad=0, cs=0,sch=0,frc=0, tgs=0,tgc=0, hfn=0,hfd=0, anyHandled=false, n=0;
  dates.forEach(d=>{{ const c=(D.components[d]||{{}})[site]; if(!c) return; n++;
    if(c.handled_phone!=null){{ anyHandled=true; }}
    hcc+=c.handled_cc||0; tcc+=c.transfer_cc||0; appt+=c.appt_phone||0; fsw+=c.fswarm_phone||0;
    asec+=c.aht_sec_sum||0; acc+=c.aht_cc_cnt||0; sqn+=c.sqs_num||0; sqd+=c.sqs_den||0; san+=c.sas_num||0; sad+=c.sas_den||0;
    cs+=c.comp_starts||0; sch+=c.sc_handled||0; frc+=c.fr_completes||0; tgs+=c.tgt_fr_start||0; tgc+=c.tgt_fr_complete||0;
  }});
  // Expert Handoff (concierge-restricted MECE) is program-total only — pool from D.handoff
  if(site==='Total'){{ dates.forEach(d=>{{ const hh=D.handoff[d]; if(hh){{ hfn+=hh[0]||0; hfd+=hh[1]||0; }} }}); }}
  if(n===0) return null;
  const pct=(a,b)=> b>0 ? Math.round(1000*a/b)/10 : null;
  // EXACT distinct handled via phone-set union. This is BOTH the displayed "Customers Handled"
  // AND the denominator for the handled-based rates (Appt/FS Warm/Appt+Transfer), so those
  // rates are consistent with the count the user sees. Fallback to summed daily handled_phone
  // if phone_sets are unavailable (older payloads).
  let h = exactHandled(dates, site);
  if(h==null){{ h=0; let saw=false; dates.forEach(d=>{{ const c=(D.components[d]||{{}})[site]; if(c&&c.handled_phone!=null){{h+=c.handled_phone; saw=true;}} }}); if(!saw) h=null; }}
  return {{
    "Customers Handled": h,
    "AHT": acc>0 ? Math.round(10*(asec/acc)/60)/10 : null,
    "SQS": pct(sqn,sqd), "SAS": pct(san,sad),
    "Transfer Rate (all)": pct(tcc,hcc),
    "Appt Rate": pct(appt,h),
    "FS Warm Transfer Rate": pct(fsw,h),
    "Appt + Transfer Rate": pct(appt+fsw,h),
    "Assisted Starts": cs,
    "Assisted Start Rate": pct(cs,sch),
    "Franchise Starts": cs,
    "Franchise Start Rate": site==='Total'? pct(cs,tgs) : null,
    "Franchise Completes": frc,
    "Franchise Complete Rate": site==='Total'? pct(frc,tgc) : null,
    "Expert Handoff": site==='Total'? pct(hfn,hfd) : null,
  }};
}}

function fmt(v,m,approx){{
  if(v===null||v===undefined||Number.isNaN(v)) return "-";
  if(m.includes("Rate")) return (+v).toLocaleString(undefined,{{maximumFractionDigits:1}})+"%";
  if(m==="SQS"||m==="SAS"||m==="AHT") return (+v).toLocaleString(undefined,{{maximumFractionDigits:1}});
  if(COUNTS.has(m)){{ const s=Math.round(v).toLocaleString(); return (approx&&m==="Customers Handled")? s+" ≈" : s; }}
  return (+v).toLocaleString();
}}
function cls(v,m){{ if(!(m in TGT_DIR)||v==null||Number.isNaN(v)) return ""; const t=D.targets[m]; const r=TGT_DIR[m]==="hi"?v/t:(v?t/v:0); return r>=1?"g":(r>=0.95?"y":"r"); }}

// ITT-eligible metrics (have a target to index against). Expert Handoff has no official
// target in the digest, so it stays raw even in ITT mode.
const ITT_METRICS = new Set(["SQS","SAS"]);
function ittClass(idx){{ if(idx==null||Number.isNaN(idx)) return ""; return idx>=100?"g":(idx>=95?"y":"r"); }}

// ---------- main table ----------
function renderGrid(dates, multiday){{
  const ittMode = document.getElementById('ittToggle').checked;
  const tbl=document.getElementById('tbl'); tbl.replaceChildren();
  const thead=document.createElement('thead'); const hr=document.createElement('tr');
  const c0=document.createElement('th'); c0.textContent="Site"; hr.appendChild(c0);
  D.metrics.forEach(m=>{{const th=document.createElement('th'); th.textContent=(ittMode&&ITT_METRICS.has(m))?m+" (ITT)":m; hr.appendChild(th);}});
  thead.appendChild(hr); tbl.appendChild(thead);
  const tb=document.createElement('tbody');
  // Customers Handled is now EXACT for any selection (poolSite -> exactHandled via phone-set
  // union), so no preset-only override and no ≈ approximation anymore.
  D.sites.forEach(s=>{{
    const row=poolSite(dates,s)||{{}};
    if(s==='ORL'){{ const h=row['Customers Handled']; if(h===null||h===undefined||h===0) return; }}
    const tr=document.createElement('tr');
    const sh=document.createElement('th'); sh.className='site'; sh.textContent=s; tr.appendChild(sh);
    D.metrics.forEach(m=>{{
      const td=document.createElement('td'); const v=row[m];
      if(ittMode && ITT_METRICS.has(m)){{
        const tgt=ittTarget(m,dates);
        const idx=(v!=null&&tgt)? Math.round(10*v/tgt*100)/10 : null;
        td.className=ittClass(idx);
        td.textContent=(idx==null)?"-":idx.toLocaleString(undefined,{{maximumFractionDigits:1}});
      }} else {{
        td.className=cls(v,m); td.textContent=fmt(v,m,false);
      }}
      tr.appendChild(td);
    }});
    tb.appendChild(tr);
  }});
  const tr=document.createElement('tr'); tr.className='tgt';
  const th=document.createElement('th'); th.className='site'; th.textContent=ittMode?"Target (100=ITT)":"Target"; tr.appendChild(th);
  D.metrics.forEach(m=>{{const td=document.createElement('td');
    if(ittMode && ITT_METRICS.has(m)){{ td.textContent="100"; }}
    else {{ const has=m in D.targets; td.textContent=has?(m.includes("Rate")?D.targets[m]+"%":D.targets[m]):""; }}
    tr.appendChild(td);}});
  tb.appendChild(tr); tbl.appendChild(tb);
}}

// ---------- drilldowns ----------
function bar(pct){{ const b=document.createElement('span'); b.className='bar'; b.style.width=Math.max(2,Math.round(pct*1.6))+'px'; return b; }}
function renderTransfer(dates){{
  const body=document.getElementById('dd_transfer_body'); body.replaceChildren();
  const agg={{}}; let total=0;
  dates.forEach(d=>{{ const x=D.transfers[d]; if(!x) return; for(const dest in x){{ agg[dest]=(agg[dest]||0)+(x[dest]||0); total+=x[dest]||0; }} }});
  if(total===0){{ body.textContent="No transfers in the selected period."; return; }}
  const rows=Object.entries(agg).sort((a,b)=>b[1]-a[1]);
  const t=document.createElement('table'); t.className='mini';
  const hr=document.createElement('tr'); ["Destination","Transfers","% of transfers",""].forEach(h=>{{const th=document.createElement('th'); th.textContent=h; hr.appendChild(th);}}); t.appendChild(hr);
  rows.forEach(([dest,n])=>{{ const pct=Math.round(1000*n/total)/10; const tr=document.createElement('tr');
    const c1=document.createElement('td'); c1.textContent=dest; const c2=document.createElement('td'); c2.textContent=n.toLocaleString();
    const c3=document.createElement('td'); c3.textContent=pct+"%"; const c4=document.createElement('td'); c4.style.textAlign='left'; c4.appendChild(bar(pct));
    tr.append(c1,c2,c3,c4); t.appendChild(tr); }});
  const cap=document.createElement('div'); cap.style.cssText='color:#6b7280;font-size:12px;margin:6px 0'; cap.textContent="Total transfers: "+total.toLocaleString()+" (concierge inbound handled). Includes PS transfers.";
  body.append(cap,t);
}}
function renderMarkers(framework, bodyId, labels){{
  const body=document.getElementById(bodyId); body.replaceChildren();
  const dates=window.__SEL__||[]; const agg={{}};
  dates.forEach(d=>{{ const fm=(D.markers[framework]||{{}})[d]; if(!fm) return; for(const mk in fm){{ const [n,dn]=fm[mk]; if(!agg[mk]) agg[mk]=[0,0]; agg[mk][0]+=n||0; agg[mk][1]+=dn||0; }} }});
  const present=labels.filter(l=>agg[l]&&agg[l][1]>0);
  if(present.length===0){{ body.textContent="No "+framework+" marker data in the selected period."; return; }}
  const t=document.createElement('table'); t.className='mini';
  const hr=document.createElement('tr'); ["Marker","Score","Sample",""].forEach(h=>{{const th=document.createElement('th'); th.textContent=h; hr.appendChild(th);}}); t.appendChild(hr);
  // overall row
  let tn=0,td=0; present.forEach(l=>{{tn+=agg[l][0]; td+=agg[l][1];}});
  const mkLabel=s=>s.replace(/_/g,' ').replace(/\\b\\w/g,c=>c.toUpperCase());
  present.forEach(l=>{{ const [n,dn]=agg[l]; const pct=Math.round(1000*n/dn)/10; const tr=document.createElement('tr');
    const c1=document.createElement('td'); c1.textContent=mkLabel(l); const c2=document.createElement('td'); c2.textContent=pct+"%";
    const c3=document.createElement('td'); c3.textContent=dn.toLocaleString(); const c4=document.createElement('td'); c4.style.textAlign='left'; c4.appendChild(bar(pct));
    tr.append(c1,c2,c3,c4); t.appendChild(tr); }});
  const ov=document.createElement('div'); ov.style.cssText='color:#1a1a2e;font-weight:600;font-size:13px;margin:6px 0';
  ov.textContent="Overall "+framework+": "+(Math.round(1000*tn/td)/10)+"%";
  body.append(ov,t);
}}

// ---------- VC vs ITT Benchmarks card (mirrors the current Total selection) ----------
function renderBench(dates, label){{
  const t=document.getElementById('bench'); t.replaceChildren();
  document.getElementById('bc_title').textContent = "VC vs ITT Benchmarks — "+label;
  const row=poolSite(dates,'Total')||{{}};
  // exact Customers Handled if a preset is active
  const handled=row['Customers Handled'];  // already exact (poolSite -> exactHandled)
  const thead=document.createElement('thead'); const hr=document.createElement('tr');
  ["Metric","Actual","ITT Benchmark"].forEach(h=>{{const th=document.createElement('th');th.textContent=h;hr.appendChild(th);}});
  thead.appendChild(hr); t.appendChild(thead);
  const tb=document.createElement('tbody');
  const addRow=(metric,actualText,idx)=>{{
    const tr=document.createElement('tr');
    const c1=document.createElement('td'); c1.textContent=metric;
    const c2=document.createElement('td'); c2.textContent=actualText;
    const c3=document.createElement('td');
    if(idx==null){{ c3.textContent="—"; }}
    else {{ c3.textContent=idx.toLocaleString(undefined,{{maximumFractionDigits:1}}); c3.className=idx>=100?"ittg":(idx>=95?"":"ittr"); }}
    tr.append(c1,c2,c3); tb.appendChild(tr);
  }};
  // Customers Handled — no published target
  addRow("Customers Handled", handled==null?"-":Math.round(handled).toLocaleString(), null);
  // SQS / SAS — actual + ITT index
  ["SQS","SAS"].forEach(m=>{{
    const v=row[m]; const tgt=ittTarget(m,dates);
    const idx=(v!=null&&tgt)? Math.round(10*v/tgt*100)/10 : null;
    addRow(m, v==null?"-":(+v).toLocaleString(undefined,{{maximumFractionDigits:1}}), idx);
  }});
  // Expert Handoff — actual %, no published target
  const eh=row['Expert Handoff'];
  addRow("Expert Handoff", eh==null?"-":(+eh).toLocaleString(undefined,{{maximumFractionDigits:1}})+"%", null);
  t.appendChild(tb);
}}

// ---------- Key Insights: rule-based bullets recomputed over the current selection ----------
// Deterministic computations (not hand-written text): volume + busiest day, above/below
// target, biggest moves vs the prior equal-length period, SAS/SQS marker drivers, top
// transfer destination, Expert Handoff with raw counts. Program-Total view.
function renderInsights(dates, label){{
  document.getElementById('ins_title').textContent = "Key Insights — "+label;
  const ul=document.getElementById('ins_list'); ul.replaceChildren();
  const li=(parts)=>{{ const e=document.createElement('li');
    parts.forEach(p=>{{ if(typeof p==='string') e.appendChild(document.createTextNode(p)); else e.appendChild(p); }});
    ul.appendChild(e); }};
  const bold=s=>{{const b=document.createElement('b');b.textContent=s;return b;}};
  const span=(s,cls)=>{{const x=document.createElement('span');x.className=cls;x.textContent=s;return x;}};
  const f1=v=>(Math.round(v*10)/10).toLocaleString(undefined,{{maximumFractionDigits:1}});
  const sgn=v=>(v>0?"+":"")+f1(v);

  const cur=poolSite(dates,'Total');
  if(!cur){{ li(["No data in this selection."]); return; }}

  // prior window = the equal-calendar-length window immediately before the selection;
  // if it has no data days (e.g. season start), fall back to the last N data days before.
  const MS=86400000;
  const d0=new Date(dates[0]+'T00:00:00'), d1=new Date(dates[dates.length-1]+'T00:00:00');
  const nCal=Math.round((d1-d0)/MS)+1;
  const iso=d=>d.toISOString().slice(0,10);
  let prevDates=D.days.filter(x=> x>=iso(new Date(d0.getTime()-MS*nCal)) && x<=iso(new Date(d0.getTime()-MS)));
  if(prevDates.length===0) prevDates=D.days.filter(x=>x<dates[0]).slice(-dates.length);
  const prev=prevDates.length? poolSite(prevDates,'Total') : null;
  const prevLab=prevDates.length? (prevDates[0].slice(5)+"–"+prevDates[prevDates.length-1].slice(5)) : null;

  // 1) volume: exact handled + busiest day in the selection
  if(cur['Customers Handled']!=null){{
    let bd=null,bv=-1;
    dates.forEach(d=>{{ const c=(D.components[d]||{{}})['Total']; if(c&&c.handled_phone!=null&&c.handled_phone>bv){{bv=c.handled_phone;bd=d;}} }});
    const parts=[bold(Math.round(cur['Customers Handled']).toLocaleString())," customers handled (exact, repeat callers deduped)"];
    if(bd&&dates.length>1) parts.push("; busiest day "+new Date(bd+'T00:00:00').toLocaleDateString(undefined,{{weekday:'short'}})+" "+bd.slice(5)+" ("+Math.round(bv).toLocaleString()+")");
    parts.push("."); li(parts);
  }}

  // 2) target performance (date-aware SAS target; AHT lower-is-better)
  const sasT=sasTargetWeighted(dates);
  const tgtRows=[["SQS",cur.SQS,D.itt.sqs_target,"pts","hi"],["SAS",cur.SAS,sasT,"pts","hi"],
                 ["AHT",cur.AHT,D.targets["AHT"],"min","lo"],
                 ["Appt + Transfer Rate",cur["Appt + Transfer Rate"],D.targets["Appt + Transfer Rate"],"pp","hi"],
                 ["Assisted Start Rate",cur["Assisted Start Rate"],D.targets["Assisted Start Rate"],"pp","hi"]];
  const above=[],below=[];
  tgtRows.forEach(r=>{{ const m=r[0],v=r[1],tg=r[2],u=r[3],dir=r[4]; if(v==null||tg==null) return;
    const diff=dir==="hi"? v-tg : tg-v; (diff>=0?above:below).push({{m:m,v:v,tg:tg,diff:diff,u:u}}); }});
  if(above.length){{ const p=["Above target: "];
    above.sort((a,b)=>b.diff-a.diff).forEach((r,i)=>{{ if(i)p.push("; ");
      p.push(bold(r.m)," "+f1(r.v)+" (",span("+"+f1(r.diff)+" "+r.u,"up")," vs "+f1(r.tg)+")"); }});
    p.push("."); li(p); }}
  if(below.length){{ const p=["Below target: "];
    below.sort((a,b)=>a.diff-b.diff).forEach((r,i)=>{{ if(i)p.push("; ");
      p.push(bold(r.m)," "+f1(r.v)+" (",span(f1(r.diff)+" "+r.u,"down")," vs "+f1(r.tg)+")"); }});
    p.push("."); li(p); }}

  // 3) biggest moves vs the prior period (threshold 0.5 to skip noise)
  if(prev){{
    const movers=[];
    [["SQS","pts"],["SAS","pts"],["Expert Handoff","pp"],["Transfer Rate (all)","pp"],["Appt Rate","pp"],["AHT","min"]]
      .forEach(r=>{{ const m=r[0],u=r[1]; const a=cur[m],b=prev[m];
        if(a!=null&&b!=null){{ const dd=a-b; if(Math.abs(dd)>=0.5) movers.push({{m:m,d:dd,u:u}}); }} }});
    if(movers.length){{
      movers.sort((a,b)=>Math.abs(b.d)-Math.abs(a.d));
      const p=["vs prior period ("+prevLab+"): "];
      movers.slice(0,3).forEach((r,i)=>{{ if(i)p.push(", ");
        const good=(r.m==="AHT")? r.d<0 : r.d>0;  // for AHT lower is better
        p.push(bold(r.m)," ",span(sgn(r.d)+" "+r.u, good?"up":"down")); }});
      p.push("."); li(p);
    }} else li(["vs prior period ("+prevLab+"): all key metrics steady (moves under 0.5)."]);
  }}

  // 4+5) SAS / SQS marker drivers: weakest marker + biggest decline/gain vs prior
  [["SAS",D.sas_markers],["SQS",D.sqs_markers]].forEach(fwrow=>{{
    const fw=fwrow[0], mks=fwrow[1];
    if(cur[fw]==null||!D.markers[fw]) return;
    const rowsv=mks.map(mk=>({{mk:mk, v:markerVal(fw,mk,dates), p:(prev&&prevDates.length)? markerVal(fw,mk,prevDates):null}})).filter(r=>r.v!=null);
    if(!rowsv.length) return;
    const weakest=rowsv.reduce((a,b)=>a.v<=b.v?a:b);
    const p=[fw+" markers: weakest ",bold(pretty(weakest.mk))," ("+f1(weakest.v)+")"];
    const wd=rowsv.filter(r=>r.p!=null).map(r=>({{mk:r.mk,v:r.v,d:r.v-r.p}}));
    if(wd.length){{
      const neg=wd.reduce((a,b)=>a.d<=b.d?a:b), pos=wd.reduce((a,b)=>a.d>=b.d?a:b);
      if(neg.d<=-1) p.push("; biggest decline ",bold(pretty(neg.mk))," ",span(sgn(neg.d),"down"));
      if(pos.d>=1)  p.push("; biggest gain ",bold(pretty(pos.mk))," ",span(sgn(pos.d),"up"));
    }}
    p.push("."); li(p);
  }});

  // 6) transfer mix: top destination by pooled volume over the selection
  const dt2={{}}; let hcc=0,tcc=0;
  dates.forEach(d=>{{ const t2=D.transfers[d]; if(t2) for(const k in t2){{ if(k!=='null') dt2[k]=(dt2[k]||0)+(t2[k]||0); }}
    const c=(D.components[d]||{{}})['Total']; if(c){{ hcc+=c.handled_cc||0; tcc+=c.transfer_cc||0; }} }});
  const dkeys=Object.keys(dt2);
  if(dkeys.length&&hcc>0&&tcc>0){{
    const top=dkeys.reduce((a,b)=>dt2[a]>=dt2[b]?a:b);
    li(["Top transfer destination: ",bold(pretty(top))," — "+f1(100*dt2[top]/hcc)+"% of handled ("+f1(100*dt2[top]/tcc)+"% of all transfers)."]);
  }}

  // 7) Expert Handoff with raw counts
  let hn=0,hd2=0; dates.forEach(d=>{{ const h=D.handoff[d]; if(h){{hn+=h[0]||0;hd2+=h[1]||0;}} }});
  if(hd2>0) li(["Expert Handoff: ",bold(f1(100*hn/hd2)+"%")," of not-started callers handed off ("+Math.round(hn).toLocaleString()+" of "+Math.round(hd2).toLocaleString()+")."]);
}}

// ---------- Full-season trend: any metric, daily/weekly/monthly, inline SVG ----------
// bucketValue pools the SAME way poolSite does, so a bucket's value == the grid value for
// that date range. Returns the metric's value over `dates` for `site`, or null.
function bucketValue(metric, dates, site){{
  const row = poolSite(dates, site);
  return row ? row[metric] : null;
}}
// Group the full season's days into buckets keyed by daily / ISO-week / month.
function bucketsFor(gran, site){{
  const days = D.days.filter(d => (D.components[d]||{{}})[site] || (site==='Total'));
  const all = D.days.slice();  // already sorted, full season from day_min
  const groups = [];  // each: label, key, dates[]
  if(gran==='daily'){{
    all.forEach(d => groups.push({{label:d.slice(5), key:d, dates:[d]}}));
  }} else if(gran==='monthly'){{
    const m = {{}};
    all.forEach(d => {{ const k=d.slice(0,7); (m[k]=m[k]||[]).push(d); }});
    Object.keys(m).sort().forEach(k => groups.push({{label:k, key:k, dates:m[k]}}));
  }} else {{ // weekly — bucket by the Monday of each ISO week
    const m = {{}};
    all.forEach(d => {{
      const dt=new Date(d+'T00:00:00'); const dow=(dt.getDay()+6)%7;  // Mon=0
      const mon=new Date(dt); mon.setDate(dt.getDate()-dow);
      const k=mon.toISOString().slice(0,10); (m[k]=m[k]||[]).push(d);
    }});
    Object.keys(m).sort().forEach(k => groups.push({{label:k.slice(5), key:k, dates:m[k]}}));
  }}
  return groups;
}}
// metric metadata: is it a 0–100 score/rate (target-able) or a count? + format
function isPctMetric(m){{ return m.includes("Rate") || m==="SQS" || m==="SAS" || m==="Expert Handoff"; }}
function renderTrend(){{
  const metric = document.getElementById('trend_metric').value;
  const gran   = document.getElementById('trend_gran').value;
  const site   = document.getElementById('trend_site').value || 'Total';
  const host=document.getElementById('trend_chart'); host.replaceChildren();
  const groups = bucketsFor(gran, site);
  const pct = isPctMetric(metric);
  const sfx = (metric.includes('Rate')||metric==='Expert Handoff')?'%':'';
  const fmtVal=v=> v==null? '-' : (pct ? (Math.round(v*10)/10).toLocaleString(undefined,{{maximumFractionDigits:1}})+sfx
                                       : Math.round(v).toLocaleString());

  // assemble series: Total (solid) + dashed breakdown lines, mirroring Aili's vc-dashboard
  // trend construction (Total solid 2.5px + per-marker dashed 1.5px, nulls break the line)
  const TOTC="#4f46e5";
  const PAL=["#10b981","#f59e0b","#3b82f6","#ef4444","#8b5cf6","#ec4899","#14b8a6","#f97316","#84cc16","#06b6d4"];
  const totVals=groups.map(g=>{{ const v=bucketValue(metric,g.dates,site); return (v==null||Number.isNaN(v))?null:v; }});
  const S=[];
  const wantBreak=(metric==='SAS'||metric==='SQS'||metric==='Transfer Rate (all)');
  if(site==='Total' && metric==='SAS'){{
    S.push({{name:"Total SAS",color:TOTC,dashed:false,vals:totVals}});
    D.sas_markers.forEach((mk,i)=>S.push({{name:pretty(mk),color:PAL[i%PAL.length],dashed:true,vals:groups.map(g=>markerVal('SAS',mk,g.dates))}}));
  }} else if(site==='Total' && metric==='SQS'){{
    S.push({{name:"Total SQS",color:TOTC,dashed:false,vals:totVals}});
    D.sqs_markers.forEach((mk,i)=>S.push({{name:pretty(mk),color:PAL[i%PAL.length],dashed:true,vals:groups.map(g=>markerVal('SQS',mk,g.dates))}}));
  }} else if(site==='Total' && metric==='Transfer Rate (all)'){{
    S.push({{name:"Total Transfer Rate",color:TOTC,dashed:false,vals:totVals}});
    transferDests().forEach((ds,i)=>S.push({{name:pretty(ds),color:PAL[i%PAL.length],dashed:true,vals:groups.map(g=>destVal(ds,g.dates))}}));
  }} else {{
    S.push({{name:metric,color:TOTC,dashed:false,vals:totVals}});
  }}

  const nz=totVals.filter(v=>v!=null).length;
  document.getElementById('trend_sub').textContent =
    `${{site}} · ${{metric}} · ${{gran}} · ${{D.day_min}} → ${{D.day_max}} (${{nz}} ${{gran==='daily'?'days':gran==='weekly'?'weeks':'months'}})`
    + ((wantBreak && site!=='Total') ? " · breakdown lines shown for Total" : "");

  // legend: one entry per series (+ target refs for SQS/SAS)
  const lg=document.getElementById('trend_legend'); lg.replaceChildren();
  const addLeg=(color,label,line)=>{{ const sp=document.createElement('span'); const i=document.createElement('i'); i.className='sw';
    i.style.background=color; if(line){{i.style.height='2px';i.style.width='14px';i.style.borderRadius='0';}} sp.append(i,document.createTextNode(label)); lg.appendChild(sp); }};
  S.forEach(s=>addLeg(s.color, s.name, s.dashed));
  let sqsT=null, sasT=null;
  if(metric==='SQS') sqsT=D.itt.sqs_target;
  if(metric==='SAS') sasT=sasTargetWeighted(D.days);
  if(sqsT!=null) addLeg("#cbd5e1","target "+sqsT,true);
  if(sasT!=null) addLeg("#cbd5e1","target "+(Math.round(sasT*10)/10)+" (date-aware)",true);

  if(nz===0){{ const e=document.createElement('div'); e.style.cssText='color:#9ca3af;font-size:13px;padding:18px'; e.textContent="No data for "+metric+" at "+site+"."; host.appendChild(e); return; }}

  const SVGNS="http://www.w3.org/2000/svg";
  const W=1000, H=280, PADL=46, PADR=16, PADT=14, PADB=30;
  // y-domain: 0–100 for pct metrics (stable, comparable); data-driven for counts
  let ymin=0, ymax=100;
  if(!pct){{ const mx=Math.max(...totVals.filter(v=>v!=null)); ymax = mx<=0?1:mx*1.1; }}
  const xN=groups.length;
  const xstep=(W-PADL-PADR)/Math.max(1,xN-1);
  const x=i=> xN<=1 ? (PADL+(W-PADL-PADR)/2) : PADL + i*xstep;
  const y=v=> PADT + (ymax-v)/(ymax-ymin)*(H-PADT-PADB);
  const mk=(tag,attrs)=>{{const e=document.createElementNS(SVGNS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);return e;}};
  const svg=document.createElementNS(SVGNS,"svg"); svg.setAttribute("viewBox",`0 0 ${{W}} ${{H}}`);
  svg.setAttribute("role","img"); svg.setAttribute("aria-label",`${{gran}} trend of ${{metric}} for ${{site}}`);
  // gridlines + y labels (5 ticks)
  const fmtY=v=> pct ? (''+Math.round(v)) : (v>=1000? (Math.round(v/100)/10)+'k' : ''+Math.round(v));
  for(let t=0;t<=4;t++){{ const gv=ymin+(ymax-ymin)*t/4;
    svg.appendChild(mk("line",{{class:"tgrid",x1:PADL,x2:W-PADR,y1:y(gv),y2:y(gv)}}));
    const tx=mk("text",{{class:"taxis",x:PADL-6,y:y(gv)+3,"text-anchor":"end"}}); tx.textContent=fmtY(gv); svg.appendChild(tx);
  }}
  // target reference lines
  if(sqsT!=null) svg.appendChild(mk("line",{{x1:PADL,x2:W-PADR,y1:y(sqsT),y2:y(sqsT),stroke:"#cbd5e1","stroke-width":1.5}}));
  if(sasT!=null) svg.appendChild(mk("line",{{x1:PADL,x2:W-PADR,y1:y(sasT),y2:y(sasT),stroke:"#cbd5e1","stroke-width":1.5,"stroke-dasharray":"4 3"}}));
  // x labels: thin out to ~10 max
  const lstep=Math.max(1, Math.ceil(xN/10));
  groups.forEach((g,i)=>{{ if(i%lstep===0 || i===xN-1){{ const tx=mk("text",{{class:"taxis",x:x(i),y:H-9,"text-anchor":"middle"}}); tx.textContent=g.label; svg.appendChild(tx); }} }});
  // polyline segments per series — a null bucket breaks the line (Aili's spanGaps:false)
  const showDots = xN<=62;
  S.forEach(s=>{{
    let run=[];
    const flush=()=>{{ if(run.length>1) svg.appendChild(mk("polyline",{{fill:"none",stroke:s.color,
        "stroke-width":s.dashed?1.5:2.5,"stroke-linejoin":"round","stroke-dasharray":s.dashed?"5 4":"none",
        points:run.map(pt=>`${{x(pt[0])}},${{y(pt[1])}}`).join(" ")}}));
      run=[]; }};
    s.vals.forEach((v,i)=>{{ if(v==null){{ flush(); }} else run.push([i,v]); }});
    flush();
    if(showDots || !s.dashed){{
      s.vals.forEach((v,i)=>{{ if(v==null) return;
        svg.appendChild(mk("circle",{{class:"tdot",cx:x(i),cy:y(v),r:showDots?(s.dashed?2.5:3):1.8,fill:s.color}})); }});
    }}
  }});
  // hover: vertical guide + index-mode tooltip showing EVERY series value at the hovered
  // bucket (mirrors Aili's Chart.js tooltip mode:'index', intersect:false)
  const guide=mk("line",{{x1:0,x2:0,y1:PADT,y2:H-PADB,stroke:"#9ca3af","stroke-width":1,"stroke-dasharray":"3 3",visibility:"hidden"}});
  svg.appendChild(guide);
  const tip=document.createElement('div'); tip.className='ttip'; host.appendChild(tip);
  svg.addEventListener('mousemove', e=>{{
    const r=svg.getBoundingClientRect(); if(r.width===0) return;
    const vx=(e.clientX-r.left)*W/r.width;
    let i=Math.round((vx-PADL)/xstep); i=Math.max(0,Math.min(xN-1,i));
    guide.setAttribute("x1",x(i)); guide.setAttribute("x2",x(i)); guide.setAttribute("visibility","visible");
    tip.replaceChildren();
    const tt=document.createElement('div'); tt.className='tt-title';
    tt.textContent=(gran==='weekly'?"wk of ":"")+groups[i].key; tip.appendChild(tt);
    S.forEach(s=>{{ const v=s.vals[i]; if(v==null) return;
      const row=document.createElement('div'); row.className='tt-row';
      const sw=document.createElement('i'); sw.className='sw'; sw.style.background=s.color;
      const nm=document.createElement('span'); nm.textContent=s.name;
      const vv=document.createElement('span'); vv.className='tt-val'; vv.textContent=fmtVal(v);
      row.append(sw,nm,vv); tip.appendChild(row); }});
    const hostR=host.getBoundingClientRect();
    const px=x(i)*r.width/W + (r.left-hostR.left);
    tip.style.display='block';
    const tw=tip.offsetWidth||170;
    tip.style.left=(px+14+tw>hostR.width ? Math.max(0,px-tw-14) : px+14)+'px';
    tip.style.top=Math.max(0,Math.min(hostR.height-40, e.clientY-hostR.top+12))+'px';
  }});
  svg.addEventListener('mouseleave', ()=>{{ guide.setAttribute("visibility","hidden"); tip.style.display='none'; }});
  host.appendChild(svg);
}}

// ---------- selection driver ----------
function select(label, dates, multiday){{
  window.__SEL__=dates; window.__MULTI__=multiday;
  // __PRESET__ = the preset name when the label matches a known preset (enables exact
  // server-precomputed Customers Handled); null for single-day / custom-range selections.
  window.__PRESET__ = (D.presets && D.presets.indexOf(label) !== -1) ? label : null;
  renderGrid(dates, multiday);
  renderBench(dates, label);
  renderInsights(dates, label);
  // NOTE: the trend chart is full-season + independent of this selection (it has its own
  // metric/granularity/site controls), so it is NOT re-rendered on grid selection changes.
  renderTransfer(dates);
  if(document.getElementById('dd_sas').open) renderMarkers('SAS','dd_sas_body',D.sas_markers);
  if(document.getElementById('dd_sqs').open) renderMarkers('SQS','dd_sqs_body',D.sqs_markers);
  const vw=document.getElementById('viewing'); vw.replaceChildren();
  const b=document.createElement('b'); b.textContent=label; vw.appendChild(document.createTextNode("Showing: ")); vw.appendChild(b);
  if(multiday) vw.appendChild(document.createTextNode(" ("+dates.length+" days: "+dates[0]+" → "+dates[dates.length-1]+")"));
}}
// ITT toggle: re-render the grid for the current selection
document.getElementById('ittToggle').addEventListener('change',()=>{{ if(window.__SEL__) renderGrid(window.__SEL__, window.__MULTI__); }});
// lazy-render markers when a panel is first opened
document.getElementById('dd_sas').addEventListener('toggle',e=>{{ if(e.target.open) renderMarkers('SAS','dd_sas_body',D.sas_markers); }});
document.getElementById('dd_sqs').addEventListener('toggle',e=>{{ if(e.target.open) renderMarkers('SQS','dd_sqs_body',D.sqs_markers); }});

// presets
const pc=document.getElementById('presets');
D.presets.forEach((p,i)=>{{ const b=document.createElement('button'); b.textContent=p; b.dataset.k=p;
  if(i===0) b.classList.add('active');
  b.onclick=()=>{{ document.querySelectorAll('.presets button').forEach(x=>x.classList.remove('active')); b.classList.add('active');
    document.getElementById('daypick').value=""; document.getElementById('rstart').value=""; document.getElementById('rend').value="";
    const [s,e]=rangeForPreset(p); select(p, daysInRange(s,e), p!=='Yesterday'); }};
  pc.appendChild(b); }});
// single day
const dp=document.getElementById('daypick'); dp.min=D.day_min; dp.max=D.day_max;
dp.onchange=()=>{{ if(!dp.value) return; document.querySelectorAll('.presets button').forEach(x=>x.classList.remove('active'));
  document.getElementById('rstart').value=""; document.getElementById('rend').value="";
  if(D.components[dp.value]) select(dp.value,[dp.value],false);
  else {{ document.getElementById('tbl').replaceChildren(); const vw=document.getElementById('viewing'); vw.replaceChildren(); const b=document.createElement('b'); b.textContent=dp.value; vw.appendChild(document.createTextNode("No data for ")); vw.appendChild(b); }} }};
// range
const rs=document.getElementById('rstart'), re=document.getElementById('rend');
rs.min=re.min=D.day_min; rs.max=re.max=D.day_max;
document.getElementById('rgo').onclick=()=>{{
  if(!rs.value||!re.value) return; let a=rs.value,b=re.value; if(a>b){{[a,b]=[b,a];}}
  document.querySelectorAll('.presets button').forEach(x=>x.classList.remove('active')); dp.value="";
  const dates=daysInRange(a,b); if(dates.length===0){{ document.getElementById('viewing').textContent="No data in that range."; return; }}
  select(a+" → "+b, dates, dates.length>1);
}};
// ----- trend controls (full-season, independent of the grid selection) -----
(function(){{
  const ms=document.getElementById('trend_metric');
  // metric dropdown = every grid metric; default to SQS
  D.metrics.forEach(m=>{{ const o=document.createElement('option'); o.value=m; o.textContent=m; if(m==='SQS') o.selected=true; ms.appendChild(o); }});
  const ss=document.getElementById('trend_site');
  D.sites.forEach(s=>{{ const o=document.createElement('option'); o.value=s; o.textContent=s; ss.appendChild(o); }});  // Total default (first)
  ['trend_metric','trend_gran','trend_site'].forEach(id=>document.getElementById(id).addEventListener('change', renderTrend));
}})();

// initial: render the grid (Yesterday) and the trend (full season, SQS daily)
(function(){{ const [s,e]=rangeForPreset('Yesterday'); select('Yesterday', daysInRange(s,e), false); renderTrend(); }})();
</script>
</div></body></html>"""


if __name__ == "__main__":
    import os
    p = json.load(open("/tmp/vcm_full_data.json"))
    html = render_interactive(p)
    os.makedirs("/tmp/vcm_publish", exist_ok=True); os.makedirs("/tmp/vcm_preview", exist_ok=True)
    open("/tmp/vcm_publish/index.html", "w").write(html)
    open("/tmp/vcm_preview/index.html", "w").write(html)
    open("/tmp/vcm_publish/data.json", "w").write(json.dumps(p, indent=2))
    print(f"rendered {len(html)} bytes")
    for s in ["<USER>", "daypick", "rgo", "dd_transfer", "dd_sas", "dd_sqs", "poolSite",
              "renderBench", "renderTrend", "exactHandled", "phone_sets", "VC vs ITT Benchmarks",
              "trend_metric", "trend_gran", "trend_site", "bucketsFor", "polyline",
              "markerVal", "destVal", "transferDests", "ttip", "tt-title", "mouseleave",
              "renderInsights", "ins_list", "Key Insights"]:
        assert s in html, f"missing {s}"
    assert ".innerHTML" not in html
    # the old ≈ approximation note must be gone
    assert "approximate (≈)" not in html, "stale ≈ note still present"
    print("checks: contact, day picker, range, 3 drilldowns, pooling, ITT card, trend dropdown+granularity, EXACT handled (no ≈), no innerHTML — all present")
