# <USER>'s Agentic Playground

Hub for everything I'm building with Cursor and Claude Code — agents, automations, skills, and shareable HTML reports for the Activate Experts (AE) Concierge program and CG Data Analytics work.

> **TL;DR — the six things I work on:**
> 1. **AE Concierge AI Agent** — daily KPI digest, thread Q&A, deep dives. Two repos kept in sync.
> 2. **Virtual Concierge Metrics Automation** — server-side daily refresh of the concierge STO KPI book + interactive dashboard (now with a TYTD window).
> 3. **RISA — Return Insight Summary Agent** — explains YoY refund/owe changes in plain language; pipeline + pitch deck + sizing.
> 4. **Customer Cornerstone** — FS-abandoner research vaults: IDI testimony cross-examined against production data.
> 5. **AI Hump Day** — weekly AI shareout co-hosted with Minion the AI kitty; the whole season now runs on Minion's scheduled-task crew.
> 6. **HTML Reports, Strategy Briefs & Sizing Calculators** — stakeholder-facing analyses served via GitHub Pages.

---

## 📈 Latest developments & impact

| When | What shipped | Impact |
|---|---|---|
<LINE REDACTED FOR PUBLIC CLONE>
| **Jul 1–2** | **Concierge handle-rate RCA** — handle rate dropped into the red (~80–82% Jun 29–30 vs steady 92–96%); Layer-2 drill-down read **871 raw call transcripts** | Surge identified as an **outbound-generated callback loop**: 30.7% of surge calls were customers returning a missed concierge call/text vs a 20.2% baseline (~50→134/day) — fix is dialer/voicemail behavior, not staffing |
| **Jul 1** | **After-Hours Agentic Voice Concierge net-value sizing** (11x pilot) — 6-gate funnel with cost side, call pools reproduced from the data, ARPC blended from the cohort's own SKU mix | Peak mid-case **~$262K net value** (revenue $340K − 11x cost $78K, 4.3× ROI) — deliberately far below the PRD's $2.07M illustration, with every gate carrying a data anchor or benchmark |
| **Jun 17 – Jul 1** | **AI Hump Day sessions 2–4** shipped + the season made autonomous: Minion's scheduled-task crew (Tue news refresh w/ Inside-Intuit scan, Tue spotlight judge, Fri themed ritual, Wed hype post) + 30-min forum processor | Weekly production now runs itself — sessions archived with recordings & recaps at [sessions/](<REDACTED_INTERNAL_URL>); session 5 lands **Jul 8** |
| **Jun 9–10** | **Virtual Concierge Metrics automation**, end-to-end: validated SQL → Databricks notebook → daily Superglue job (IDPS runtime secrets) → auto-formatted Google Sheet tabs + interactive dashboard, mirrored to the CGCS Report Hub | The daily STO KPI book now refreshes **laptop-free**. Every Yesterday-window core metric reconciled **exactly** against the manually built sheet (Handled 217, AHT 9.3, SQS 94.3, SAS 61.3, …); Assisted Starts YTD exact at 35,279 |
| **Jun 2–5** | **RISA prototype + pitch** ("Accelerate the FS Last Mile"): deterministic YoY tax-change engine, native TaxML ingestion, Opus 4.6 grounded explainer, reveal-shock sizing calculator | Engine validated on a **10K stratified sample** (~78% of FS gets high-confidence output); verified end-to-end on real TY24/TY25 returns; sizing mid-case **$1.05M/yr** recoverable (range $301K–$3.2M) across 45,940 Client Review abandoners |
| **May 14 – Jun 3** | **Customer Cornerstone FS-abandoner cohort** completed | **8 core-abandoner IDI vaults (11 vaults total** incl. the pilot + boundary subjects**)**, each reconciled testimony-vs-production-data; 8 surface triggers collapsed into **3 root-cause archetypes**; 35 numbered findings + a public corrections log |
| **Jun 1–2** | **"Who Abandons" synthesis** | Of 45,940 TY25 Client Review abandoners: **59% had no TT prior-year anchor**; of FS-returning abandoners, **54% saw a worse YoY outcome** — it's the *change*, not the absolute number, that drives reveal shock |
| **May 13 →** | **AI Hump Day** moved in-repo and made self-running | launchd forum processor (30-min poll), DS-relevance news auto-picker, per-week session archives; season opener **Jun 10** in the new 45-minute format |

---

## 1. AE Concierge AI Agent (primary)

