// After-Hours Agentic Voice Concierge — Sizing Calculator
// 6-gate revenue funnel + 11x cost side + net value, seasonality-aware.
// Model lives in computeScenario() and the funnel stages array (renderFunnel).
// Everything else is reusable plumbing from the sizing-calculator skill.

let DATA = null;
let CURRENT = {};
let SEASON = 'peak'; // 'peak' | 'postpeak' — set by the season toggle

// ============== FORMATTERS ==============
const fmt = {
  percent: (v) => (v * 100).toFixed(1) + '%',
  pp: (v) => '+' + v + 'pp',
  number: (v) => Math.round(v).toLocaleString('en-US'),
  currency: (v) => '$' + v.toFixed(2),
  money: (v) => {
    const s = v < 0 ? '-' : '';
    const a = Math.abs(v);
    if (a >= 1e6) return s + '$' + (a / 1e6).toFixed(2) + 'M';
    if (a >= 1e3) return s + '$' + (a / 1e3).toFixed(0) + 'K';
    return s + '$' + a.toFixed(0);
  },
  count: (v) => {
    if (Math.abs(v) >= 1e6) return (v / 1e6).toFixed(2) + 'M';
    if (Math.abs(v) >= 1e3) return (v / 1e3).toFixed(1) + 'K';
    return Math.round(v).toLocaleString('en-US');
  }
};

function formatValue(value, format) {
  if (format === 'percent') return fmt.percent(value);
  if (format === 'pp') return fmt.pp(value);
  if (format === 'number') return fmt.number(value);
  if (format === 'currency') return fmt.currency(value);
  if (format === 'currency_int') return '$' + Math.round(value).toLocaleString('en-US');
  return value;
}

// Safe DOM helpers — textContent only, no innerHTML.
function el(tag, opts = {}, children = []) {
  const e = document.createElement(tag);
  if (opts.text !== undefined) e.textContent = opts.text;
  if (opts.cls) e.className = opts.cls;
  if (opts.id) e.id = opts.id;
  if (opts.attrs) Object.entries(opts.attrs).forEach(([k, v]) => e.setAttribute(k, v));
  if (opts.style) Object.entries(opts.style).forEach(([k, v]) => e.style[k] = v);
  children.forEach(c => { if (c) e.appendChild(c); });
  return e;
}
function clearChildren(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function svgEl(tag, attrs = {}, text) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
  if (text !== undefined) e.textContent = text;
  return e;
}

// ============== SEASON ANCHOR SETS ==============
// Peak vs post-peak swap: the G1 pool + the mids of the three season-sensitive gates.
// Everything else (G3, G4, cost) is season-agnostic.
function seasonPool() {
  return SEASON === 'peak'
    ? DATA.actuals.afterhours_calls.value
    : DATA.actuals.afterhours_calls_postpeak.value;
}
const SEASON_MIDS = {
  peak:     { g2_incomplete_rate: 0.686, g5_appt_rate: 0.343, g6_show_convert_rate: 0.556 },
  postpeak: { g2_incomplete_rate: 0.473, g5_appt_rate: 0.257, g6_show_convert_rate: 0.462 }
};

