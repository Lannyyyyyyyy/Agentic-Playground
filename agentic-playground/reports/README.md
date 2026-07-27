# Reports — Shareable HTML Dashboards

Interactive analyses and dashboards authored by [@<USER>](<REDACTED_INTERNAL_URL>). Every report below renders directly in your browser via GitHub Pages — **just click the "Open Report" link**.

> 💡 **How this works:** Reports are served from GitHub Pages at `<REDACTED_INTERNAL_HOST>/pages/<USER>/<USER>-agentic-playground/reports/`. If a freshly pushed report returns a 404, wait 1–2 minutes for Pages to rebuild, then refresh.

---

## Report Catalog

### 🧭 Strategy & Planning

<LINE REDACTED FOR PUBLIC CLONE>
Two senior-leader interactive briefs behind one **report switcher** (top-left toggle), light executive theme. **① Customer Success (ICS)** — the **$650M YoY OI** plan (OI waterfall, $427M efficiency levers, $1.83B budget); a **Finance Lens** from the ICS Strategic-Finance Atlas (dwong10): the three-shift pattern, **MCP-as-P&L-event / Expedia disintermediation risk**, **fund/starve/test ledger**, threats (**Basis**, **Thrive-Crete**), the **produce→underwrite** expert redraw + 4 design traps, and the **760→680 FTE** right-sizing; AI-vs-Human ownership matrix + three-tier HI model; risk watch list; sortable metric table. **② Consumer Group (CG)** — the FY27 plan to become the **daily financial assistant** across TurboTax + Credit Karma + Money: the deliberate **−$134M tax-lineup trade**, category-growth removed from the base plan, the three priorities (**Transform DIY Tax · Breakthrough Assisted · Platform Flywheel**), customer/market context, **Platform ARPC $189→$203** North Star, drivers table, and a risk watch list. Each report has its own 8 tabs and sortable tables; all data embedded, no live connection.
<LINE REDACTED FOR PUBLIC CLONE>

---

### 📚 EOS Learnings — AE Concierge TY25 End-of-Season

> All season-end analyses for the AE Concierge TY25 program live in [`EOS Learnings/`](EOS%20Learnings/). These three reports together tell the full TY25 story: what changed, what worked, and the cleanest causal read on incrementality.

#### AE Concierge TY25 — Season Story (Timeline & KPI Deltas)
Interactive Figma timeline showing the 20 operational changes that shaped TY25, paired with measured KPI deltas. Covers IVR/routing (Option 2 routing, queue expansions), marketing (LSA pause, $150 offer), product (Concierge v3.5, SFDC upgrades), OPS (SD outbound shift), SAS/SQS quality frameworks, and the 7 highest-impact outbound campaigns (Post Auth Pre Engage, <REDACTED_CAMPAIGN>, TY25 Retention, WIP Client Review, Fresh Entitlements WIP, <REDACTED_CAMPAIGN>, Early Abandoners). Full-width interactive Figma board embedded.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](EOS%20Learnings/<REDACTED_GDOC_ID>.html) · [Figma board](https://www.figma.com/board/CHzkm2zB2WErtE0PipBj0l/) · _Added 2026-04-21_

#### AE Concierge TY25 — End of Season Recap
Full-season (Nov 15, 2025 → Apr 16, 2026) recap of the AE Concierge program. Topline KPIs, FS S2C comparison vs regular FS (AE Online, Non-AE), ET2S/S2C by concierge mechanic (appt sched, warm transfer, other), SKU mix of starts/completes, and **per-marketing-channel FS S2C analysis testing selection vs treatment effect**. Includes exec summary with key celebrations.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](EOS%20Learnings/ae-concierge-eos-recap-2026-04-16.html) · _Updated 2026-04-21_

