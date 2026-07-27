---
name: interactive-sizing-calculator
description: >-
  Build interactive what-if sizing calculators (4-file pattern: index.html / calculator.js / styles.css / data.json)
  with locked actuals, adjustable assumptions, and a live-recomputed revenue/volume model. Routes between three
  sizing types (Funnel, TAM, PRD-sized) and integrates Figma frames or video walkthroughs as a UX gallery wired to
  funnel stages. Use when a PM, partner, or leader asks "how big could X be?" and needs a defensible interactive
  number with sliders for stakeholder review.
---

# Interactive Sizing Calculator Skill

> **Provenance:** Distilled from the 2-Way SMS Concierge sizing (March 2026 PRD) at
> `<USER>/<USER>-agentic-playground/reports/Sizing/sms-concierge/` and validated against the
> Live Chat Concierge sizing (April 2026 PRD) at `reports/Sizing/livechat-concierge/`.
> Output destination: `<REDACTED_INTERNAL_HOST>/<USER>/<USER>-agentic-playground/reports/Sizing/{name}/` per durable user preference.

## When to Use

- A PM, partner, or leader asks "how big could X be?" and needs a defensible number
- A PRD needs a sizing section with actuals + assumptions + sensitivity
- An interactive what-if model where stakeholders drag sliders and watch revenue/units update
- A report that must distinguish **what we measured** (actuals) from **what we're betting on** (assumptions)

## When NOT to Use

| Need | Use instead |
|------|-------------|
| Static SQL-backed brief, no interactive controls | `html-data-dashboard` |
| One-off illustrative demo with mock data | `demo-builder` |
| Dimensional cohort analysis (ITPY, ACDC) | `tto-retention-analytics` |
| Forecast a single metric (units / contacts) | `forecast-unit-impact` / `forecast-contact-impact` |

**Forcing question:** "Will the audience drag a slider to test scenarios?" If no → use one of the alternatives.

## Output Destination

Per durable user preference, all sizing reports go to:

```
<REDACTED_INTERNAL_HOST>/<USER>/<USER>-agentic-playground/tree/master/reports/Sizing/{kebab-name}/
```

Push via `gh api` Contents API (not local clone). Filenames: `index.html`, `calculator.js`, `styles.css`, `data.json`, optional `screenshots/`.

## Mode 0 — Intake (ALWAYS RUN FIRST)

Before scaffolding anything, ask the user **two questions in one message**:

```
What kind of sizing is this?

  1. Funnel sizing — gate-by-gate conversion model with branching paths
     (e.g. visitors → CTA tap → form → engaged → completed)
  2. TAM sizing — top-down addressable market sizing
     (e.g. eligible cohort × adoption rate × ARPC)
  3. PRD sizing — Funnel sizing scoped to a specific PRD,
     with PRD context (Figma frames, scope, success metrics) pulled in

If PRD sizing: paste the PRD link(s) — Confluence, Google Doc,
or Figma URL — so I can pull scope and surface mocks into the report.
```

Wait for the user's answer. Do NOT proceed without it. The answer routes to Mode 1A / 1B / 1C below.

### Routing the answer

| User says | Route | Key difference |
|---|---|---|
| "1" / "funnel" / describes gates and drop-offs | **Mode 1A** | Multi-stage funnel, optional branching paths |
| "2" / "TAM" / "addressable" / "top-down" | **Mode 1B** | Single-equation `TAM × adoption × ARPC` |
| "3" / "PRD" / pastes a Confluence / Doc / Figma URL | **Mode 1C** | Mode 1A + PRD context ingestion |