Claude Code-native data agent with a 3-layer knowledge graph for AE Concierge program analytics. Runs the daily 9am Slack KPI digest, answers digest-thread Q&A once daily, fields deep-dive analyses on demand (e.g. the Jul 1–2 handle-rate RCA below), and publishes shareable HTML dashboards.

**Lives in two repos — kept in sync via [`scripts/sync-to-team-repo.sh`](<REDACTED_INTERNAL_URL>) in the personal repo:**

| Repo | Branch | Purpose |
|---|---|---|
| 🟢 [<USER>/ae-concierge-agent](<REDACTED_INTERNAL_URL>) | `main` | Personal — <USER>'s working tree |
| 🟢 [<ORG>/<TEAM_REPO>/agents/ae-concierge](<REDACTED_INTERNAL_URL>) | `master` | Team — for teammates to install |
| 🔵 [<ORG>/<TEAM_REPO>/tree/live-context](<REDACTED_INTERNAL_URL>) | `live-context` | Shared Layer 3 context — daily Slack scrapes & GDoc snapshots, fanned out to all teammate installs |

**Architecture highlights:**
- 3-layer knowledge graph: structural (Layer 1) / curated (Layer 2) / live ephemeral (Layer 3)
- Daily KPI digest scheduled task via `caffeinate` + Claude Code local scheduler (9:05am PT)
- Daily digest-thread Q&A monitor at 9:15am PT (reduced from 15-min polling on 2026-06-23 to cut redundant runs)
- SessionStart hook auto-fetches shared Layer 3 for reader installs (no Slack scraping required for teammates)
- Validated against 36+ hard data rules ([`validated-facts.md`](<REDACTED_INTERNAL_URL>))

---

## 2. Virtual Concierge Metrics Automation 🆕

Automates the **Inbound metrics block** of the Virtual Concierge Metrics Google Sheet — the daily KPI book reviewed in the concierge STO meeting — and publishes an interactive dashboard. Fully server-side: **no laptop required**.

```
validated SQL ─→ Databricks notebook ─→ Superglue daily job (secrets fetched from IDPS at runtime)
                      ├─→ writes + auto-formats the daily sheet tab (color-coding, zebra, frozen headers)
                      └─→ publishes the interactive dashboard (+ daily mirror to the CGCS Report Hub)
```