#### AE Concierge TY25 — Latest Incrementality Read ⭐
**Cleanest, most recent incrementality read.** Two-question framing: **(1) ET2S** compared within AE channels (Concierge vs Online vs Mixed) — Concierge alone ≈ Online alone (ATT −0.6 pp); Mixed (Online + Concierge) lifts +28.3 pp ATT vs Online, the program's distinctive value. **(2) S2C** compared against Non-AE — Mixed +44.9 pp, Online +33.9 pp, Concierge +24.9 pp halo. PYS-stratified ATT throughout. TY26 takeaway: position Concierge as a complement to Online (compounding), not a substitute.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](EOS%20Learnings/<REDACTED_GDOC_ID>.html) · _Added 2026-04-29_

---

### 📊 AE Concierge — Performance & Operational Dashboards

#### Virtual Concierge Metrics — Interactive Daily KPI Dashboard ⭐
Interactive daily KPI book for the Virtual Concierge program (FH / ORL / SD + Total). Pick a **preset window** (Yesterday / Last 7 Days / Last 30 Days / MTD / YTD), a **specific day**, or a **custom date range** — all 14 metrics recompute client-side (Customers Handled, AHT, SQS, SAS, Transfer Rate, Appt Rate, FS Warm Transfer, Appt+Transfer, Assisted Starts, Franchise) with color-coding vs target. Three expandable **drilldowns**: transfer-destination breakdown, SAS individual marker scores, and SQS individual marker scores. ORL auto-hides when a selection has no Orlando data. Rates pooled exactly from daily numerator/denominator; refreshed daily via Superglue (PT timestamp + contact in footer).
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · _Added 2026-06-10_

#### Inbound Concierge Volume Planning — Peak / Post-Peak Toggle
Inbound call volume dashboard with a toggle between **Peak Season** (Nov 17, 2025 – Apr 16, 2026; 201,914 calls / 132 active days) and **Post-Peak** (Apr 17, 2026 – May 28, 2026; 7,306 calls / 41 active days). MECE-filtered to FH / Orlando / SD concierge queues only. Includes Pacific-time heatmap, customer local-time heatmap, HOO coverage, and after-hours callback rate. Notable post-peak signals: peak day shifts Monday → Wednesday, HOO % and callback rate stay remarkably stable (~85% / ~20%).
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](inbound-concierge-volume-planning.html) · _Renamed 2026-06-01 · Updated 2026-05-29_

---

### 📞 IVR / Routing Analyses

#### IVR Prompt 1 vs 2 — Customer Intent, Conversion & VOC Analysis
Compares outcomes for customers who pressed 1 vs 2 on the concierge IVR prompt. Customer intent signals, downstream conversion, and VOC themes that informed the Press 2 → Product Support re-route decision (2026-04-10).
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](ivr-prompt-completion-analysis.html) · _Updated 2026-04-07_

#### Concierge → Product Support Transfer Analysis
Breakdown of concierge transfers to Product Support (3/4 – 3/18, 2026). Volume, reasons, and downstream impact.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](ps-transfer-dashboard.html) · _Updated 2026-04-07_

---

### 🧪 Experiment Reads

#### FS WIP Detach / Unassign Test — Statistical Analysis
Full statistical test read for the FS WIP detach/unassign experiment. Includes confidence intervals and decision recommendation.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](detach-test-full-read.html) · _Updated 2026-04-07_

---

### 🔧 Operations Analyses

#### Concierge Handle-Rate Drop & Contact-Driver RCA (Jun 29–Jul 1) ⭐ NEW
Root-cause analysis of the concierge handle-rate drop into the red (~80–82% on Jun 29–30, down from a steady 92–96%) driven by a ~2× inbound volume surge to the `<REDACTED_QUEUE>` queue. Uses the AE Concierge Agent's canonical handle-rate definition. **Layer-2 drill-down reads 871 raw call transcripts** and finds the surge is an **outbound-generated callback wave** — 30.7% of surge calls are customers returning a missed concierge call/text ("I got a call from you guys, don't know what it was about"), up from a 20.2% baseline (2.7× jump, ~50→134/day), accounting for nearly the entire volume increase. Includes daily handle-rate chart, outbound→inbound loop, hour-of-day capacity gap, driver mix, redacted verbatims, and staffing + experience recommendations.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](concierge-handle-rate-surge-2026-07-02.html) · _Added 2026-07-02_