// ============== CORE MODEL ==============
// Pure: (assumptions, actuals, pool) → result. No DOM, no globals.
// Funnel: G1 pool → G2 didn't complete → G3 tax intent → G4 AI consent (=engaged/connected)
//         → G5 book appt → G6 complete Assisted Start → revenue; cost = connected × per-call.
function computeScenario(assumptions, actuals, pool) {
  const X = assumptions;
  const arpc = X.blended_arpc;                      // self-computed blended ARPC (adjustable)

  const g1 = pool;                                  // after-hours calls
  const g2 = g1 * X.g2_incomplete_rate;             // didn't complete in product
  const g3 = g2 * X.g3_tax_intent_rate;             // tax-related / in-scope
  const connected = g3 * X.g4_ai_consent_rate;      // consented after AI disclosure = engaged/connected
  const bookings = connected * X.g5_appt_rate;      // chose to book an appointment
  const units = bookings * X.g6_show_convert_rate;  // completed an Assisted Start

  const revenue = units * arpc;
  const cost = connected * X.cost_per_connected_call; // 11x bills per CONNECTED call
  const net = revenue - cost;

  return {
    inbound_funnel: {
      g1_calls: g1,
      g2_incomplete: g2,
      g3_taxintent: g3,
      g4_connected: connected,
      g5_bookings: bookings,
      g6_units: units,
      effective_engagement_rate: g1 > 0 ? units / g1 : 0
    },
    econ: {
      connected: connected,
      bookings: bookings,
      units: units,
      revenue: revenue,
      cost: cost,
      net: net,
      roi_multiple: cost > 0 ? revenue / cost : 0,
      rev_per_call: g1 > 0 ? revenue / g1 : 0
    },
    totals: {
      revenue_lift: net,           // headline = NET value
      total_completes: units,
      total_run_rate: revenue
    }
  };
}

// ============== UI BUILDERS ==============
function buildHeader() {
  const m = DATA.meta;
  document.getElementById('header-title').textContent = m.title;
  document.getElementById('header-subtitle').textContent = m.subtitle;
  const meta = document.getElementById('header-meta');
  clearChildren(meta);
  if (m.data_pull_date) meta.appendChild(el('span', { text: '📅 Data pulled: ' + m.data_pull_date }));
  if (m.tax_year) meta.appendChild(el('span', { text: '📊 Source: ' + m.tax_year + ' concierge actuals' }));
  if (m.scope) meta.appendChild(el('span', { text: '🎯 ' + m.scope }));
}

function buildPrdContext() {
  if (!DATA.prd_context) return;
  const wrap = document.getElementById('prd-context-body');
  if (!wrap) return;
  clearChildren(wrap);
  const p = DATA.prd_context;
  if (p.scope) wrap.appendChild(el('p', { text: p.scope, style: { marginBottom: '12px' } }));
  const sect = (title, arr, muted) => {
    if (!arr || !arr.length) return;
    wrap.appendChild(el('div', { text: title, style: { fontSize: '11px', textTransform: 'uppercase', color: '#6b7c93', fontWeight: '600', marginBottom: '4px' } }));
    const ul = el('ul', { style: { paddingLeft: '20px', marginBottom: '12px', color: muted ? '#6b7c93' : '#425466' } });
    arr.forEach(s => ul.appendChild(el('li', { text: s, style: { fontSize: '13px', marginBottom: '3px' } })));
    wrap.appendChild(ul);
  };
  sect('Priorities', p.priorities, false);
  sect('Success Metrics', p.success_metrics, false);
  sect('Out of scope', p.out_of_scope, true);
  if (p.link) wrap.appendChild(el('a', { text: 'View PRD →', attrs: { href: p.link, target: '_blank' }, style: { color: '#635bff', fontWeight: '600', fontSize: '13px' } }));
}

function buildActuals() {
  const wrap = document.getElementById('actuals-body');
  clearChildren(wrap);
  const table = el('table', { cls: 'actuals-table' });
  Object.keys(DATA.actuals).forEach(key => {
    const a = DATA.actuals[key];
    let displayValue;
    const v = a.value;
    if (v > 0 && v < 1) displayValue = fmt.percent(v);
    else if (key.includes('arpc')) displayValue = '$' + v;
    else displayValue = fmt.number(v);
    const labelCell = el('td');
    labelCell.appendChild(document.createTextNode(a.label));
    if (a.source) labelCell.appendChild(el('span', { cls: 'actuals-source', text: a.source }));
    const valCell = el('td', { text: displayValue });
    const row = el('tr');
    row.appendChild(labelCell); row.appendChild(valCell);
    table.appendChild(row);
  });
  wrap.appendChild(table);
}