If the user pastes a Figma URL without picking a number, default to **Mode 1C** (it's a PRD).

## Mode 1A — Funnel Sizing

### Step 1: Define the funnel

Ask the user to describe the gates from top to bottom. Capture for each gate:
- **Label** (e.g. "G2: Tap 'Connect with expert'")
- **Anchor** — TY25 actual value if one exists, otherwise mark "no anchor"
- **Source table / column** if anchored (e.g. `<REDACTED_TABLE>`)

Then ask if there are **branching paths** at any gate (Path A: appt-booked, Path B: direct-link, Path C: outbound campaign in the SMS example).

### Step 2: Define the actuals

Locked numbers from the data lake. Each actual has `value`, `label`, `source`. Use Databricks MCP to verify each one — never invent table names. If pydatalake is available, prefer it.

For each actual, classify confidence:
- **Direct measurement** (e.g. `count(distinct accountid)`) → high
- **Derived ratio** (e.g. `revenue / completers`) → high
- **Cross-table join** → medium, document the join

### Step 3: Define the assumptions

Adjustable sliders. Each assumption needs:

| Field | Purpose |
|---|---|
| `label` | Display name (must read as a sentence) |
| `low` / `mid` / `high` | Preset values for "All Low / All Mid / All High" buttons |
| `min` / `max` / `step` | Slider bounds |
| `format` | `percent` / `pp` / `number` / `currency` / `currency_int` |
| `rationale` | One-sentence "why this range" — shown in tooltip; this is what defends the number in a review |
| `confidence` | `High` / `Medium` / `Low` — drives badge color |

**Rationale rule:** Every assumption rationale must cite either an internal anchor ("TY25 actual = X") or an external benchmark ("Healthcare SMS reminders reduce no-shows 25-40%"). No bare claims.

### Step 4: Write `computeScenario()`

A pure function: `(assumptions, actuals) → result`. No DOM, no globals, no side effects. The function flows top-down through gates, branches at decision points, and returns `{ inbound_funnel, path_a, path_b, path_c, totals }`.

**Guardrail:** If two assumptions are share-of-pool (e.g. `appt_share + direct_share`), cap at 100% by scaling proportionally when their sum exceeds 1. The SMS calculator's `appt_share_eff` / `direct_share_eff` shows the pattern.

### Step 5: Scaffold the 4 files

Copy from `assets/` and replace placeholders:
- `assets/data.json` — fill in `meta`, `actuals`, `assumptions`
- `assets/calculator.js` — replace `computeScenario()` body, keep the formatters / DOM helpers / funnel SVG / lightbox unchanged
- `assets/index.html` — adjust `<title>`, headline label, stat cards, path tab labels
- `assets/styles.css` — keep as-is (Stripe-inspired theme); only override `--accent` if the project demands a different brand

## Mode 1B — TAM Sizing

Simpler than Funnel. The model is `eligible_pool × adoption_rate × ARPC` with optional layers.

### Step 1: Define the pool

The denominator. Pull from data lake (e.g. "active TurboTax filers in TY25" → `ae_online_master`).

### Step 2: Define the layers

Each layer is a multiplicative reduction:
1. Eligibility filter (what % of pool qualifies?)
2. Adoption rate (what % of eligible users adopt?)
3. Activation rate (what % of adopters complete the value action?)
4. Monetization (ARPC, conversion to paid, etc.)

Each layer becomes one slider in `assumptions`.

### Step 3: Reuse the 4-file pattern

Same templates, but `computeScenario()` is `pool * layer1 * layer2 * ... * arpc`. The funnel SVG can render the same way — each "gate" is a layer.

**Skip the path-tabs UI** for pure TAM (no branching). Hide `.path-tabs` in CSS or omit from index.html.

## Mode 1C — PRD Sizing

Mode 1A + PRD context ingestion. This is the highest-value mode and where Figma integration earns its keep.

### Step 1: Ingest the PRD

For each link the user provides:

| Link type | How to read |
|---|---|
| Confluence | `mcp__bc13de2d-...__getConfluencePage` (resolve page ID from URL) |
| Google Doc | `mcp__google-drive-mcp__read_document` |
| Figma | Mode 2 (separate flow below) |
| Jira | `mcp__bc13de2d-...__getJiraIssue` |

Extract from the PRD:
- **Scope sentence** — the one-line "what we're building" (goes into `meta.scope`)
- **Success metrics** — what the PRD calls "wins" (informs which KPIs to surface)
- **Out-of-scope** — flag in the report so reviewers don't double-count
- **Dependencies / risks** — these often translate directly into Low-confidence assumptions

### Step 2: Run Mode 1A

Continue with funnel definition (Step 1 of Mode 1A), but pre-populate from the PRD:
- If the PRD mentions specific surfaces (e.g. "5 PRD surfaces: TOF LP, Organic LP, Storefront..."), put that in `meta.scope`
- If the PRD lists priorities (e.g. "Priority 1: outbound; Priority 2: inbound..."), each priority maps to a path

### Step 3: Run Mode 2 (Figma integration)

If a Figma URL was provided, run Mode 2 below before scaffolding files. This populates `screenshots/` and the gallery section of `index.html`.

### Step 4: Scaffold + add a "PRD Context" card

Insert this card in `index.html` above the Annual Impact Breakdown:

```html
<div class="card">
  <h2>PRD Context <span class="badge actuals">Source</span></h2>
  <div id="prd-context-body"></div>
</div>
```

Render scope, success metrics, out-of-scope, and PRD link(s) in this card. Put the PRD content in `data.json` under a new `prd_context` block:

```json
"prd_context": {
  "title": "...",
  "link": "<REDACTED_INTERNAL_URL>",
  "scope": "...",
  "success_metrics": ["..."],
  "out_of_scope": ["..."],
  "priorities": ["P1: ...", "P2: ..."]
}
```

## Mode 2 — Figma Integration

Triggered from Mode 1C when a Figma URL is provided, or invokable directly: "wire Figma frames into the funnel".

> **Mode 2.5 — Video walkthrough fallback:** when the user has a video file (e.g. screenshare `.mp4`) instead of a Figma URL, use ffmpeg to extract candidate frames, then select keepers. Validated workflow:
> ```bash
> # 1. Get duration
> mdls -name kMDItemDurationSeconds /path/to/video.mp4
>
> # 2. Extract one frame every 10s (adjust for video length)
> mkdir -p /tmp/frames && ffmpeg -i /path/to/video.mp4 -vf "fps=1/10" /tmp/frames/frame_%03d.png
>
> # 3. Read frames sequentially, identify funnel-gate frames, copy keepers
> cp /tmp/frames/frame_001.png screenshots/g1-landing.png
> # ...
>
> # 4. For dense regions, re-extract at higher rate from a window
> ffmpeg -i video.mp4 -ss 105 -t 30 -vf "fps=1/3" /tmp/frames/zoom_%03d.png
> ```
> Install ffmpeg via `brew install ffmpeg` if missing (~50MB, reversible). This path was field-tested against a 4-min Slack screenshare and produced 3 usable gate screenshots in ~3 minutes.

### Prereqs

- Figma MCP available (`mcp__cf4f61ba-...__get_screenshot`, `get_design_context`, `get_metadata`)
- The Figma file's frames are named in a way that maps to funnel gates (e.g. "G1 — Landing", "G2 — Connect Modal"). If they aren't, ask the user to provide a `gate → Figma node ID` mapping.

### Step 1: Resolve the file

```
mcp__cf4f61ba-...__get_metadata(figma_url)
→ returns the file structure, page list, frame list
```

Locate the page that contains the funnel mocks. Ask the user to confirm if ambiguous.

### Step 2: Map gates to frames

If frames are named with gate prefixes ("G1", "G2", "G3a", "G3b"...), auto-map. Otherwise prompt:

```
I see these frames on the page:
  - "Landing State"
  - "SMS Modal"
  - "Phone Form"
  - "Notification"
  - "Thread"

Which frame maps to each funnel gate?
  G1 (Page visit): ?
  G2 (CTA tap):    ?
  ...
```

### Step 3: Export screenshots

For each mapped frame:
```
mcp__cf4f61ba-...__get_screenshot(node_id, format='png')
```

Save to `screenshots/{gate-id}.png` (e.g. `screenshots/g1-landing.png`, matching the SMS-concierge convention).

### Step 4: Generate the gallery HTML

For each mapped frame, emit a `<figure class="ux-step-mini">` block matching the SMS-concierge pattern:

```html
<figure class="ux-step-mini">
  <img src="screenshots/g2-connect.png" alt="G2 Connect modal"
       onerror="this.style.display='none';this.nextElementSibling.style.display='flex';">
  <div class="ux-mini-placeholder">G2</div>
  <figcaption>
    <span class="ux-gate-mini">G2</span>
    <span class="ux-label-mini">Tap Connect</span>
  </figcaption>
</figure>
```

The `onerror` handler shows a placeholder if the screenshot fails to load — keep it.

### Step 5: Fetch design tokens (optional, deferred)

If the user explicitly asks ("match the brand colors"), call `get_variable_defs` and merge into `:root` in `styles.css`. Otherwise skip — the default Stripe-inspired theme is the safe choice.

## The 4-File Contract (all modes)

Every sizing calculator project produces exactly these files:

```
{project-name}/
├── index.html       ← layout + element IDs that calculator.js targets
├── calculator.js    ← computeScenario() + UI builders + funnel SVG + lightbox
├── styles.css       ← Stripe-inspired theme (see styles.css template)
├── data.json        ← meta + actuals + assumptions (+ prd_context for Mode 1C)
└── screenshots/     ← optional, populated by Mode 2 if Figma provided
    ├── g1-*.png
    └── ...
```

**Why 4 files, not 1:** Pre-computed filter slices and external data files keep the HTML diff small. Refreshing assumptions = touching `data.json` only (~8KB) instead of rewriting a 60KB monolith. This matches the durable preference for dynamic 4-file reports.

## The 3-Tier Data Contract (data.json)

| Tier | Section | Editable by | Purpose |
|---|---|---|---|
| 1. **Display** | `meta` | Author | Title, subtitle, scope, data pull date — branding |
| 2. **Locked** | `actuals` | Data only | Measured values from data lake, with `source` citations — never adjustable in UI |
| 3. **Adjustable** | `assumptions` | Stakeholders | Slider-driven what-ifs, with `low/mid/high/min/max/step/rationale/confidence` |
| (4. PRD) | `prd_context` | Author (Mode 1C) | Scope, success metrics, links — surfaced in PRD Context card |

The locked-vs-adjustable split is **the** load-bearing concept. Reviewers trust the calculator only when they can see at a glance which numbers are measured (green "Locked" badge) vs. assumed (yellow "Adjustable" badge).

## Modeling Patterns (lessons from real PRDs)

### Pattern: PRD triggers ≠ funnel sliders (aggregate, don't decompose)

When a PRD lists multiple intervention triggers (e.g. Live Chat PRD: "6 trigger types — sales-stall, objection, upsell, anxiety, abandonment, complex tax"), do NOT make 6 separate sliders. **Collapse into one aggregate handoff/conversion rate.**

**Why:** triggers describe the *mechanism* by which a state change happens; sliders describe the *aggregate rate* of that state change. Stakeholders care about the rate, Operations cares about the trigger mix. Mixing them in the UI conflates two abstraction levels.

**How to apply:** put one slider on the aggregate (e.g. `gate5_aic_to_hc_handoff_rate`), and list all individual triggers in the rationale tooltip so the audit trail is preserved. If Operations later wants per-trigger tuning, that's a v2 decomposition.

### Pattern: Auth-fallback when Databricks is expired

If `pydatalake auth` is expired and the user can't re-auth in this session, **don't block on data verification** — reuse anchors from a sibling sizing project on the same cohort. Document the reuse in `actuals[].source` (e.g. `"Reused from sms-concierge sizing — same Mobile Web TY25 cohort"`). Better to ship with a labeled assumption than block a stakeholder review.

## Anti-Patterns

- ❌ **Inventing actuals.** Every value in `actuals` must have a `source` field that names the table and (ideally) the SQL. If you can't cite it, it's an assumption, not an actual.
- ❌ **Bare assumption ranges.** `low: 0.04, mid: 0.06, high: 0.09` with no rationale. Reviewers will discard the whole calculator. Always cite an anchor.
- ❌ **Mixing actuals and assumptions in one slider.** If you find yourself wanting a slider on a value labeled "TY25 actual," it's an assumption — move it.
- ❌ **Hardcoded path counts.** The funnel SVG handles arbitrary stage counts via `stages.forEach`. Don't bake "5 stages" into the SVG geometry.
- ❌ **Inline `<style>` or `<script>` in index.html.** Keep the 4-file separation. The only inline JS allowed is the `<script src="calculator.js">` tag.
- ❌ **Skipping the rationale tooltip.** Every assumption row needs `ⓘ` with `data-tip="..."` — this is the audit trail in tooltip form.

## Verification Checklist (before publishing)

- [ ] Every `actuals` entry has `source` citing a table
- [ ] Every `assumptions` entry has `rationale` and `confidence`
- [ ] `computeScenario()` is pure (no DOM access, no globals other than its inputs)
- [ ] "All Low / All Mid / All High / Reset" buttons all work
- [ ] Path tabs (if any) all render without console errors
- [ ] Funnel SVG renders for the smallest path (no ratio < 0.001 errors)
- [ ] Lightbox opens on screenshot click and closes on Escape
- [ ] Mobile: layout collapses to single column at <1100px
- [ ] **Desktop screenshot: take a proof screenshot at ≥1200px viewport** before declaring done — preview iframes default narrow and hide the right-column assumptions panel. Use `preview_eval` to set viewport size if needed.
- [ ] No hardcoded SQL in calculator.js — all data flows through data.json
- [ ] Pushed to `<USER>-agentic-playground/reports/Sizing/{name}/` via gh API
- [ ] `reports/Sizing/README.md` updated with the new study (per durable preference)

## Assets

Copy from `assets/` in this skill folder:
- `assets/index.html` — base markup
- `assets/calculator.js` — base logic with `computeScenario()` stub
- `assets/styles.css` — Stripe-inspired theme (no edits needed)
- `assets/data.json` — base 3-tier structure with one example actual + assumption

## Dual-Sync Rule (canonical locations — keep in sync)

This skill lives in **two places**. Every edit must be pushed to **both**:

| Location | Path | How to update |
|---|---|---|
| **Local** (personal use) | `~/.claude/skills/interactive-sizing-calculator/` | Direct file edits |
| **CGDS Open Market** (team-shared) | `<ORG>/cg-datascience-open-market` → `plugins/utilities/skills/interactive-sizing-calculator/` | `gh api --hostname <REDACTED_INTERNAL_HOST> --method PUT` |

**Push both sides on every edit.** Mirror the AE Concierge agent dual-push pattern:
```bash
# After editing local SKILL.md:
SHA=$(gh api --hostname <REDACTED_INTERNAL_HOST> \
  "repos/<ORG>/cg-datascience-open-market/contents/plugins/utilities/skills/interactive-sizing-calculator/SKILL.md" \
  --jq .sha)
CONTENT=$(base64 < ~/.claude/skills/interactive-sizing-calculator/SKILL.md | tr -d '\n')
jq -n --arg msg "Update interactive-sizing-calculator: <change>" --arg c "$CONTENT" --arg s "$SHA" \
  '{message:$msg, content:$c, sha:$s}' | \
gh api --hostname <REDACTED_INTERNAL_HOST> --method PUT \
  "repos/<ORG>/cg-datascience-open-market/contents/plugins/utilities/skills/interactive-sizing-calculator/SKILL.md" \
  --input -
# Repeat for assets/* (each file is its own PUT call, sha required only on update)
```

**Neither side is legacy.** The local copy is what the user invokes via Claude Code; the open-market copy is what teammates install via the marketplace. Keeping them in lock-step is the durable preference (memory: `<REDACTED_GDOC_ID>.md`).

## Provenance

This skill distills patterns from `contributors/<USER>/projects/sizing-reports/sms-concierge` (March-May 2026 PRD) and was validated against the Live Chat Concierge sizing (April 2026 PRD). Source files at:
- `<REDACTED_INTERNAL_HOST>/<USER>/<USER>-agentic-playground/tree/master/reports/Sizing/sms-concierge/`
- `<REDACTED_INTERNAL_HOST>/<USER>/<USER>-agentic-playground/tree/master/reports/Sizing/livechat-concierge/`

The funnel-with-gallery layout, sqrt-scaled SVG funnel, lightbox, and 3-tier data contract are all field-tested patterns from those projects.