- **One SQL, whole grid:** [`virtual_concierge_metrics.sql`](Virtual%20Concierge%20Metrics%20Automation/sql/virtual_concierge_metrics.sql) computes **13 metrics × 4 sites (Total / FH / ORL / SD) × 4 windows (Yesterday / Last 7 Days / YTD / TYTD)** as one tidy long table — the TYTD window (11/15 season floor) was added 2026-06-23. Seven companion drilldown SQLs cover daily components, transfer destinations, SAS/SQS markers, expert handoff, window handled counts, and phone sets.
- 📊 **[Interactive dashboard](<REDACTED_INTERNAL_URL>)** — preset windows (incl. TYTD) + single-day picker, Transfer/SAS/SQS drilldowns, **ITT-vs-target** view, concierge-restricted Expert Handoff, green/yellow/red color-coding vs target, and ORL auto-suppressed after Orlando's closure.
- **Validated against the sheet** (6/8 tab, reconciled 2026-06-09): every Yesterday/Total core metric matched exactly. The one known caveat (FS warm-transfer YTD straddles a mid-season queue rename) is documented in the [project README](Virtual%20Concierge%20Metrics%20Automation/README.md).
- Setup: [`SUPERGLUE_SETUP.md`](Virtual%20Concierge%20Metrics%20Automation/setup/SUPERGLUE_SETUP.md) — including the lowercase env-var parameter pattern and the IDPS secret fetch (Superglue jobs can't edit Base Params).

---

## 3. RISA — Return Insight Summary Agent (FS Last Mile) 🆕

Prototype agent that explains, in plain language, **why a customer's refund or balance due changed year-over-year** — every driver (income, withholding, credits, deductions, capital-gains / self-employment / NIIT mechanics) quantified and **summing exactly to the filed result**. Born directly out of the Cornerstone research below: the #1 abandonment trigger is reveal shock at Client Review with no explanation.

| Piece | Link | What it is |
|---|---|---|
| 🧮 Pipeline (runnable) | [`GED/`](GED) | TaxML XML adapter → deterministic insight engine → Opus 4.6 explainer (grounded + number-verified). Ships with synthetic samples. |
| 🎤 Pitch deck | [GED-deck](<REDACTED_INTERNAL_URL>) | "Accelerate the FS Last Mile" — abandoner verbatims → current-state gaps → live RISA demo → sizing |
| 🗺️ Journey blueprint | [GED-journey](<REDACTED_INTERNAL_URL>) | Dual customer × expert swimlanes at Client Review (File / Detach / WIP lanes) |
| 📊 WIP vs Detached | [reports/GED](<REDACTED_INTERNAL_URL>) | Corrected departure framing for the abandoner cohort |
| 💰 Sizing calculator | [ged-fs-abandonment](<REDACTED_INTERNAL_URL>) | z/f reveal-shock recovery model — **mid $1.05M/yr**, range $301K–$3.2M |

- The engine carries a per-customer **confidence flag** that gates the LLM: narrate high, caveat medium, suppress low. Any dollar figure the model emits that isn't in the source JSON is rejected and replaced with a safe template — **the engine owns the numbers; the model only owns the words.**
<LINE REDACTED FOR PUBLIC CLONE>

---

## 4. Customer Cornerstone Project

Deep-research program reconstructing individual FS customers' journeys — **IDI testimony cross-examined against production data** (PAM, clickstream, expert-internal chats, VOC) so every claim is verified, corrected, or formally retracted.

- **8 core FS-abandoner vaults** (11 total with the FS-completer pilot and two Desktop boundary subjects) — each a node/edge trajectory graph built with pre-snapshot discipline (data pulled *before* reading the transcript), plus a data-vs-testimony reconciliation.
- **Cohort synthesis** ([`ARCHETYPES_AND_SYNTHESIS.md`](Customer%20Cornerstone%20Project/data/ARCHETYPES_AND_SYNTHESIS.md)): 8 surface triggers collapse into **3 root-cause archetypes**, with a trait heatmap, intervention matrix, and population-scale context (14,674-customer cohort).
- **35 numbered findings** in [`PROJECT_LEARNINGS.md`](Customer%20Cornerstone%20Project/PROJECT_LEARNINGS.md) — e.g. the **Correctness–Satisfaction Inversion** (the more comforting competitor answer can be the wrong one) and at-risk-queue routing failures.
- **Corrections log** — an honest-methodology audit trail: a fabricated price anchor was caught by backstop PAM audit, formally retracted, and its vocab type invalidated. Pre-snapshot discipline = clean vaults; narrative-first = fabrication risk.
- Explore: [Vault viewer](<REDACTED_INTERNAL_URL>) · [Client Review journey map](<REDACTED_INTERNAL_URL>) · [WIP vs Detached](<REDACTED_INTERNAL_URL>) · [legacy dashboard](<REDACTED_INTERNAL_URL>)

---

## 5. AI Hump Day 🐱

Weekly AI shareout (**Wednesdays 12:15–1:00 PM PT**, `#ai-hump-day`) co-hosted with **Minion** — an AI kitty agent who runs the dashboard, picks the news and meme, judges the weekly spotlight, and processes forum submissions. The whole production system lives in [`AI Hump Day/`](AI%20Hump%20Day):

- 🎤 [Live dashboard](<REDACTED_INTERNAL_URL>) · 📅 [Session archive](<REDACTED_INTERNAL_URL>) · 🙋 [Sign-ups](<REDACTED_INTERNAL_URL>) · 💬 [Open Forum](<REDACTED_INTERNAL_URL>)
- **Self-running via Minion's scheduled-task crew:** Tuesday news refresh (external feeds + a fresh **Inside Intuit** scan of 4 Slack channels), Tuesday 10am spotlight judge (picks Friday's themed-thread winner — never the host), Tuesday meme auto-pick, Wednesday-morning hype post, and a Friday-noon themed ritual post (6 rotating themes + seed example). A `launchd` job polls forum submissions every 30 minutes (GitHub Actions are disabled at the org level, so processing runs server-side on a Mac); the archiver freezes each week's dashboard + meme + recording + recap forever.
- **DS-relevance news scorer** auto-picks the week's items (favors agent/Claude practitioner content, demotes IPO/funding noise) — rendered as **Big News**, **For Data Scientists**, and **Inside Intuit**.
- Season status: **sessions 1–4 archived** (Jun 10 · Jun 17 · Jun 24 · Jul 1 "Episode IV: A New Pipeline"); **session 5 lands Jul 8** in the 45-minute format (Shareout 10 → Sign-ups → Open Forum 27).

