/* Campaign DNIS Tracker — renders from data.json.
   All data-derived strings pass through esc() before HTML interpolation. */
(async function () {
  const data = await fetch("data.json").then(r => r.json());
  const meta = data.meta;
  const TARGET_QUEUE = meta.target_queue;

  // ---------- helpers ----------
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmtInt = n => n == null ? "—" : n.toLocaleString("en-US");
  const fmtPct = (num, den) => (!den ? "—" : (100 * num / den).toFixed(1) + "%");
  const fmtDur = s => {
    if (s == null || isNaN(s)) return "—";
    const m = Math.floor(s / 60), sec = Math.round(s % 60);
    return m + ":" + String(sec).padStart(2, "0");
  };
  const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const DAYS = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
  const parseISO = iso => { const [y, m, d] = iso.split("-").map(Number); return Date.UTC(y, m - 1, d); };
  const toISO = ms => new Date(ms).toISOString().slice(0, 10);
  const fmtShort = iso => { const d = new Date(parseISO(iso)); return MONTHS[d.getUTCMonth()] + " " + d.getUTCDate(); };
  const fmtLong = iso => { const d = new Date(parseISO(iso)); return DAYS[d.getUTCDay()] + ", " + MONTHS[d.getUTCMonth()] + " " + d.getUTCDate(); };
  const calendar = (startISO, endISO) => {
    const out = []; for (let t = parseISO(startISO); t <= parseISO(endISO); t += 86400000) out.push(toISO(t));
    return out;
  };
  const css = v => getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(v).trim();
  const niceTicks = max => {
    if (max <= 0) return { max: 4, ticks: [0, 1, 2, 3, 4] };
    const raw = max / 4, pow = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 5, 10].map(k => k * pow).find(s => s * 4 >= max) || 10 * pow;
    const top = Math.ceil(max / step) * step;
    const ticks = []; for (let v = 0; v <= top; v += step) ticks.push(v);
    return { max: top, ticks };
  };

  // ---------- aggregate campaign rows (per-day across queues) ----------
  const campRows = data.campaign_daily || [];
  const campByDay = new Map();
  for (const r of campRows) {
    const a = campByDay.get(r.dt) || { dt: r.dt, contacts: 0, offered: 0, handled: 0, abandoned: 0, handleSec: 0, queueSec: 0 };
    a.contacts += r.contacts; a.offered += r.offered; a.handled += r.handled; a.abandoned += r.abandoned;
    a.handleSec += (r.aht_sec || 0) * r.handled;
    a.queueSec += (r.asa_sec || 0) * r.offered;
    campByDay.set(r.dt, a);
  }
  const campDays = [...campByDay.values()].sort((a, b) => a.dt < b.dt ? -1 : 1);
  const totals = campDays.reduce((t, d) => ({
    contacts: t.contacts + d.contacts, offered: t.offered + d.offered, handled: t.handled + d.handled,
    abandoned: t.abandoned + d.abandoned, handleSec: t.handleSec + d.handleSec, queueSec: t.queueSec + d.queueSec
  }), { contacts: 0, offered: 0, handled: 0, abandoned: 0, handleSec: 0, queueSec: 0 });
  const misroutes = campRows.filter(r => r.queue !== TARGET_QUEUE);
  const live = campDays.length > 0;

  // ---------- header / meta (textContent — no HTML needed) ----------
  $("meta-dnis").textContent = meta.campaign_dnis_display + " " + meta.campaign_dnis;
  $("meta-queue").textContent = TARGET_QUEUE;
  $("meta-source").textContent = meta.source_table;
  $("foot-source").textContent = meta.source_table;
  $("meta-through").textContent = meta.data_through_pst;
  $("meta-generated").textContent = String(meta.generated_at_utc).replace("T", " ").replace("Z", " UTC");
  document.querySelectorAll(".dnis-inline").forEach(el => el.textContent = meta.campaign_dnis);

  const badge = $("status-badge");
  if (live) {
    badge.textContent = "Live — first call " + fmtShort(meta.campaign_first_call || campDays[0].dt);
    badge.className = "badge badge-live";
  } else {
    badge.textContent = "Pre-launch · tracking armed";
    badge.className = "badge badge-prelaunch";
  }
  if (meta.notes && meta.notes.length) {
    const b = $("banner");
    b.hidden = false;
    for (const n of meta.notes) {
      const div = document.createElement("div");
      div.textContent = n;
      b.appendChild(div);
    }
  }

  // ---------- KPI tiles ----------
  const kpis = [
    { label: "Campaign calls", value: fmtInt(totals.contacts), sub: live ? "since " + fmtShort(campDays[0].dt) : "awaiting first call" },
    { label: "Handled", value: fmtInt(totals.handled), sub: "customer-handled" },
    { label: "Abandoned", value: fmtInt(totals.abandoned), sub: "queue-leg abandons" },
    { label: "Handle rate", value: fmtPct(totals.handled, totals.offered), sub: "handled ÷ offered" },
    { label: "ASA", value: totals.offered ? fmtDur(totals.queueSec / totals.offered) : "—", sub: "avg speed of answer" },
    { label: "AHT", value: totals.handled ? fmtDur(totals.handleSec / totals.handled) : "—", sub: "talk + hold + ACW" }
  ];
  $("kpi-row").innerHTML = kpis.map(k =>
    `<div class="kpi"><div class="kpi-label">${esc(k.label)}</div>` +
    `<div class="kpi-value${k.value === "—" || k.value === "0" ? " dim" : ""}">${esc(k.value)}</div>` +
    `<div class="kpi-sub">${esc(k.sub)}</div></div>`).join("");

  // ---------- tooltip ----------
  const tip = $("tooltip");
  const showTip = (html, x, y) => {
    tip.innerHTML = html; // callers build html exclusively from esc()'d strings + fixed markup
    tip.hidden = false;
    const r = tip.getBoundingClientRect();
    tip.style.left = Math.min(x + 14, window.innerWidth - r.width - 8) + "px";
    tip.style.top = Math.max(8, y - r.height - 12) + "px";
  };
  const hideTip = () => { tip.hidden = true; };
  const ttRow = (color, label, value) =>
    `<div class="tt-row"><span class="tt-dot" style="background:${esc(color)}"></span>${esc(label)}<span class="tt-num">${esc(value)}</span></div>`;

  // ---------- chart scaffolding ----------
  const W = 1000, H = 300, M = { t: 14, r: 16, b: 28, l: 48 };
  const plotW = W - M.l - M.r, plotH = H - M.t - M.b;
  const svgEl = (tag, attrs) => {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const k in attrs) el.setAttribute(k, attrs[k]);
    return el;
  };
  function frame(svg, days, yMaxInfo) {
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    const band = plotW / days.length;
    const x = i => M.l + i * band;
    const y = v => M.t + plotH * (1 - v / yMaxInfo.max);
    for (const t of yMaxInfo.ticks) {
      svg.appendChild(svgEl("line", { x1: M.l, x2: W - M.r, y1: y(t), y2: y(t), class: "gridline" }));
      const lb = svgEl("text", { x: M.l - 8, y: y(t) + 3.5, "text-anchor": "end", class: "axis-text" });
      lb.textContent = t.toLocaleString("en-US");
      svg.appendChild(lb);
    }
    const every = Math.max(1, Math.ceil(days.length / 10));
    days.forEach((d, i) => {
      if (i % every === 0 || i === days.length - 1) {
        const lb = svgEl("text", { x: x(i) + band / 2, y: H - 8, "text-anchor": "middle", class: "axis-text" });
        lb.textContent = fmtShort(d);
        svg.appendChild(lb);
      }
    });
    svg.appendChild(svgEl("line", { x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), class: "axis-line" }));
    return { band, x, y };
  }
  // bar path: 4px rounded data-end, square at baseline
  function barPath(cx, w, y0, y1) {
    const r = Math.min(4, w / 2, Math.max(0, y0 - y1));
    const xL = cx - w / 2, xR = cx + w / 2;
    if (y0 - y1 < 1) return null;
    return `M${xL},${y0} L${xL},${y1 + r} Q${xL},${y1} ${xL + r},${y1} L${xR - r},${y1} Q${xR},${y1} ${xR},${y1 + r} L${xR},${y0} Z`;
  }

  // ---------- Chart A: campaign daily bars ----------
  (function chartCampaign() {
    const svg = $("chart-campaign");
    const endISO = meta.data_through_pst;
    const startISO = live ? campDays[0].dt : toISO(parseISO(endISO) - 13 * 86400000);
    const days = calendar(startISO, endISO);
    const vals = new Map(campDays.map(d => [d.dt, d]));
    const yInfo = niceTicks(Math.max(4, ...days.map(d => (vals.get(d) || {}).contacts || 0)));
    const { band, x, y } = frame(svg, days, yInfo);
    const blue = css("--series-1") || "#2a78d6";
    const barW = Math.min(24, band * 0.68);
    days.forEach((d, i) => {
      const v = vals.get(d);
      if (v && v.contacts > 0) {
        const p = barPath(x(i) + band / 2, barW, y(0), y(v.contacts));
        if (p) svg.appendChild(svgEl("path", { d: p, fill: blue }));
      }
      const hit = svgEl("rect", { x: x(i), y: M.t, width: band, height: plotH, class: "bar-hit" });
      hit.addEventListener("mousemove", e => {
        const c = v || { contacts: 0, handled: 0, abandoned: 0 };
        showTip(`<div class="tt-date">${esc(fmtLong(d))}</div>` +
          ttRow(blue, "Calls", fmtInt(c.contacts)) +
          ttRow("transparent", "Handled", fmtInt(c.handled)) +
          ttRow("transparent", "Abandoned", fmtInt(c.abandoned)), e.clientX, e.clientY);
      });
      hit.addEventListener("mouseleave", hideTip);
      svg.appendChild(hit);
    });
    if (!live) $("campaign-empty").hidden = false;
  })();

  // ---------- Chart B: queue context (line) + campaign (bars) ----------
  (function chartContext() {
    const svg = $("chart-context");
    const qRows = data.queue_daily || [];
    if (!qRows.length) return;
    const qMap = new Map(qRows.map(r => [r.dt, r]));
    const days = calendar(qRows[0].dt, meta.data_through_pst);
    const yInfo = niceTicks(Math.max(...qRows.map(r => r.contacts)));
    const { band, x, y } = frame(svg, days, yInfo);
    const blue = css("--series-1") || "#2a78d6", orange = css("--series-2") || "#eb6834";
    const surface = css("--surface-2") || "#ffffff";

    // campaign bars
    const cMap = new Map(campDays.map(d => [d.dt, d]));
    const barW = Math.min(24, band * 0.68);
    days.forEach((d, i) => {
      const v = cMap.get(d);
      if (v && v.contacts > 0) {
        const p = barPath(x(i) + band / 2, barW, y(0), y(v.contacts));
        if (p) svg.appendChild(svgEl("path", { d: p, fill: blue }));
      }
    });

    // queue line — break segments on closed days
    const segs = [];
    let cur = [];
    days.forEach((d, i) => {
      const r = qMap.get(d);
      if (r) cur.push([x(i) + band / 2, y(r.contacts)]);
      else if (cur.length) { segs.push(cur); cur = []; }
    });
    if (cur.length) segs.push(cur);
    for (const seg of segs) {
      if (seg.length > 1) {
        const dAttr = "M" + seg.map(p => p[0] + "," + p[1]).join(" L");
        svg.appendChild(svgEl("path", { d: dAttr, fill: "none", stroke: orange, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
      }
      for (const p of seg)
        svg.appendChild(svgEl("circle", { cx: p[0], cy: p[1], r: 4, fill: orange, stroke: surface, "stroke-width": 2 }));
    }

    // crosshair + tooltip
    const hair = svgEl("line", { y1: M.t, y2: M.t + plotH, stroke: css("--border") || "#e4e3df", "stroke-width": 1, visibility: "hidden" });
    svg.appendChild(hair);
    const overlay = svgEl("rect", { x: M.l, y: M.t, width: plotW, height: plotH, fill: "transparent" });
    overlay.addEventListener("mousemove", e => {
      const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY;
      const loc = pt.matrixTransform(svg.getScreenCTM().inverse());
      const i = Math.max(0, Math.min(days.length - 1, Math.floor((loc.x - M.l) / band)));
      const d = days[i], q = qMap.get(d), c = cMap.get(d);
      const cx = x(i) + band / 2;
      hair.setAttribute("x1", cx); hair.setAttribute("x2", cx); hair.setAttribute("visibility", "visible");
      let html = `<div class="tt-date">${esc(fmtLong(d))}</div>`;
      html += ttRow(orange, "Queue total", q ? fmtInt(q.contacts) : "closed");
      html += ttRow(blue, "Campaign", fmtInt(c ? c.contacts : 0));
      if (q && c && c.contacts > 0) html += ttRow("transparent", "Share", fmtPct(c.contacts, q.contacts));
      showTip(html, e.clientX, e.clientY);
    });
    overlay.addEventListener("mouseleave", () => { hideTip(); hair.setAttribute("visibility", "hidden"); });
    svg.appendChild(overlay);

    $("legend-context").innerHTML =
      `<span class="legend-item"><span class="legend-linekey" style="background:${esc(orange)}"></span>Queue total inbound (all numbers)</span>` +
      `<span class="legend-item"><span class="legend-swatch" style="background:${esc(blue)}"></span>Campaign ${esc(meta.campaign_dnis)}</span>`;
  })();

  // ---------- misroute panel ----------
  if (misroutes.length) {
    $("misroute-card").hidden = false;
    $("misroute-table").innerHTML =
      "<thead><tr><th>Date</th><th>Queue</th><th>Calls</th><th>Handled</th><th>Abandoned</th></tr></thead><tbody>" +
      misroutes.map(r =>
        `<tr><td>${esc(fmtShort(r.dt))}</td><td style="text-align:left"><code>${esc(r.queue)}</code></td>` +
        `<td>${esc(fmtInt(r.contacts))}</td><td>${esc(fmtInt(r.handled))}</td><td>${esc(fmtInt(r.abandoned))}</td></tr>`).join("") +
      "</tbody>";
  }

  // ---------- campaign daily table ----------
  if (campDays.length) {
    $("campaign-table").innerHTML =
      "<thead><tr><th>Date</th><th>Calls</th><th>Handled</th><th>Abandoned</th><th>Handle rate</th><th>ASA</th><th>AHT</th></tr></thead><tbody>" +
      campDays.slice().reverse().map(d =>
        `<tr><td>${esc(fmtLong(d.dt))}</td><td>${esc(fmtInt(d.contacts))}</td><td>${esc(fmtInt(d.handled))}</td>` +
        `<td>${esc(fmtInt(d.abandoned))}</td><td>${esc(fmtPct(d.handled, d.offered))}</td>` +
        `<td>${esc(d.offered ? fmtDur(d.queueSec / d.offered) : "—")}</td><td>${esc(d.handled ? fmtDur(d.handleSec / d.handled) : "—")}</td></tr>`).join("") +
      "</tbody>";
  } else {
    $("campaign-table-empty").hidden = false;
  }

  // ---------- queue baseline table ----------
  (function queueTable() {
    const qRows = (data.queue_daily || []).slice().reverse();
    const cMap = new Map(campDays.map(d => [d.dt, d]));
    $("queue-table").innerHTML =
      "<thead><tr><th>Date</th><th>Queue inbound</th><th>Handled</th><th>Abandoned</th><th>Handle rate</th><th>ASA</th><th>AHT</th><th>Campaign calls</th><th>Campaign share</th></tr></thead><tbody>" +
      qRows.map(r => {
        const c = cMap.get(r.dt);
        return `<tr><td>${esc(fmtLong(r.dt))}</td><td>${esc(fmtInt(r.contacts))}</td><td>${esc(fmtInt(r.handled))}</td>` +
          `<td>${esc(fmtInt(r.abandoned))}</td><td>${esc(fmtPct(r.handled, r.offered))}</td>` +
          `<td>${esc(fmtDur(r.asa_sec))}</td><td>${esc(fmtDur(r.aht_sec))}</td>` +
          `<td class="${c ? "" : "dim"}">${esc(fmtInt(c ? c.contacts : 0))}</td>` +
          `<td class="${c ? "" : "dim"}">${c ? esc(fmtPct(c.contacts, r.contacts)) : "—"}</td></tr>`;
      }).join("") +
      "</tbody>";
  })();
})();
