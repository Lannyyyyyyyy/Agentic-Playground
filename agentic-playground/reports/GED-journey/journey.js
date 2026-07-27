(() => {
  "use strict";
  // NOTE: all rendered content originates from the author-controlled, static data.json
  // (no user input, no URL params, no network-fetched untrusted data). innerHTML is safe by construction here.
  const fmt = (n) => n.toLocaleString("en-US");
  let DATA = null;
  let current = "detach";   // default to the largest-leak outcome so the problem shows first
  let mode = "all";

  fetch("data.json?v=1").then(r => r.json()).then(d => { DATA = d; init(); })
    .catch(e => { document.getElementById("title").textContent = "Failed to load data.json"; console.error(e); });

  function init() {
    document.getElementById("title").textContent = DATA.meta.title;
    document.getElementById("subtitle").textContent = DATA.meta.subtitle;
    document.getElementById("footer").innerHTML =
      "Sources: " + DATA.meta.sources + "<br>" + DATA.meta.tax_year +
      " &middot; pulled " + DATA.meta.data_pull_date +
<LINE REDACTED FOR PUBLIC CLONE>
    renderFunnel();
    renderTabs();
    renderInsight();
    wireMode();
    render();
  }

  function renderFunnel() {
    const t = DATA.top_line;
    document.getElementById("reach-total").textContent = fmt(t.reach_review_total) + " FS customers";
    const bar = document.getElementById("funnel-bar");
    const fileFlex = Math.max(t.file.pct_of_reach, 60);     // visually cap so the abandon segment stays legible
    const abFlex = Math.max(t.abandon.pct_of_reach, 22);
    bar.innerHTML =
      '<div class="fb-seg fb-file" style="flex:' + fileFlex + '">' +
        '<span class="fb-pct">' + t.file.pct_of_reach + '%</span>' +
        '<span class="fb-lab">' + t.file.label + ' &middot; ' + fmt(t.file.n) + '</span>' +
      '</div>' +
      '<div class="fb-seg fb-abandon" style="flex:' + abFlex + '">' +
        '<span class="fb-pct">' + t.abandon.pct_of_reach + '%</span>' +
        '<span class="fb-lab">' + t.abandon.label + ' &middot; ' + fmt(t.abandon.n) + '</span>' +
      '</div>';
    const s = DATA.abandon_split;
    document.getElementById("abandon-split").innerHTML =
      '<div class="as-chip detach"><div class="as-n">' + fmt(s.detach.n) + ' <span style="font-size:13px">(' + s.detach.pct_of_abandon + '%)</span></div><div class="as-l">' + s.detach.label + '</div></div>' +
      '<div class="as-chip wip"><div class="as-n">' + fmt(s.wip.n) + ' <span style="font-size:13px">(' + s.wip.pct_of_abandon + '%)</span></div><div class="as-l">' + s.wip.label + '</div></div>';
  }

  function renderTabs() {
    const tabs = document.getElementById("outcome-tabs");
    tabs.innerHTML = DATA.outcomes.map(function(o) {
      const vol = o.id === "file"
        ? (o.pct_of_reach + "% &middot; " + fmt(o.n))
        : (o.pct_of_abandon + "% of abandon &middot; " + fmt(o.n));
      return '<button class="otab ' + o.id + ' ' + (o.id===current?'active':'') + '" data-id="' + o.id + '">' +
        '<span class="ot-top"><span class="ot-dot"></span><span class="ot-name">' + o.label + '</span></span>' +
        '<span class="ot-vol">' + vol + '</span>' +
      '</button>';
    }).join("");
    tabs.querySelectorAll(".otab").forEach(function(b) {
      b.addEventListener("click", function() { current = b.dataset.id; mode = "all"; syncTabs(); render(); });
    });
  }
  function syncTabs() {
    document.querySelectorAll(".otab").forEach(function(b){ b.classList.toggle("active", b.dataset.id === current); });
  }

  function wireMode() {
    document.querySelectorAll(".mt-btn").forEach(function(b) {
      b.addEventListener("click", function() { mode = b.dataset.mode;
        document.querySelectorAll(".mt-btn").forEach(function(x){ x.classList.toggle("active", x === b); });
        renderBanner(); });
    });
  }

  function outcome() { return DATA.outcomes.find(function(o){ return o.id === current; }); }

  function render() {
    const o = outcome();
    const mt = document.getElementById("mode-toggle");
    mt.hidden = (o.id === "file");
    if (!mt.hidden) { mode = "all"; document.querySelectorAll(".mt-btn").forEach(function(x){ x.classList.toggle("active", x.dataset.mode === "all"); }); }
    renderBanner();
    renderLanes(o);
    renderVerbatims(o);
  }

  function renderBanner() {
    const o = outcome();
    const banner = document.getElementById("bp-banner");
    banner.className = "bp-outcome-banner " + o.tone;
    let extra = "";
    if (mode === "vocal") extra = ' &nbsp;&middot;&nbsp; <span style="font-weight:600;opacity:.92">Vocal lens: ' + fmt(DATA.engagement_mode.vocal.n) + ' (' + DATA.engagement_mode.vocal.pct_of_abandon + '%) &mdash; ' + DATA.engagement_mode.vocal.desc + '</span>';
    if (mode === "silent") extra = ' &nbsp;&middot;&nbsp; <span style="font-weight:600;opacity:.92">Silent lens: ' + fmt(DATA.engagement_mode.silent.n) + ' (' + DATA.engagement_mode.silent.pct_of_abandon + '%) &mdash; ' + DATA.engagement_mode.silent.desc + '</span>';
    banner.innerHTML = '<b>' + o.label + '</b> &mdash; ' + o.one_line + extra;
  }

  function renderLanes(o) {
    const stages = DATA.stages;
    const stageHTML = stages.map(function(st, i) {
      const c = o.customer_lane.find(function(x){ return x.stage === st; }) || {};
      const e = o.expert_lane.find(function(x){ return x.stage === st; }) || {};
      return '<div class="stage-col">' +
        '<div class="stage-head">' + (i+1) + '. ' + st + '</div>' +
        '<div class="cell cust">' +
          (c.feel ? '<span class="feel">' + c.feel + '</span>' : "") +
          '<div class="act">' + (c.action || "") + '</div>' +
          '<div class="det">' + (c.detail || "") + '</div>' +
        '</div>' +
        '<div class="cell exp">' +
          '<span class="role">Expert</span>' +
          '<div class="act">' + (e.action || "") + '</div>' +
          '<div class="det">' + (e.detail || "") + '</div>' +
        '</div>' +
      '</div>';
    }).join("");
    document.getElementById("lane-stages").innerHTML = stageHTML;
  }

  function renderVerbatims(o) {
    const card = document.getElementById("verbatims-card");
    if (!o.verbatims || !o.verbatims.length) { card.hidden = true; return; }
    card.hidden = false;
    document.getElementById("vb-row").innerHTML = o.verbatims.map(function(v) {
      const txt = v.text.charAt(0) === "(" ? v.text : ("“" + v.text + "”");
      const spk = v.speaker === "system" ? "In-product notification" : v.speaker;
      return '<div class="vq ' + v.speaker + '">' +
        '<div class="vq-spk">' + spk + '</div>' +
        '<div class="vq-text">' + txt + '</div>' +
        '<div class="vq-note">' + v.note + '</div>' +
      '</div>';
    }).join("");
  }

  function renderInsight() {
    document.getElementById("ins-headline").textContent = DATA.insight.headline;
    document.getElementById("ins-points").innerHTML = DATA.insight.points.map(function(p){ return '<li>' + p + '</li>'; }).join("");
  }
})();