---

## 6. HTML Reports

All shareable reports live in [`/reports`](reports) (catalog: [`reports/README.md`](reports/README.md)) and are served via **GitHub Pages**:
**<REDACTED_INTERNAL_URL>

### Strategy & Planning 🆕

- 📄 [ICS FY27 — Ecosystem Narrative: Critical Points & Key Strategies](<REDACTED_INTERNAL_URL>) — senior-leader interactive brief on the FY27 plan: $650M OI waterfall, Finance Lens, expert-model redraw, AI-vs-Human ownership matrix, risk watch list

### AE Concierge — Operational

- 📄 [Concierge Handle-Rate Drop & Contact-Driver RCA (Jun 29–Jul 1)](<REDACTED_INTERNAL_URL>) 🆕 — 871 transcripts read; the surge is an outbound-generated callback loop, not a staffing problem
- 📄 [Inbound Concierge Volume Planning](<REDACTED_INTERNAL_URL>) — renamed from "Concierge Dashboard"; MECE-filtered and FS-Concierge-scoped, with a Peak/Post-Peak toggle, HOO% (Mon–Sat 8a–6p, Sun 8a–5p PT), and after-hours callback rate
- 📄 [Virtual Concierge Metrics](<REDACTED_INTERNAL_URL>) — daily interactive dashboard (Section 2)
- 📄 [Agent Presentation (2026-04-29)](<REDACTED_INTERNAL_URL>) — agent architecture overview deck

### AE Concierge — End-of-Season Learnings

[`reports/EOS Learnings/`](reports/EOS%20Learnings) — TY25 retrospectives and incrementality reads.

- 📄 [End-of-Season Recap — TY25 (11/15/2025 – 4/16/2026)](<REDACTED_INTERNAL_URL>)
- 📄 [TY25 Season Timeline (2026-04-21)](<REDACTED_INTERNAL_URL>)
- 📄 [Incrementality — Latest (2026-04-29)](<REDACTED_INTERNAL_URL>)

### Operations & Routing

- 📄 [Bulk Unassign Viz](<REDACTED_INTERNAL_URL>)
- 📄 [Detach Test Full Read](<REDACTED_INTERNAL_URL>)
- 📄 [FS Callback Analysis](<REDACTED_INTERNAL_URL>)
- 📄 [IVR Prompt Completion Analysis](<REDACTED_INTERNAL_URL>)
- 📄 [PS Transfer Dashboard](<REDACTED_INTERNAL_URL>)
- 📄 [Reauth Viz](<REDACTED_INTERNAL_URL>)
- 📄 [Scheduled Tasks Dashboard](<REDACTED_INTERNAL_URL>) — auto-refreshed daily at 9:37 AM PT

### RISA & Customer Cornerstone

Linked from Sections 3 and 4 above (`reports/GED*`, `reports/customer-cornerstone/`, `reports/Customer Cornerstone/`).

---

## 7. Sizing Calculators

Interactive what-if reports — Funnel/TAM/PRD-style sizing with locked actuals and adjustable assumptions, built via my `interactive-sizing-calculator` skill (maintained in `~/.claude/skills/` and the [CGDS Open Market](<REDACTED_INTERNAL_URL>)).

[`reports/Sizing/`](reports/Sizing) — see the [Sizing catalog README](reports/Sizing/README.md) for the latest list.

| Calculator | Folder |
|---|---|
| 🆕 After-Hours Agentic Voice Concierge (11x pilot, net value) | [`reports/Sizing/afterhours-voice-concierge/`](reports/Sizing/afterhours-voice-concierge) |
| RISA / FS Client Review Abandonment (reveal-shock recovery) | [`reports/Sizing/ged-fs-abandonment/`](reports/Sizing/ged-fs-abandonment) |
| LiveChat Concierge | [`reports/Sizing/livechat-concierge/`](reports/Sizing/livechat-concierge) |
| One-Click Chat Reply | [`reports/Sizing/one-click-chat-reply/`](reports/Sizing/one-click-chat-reply) |
| SMS Concierge | [`reports/Sizing/sms-concierge/`](reports/Sizing/sms-concierge) |

---

## 8. Automations (daily-running)