function buildAssumptions() {
  const wrap = document.getElementById('assumptions-body');
  clearChildren(wrap);
  Object.keys(DATA.assumptions).forEach(key => {
    const a = DATA.assumptions[key];
    CURRENT[key] = a.mid;
    const row = el('div', { cls: 'assumption-row', attrs: { 'data-key': key } });
    const header = el('div', { cls: 'assumption-header' });
    const labelDiv = el('div', { cls: 'assumption-label' });
    labelDiv.appendChild(document.createTextNode(a.label + ' '));
    if (a.rationale) labelDiv.appendChild(el('span', { cls: 'tooltip', text: 'ⓘ', attrs: { 'data-tip': a.rationale } }));
    header.appendChild(labelDiv);
    header.appendChild(el('div', { cls: 'assumption-value', id: 'val-' + key, text: formatValue(a.mid, a.format) }));
    row.appendChild(header);
    const controls = el('div', { cls: 'assumption-controls' });
    const slider = el('input', { cls: 'slider', id: 'slider-' + key, attrs: { type: 'range', min: a.min, max: a.max, step: a.step, value: a.mid } });
    controls.appendChild(slider);
    const presets = el('div', { cls: 'preset-buttons' });
    ['low', 'mid', 'high'].forEach(p => {
      presets.appendChild(el('button', { cls: 'preset-btn' + (p === 'mid' ? ' active' : ''), text: p.charAt(0).toUpperCase() + p.slice(1), attrs: { 'data-preset': p, 'data-key': key } }));
    });
    controls.appendChild(presets);
    row.appendChild(controls);
    const meta = el('div', { cls: 'assumption-meta' });
    meta.appendChild(el('span', { text: 'Range: ' + formatValue(a.low, a.format) + ' – ' + formatValue(a.high, a.format) }));
    if (a.confidence) meta.appendChild(el('span', { cls: 'confidence-badge ' + a.confidence.toLowerCase(), text: a.confidence + ' Confidence' }));
    row.appendChild(meta);
    wrap.appendChild(row);
  });

  Object.keys(DATA.assumptions).forEach(key => {
    const slider = document.getElementById('slider-' + key);
    slider.addEventListener('input', (e) => {
      CURRENT[key] = parseFloat(e.target.value);
      document.getElementById('val-' + key).textContent = formatValue(CURRENT[key], DATA.assumptions[key].format);
      updatePresetButtons(key);
      recompute();
    });
  });
  document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.key, preset = btn.dataset.preset;
      const value = DATA.assumptions[key][preset];
      CURRENT[key] = value;
      document.getElementById('slider-' + key).value = value;
      document.getElementById('val-' + key).textContent = formatValue(value, DATA.assumptions[key].format);
      updatePresetButtons(key);
      recompute();
    });
  });
  document.getElementById('reset-btn').addEventListener('click', () => setAllPreset('mid'));
  document.getElementById('low-all-btn').addEventListener('click', () => setAllPreset('low'));
  document.getElementById('mid-all-btn').addEventListener('click', () => setAllPreset('mid'));
  document.getElementById('high-all-btn').addEventListener('click', () => setAllPreset('high'));
}

function updatePresetButtons(key) {
  const a = DATA.assumptions[key], v = CURRENT[key];
  document.querySelectorAll('.preset-btn[data-key="' + key + '"]').forEach(btn => {
    btn.classList.toggle('active', Math.abs(a[btn.dataset.preset] - v) < a.step / 2);
  });
}
function setAllPreset(preset) {
  Object.keys(DATA.assumptions).forEach(key => {
    const a = DATA.assumptions[key], v = a[preset];
    CURRENT[key] = v;
    document.getElementById('slider-' + key).value = v;
    document.getElementById('val-' + key).textContent = formatValue(v, a.format);
    updatePresetButtons(key);
  });
  recompute();
}

