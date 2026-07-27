// One-Click Chat Reply — TY25 Sizing Calculator
// Dual-track model: A = measured (post-peak readout), B = PRD original
// Pure compute layer in computeScenario(); rest is reusable plumbing.

let DATA = null;
let CURRENT = {};

// ============== FORMATTERS ==============
const fmt = {
  percent: (v) => (v * 100).toFixed(1) + '%',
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
  },
  hours: (v) => {
    if (Math.abs(v) >= 1e6) return (v / 1e6).toFixed(2) + 'M hrs';
    if (Math.abs(v) >= 1e3) return (v / 1e3).toFixed(1) + 'K hrs';
    return Math.round(v).toLocaleString('en-US') + ' hrs';
  },
  fte: (v) => v.toFixed(1) + ' FTE'
};

function formatValue(value, format) {
  if (format === 'percent') return fmt.percent(value);
  if (format === 'pp') return fmt.pp(value);
  if (format === 'number') return fmt.number(value);
  if (format === 'currency') return fmt.currency(value);
  if (format === 'currency_int') return '$' + Math.round(value).toLocaleString('en-US');
  return value;
}

// Safe DOM helper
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

function svgEl(tag, attrs = {}, text) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
  if (text !== undefined) e.textContent = text;
  return e;
}

// ============== CORE MODEL — dual-track, per-completer headline ==============
// Pure: (assumptions, actuals) → result.
// Headline metric: CST hours saved per COMPLETED engagement × number of completed engs / 60.
function computeScenario(X, A) {
  // Volume base
  const annual_engs = A.annual_ttl_fs_engagements.value;
  const peak_engs = annual_engs * X.ty25_peak_share;
  const eligible_engs = peak_engs * X.rollout_eligibility_rate;
  const completed_engs = eligible_engs * X.completion_rate_at_scale;

  // ===== Track A: Measured CST reduction PER COMPLETED ENG × cohort × saturation =====
  // Anchored to 1.54 min from 3rd peak readout §6.2 (completed engs only)
  const measured_cst_per_completer = A.measured_cst_reduction_per_completed_eng.value;
  const trackA_min_per_completer = measured_cst_per_completer * X.cohort_lift_multiplier * X.saturation_factor;
  const trackA_total_mins = completed_engs * trackA_min_per_completer;
  const trackA_total_hours = trackA_total_mins / 60;
  const trackA_dollars = trackA_total_mins * A.ttl_cost_per_min_dollars.value;

  // ===== Track B: PRD original logic — 17 messages × per_msg_savings × haircut =====
  // Applied to COMPLETED engs (so it's directly comparable to Track A)
  const msgs_per_eng = A.expert_messages_per_eng.value;
  const per_msg_min = X.prd_per_message_savings_secs / 60;
  const trackB_min_per_completer = msgs_per_eng * per_msg_min * X.haircut_factor;
  const trackB_total_mins = completed_engs * trackB_min_per_completer;
  const trackB_total_hours = trackB_total_mins / 60;
  const trackB_dollars = trackB_total_mins * A.ttl_cost_per_min_dollars.value;

  // ===== Funnel for visualization (uses completed-eng rates from §6.1) =====
  const open_rate = A.completed_open_rate.value;
  const display_rate = A.completed_display_rate.value;
  const acceptance_rate = X.ai_acceptance_at_scale;
  const edit_rate = A.measured_edit_rate.value;

  const opened = completed_engs * open_rate;
  const displayed = completed_engs * display_rate;
  const sent = displayed * acceptance_rate;
  const unedited = sent * (1 - edit_rate);

  // FTE-equivalent for the TY25 Jan-Apr period (~3.5 months)
  const period_fte_hours = 2080 * 3.5 / 12;

  return {
    funnel: {
      annual_engs,
      peak_engs,
      eligible_engs,
      completed_engs,
      opened,
      displayed,
      sent,
      unedited
    },
    track_a: {
      label: 'Track A — Measured (3rd Peak Completed Engs)',
      min_per_completer: trackA_min_per_completer,
      total_mins: trackA_total_mins,
      total_hours: trackA_total_hours,
      total_dollars: trackA_dollars,
      total_dollars_M_units: trackA_total_mins * A.ttl_cost_per_min_m.value / 1e6,
      fte_equivalent: trackA_total_hours / period_fte_hours
    },
    track_b: {
      label: 'Track B — PRD Original Sizing',
      min_per_completer: trackB_min_per_completer,
      total_mins: trackB_total_mins,
      total_hours: trackB_total_hours,
      total_dollars: trackB_dollars,
      total_dollars_M_units: trackB_total_mins * A.ttl_cost_per_min_m.value / 1e6,
      fte_equivalent: trackB_total_hours / period_fte_hours
    },
    consensus: {
      hours_low: Math.min(trackA_total_hours, trackB_total_hours),
      hours_high: Math.max(trackA_total_hours, trackB_total_hours),
      hours_mid: (trackA_total_hours + trackB_total_hours) / 2,
      gap_pct: trackA_total_hours > 0
        ? Math.abs(trackA_total_hours - trackB_total_hours) / trackA_total_hours
        : 0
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
  if (m.data_pull_date) meta.appendChild(el('span', { text: '📅 Built: ' + m.data_pull_date }));
  if (m.tax_year) meta.appendChild(el('span', { text: '📊 Source: ' + m.tax_year + ' actuals + 3rd peak readout' }));
  if (m.scope) meta.appendChild(el('span', { text: '🎯 Scope: ' + m.scope }));
}

function buildPrdContext() {
  if (!DATA.prd_context) return;
  const wrap = document.getElementById('prd-context-body');
  if (!wrap) return;
  clearChildren(wrap);
  const p = DATA.prd_context;

  if (p.scope) wrap.appendChild(el('p', { text: p.scope, style: { marginBottom: '12px', fontSize: '13px', lineHeight: '1.5' } }));

  if (p.priorities && p.priorities.length) {
    wrap.appendChild(el('div', { text: 'Priorities', style: { fontSize: '11px', textTransform: 'uppercase', color: '#6b7c93', fontWeight: '600', marginBottom: '4px', marginTop: '8px' } }));
    const ul = el('ul', { style: { paddingLeft: '20px', marginBottom: '12px' } });
    p.priorities.forEach(s => ul.appendChild(el('li', { text: s, style: { fontSize: '13px', marginBottom: '2px' } })));
    wrap.appendChild(ul);
  }

  if (p.success_metrics && p.success_metrics.length) {
    wrap.appendChild(el('div', { text: 'Success Metrics', style: { fontSize: '11px', textTransform: 'uppercase', color: '#6b7c93', fontWeight: '600', marginBottom: '4px' } }));
    const ul = el('ul', { style: { paddingLeft: '20px', marginBottom: '12px' } });
    p.success_metrics.forEach(s => ul.appendChild(el('li', { text: s, style: { fontSize: '13px', marginBottom: '2px' } })));
    wrap.appendChild(ul);
  }

  if (p.out_of_scope && p.out_of_scope.length) {
    wrap.appendChild(el('div', { text: 'Out of scope', style: { fontSize: '11px', textTransform: 'uppercase', color: '#6b7c93', fontWeight: '600', marginBottom: '4px' } }));
    const ul = el('ul', { style: { paddingLeft: '20px', marginBottom: '12px', color: '#6b7c93' } });
    p.out_of_scope.forEach(s => ul.appendChild(el('li', { text: s, style: { fontSize: '13px', marginBottom: '2px' } })));
    wrap.appendChild(ul);
  }

  if (p.link) {
    const a = el('a', { text: 'View PRD →', attrs: { href: p.link, target: '_blank' }, style: { color: '#635bff', fontWeight: '600', fontSize: '13px' } });
    wrap.appendChild(a);
  }
}

function buildActuals() {
  const wrap = document.getElementById('actuals-body');
  clearChildren(wrap);

  const table = el('table', { cls: 'actuals-table' });
  Object.keys(DATA.actuals).forEach(key => {
    if (key.startsWith('_')) return;
    const a = DATA.actuals[key];
    let displayValue;
    if (key.includes('rate') || (a.value < 1 && a.value > 0)) displayValue = fmt.percent(a.value);
    else if (key.includes('cost') && key.includes('dollars')) displayValue = '$' + a.value.toFixed(3) + '/min';
    else if (key.includes('cst_reduction')) displayValue = a.value.toFixed(2) + ' min';
    else displayValue = fmt.count(a.value);

    const labelCell = el('td');
    labelCell.appendChild(document.createTextNode(a.label));
    if (a.source) labelCell.appendChild(el('span', { cls: 'actuals-source', text: a.source }));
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
    if (a.rationale) {
      const tip = el('span', { cls: 'tooltip', text: 'ⓘ', attrs: { 'data-tip': a.rationale } });
      labelDiv.appendChild(tip);
    }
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
    if (a.confidence) {
      meta.appendChild(el('span', { cls: 'confidence-badge ' + a.confidence.toLowerCase(), text: a.confidence + ' Confidence' }));
    }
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
  renderTracks(result);
  renderFunnel(result);
}

function renderHeadline(r) {
  // Headline: Track A AVERAGE hours saved per completer
  // = total_mins / completed_engs / 60 = min_per_completer / 60
  const trackA_hrs_per_completer = r.track_a.min_per_completer / 60;
  const trackB_hrs_per_completer = r.track_b.min_per_completer / 60;

  document.getElementById('headline-value').textContent = trackA_hrs_per_completer.toFixed(3) + ' hrs/completer';

  const breakdown = 'Track A: ' + trackA_hrs_per_completer.toFixed(3) + ' hrs/completer · ' +
                    'Track B (PRD): ' + trackB_hrs_per_completer.toFixed(3) + ' hrs/completer · ' +
                    'Across ' + fmt.count(r.funnel.completed_engs) + ' completed engs = ' +
                    fmt.hours(r.track_a.total_hours) + ' total (Track A)';
  document.getElementById('headline-breakdown').textContent = breakdown;

  // Stats — show average hours/completer as primary, total hours as sub-line
  document.getElementById('stat-track-a-hours').textContent = trackA_hrs_per_completer.toFixed(3) + ' hrs';
  document.getElementById('stat-track-a-sub').textContent =
    'per completer · ' + fmt.hours(r.track_a.total_hours) + ' total · $' + r.track_a.total_dollars_M_units.toFixed(2) + 'M';

  document.getElementById('stat-track-b-hours').textContent = trackB_hrs_per_completer.toFixed(3) + ' hrs';
  document.getElementById('stat-track-b-sub').textContent =
    'per completer · ' + fmt.hours(r.track_b.total_hours) + ' total · $' + r.track_b.total_dollars_M_units.toFixed(2) + 'M';

  document.getElementById('stat-eligible').textContent = fmt.count(r.funnel.completed_engs);
  document.getElementById('stat-eligible-sub').textContent = 'TY25 Jan-Apr completed engs';

  document.getElementById('stat-gap').textContent = fmt.percent(r.consensus.gap_pct);
  document.getElementById('stat-gap-sub').textContent = 'Track A vs Track B';
}

function renderTracks(r) {
  const wrap = document.getElementById('results-body');
  clearChildren(wrap);

  // Volume context box (shared by both tracks)
  const volBox = el('div', { cls: 'track-box', style: { marginBottom: '16px', background: '#f6f9fc', padding: '12px 14px', borderRadius: '8px' } });
  volBox.appendChild(el('h3', { text: 'Volume Funnel — Annual → Completed', style: { fontSize: '13px', marginBottom: '8px', color: '#0a2540' } }));
  const tableV = el('table', { cls: 'result-table' });
  const tbV = el('tbody');
  tbV.appendChild(rowFn('Annual TTL FS engagements', fmt.count(r.funnel.annual_engs), ''));
  tbV.appendChild(rowFn('TY25 Jan-Apr peak share × eligibility', fmt.count(r.funnel.eligible_engs), ''));
  tbV.appendChild(rowFn('Completed engs (× completion rate)', fmt.count(r.funnel.completed_engs), '', 'subtotal'));
  tableV.appendChild(tbV);
  volBox.appendChild(tableV);
  wrap.appendChild(volBox);

  // Track A breakdown (per-completer)
  const trackBox = el('div', { cls: 'track-box track-a' });
  trackBox.appendChild(el('h3', { text: r.track_a.label, style: { fontSize: '14px', marginBottom: '8px', color: '#0a2540' } }));

  const measuredBaseline = DATA.actuals.measured_cst_reduction_per_completed_eng.value;
  const cohort = CURRENT.cohort_lift_multiplier;
  const sat = CURRENT.saturation_factor;

  const tableA = el('table', { cls: 'result-table' });
  const tbA = el('tbody');
  tbA.appendChild(rowFn('Measured baseline (3rd peak completed engs)', measuredBaseline.toFixed(2) + ' min/completer', ''));
  tbA.appendChild(rowFn('× Cohort lift', (cohort * 100).toFixed(0) + '%', ''));
  tbA.appendChild(rowFn('× Saturation factor', (sat * 100).toFixed(0) + '%', ''));
  tbA.appendChild(rowFn('= Min/completer at scale', r.track_a.min_per_completer.toFixed(2) + ' min', '', 'subtotal'));
  tbA.appendChild(rowFn('= Avg hrs/completer ★ HEADLINE', (r.track_a.min_per_completer / 60).toFixed(3) + ' hrs', '', 'total'));
  tbA.appendChild(rowFn('× Completed engs', fmt.count(r.funnel.completed_engs), ''));
  tbA.appendChild(rowFn('Total CST hours saved', fmt.hours(r.track_a.total_hours), '$' + r.track_a.total_dollars_M_units.toFixed(2) + 'M', 'subtotal'));
  tableA.appendChild(tbA);
  trackBox.appendChild(tableA);
  wrap.appendChild(trackBox);

  // Track B breakdown (per-completer, PRD original)
  const trackBoxB = el('div', { cls: 'track-box track-b', style: { marginTop: '16px' } });
  trackBoxB.appendChild(el('h3', { text: r.track_b.label, style: { fontSize: '14px', marginBottom: '8px', color: '#0a2540' } }));

  const tableB = el('table', { cls: 'result-table' });
  const tbB = el('tbody');
  const msgs = DATA.actuals.expert_messages_per_eng.value;
  const perMsgSec = CURRENT.prd_per_message_savings_secs;
  const haircut = CURRENT.haircut_factor;
  tbB.appendChild(rowFn('Messages per completer', msgs.toString(), ''));
  tbB.appendChild(rowFn('× Per-message savings (PRD)', (perMsgSec/60).toFixed(2) + ' min', ''));
  tbB.appendChild(rowFn('× Haircut factor', (haircut*100).toFixed(0) + '%', ''));
  tbB.appendChild(rowFn('= Min/completer (PRD logic)', r.track_b.min_per_completer.toFixed(2) + ' min', '', 'subtotal'));
  tbB.appendChild(rowFn('= Avg hrs/completer ★ HEADLINE', (r.track_b.min_per_completer / 60).toFixed(3) + ' hrs', '', 'total'));
  tbB.appendChild(rowFn('× Completed engs', fmt.count(r.funnel.completed_engs), ''));
  tbB.appendChild(rowFn('Total CST hours saved', fmt.hours(r.track_b.total_hours), '$' + r.track_b.total_dollars_M_units.toFixed(2) + 'M', 'subtotal'));
  tableB.appendChild(tbB);
  trackBoxB.appendChild(tableB);
  wrap.appendChild(trackBoxB);

  // Comparison note
  const cmp = el('div', { cls: 'comparison-note', style: {
    marginTop: '16px', padding: '12px 14px', background: '#f0eeff', borderRadius: '8px',
    fontSize: '13px', borderLeft: '3px solid #635bff'
  }});
  const dir = r.track_a.total_hours > r.track_b.total_hours ? 'higher' : 'lower';
  cmp.appendChild(el('strong', { text: 'Track comparison: ' }));
  cmp.appendChild(document.createTextNode('Track A (measured) is '));
  cmp.appendChild(el('strong', { text: fmt.percent(r.consensus.gap_pct) }));
  cmp.appendChild(document.createTextNode(' ' + dir + ' than Track B (PRD original). '));
  if (r.consensus.gap_pct < 0.20) {
    cmp.appendChild(document.createTextNode('Tracks converge — confidence in size is high.'));
  } else if (r.consensus.gap_pct < 0.50) {
    cmp.appendChild(document.createTextNode('Modest divergence — consistent with experiment-to-rollout gap.'));
  } else {
    cmp.appendChild(document.createTextNode('Large divergence — re-examine assumptions for the larger track.'));
  }
  wrap.appendChild(cmp);
}

function rowFn(label, volume, money, cls) {
  const tr = el('tr', { cls: cls || '' });
  tr.appendChild(el('td', { text: label }));
  tr.appendChild(el('td', { text: volume }));
  tr.appendChild(el('td', { text: money }));
  return tr;
}

// ============== FUNNEL VIZ ==============
function renderFunnel(r) {
  const F = r.funnel;
  const stages = [
    { label: 'TTL FS Engagements (annual)', value: F.annual_engs },
    { label: 'TY25 Jan–Apr Peak Volume', value: F.peak_engs },
    { label: 'Eligible (chat-window first access)', value: F.eligible_engs },
    { label: 'Completed Engagements ★ (sizing base)', value: F.completed_engs },
    { label: 'One-Click Chat Opened (38% on completed)', value: F.opened },
    { label: 'AI Response Displayed (29% on completed)', value: F.displayed },
    { label: 'AI Response Sent', value: F.sent },
    { label: 'Sent Without Edit', value: F.unedited }
  ];

  const title = 'Engagement Funnel — Annual → Peak → Eligible → ★Completed → AI Sent';
  const barH = 28;
  const gap = 6;
  const w = 720;
  const h = 30 + stages.length * (barH + gap) + 10;
  const topMaxWidth = 540;
  const minBarWidth = 40;
  const inBarLabelMin = 240;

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
    const ratio = s.value / topVal;
    const proportional = topMaxWidth * Math.sqrt(ratio);
    return Math.max(minBarWidth, proportional);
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
      const compact = fmt.count(s.value);
      svg.appendChild(svgEl('text', {
        x: w / 2, y: y + barH / 2 + 4,
        'text-anchor': 'middle', 'font-size': 10, 'font-weight': 700, fill: 'white'
      }, compact));
      svg.appendChild(svgEl('text', {
        x: x + widthPx + 8, y: y + barH / 2 + 4,
        'text-anchor': 'start', 'font-size': 10, 'font-weight': 500, fill: '#0a2540'
      }, s.label + ' (' + pctLabel + ')'));
    }
  });

  wrap.appendChild(svg);
}

// ============== INIT ==============
async function init() {
  try {
    const resp = await fetch('data.json?v=3');
    DATA = await resp.json();
    buildHeader();
    buildPrdContext();
    buildActuals();
    buildAssumptions();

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
