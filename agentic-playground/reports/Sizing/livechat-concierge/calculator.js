// Live Chat Concierge — Sizing Calculator
// 6-gate funnel from PRD: G1 Visit → G2 Connect CTA → G3 Choose Chat
//   → G4 AIC engages → G5 HC handoff trigger fires → G6 HC engages within 30s
// Branches at G6: Path A (appt-booked), Path B (direct close), Path C (abandonment recovery)

let DATA = null;
let CURRENT = {};

// ============== FORMATTERS ==============
const fmt = {
  percent: (v) => (v * 100).toFixed(2) + '%',
  pp: (v) => '+' + v + 'pp',
  number: (v) => Math.round(v).toLocaleString('en-US'),
  currency: (v) => '$' + v.toFixed(2),
  money: (v) => {
    if (Math.abs(v) >= 1e6) return '$' + (v / 1e6).toFixed(2) + 'M';
    if (Math.abs(v) >= 1e3) return '$' + (v / 1e3).toFixed(0) + 'K';
    return '$' + v.toFixed(0);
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

// ============== CORE MODEL ==============
function computeScenario(assumptions, actuals) {
  const A = actuals;
  const X = assumptions;

  // Gates 1-6: shared inbound chat funnel
  const g1_visitors = A.mobile_web_visitors.value;
  const g2_cta_taps = g1_visitors * X.gate2_cta_tap_rate;
  const g3_chose_chat = g2_cta_taps * X.gate3_chat_share;
  const g4_aic_engaged = g3_chose_chat * X.gate4_aic_engage_rate;
  const g5_hc_triggered = g4_aic_engaged * X.gate5_aic_to_hc_handoff_rate;
  const g6_hc_engaged = g5_hc_triggered * X.gate6_hc_handle_rate;

  // Branch at G6: appt vs direct close. Cap shares at 100%.
  const appt_share = X.appt_share_of_engaged;
  const direct_share = X.direct_close_share_of_engaged;
  const total_share = appt_share + direct_share;
  const appt_share_eff = total_share > 1 ? appt_share / total_share : appt_share;
  const direct_share_eff = total_share > 1 ? direct_share / total_share : direct_share;

  // PATH A: HC engaged → Appt booked → Show → Start → Complete
  const appts_booked = g6_hc_engaged * appt_share_eff;
  const show_rate_eff = Math.min(1, A.show_rate_baseline.value + (X.show_rate_lift_pp / 100));
  const appts_showed = appts_booked * show_rate_eff;
  const path_a_starts = appts_showed * A.appt_to_start_rate.value;
  const path_a_completes = path_a_starts * A.start_to_complete_rate.value;
  const path_a_revenue = path_a_completes * X.arpc;

  // PATH B: HC engaged → Direct close (auth link / FS upsell in-chat) → Start → Complete
  // Use auth-link → start rate as proxy (50% per SMS data.json convention; embedded chat is similar)
  const path_b_links_sent = g6_hc_engaged * direct_share_eff;
  const path_b_starts = path_b_links_sent * 0.50; // documented: SMS auth_to_start = 50%
  const path_b_completes = path_b_starts * A.start_to_complete_rate.value;
  const path_b_revenue = path_b_completes * X.arpc;

  // PATH C: Abandonment recovery — users who would have left but PRD trigger 5 re-engaged them
  // Pool = AIC-engaged users who would have churned (1 - handoff rate, since those become inactive)
  // Recovered users go through the same downstream conversion as Path A (appt route)
  const path_c_pool = g4_aic_engaged * (1 - X.gate5_aic_to_hc_handoff_rate);
  const path_c_recovered = path_c_pool * X.abandonment_recovery_rate;
  const path_c_appts = path_c_recovered * appt_share_eff;
  const path_c_showed = path_c_appts * show_rate_eff;
  const path_c_starts = path_c_showed * A.appt_to_start_rate.value;
  const path_c_completes = path_c_starts * A.start_to_complete_rate.value;
  const path_c_revenue = path_c_completes * X.arpc;

  const revenue_lift = path_a_revenue + path_b_revenue + path_c_revenue;
  const total_completes = path_a_completes + path_b_completes + path_c_completes;
  const effective_engagement_rate = g1_visitors > 0 ? g6_hc_engaged / g1_visitors : 0;

  return {
    inbound_funnel: {
      g1_visitors, g2_cta_taps, g3_chose_chat,
      g4_aic_engaged, g5_hc_triggered, g6_hc_engaged,
      effective_engagement_rate
    },
    path_a: { engaged: g6_hc_engaged, booked: appts_booked, showed: appts_showed, starts: path_a_starts, completes: path_a_completes, revenue: path_a_revenue },
    path_b: { engaged: g6_hc_engaged, links: path_b_links_sent, starts: path_b_starts, completes: path_b_completes, revenue: path_b_revenue },
    path_c: { pool: path_c_pool, recovered: path_c_recovered, appts: path_c_appts, completes: path_c_completes, revenue: path_c_revenue },
    totals: { revenue_lift, total_completes, total_run_rate: revenue_lift }
  };
}

// ============== UI BUILDERS ==============
function buildHeader() {
  const m = DATA.meta;
  document.getElementById('header-title').textContent = m.title;
  document.getElementById('header-subtitle').textContent = m.subtitle;
  const meta = document.getElementById('header-meta');
  clearChildren(meta);
  meta.appendChild(el('span', { text: '📅 Data pulled: ' + m.data_pull_date }));
  meta.appendChild(el('span', { text: '📊 Source: ' + m.tax_year + ' actuals' }));
  meta.appendChild(el('span', { text: '🎯 Scope: ' + m.scope }));
}

function buildPrdContext() {
  if (!DATA.prd_context) return;
  const wrap = document.getElementById('prd-context-body');
  if (!wrap) return;
  clearChildren(wrap);
  const p = DATA.prd_context;

  if (p.scope) wrap.appendChild(el('p', { text: p.scope, style: { marginBottom: '12px', fontSize: '13px', lineHeight: '1.5' } }));

  function section(title, items, mutedStyle) {
    if (!items || !items.length) return;
    wrap.appendChild(el('div', { text: title, style: { fontSize: '11px', textTransform: 'uppercase', color: '#6b7c93', fontWeight: '600', marginBottom: '4px', marginTop: '8px' } }));
    const ul = el('ul', { style: { paddingLeft: '20px', marginBottom: '8px', color: mutedStyle ? '#6b7c93' : 'inherit' } });
    items.forEach(s => ul.appendChild(el('li', { text: s, style: { fontSize: '13px' } })));
    wrap.appendChild(ul);
  }

  section('Priorities', p.priorities);
  section('Success Metrics', p.success_metrics);
  section('Out of scope', p.out_of_scope, true);

  if (p.link) {
    wrap.appendChild(el('a', { text: 'View PRD →', attrs: { href: p.link, target: '_blank' }, style: { color: '#635bff', fontWeight: '600', fontSize: '13px', display: 'inline-block', marginTop: '8px' } }));
  }
}

function buildActuals() {
  const wrap = document.getElementById('actuals-body');
  clearChildren(wrap);

  const order = [
    'mobile_web_visitors', 'mobile_web_auths', 'mobile_web_starts', 'mobile_web_completes',
    'mobile_web_revenue', 'mobile_arpc',
    'current_call_cta_tap_rate', 'appt_to_start_rate', 'show_rate_baseline',
    'start_to_complete_rate', 'appt_book_rate_engaged_voice'
  ];

  const table = el('table', { cls: 'actuals-table' });
  order.forEach(key => {
    const a = DATA.actuals[key];
    if (!a) return;
    let displayValue;
    if (key.includes('rate')) displayValue = fmt.percent(a.value);
    else if (key === 'mobile_arpc') displayValue = '$' + a.value.toFixed(2);
    else if (key === 'mobile_web_revenue') displayValue = fmt.money(a.value);
    else displayValue = fmt.count(a.value);

    const labelCell = el('td');
    labelCell.appendChild(document.createTextNode(a.label));
    labelCell.appendChild(el('span', { cls: 'actuals-source', text: a.source }));
    const valCell = el('td', { text: displayValue });

    const row = el('tr');
    row.appendChild(labelCell);
    row.appendChild(valCell);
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
    const slider = el('input', { cls: 'slider', id: 'slider-' + key, attrs: {
      type: 'range', min: a.min, max: a.max, step: a.step, value: a.mid
    }});
    controls.appendChild(slider);

    const presets = el('div', { cls: 'preset-buttons' });
    ['low', 'mid', 'high'].forEach(p => {
      const btn = el('button', {
        cls: 'preset-btn' + (p === 'mid' ? ' active' : ''),
        text: p.charAt(0).toUpperCase() + p.slice(1),
        attrs: { 'data-preset': p, 'data-key': key }
      });
      presets.appendChild(btn);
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
    document.getElementById('slider-' + key).addEventListener('input', (e) => {
      CURRENT[key] = parseFloat(e.target.value);
      document.getElementById('val-' + key).textContent = formatValue(CURRENT[key], DATA.assumptions[key].format);
      updatePresetButtons(key);
      recompute();
    });
  });

  document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.key;
      const value = DATA.assumptions[key][btn.dataset.preset];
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
  const a = DATA.assumptions[key];
  const v = CURRENT[key];
  document.querySelectorAll('.preset-btn[data-key="' + key + '"]').forEach(btn => {
    const presetVal = a[btn.dataset.preset];
    btn.classList.toggle('active', Math.abs(presetVal - v) < a.step / 2);
  });
}

function setAllPreset(preset) {
  Object.keys(DATA.assumptions).forEach(key => {
    const a = DATA.assumptions[key];
    const v = a[preset];
    CURRENT[key] = v;
    document.getElementById('slider-' + key).value = v;
    document.getElementById('val-' + key).textContent = formatValue(v, a.format);
    updatePresetButtons(key);
  });
  recompute();
}

// ============== RESULT RENDERING ==============
function recompute() {
  const result = computeScenario(CURRENT, DATA.actuals);
  renderHeadline(result);
  renderResults(result);
  renderFunnel(result);
}

function renderHeadline(r) {
  document.getElementById('headline-value').textContent = fmt.money(r.totals.revenue_lift);
  document.getElementById('headline-breakdown').textContent =
    'Path A: ' + fmt.money(r.path_a.revenue) +
    ' · Path B: ' + fmt.money(r.path_b.revenue) +
    ' · Path C: ' + fmt.money(r.path_c.revenue);

  document.getElementById('stat-completes').textContent = fmt.count(r.totals.total_completes);
  document.getElementById('stat-revenue').textContent = fmt.money(r.totals.revenue_lift);

  const eer = document.getElementById('stat-engagement-rate');
  if (eer) {
    eer.textContent = fmt.percent(r.inbound_funnel.effective_engagement_rate);
    document.getElementById('stat-engagement-rate-sub').textContent =
      fmt.count(r.inbound_funnel.g6_hc_engaged) + ' HC chats/yr (G1→G6)';
  }

  const eba = document.getElementById('stat-engaged-no-action');
  if (eba) {
    const total_share = (CURRENT.appt_share_of_engaged || 0) + (CURRENT.direct_close_share_of_engaged || 0);
    const no_action_share = Math.max(0, 1 - Math.min(1, total_share));
    eba.textContent = fmt.percent(no_action_share);
    document.getElementById('stat-engaged-no-action-sub').textContent =
      fmt.count(r.inbound_funnel.g6_hc_engaged * no_action_share) + ' engaged, didn\'t act';
  }
}

function renderResults(r) {
  const wrap = document.getElementById('results-body');
  clearChildren(wrap);

  const table = el('table', { cls: 'result-table' });
  const thead = el('thead');
  const headRow = el('tr');
  ['Component', 'Volume', '$ Impact'].forEach(h => headRow.appendChild(el('th', { text: h })));
  thead.appendChild(headRow);
  table.appendChild(thead);

  const tbody = el('tbody');
  function row(label, volume, money, cls) {
    const tr = el('tr', { cls: cls || '' });
    tr.appendChild(el('td', { text: label }));
    tr.appendChild(el('td', { text: volume }));
    tr.appendChild(el('td', { text: money }));
    return tr;
  }

  tbody.appendChild(row(
    'Path A — AIC + HC → Appt → Complete',
    fmt.count(r.path_a.completes) + ' completes',
    fmt.money(r.path_a.revenue)
  ));
  tbody.appendChild(row(
    'Path B — AIC + HC → Direct Close (auth link / FS upsell)',
    fmt.count(r.path_b.completes) + ' completes',
    fmt.money(r.path_b.revenue)
  ));
  tbody.appendChild(row(
    'Path C — Abandonment Recovery (PRD trigger 5)',
    fmt.count(r.path_c.completes) + ' completes',
    fmt.money(r.path_c.revenue)
  ));
  tbody.appendChild(row(
    'Total Annual Revenue Lift',
    fmt.count(r.totals.total_completes) + ' completes',
    fmt.money(r.totals.revenue_lift),
    'total'
  ));

  table.appendChild(tbody);
  wrap.appendChild(table);
}

// ============== FUNNEL VIZ ==============
function renderFunnel(r) {
  const activeTab = document.querySelector('.path-tab.active');
  const path = activeTab ? activeTab.dataset.path : 'A';
  const F = r.inbound_funnel;
  let stages, title;

  if (path === 'A') {
    title = 'Path A: Visit → Connect → Chat → AIC → HC handoff → Appt → Show → Start → Complete';
    stages = [
      { label: 'G1: Page Visit', value: F.g1_visitors },
      { label: 'G2: Tap "Connect with expert"', value: F.g2_cta_taps },
      { label: 'G3: Choose Chat (vs Call/Text)', value: F.g3_chose_chat },
      { label: 'G4: AIC Engaged (first message)', value: F.g4_aic_engaged },
      { label: 'G5: HC Handoff Triggered', value: F.g5_hc_triggered },
      { label: 'G6: HC Engaged (<30s SLA)', value: F.g6_hc_engaged },
      { label: 'Appt Booked', value: r.path_a.booked },
      { label: 'Appt Showed', value: r.path_a.showed },
      { label: 'Started', value: r.path_a.starts },
      { label: 'Completed', value: r.path_a.completes }
    ];
  } else if (path === 'B') {
    title = 'Path B: Visit → ... → HC Engaged → Direct Close (in-chat link / FS upsell) → Complete';
    stages = [
      { label: 'G1: Page Visit', value: F.g1_visitors },
      { label: 'G2: Tap "Connect with expert"', value: F.g2_cta_taps },
      { label: 'G3: Choose Chat', value: F.g3_chose_chat },
      { label: 'G4: AIC Engaged', value: F.g4_aic_engaged },
      { label: 'G5: HC Handoff Triggered', value: F.g5_hc_triggered },
      { label: 'G6: HC Engaged', value: F.g6_hc_engaged },
      { label: 'Direct Auth Link / FS Upsell', value: r.path_b.links },
      { label: 'Started', value: r.path_b.starts },
      { label: 'Completed', value: r.path_b.completes }
    ];
  } else {
    title = 'Path C: AIC Engaged but No Handoff → Abandonment Trigger Re-engages → Appt → Complete';
    stages = [
      { label: 'G4: AIC Engaged (no handoff)', value: F.g4_aic_engaged - F.g5_hc_triggered },
      { label: 'Abandonment Trigger Recovers', value: r.path_c.recovered },
      { label: 'Appt Booked', value: r.path_c.appts },
      { label: 'Appt Showed', value: r.path_c.showed },
      { label: 'Completed', value: r.path_c.completes }
    ];
  }

  const barH = 32, gap = 6, w = 720;
  const h = 30 + stages.length * (barH + gap) + 10;
  const topMaxWidth = 540, minBarWidth = 40, inBarLabelMin = 220;

  const wrap = document.getElementById('funnel-viz');
  clearChildren(wrap);

  const svg = svgEl('svg', { viewBox: '0 0 ' + w + ' ' + h, class: 'funnel-svg', xmlns: 'http://www.w3.org/2000/svg' });

  svg.appendChild(svgEl('text', {
    x: w / 2, y: 18, 'text-anchor': 'middle',
    'font-size': 13, 'font-weight': 600, fill: '#0a2540'
  }, title));

  const defs = svgEl('defs');
  const grad = svgEl('linearGradient', { id: 'grad-funnel', x1: 0, x2: 1 });
  grad.appendChild(svgEl('stop', { offset: 0, 'stop-color': '#635bff' }));
  grad.appendChild(svgEl('stop', { offset: 1, 'stop-color': '#7c4dff' }));
  defs.appendChild(grad);
  svg.appendChild(defs);

  const topVal = stages[0].value || 1;
  const widths = stages.map(s => {
    const ratio = Math.max(0, s.value) / topVal;
    return Math.max(minBarWidth, topMaxWidth * Math.sqrt(ratio));
  });

  stages.forEach((s, i) => {
    const y = 30 + i * (barH + gap);
    const widthPx = widths[i];
    const x = (w - widthPx) / 2;

    let pctLabel;
    if (i === 0) {
      pctLabel = '100% (top)';
    } else {
      const prev = stages[i - 1].value;
      const ratio = prev > 0 ? (stages[i].value / prev * 100) : 0;
      pctLabel = ratio.toFixed(1) + '% of prev';
    }

    svg.appendChild(svgEl('rect', {
      x, y, width: widthPx, height: barH, rx: 4,
      fill: 'url(#grad-funnel)', opacity: 0.92
    }));

    const labelText = s.label + ': ' + fmt.count(s.value) + ' (' + pctLabel + ')';
    if (widthPx >= inBarLabelMin) {
      svg.appendChild(svgEl('text', {
        x: w / 2, y: y + barH / 2 + 4,
        'text-anchor': 'middle', 'font-size': 11, 'font-weight': 600, fill: 'white'
      }, labelText));
    } else {
      svg.appendChild(svgEl('text', {
        x: w / 2, y: y + barH / 2 + 4,
        'text-anchor': 'middle', 'font-size': 10, 'font-weight': 700, fill: 'white'
      }, fmt.count(s.value)));
      svg.appendChild(svgEl('text', {
        x: x + widthPx + 8, y: y + barH / 2 + 4,
        'text-anchor': 'start', 'font-size': 10, 'font-weight': 500, fill: '#0a2540'
      }, s.label + ' (' + pctLabel + ')'));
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
    lbImg.src = src;
    lbImg.alt = alt;
    lbGate.textContent = gate;
    lbLabel.textContent = label;
    lb.classList.add('is-open');
    lb.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
  }
  function closeLightbox() {
    lb.classList.remove('is-open');
    lb.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    lbImg.src = '';
  }

  document.querySelectorAll('.ux-step-mini').forEach(step => {
    step.addEventListener('click', () => {
      const img = step.querySelector('img');
      if (!img || !img.src) return;
      const gate = step.querySelector('.ux-gate-mini')?.textContent || '';
      const label = step.querySelector('.ux-label-mini')?.textContent || '';
      openLightbox(img.src, img.alt, gate, label);
    });
  });

  lbClose?.addEventListener('click', closeLightbox);
  lbBackdrop?.addEventListener('click', closeLightbox);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && lb.classList.contains('is-open')) closeLightbox();
  });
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

    document.querySelectorAll('.path-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.path-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        recompute();
      });
    });

    initLightbox();
    recompute();
  } catch (e) {
    document.body.appendChild(el('div', {
      style: { padding: '40px', fontFamily: 'sans-serif', color: '#cd3d64' },
      text: 'Failed to load data.json: ' + e.message
    }));
    console.error(e);
  }
}

document.addEventListener('DOMContentLoaded', init);