// ============== SEASON TOGGLE ==============
function buildSeasonToggle() {
  const host = document.getElementById('season-toggle');
  if (!host) return;
  clearChildren(host);
  const mk = (id, label, sub) => {
    const b = el('button', { cls: 'season-btn' + (id === SEASON ? ' active' : ''), attrs: { 'data-season': id } });
    b.appendChild(el('span', { cls: 'season-btn-label', text: label }));
    b.appendChild(el('span', { cls: 'season-btn-sub', text: sub }));
    return b;
  };
  const peakN = DATA.actuals.afterhours_calls.value.toLocaleString('en-US');
  const ppN = DATA.actuals.afterhours_calls_postpeak.value.toLocaleString('en-US');
  host.appendChild(mk('peak', 'In-season (Peak)', 'Nov 17 – Apr 16 · ' + peakN + ' calls'));
  host.appendChild(mk('postpeak', 'Off-season (Post-peak)', 'Apr 17 – today · ' + ppN + ' calls'));
  host.querySelectorAll('.season-btn').forEach(b => {
    b.addEventListener('click', () => {
      SEASON = b.dataset.season;
      host.querySelectorAll('.season-btn').forEach(x => x.classList.toggle('active', x.dataset.season === SEASON));
      applySeasonMids();
      recompute();
    });
  });
}
// When season flips, snap the three season-sensitive gates to that season's measured mid.
function applySeasonMids() {
  const mids = SEASON_MIDS[SEASON];
  Object.keys(mids).forEach(key => {
    if (!DATA.assumptions[key]) return;
    const v = mids[key];
    CURRENT[key] = v;
    const s = document.getElementById('slider-' + key);
    if (s) s.value = v;
    const vv = document.getElementById('val-' + key);
    if (vv) vv.textContent = formatValue(v, DATA.assumptions[key].format);
    updatePresetButtons(key);
  });
}

function buildFooter() {
  const f = document.getElementById('page-footer');
  if (!f) return;
  clearChildren(f);
  f.appendChild(document.createTextNode(
    'Built with the interactive-sizing-calculator skill. Every anchor self-computed from ae_concierge_mece / ae_concierge_master_lh + the monetization master (Athena, TY25, ' +
    DATA.meta.data_pull_date + '). PRD numbers were NOT used directly — the funnel, call pools, and ARPC are all rebuilt from data per request.'
  ));
  f.appendChild(el('span', { cls: 'foot-note', text:
    'Modeling notes: (1) G1 pools are reproduced, not copied — peak 30,600 distinct after-hours calls (PRD asserted 30,575, 0.08% match); off-season 1,875 (Apr 17 through today, vs the PRD stale Jun 22 cutoff of 980). ' +
    '(2) ARPC is blended from the cohort’s own completed-SKU mix ($148, not the PRD’s flat $199) because half the completers convert to DIY/DIWM/free products. ' +
    '(3) G6 is the measured booking→Assisted-Start conversion (55.6% peak), kept separate from the G5 appointment rate — unlike the PRD which collapsed them into one 24.6%/9.7% ratio. ' +
    '(4) Revenue is annualized on the peak window; the pilot itself is 6 weeks. 11x bills per CONNECTED call (post-AI-consent).'
  }));
  f.appendChild(el('span', { cls: 'foot-note', text:
    'This is a sizing model for review, not a forecast. Every adjustable gate carries its data source or benchmark in the ⓘ tooltip.'
  }));
}

// ============== RESULT RENDERING ==============
function recompute() {
  const result = computeScenario(CURRENT, DATA.actuals, seasonPool());
  renderHeadline(result);
  renderResults(result);
  renderFunnel(result);
}