| Automation | What it does | Runs on |
|---|---|---|
| 🤖 [Virtual Concierge Metrics](Virtual%20Concierge%20Metrics%20Automation) | Daily STO sheet tab + interactive dashboard publish | **Superglue** (server-side, laptop-free) |
| 🤖 [Concierge KPI Automation](Concierge%20KPI%20Automation) | Daily concierge KPI Slack digest (9:05 AM PT) + thread Q&A monitor (9:15 AM PT daily) | Local scheduled tasks |
| 🤖 [STO Concierge Automation](STO%20Concierge%20Automation) | Auto-updates the AE STO sheet's concierge section | `launchd` |
| 🤖 [AI Hump Day forum processor](AI%20Hump%20Day/scripts) | GitHub Issues → forum topics, every 30 min | `launchd` |
| 🤖 AI Hump Day — Minion's crew | Tue news refresh (3 PM, incl. Inside Intuit) · Tue spotlight judge (10 AM) · Tue meme auto-pick (3:30 PM) · Wed hype post · Fri themed ritual (noon) | Claude Code scheduled tasks |
| 🤖 Scheduled-tasks dashboard refresh | Rebuilds [schedule.html](<REDACTED_INTERNAL_URL>) from live task state | Claude Code cron, 9:37 AM PT |

> Note: the AE Concierge AI Agent (Section 1) supersedes the standalone KPI Automation for daily digests — the legacy automation remains as a fallback path.

---

## 9. Cursor & Claude Code Skills

Module skills I built — installable into Cursor or Claude Code, often with companion entries in the [CGDS Open Market](<REDACTED_INTERNAL_URL>).

[`module skills/`](module%20skills) — current inventory:
- `list-pull.md` — WIP/CRM list-pull skill (raw outputs in [`list pull/`](list%20pull))
- [`interactive-sizing-calculator/`](module%20skills/interactive-sizing-calculator) — drives the Sizing reports above (incl. the new RISA calculator); also maintained in `~/.claude/skills/` and the Open Market

> Other skills I maintain that live in `~/.claude/skills/` and the Open Market (not in this repo):
> - `ae-concierge-*` — agent-specific skills (in [the agent repo](<REDACTED_INTERNAL_URL>))

---

## Folder Map

```
<USER>-agentic-playground/
├── reports/                              ← HTML reports served via GitHub Pages
│   ├── AI Hump Day/                      ← ⚠️ legacy static mirror (live copy: top-level AI Hump Day/)
│   ├── Concierge/
│   │   └── virtual-concierge-metrics/    ← daily interactive VCM dashboard
│   ├── Customer Cornerstone/             ← client-review dashboards (no-space mirror: customer-cornerstone/)
│   ├── EOS Learnings/                    ← AE Concierge end-of-season writeups
│   ├── GED/ · GED-deck/ · GED-journey/   ← RISA dashboard, pitch deck, journey blueprint
│   ├── Sizing/                           ← interactive what-if calculators (5 studies)
<LINE REDACTED FOR PUBLIC CLONE>
│   └── *.html                            ← standalone operational reports
├── AI Hump Day/                          ← weekly shareout production system (dashboard, sessions, forum, sign-ups, scripts) — the LIVE copy
├── Concierge KPI Automation/             ← daily Slack digest (legacy fallback) + thread Q&A monitor
├── Customer Cornerstone Project/         ← FS-abandoner research vaults + PROJECT_LEARNINGS + archetype synthesis
├── GED/                                  ← RISA YoY insights pipeline (runnable, synthetic samples)
├── STO Concierge Automation/             ← STO sheet refresher
├── Virtual Concierge Metrics Automation/ ← daily VCM SQL + notebook + Superglue setup
├── list pull/                            ← outputs from list-pull skill (CSVs + SQL)
├── module skills/                        ← Cursor/Claude Code skills (.md files + skill folders)
└── thoughts.md                           ← running ideas & theory-of-knowledge notes
```

---

## External Resources

1. [Claude Managed Agents (beta)](https://platform.claude.com/docs/en/managed-agents/overview) — [engineering deep dive](https://www.anthropic.com/engineering/managed-agents)
2. [Claude Code Open Source mirror](https://github.com/zackautocracy/claude-code/tree/main) — fun fact: <REDACTED> (who pulled this from the npm registry) was my high school classmate
3. [Claude Code Unpacked](https://ccunpacked.dev/#agent-loop) — useful resource for learning Claude Code internals
4. [CGDS Open Market](<REDACTED_INTERNAL_URL>) — where shared CG-DS skills live; my contributions live alongside teammates'

---

*Last updated: 2026-07-07*