#### Bulk Unassign — Customer Status Analysis
Customer-status analysis of bulk unassign events.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](bulk-unassign-viz.html) · _Updated 2026-04-07_

#### FS WIP — Unassigned Reauth Analysis
Reauthentication analysis for unassigned FS WIP customers.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](reauth-viz.html) · _Updated 2026-04-07_

#### FS Appointment Call Analysis (TY25)
Call-behavior analysis for FS appointments.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](fs-callback-analysis.html) · _Updated 2026-04-07_

#### FS Expert → Customer Callback Analysis (TY25)
Expert-initiated callback patterns and outcomes.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](fs_callback_analysis.html) · _Updated 2026-03-30_

---

### 🛠️ Tooling & Infrastructure

#### AE Concierge Agent — Team Presentation
Team presentation deck on the AE Concierge Agent (Claude Code-native, 3-layer knowledge graph, scheduled tasks integration).
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](<REDACTED_GDOC_ID>.html) · _Added 2026-04-29_

#### Scheduled Tasks Dashboard
Live dashboard for routines registered with the `scheduled-tasks` MCP server. Lists all 6 cron-driven tasks (daily KPI digest, thread monitor, forum monitor, context sync, staleness check, expert reassignment), their next-run times, and health badges (Healthy / Stale / Broken / Disabled). Click any row to inspect the underlying SKILL.md. Tier C action buttons copy ready-to-paste prompts for **Run Now**, **Disable**, **Enable**, **Edit Schedule**, and **Inspect** — turns Claude Code into a remote-control panel for your scheduled agents. Embedded JSON snapshot refreshes on demand by asking Claude *"refresh schedule dashboard data"*.
🔗 **[Open Report](<REDACTED_INTERNAL_URL>)** · [source](schedule.html) · _Added 2026-04-28_

---

## Quick Index

| # | Report | Last Updated | Link |
|---|--------|-------------:|------|
| 1 | 🧭 ⭐ **ICS FY27 — Ecosystem Narrative: Critical Points & Key Strategies** | 2026-07-06 | [Open](<REDACTED_INTERNAL_URL>) |
| 2 | 🔧 ⭐ **Concierge Handle-Rate Drop & Driver RCA** (outbound callback loop) | 2026-07-02 | [Open](<REDACTED_INTERNAL_URL>) |
| 3 | 📊 ⭐ **Virtual Concierge Metrics — Daily KPI Dashboard** (auto-refreshed daily) | 2026-06-10 | [Open](<REDACTED_INTERNAL_URL>) |
| 4 | Inbound Concierge Volume Planning | 2026-06-01 | [Open](<REDACTED_INTERNAL_URL>) |
| 5 | 📚 **EOS:** ⭐ AE Concierge Latest Incrementality Read (current) | 2026-04-29 | [Open](<REDACTED_INTERNAL_URL>) |
| 6 | AE Concierge Agent — Team Presentation | 2026-04-29 | [Open](<REDACTED_INTERNAL_URL>) |
| 7 | **Scheduled Tasks Dashboard** | 2026-04-28 | [Open](<REDACTED_INTERNAL_URL>) |
| 8 | 📚 **EOS:** AE Concierge TY25 Season Story (Timeline) | 2026-04-21 | [Open](<REDACTED_INTERNAL_URL>) |
| 9 | 📚 **EOS:** AE Concierge TY25 End-of-Season Recap | 2026-04-21 | [Open](<REDACTED_INTERNAL_URL>) |
| 10 | IVR Prompt 1 vs 2 Analysis | 2026-04-07 | [Open](<REDACTED_INTERNAL_URL>) |
| 11 | Concierge → PS Transfer Analysis | 2026-04-07 | [Open](<REDACTED_INTERNAL_URL>) |
| 12 | FS WIP Detach/Unassign Test Read | 2026-04-07 | [Open](<REDACTED_INTERNAL_URL>) |
| 13 | Bulk Unassign — Customer Status | 2026-04-07 | [Open](<REDACTED_INTERNAL_URL>) |
| 14 | FS WIP Reauth Analysis | 2026-04-07 | [Open](<REDACTED_INTERNAL_URL>) |
| 15 | FS Appointment Call Analysis | 2026-04-07 | [Open](<REDACTED_INTERNAL_URL>) |
| 16 | FS Expert → Customer Callback Analysis (legacy) | 2026-03-30 | [Open](<REDACTED_INTERNAL_URL>) |