function renderHeadline(r) {
  const e = r.econ;
  document.getElementById('headline-value').textContent = fmt.money(e.net);
  document.getElementById('headline-value').style.color = e.net >= 0 ? '#0a2540' : '#cd3d64';
  document.getElementById('headline-breakdown').textContent =
    'Revenue ' + fmt.money(e.revenue) + '  −  11x cost ' + fmt.money(e.cost) +
    '   ·   ROI ' + (e.roi_multiple).toFixed(1) + '×   ·   ' + fmt.money(e.rev_per_call) + ' rev / after-hours call' +
    '   ·   ' + (SEASON === 'peak' ? 'annualized on the peak window' : 'post-peak window');

  document.getElementById('stat-completes').textContent = fmt.count(e.units);
  document.getElementById('stat-revenue').textContent = fmt.money(e.revenue);
  const cst = document.getElementById('stat-cost');
  if (cst) cst.textContent = fmt.money(e.cost);
  const bk = document.getElementById('stat-bookings');
  if (bk) bk.textContent = fmt.count(e.bookings);

  const eer = document.getElementById('stat-engagement-rate');
  if (eer && r.inbound_funnel) eer.textContent = fmt.percent(r.inbound_funnel.effective_engagement_rate);
  const eersub = document.getElementById('stat-engagement-rate-sub');
  if (eersub) eersub.textContent = 'calls → completed units';
}

function renderResults(r) {
  const wrap = document.getElementById('results-body');
  clearChildren(wrap);
  const e = r.econ;
  const table = el('table', { cls: 'result-table' });
  const thead = el('thead'); const headRow = el('tr');
  ['Line item', 'Volume', '$'].forEach(h => headRow.appendChild(el('th', { text: h })));
  thead.appendChild(headRow); table.appendChild(thead);
  const tbody = el('tbody');
  const row = (label, volume, money, cls) => {
    const tr = el('tr', { cls: cls || '' });
    tr.appendChild(el('td', { text: label }));
    tr.appendChild(el('td', { text: volume }));
    tr.appendChild(el('td', { text: money }));
    return tr;
  };
  tbody.appendChild(row('Connected calls (11x billed)', fmt.count(e.connected), '—'));
  tbody.appendChild(row('Qualified bookings', fmt.count(e.bookings), '—'));
  tbody.appendChild(row('Completed Assisted Starts', fmt.count(e.units), '—'));
  tbody.appendChild(row('Revenue (units × $' + Math.round(CURRENT.blended_arpc) + ' blended ARPC)', fmt.count(e.units) + ' units', fmt.money(e.revenue)));
  tbody.appendChild(row('11x service cost', fmt.count(e.connected) + ' conn. calls', '−' + fmt.money(e.cost)));
  tbody.appendChild(row('Net value captured', '', fmt.money(e.net), 'total'));
  table.appendChild(tbody);
  wrap.appendChild(table);
}

