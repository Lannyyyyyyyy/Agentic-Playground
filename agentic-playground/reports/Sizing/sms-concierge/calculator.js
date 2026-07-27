// SMS Sizing Calculator — Reactive business case engine
// Loads data.json, builds UI via safe DOM methods, recomputes on every input change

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

// Safe DOM helper — creates element with textContent and attributes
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

function clearChildren(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

// SVG namespace helper
function svgEl(tag, attrs = {}, text) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
  if (text !== undefined) e.textContent = text;
  return e;
}

// ============== CORE MODEL (v4.3: 5-gate funnel, revenue-only) ==============
// SMS funnel from UX walkthrough:
//   G1 Page visit → G2 Tap "Connect with an expert" → G3 Choose SMS (vs Call/Live Chat)
//   → G4 Submit phone form + TCPA consent → G5 Open Messages & reply → G6 Concierge engages
// After G6 (engaged), users branch:
//   Path A: Book appointment → show → start → complete
//   Path B: Use auth link directly → start → complete
function computeScenario(assumptions, actuals) {
  const A = actuals;
  const X = assumptions;

  // -------- INBOUND SMS FUNNEL (G1 → G6) --------
  const g1_visitors = X.gate1_visitor_volume;
  const g2_cta_taps = g1_visitors * X.gate2_cta_tap_rate;
  const g3_chose_sms = g2_cta_taps * X.gate3_sms_share;
  const g4_form_consent = g3_chose_sms * X.gate4_form_and_consent;
  const g5_open_reply = g4_form_consent * X.gate5_open_and_reply;
  const g6_engaged = g5_open_reply * X.gate6_concierge_handle_rate;
  const sms_engaged = g6_engaged;

  // -------- BRANCH AT G5 --------
  // Engaged users either (a) book an appt, (b) use auth link directly,
  // or (c) engage but don't act. Shares are user-controlled.
  const appt_share = X.appt_share_of_engaged;
  const direct_share = X.direct_auth_share_of_engaged;
  // Guardrail: shares cap at 100% — if user pushes both high, scale proportionally
  const total_share = appt_share + direct_share;
  const appt_share_eff = total_share > 1 ? appt_share / total_share : appt_share;
  const direct_share_eff = total_share > 1 ? direct_share / total_share : direct_share;

  // PATH A: Engaged → Appt Booked → Show → Start → Complete
  const appts_booked = sms_engaged * appt_share_eff;
  const show_rate_eff = Math.min(1, A.show_rate_baseline.value + (X.show_rate_lift_pp / 100));
  const appts_showed = appts_booked * show_rate_eff;
  const path_a_starts = appts_showed * A.appt_to_start_rate.value;
  const path_a_completes = path_a_starts * A.start_to_complete_rate.value;
  const path_a_revenue = path_a_completes * X.arpc;

  // PATH B: Engaged → Direct Auth Link → Start → Complete
  const path_b_auths = sms_engaged * direct_share_eff;
  const path_b_starts = path_b_auths * A.auth_to_start_rate.value;
  const path_b_completes = path_b_starts * A.start_to_complete_rate.value;
  const path_b_revenue = path_b_completes * X.arpc;

  // PATH C: Outbound SMS Campaigns (separate funnel)
  const outbound_sends = X.outbound_sms_volume;
  const path_c_completes = outbound_sends * X.outbound_sms_complete_rate;
  const path_c_revenue = path_c_completes * X.arpc;

  const revenue_lift = path_a_revenue + path_b_revenue + path_c_revenue;
  const total_completes = path_a_completes + path_b_completes + path_c_completes;
  const total_run_rate = revenue_lift; // cost avoidance removed

  // Effective end-to-end SMS engagement rate
  const effective_engagement_rate = g1_visitors > 0 ? sms_engaged / g1_visitors : 0;

  return {
    inbound_funnel: {
      g1_visitors, g2_cta_taps, g3_chose_sms,
      g4_form_consent, g5_open_reply, g6_engaged,
      effective_engagement_rate
    },
    path_a: { engaged: sms_engaged, booked: appts_booked, showed: appts_showed, starts: path_a_starts, completes: path_a_completes, revenue: path_a_revenue },
    path_b: { engaged: sms_engaged, auths: path_b_auths, starts: path_b_starts, completes: path_b_completes, revenue: path_b_revenue },
    path_c: { sends: outbound_sends, completes: path_c_completes, revenue: path_c_revenue },
    totals: { revenue_lift, total_completes, total_run_rate }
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

function buildActuals() {
  const wrap = document.getElementById('actuals-body');
  clearChildren(wrap);

  const order = [
    'mobile_web_visitors', 'mobile_web_auths', 'mobile_web_starts', 'mobile_web_completes',
    'mobile_web_revenue', 'mobile_arpc',
    'auth_to_start_rate', 'start_to_complete_rate', 'appt_to_start_rate',
    'show_rate_baseline', 'current_call_cta_tap_rate', 'inbound_handle_rate'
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

    // Header
    const header = el('div', { cls: 'assumption-header' });
    const labelDiv = el('div', { cls: 'assumption-label' });
    labelDiv.appendChild(document.createTextNode(a.label + ' '));
    const tip = el('span', { cls: 'tooltip', text: 'ⓘ', attrs: { 'data-tip': a.rationale } });
    labelDiv.appendChild(tip);
    header.appendChild(labelDiv);
    header.appendChild(el('div', { cls: 'assumption-value', id: 'val-' + key, text: formatValue(a.mid, a.format) }));
    row.appendChild(header);

    // Controls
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

    // Meta
    const meta = el('div', { cls: 'assumption-meta' });
    meta.appendChild(el('span', { text: 'Range: ' + formatValue(a.low, a.format) + ' – ' + formatValue(a.high, a.format) }));
    meta.appendChild(el('span', { cls: 'confidence-badge ' + a.confidence.toLowerCase(), text: a.confidence + ' Confidence' }));
    row.appendChild(meta);

    wrap.appendChild(row);
  });

  // Wire up sliders
  Object.keys(DATA.assumptions).forEach(key => {
    const slider = document.getElementById('slider-' + key);
    slider.addEventListener('input', (e) => {
      CURRENT[key] = parseFloat(e.target.value);
      document.getElementById('val-' + key).textContent = formatValue(CURRENT[key], DATA.assumptions[key].format);
      updatePresetButtons(key);
      recompute();
    });
  });

  // Wire up preset buttons
  document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.key;
      const preset = btn.dataset.preset;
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

  // Surface the effective end-to-end inbound engagement rate
  const eer = document.getElementById('stat-engagement-rate');
  if (eer) {
    eer.textContent = fmt.percent(r.inbound_funnel.effective_engagement_rate);
    const eerSub = document.getElementById('stat-engagement-rate-sub');
    if (eerSub) {
      eerSub.textContent = fmt.count(r.inbound_funnel.g6_engaged) + ' threads/yr (G1→G6)';
    }
  }

  // Engaged-but-no-action stat
  const eba = document.getElementById('stat-engaged-no-action');
  if (eba) {
    const total_share = (CURRENT.appt_share_of_engaged || 0) + (CURRENT.direct_auth_share_of_engaged || 0);
    const no_action_share = Math.max(0, 1 - Math.min(1, total_share));
    eba.textContent = fmt.percent(no_action_share);
    const ebaSub = document.getElementById('stat-engaged-no-action-sub');
    if (ebaSub) {
      ebaSub.textContent = fmt.count(r.inbound_funnel.g5_engaged * no_action_share) + ' engaged but didn\'t convert';
    }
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
    'Path A — Inbound SMS → Appt → Complete',
    fmt.count(r.path_a.completes) + ' completes',
    fmt.money(r.path_a.revenue)
  ));
  tbody.appendChild(row(
    'Path B — Inbound SMS → Direct Auth Link → Complete',
    fmt.count(r.path_b.completes) + ' completes',
    fmt.money(r.path_b.revenue)
  ));
  tbody.appendChild(row(
    'Path C — Outbound SMS Campaigns',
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

// ============== FUNNEL VIZ (vanilla SVG) ==============
function renderFunnel(r) {
  const activeTab = document.querySelector('.path-tab.active');
  const path = activeTab ? activeTab.dataset.path : 'A';
  let stages, title;

  const F = r.inbound_funnel;
  if (path === 'A') {
    title = 'Path A: Page → Connect → SMS → Form+Consent → Reply → Engage → Appt → Complete';
    stages = [
      { label: 'G1: Page Visit', value: F.g1_visitors },
      { label: 'G2: Tap "Connect with expert"', value: F.g2_cta_taps },
      { label: 'G3: Choose SMS (vs Call/Chat)', value: F.g3_chose_sms },
      { label: 'G4: Submit Form + TCPA Consent', value: F.g4_form_consent },
      { label: 'G5: Open Messages & Reply', value: F.g5_open_reply },
      { label: 'G6: Concierge Engaged', value: F.g6_engaged },
      { label: 'Appts Booked', value: r.path_a.booked },
      { label: 'Appts Showed', value: r.path_a.showed },
      { label: 'Starts (post-appt)', value: r.path_a.starts },
      { label: 'Completes', value: r.path_a.completes }
    ];
  } else if (path === 'B') {
    title = 'Path B: Page → Connect → SMS → Form+Consent → Reply → Engage → Direct Auth → Complete';
    stages = [
      { label: 'G1: Page Visit', value: F.g1_visitors },
      { label: 'G2: Tap "Connect with expert"', value: F.g2_cta_taps },
      { label: 'G3: Choose SMS (vs Call/Chat)', value: F.g3_chose_sms },
      { label: 'G4: Submit Form + TCPA Consent', value: F.g4_form_consent },
      { label: 'G5: Open Messages & Reply', value: F.g5_open_reply },
      { label: 'G6: Concierge Engaged', value: F.g6_engaged },
      { label: 'Used Direct Auth Link', value: r.path_b.auths },
      { label: 'Starts', value: r.path_b.starts },
      { label: 'Completes', value: r.path_b.completes }
    ];
  } else {
    title = 'Path C: Outbound SMS Campaigns';
    stages = [
      { label: 'Outbound SMS Sends', value: r.path_c.sends },
      { label: 'Completes', value: r.path_c.completes }
    ];
  }

  // Dynamic height — taller funnels need more room
  const barH = 32;
  const gap = 6;
  const w = 720; // wider canvas to fit external labels on narrow bars
  const h = 30 + stages.length * (barH + gap) + 10;
  const topMaxWidth = 540;    // top bar narrower than canvas to leave room for outside labels
  const minBarWidth = 40;     // very narrow floor so funnel shape is visible
  const inBarLabelMin = 220;  // bars wider than this show the full label inside

  const wrap = document.getElementById('funnel-viz');
  clearChildren(wrap);

  const svg = svgEl('svg', { viewBox: '0 0 ' + w + ' ' + h, class: 'funnel-svg', xmlns: 'http://www.w3.org/2000/svg' });

  // Title
  svg.appendChild(svgEl('text', {
    x: w / 2, y: 18, 'text-anchor': 'middle',
    'font-size': 13, 'font-weight': 600, fill: '#0a2540'
  }, title));

  // Gradient def
  const defs = svgEl('defs');
  const grad = svgEl('linearGradient', { id: 'grad-funnel', x1: 0, x2: 1 });
  grad.appendChild(svgEl('stop', { offset: 0, 'stop-color': '#635bff' }));
  grad.appendChild(svgEl('stop', { offset: 1, 'stop-color': '#7c4dff' }));
  defs.appendChild(grad);
  svg.appendChild(defs);

  // Compute widths — sqrt(value/top) compresses extreme ratios so the funnel
  // SHAPE remains readable (G2 at 6% of top still gets a visible bar) while still
  // showing relative drop-offs (smaller value → narrower bar, monotonically).
  // The actual numeric % is shown in the label; this is purely visual scaling.
  const topVal = stages[0].value || 1;
  const widths = stages.map(s => {
    const ratio = s.value / topVal;
    const proportional = topMaxWidth * Math.sqrt(ratio);
    return Math.max(minBarWidth, proportional);
  });

  stages.forEach((s, i) => {
    const y = 30 + i * (barH + gap);
    const widthPx = widths[i];
    const x = (w - widthPx) / 2;

    // Stage-over-stage retention percentage; first stage has no predecessor
    let pctLabel;
    if (i === 0) {
      pctLabel = '100% (top)';
    } else {
      const prev = stages[i - 1].value;
      const ratio = prev > 0 ? (stages[i].value / prev * 100) : 0;
      pctLabel = ratio.toFixed(1) + '% of prev';
    }

    // Bar
    svg.appendChild(svgEl('rect', {
      x, y, width: widthPx, height: barH, rx: 4,
      fill: 'url(#grad-funnel)', opacity: 0.92
    }));

    // Label placement: inside if bar is wide enough, else to the right
    const labelText = s.label + ': ' + fmt.count(s.value) + ' (' + pctLabel + ')';
    if (widthPx >= inBarLabelMin) {
      svg.appendChild(svgEl('text', {
        x: w / 2, y: y + barH / 2 + 4,
        'text-anchor': 'middle', 'font-size': 11, 'font-weight': 600, fill: 'white'
      }, labelText));
    } else {
      // Compact label inside the bar
      const compact = fmt.count(s.value);
      svg.appendChild(svgEl('text', {
        x: w / 2, y: y + barH / 2 + 4,
        'text-anchor': 'middle', 'font-size': 10, 'font-weight': 700, fill: 'white'
      }, compact));
      // Full label outside the bar (right side)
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

  // Click any thumbnail to open; pull caption from figcaption text
  document.querySelectorAll('.ux-step-mini').forEach(step => {
    step.addEventListener('click', () => {
      const img = step.querySelector('img');
      if (!img || !img.src) return; // skip if image failed to load (placeholder)
      const gate = step.querySelector('.ux-gate-mini')?.textContent || '';
      const label = step.querySelector('.ux-label-mini')?.textContent || '';
      openLightbox(img.src, img.alt, gate, label);
    });
  });

  // Close handlers
  lbClose?.addEventListener('click', closeLightbox);
  lbBackdrop?.addEventListener('click', closeLightbox);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && lb.classList.contains('is-open')) closeLightbox();
  });
}

// ============== INIT ==============
async function init() {
  try {
    const resp = await fetch('data.json?v=4.6');
    DATA = await resp.json();
    buildHeader();
    buildActuals();
    buildAssumptions();

    document.querySelectorAll('.path-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.path-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        recompute();
      });
    });

    // Wire up lightbox interactivity for screenshots
    initLightbox();

    recompute();
  } catch (e) {
    const errDiv = el('div', {
      style: { padding: '40px', fontFamily: 'sans-serif', color: '#cd3d64' },
      text: 'Failed to load data.json: ' + e.message
    });
    document.body.appendChild(errDiv);
    console.error(e);
  }
}

document.addEventListener('DOMContentLoaded', init);