---

## More in this folder

Grouped artifacts with their own catalogs or entry points:

- 💰 **[`Sizing/`](Sizing/)** — 5 interactive what-if sizing calculators (After-Hours Voice Concierge, RISA/FS Abandonment, LiveChat, One-Click Chat Reply, SMS). Catalog: [`Sizing/README.md`](Sizing/README.md)
- 🧮 **RISA artifacts** — [`GED-deck/`](GED-deck/) pitch deck · [`GED-journey/`](GED-journey/) Client Review journey blueprint · [`GED/`](GED/) WIP-vs-Detached dashboard (pipeline lives at repo root [`GED/`](../GED))
- 🔍 **Customer Cornerstone** — [`Customer Cornerstone/`](Customer%20Cornerstone/) client-review dashboards (no-space mirror [`customer-cornerstone/`](customer-cornerstone/) for older links, plus legacy [`customer-cornerstone.html`](customer-cornerstone.html))
- 🐱 **[`AI Hump Day/`](AI%20Hump%20Day/)** — ⚠️ legacy static mirror (May 2026); the live dashboard/sessions/forum/sign-ups are served from the top-level [`/AI Hump Day/`](../AI%20Hump%20Day) folder

---

## Folder Layout

```
reports/
├── README.md                          ← you are here
<LINE REDACTED FOR PUBLIC CLONE>
├── EOS Learnings/                     ← 📚 AE Concierge TY25 season-end analyses
│   ├── <REDACTED_GDOC_ID>.html
│   ├── ae-concierge-eos-recap-2026-04-16.html
│   └── <REDACTED_GDOC_ID>.html
├── Concierge/
│   └── virtual-concierge-metrics/     ← 📊 daily interactive VCM dashboard (Superglue-refreshed)
├── Sizing/                            ← 💰 5 interactive sizing calculators (own README catalog)
├── GED/ · GED-deck/ · GED-journey/    ← 🧮 RISA dashboard, pitch deck, journey blueprint
├── Customer Cornerstone/              ← 🔍 client-review dashboards (mirror: customer-cornerstone/)
├── AI Hump Day/                       ← ⚠️ legacy static mirror — live copy at top-level /AI Hump Day/
└── *.html                             ← standalone dashboards & analyses
```

---

## Contributing a New Report

To add a new shareable report:

1. Author the HTML locally, keeping it self-contained (inline CSS/JS, no external dependencies beyond CDN libraries).
2. Name it descriptively: `<topic>-<detail>-YYYY-MM-DD.html` (kebab-case, ISO date).
3. Decide placement:
   - **EOS / season-end AE Concierge analyses** → `reports/EOS Learnings/`
   - **Sizing calculators** → `reports/Sizing/<name>/` (and add it to `Sizing/README.md`)
   - **Multi-file interactive reports** → their own subfolder with an `index.html`
   - **Everything else** → `reports/` root
4. Push to the chosen path on `master` — Pages rebuilds in 1–2 minutes.
5. Add an entry to this README with the GitHub Pages URL and a one-paragraph description.

**Quick push via `gh` CLI (for files <1 MB):**

```bash
file=path/to/your-report.html
target_dir="reports"   # or "reports/EOS%20Learnings" for EOS files
content_b64=$(base64 -i "$file" | tr -d '\n')
gh api --hostname <REDACTED_INTERNAL_HOST> --method PUT \
  /repos/<USER>/<USER>-agentic-playground/contents/$target_dir/$(basename "$file") \
  -f message="Add <description>" \
  -f content="$content_b64" \
  -f branch="master"
```

For files ≥ 1 MB: clone the repo, copy the file, commit, and push.

---

_Maintained by [@<USER>](<REDACTED_INTERNAL_URL>). README auto-generated and updated whenever reports are added._