// ============== FUNNEL VIZ (vanilla SVG, sqrt-scaled) ==============
function renderFunnel(r) {
  const F = r.inbound_funnel;
  const title = 'Revenue funnel — after-hours call → completed Assisted Start';
  const stages = [
    { label: 'G1 · After-hours calls', value: F.g1_calls },
    { label: 'G2 · Didn’t complete in product', value: F.g2_incomplete },
    { label: 'G3 · Tax-related / in-scope', value: F.g3_taxintent },
    { label: 'G4 · Consented after AI disclosure', value: F.g4_connected },
    { label: 'G5 · Booked an appointment', value: F.g5_bookings },
    { label: 'G6 · Completed Assisted Start', value: F.g6_units }
  ];

  const barH = 34, gap = 8, w = 720;
  const h = 30 + stages.length * (barH + gap) + 10;
  const topMaxWidth = 540, minBarWidth = 44, inBarLabelMin = 200;
  const wrap = document.getElementById('funnel-viz');
  clearChildren(wrap);
  const svg = svgEl('svg', { viewBox: '0 0 ' + w + ' ' + h, class: 'funnel-svg', xmlns: 'http://www.w3.org/2000/svg' });
  svg.appendChild(svgEl('text', { x: w / 2, y: 18, 'text-anchor': 'middle', 'font-size': 13, 'font-weight': 600, fill: '#0a2540' }, title));
  const defs = svgEl('defs');
  const grad = svgEl('linearGradient', { id: 'grad-funnel', x1: 0, x2: 1 });
  grad.appendChild(svgEl('stop', { offset: 0, 'stop-color': '#635bff' }));
  grad.appendChild(svgEl('stop', { offset: 1, 'stop-color': '#00d4b5' }));
  defs.appendChild(grad); svg.appendChild(defs);

  const topVal = stages[0].value || 1;
  const widths = stages.map(s => Math.max(minBarWidth, topMaxWidth * Math.sqrt((s.value || 0) / topVal)));

  stages.forEach((s, i) => {
    const y = 30 + i * (barH + gap);
    const widthPx = widths[i];
    const x = (w - widthPx) / 2;
    let pctLabel;
    if (i === 0) pctLabel = '100% (top)';
    else {
      const prev = stages[i - 1].value;
      pctLabel = (prev > 0 ? (stages[i].value / prev * 100) : 0).toFixed(1) + '% of prev';
    }
    svg.appendChild(svgEl('rect', { x, y, width: widthPx, height: barH, rx: 4, fill: 'url(#grad-funnel)', opacity: 0.92 }));
    const labelText = s.label + ': ' + fmt.count(s.value) + ' (' + pctLabel + ')';
    if (widthPx >= inBarLabelMin) {
      svg.appendChild(svgEl('text', { x: w / 2, y: y + barH / 2 + 4, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': 600, fill: 'white' }, labelText));
    } else {
      svg.appendChild(svgEl('text', { x: w / 2, y: y + barH / 2 + 4, 'text-anchor': 'middle', 'font-size': 10, 'font-weight': 700, fill: 'white' }, fmt.count(s.value)));
      svg.appendChild(svgEl('text', { x: x + widthPx + 8, y: y + barH / 2 + 4, 'text-anchor': 'start', 'font-size': 10, 'font-weight': 500, fill: '#0a2540' }, s.label.replace(/^G\d · /, '') + ' (' + pctLabel + ')'));
    }
  });
  wrap.appendChild(svg);
}

// ============== LIGHTBOX ==============
function initLightbox() {
  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lightbox-img');
  const lbGate = document.getElementById('lightbox-gate');
  const lbLabel = document.getElementById('lightbox-label');
  const lbClose = document.getElementById('lightbox-close');
  const lbBackdrop = lb?.querySelector('.lightbox-backdrop');
  if (!lb || !lbImg) return;
  function openLightbox(src, alt, gate, label) {
    lbImg.src = src; lbImg.alt = alt; lbGate.textContent = gate; lbLabel.textContent = label;
    lb.classList.add('is-open'); lb.setAttribute('aria-hidden', 'false'); document.body.style.overflow = 'hidden';
  }
  function closeLightbox() {
    lb.classList.remove('is-open'); lb.setAttribute('aria-hidden', 'true'); document.body.style.overflow = ''; lbImg.src = '';
  }
  document.querySelectorAll('.ux-step-mini').forEach(step => {
    step.addEventListener('click', () => {
      const img = step.querySelector('img');
      if (!img || !img.src) return;
      openLightbox(img.src, img.alt, step.querySelector('.ux-gate-mini')?.textContent || '', step.querySelector('.ux-label-mini')?.textContent || '');
    });
  });
  lbClose?.addEventListener('click', closeLightbox);
  lbBackdrop?.addEventListener('click', closeLightbox);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && lb.classList.contains('is-open')) closeLightbox(); });
}

// ============== INIT ==============
async function init() {
  try {
    const resp = await fetch('data.json?v=1');
    DATA = await resp.json();
    buildHeader();
    buildPrdContext();
    buildActuals();
    buildAssumptions();
    buildSeasonToggle();
    buildFooter();
    applySeasonMids();   // ensure mids match the default season (peak)
    initLightbox();
    recompute();
  } catch (e) {
    document.body.appendChild(el('div', { style: { padding: '40px', fontFamily: 'sans-serif', color: '#cd3d64' }, text: 'Failed to load data.json: ' + e.message }));
    console.error(e);
  }
}
document.addEventListener('DOMContentLoaded', init);
