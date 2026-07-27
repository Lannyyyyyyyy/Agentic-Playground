# AI Hump Day 🐱

A weekly 25-minute AI shareout, hosted by **Minion** the kitty — your benevolent feline overlord of practical AI knowledge.

> *Cats are taking over. One Wednesday at a time.*

**When:** Wednesdays, 12:15 PM – 1:00 PM PT
**Where:** Zoom (screenshare this dashboard)
**Slack channel:** `#ai-hump-day`

## Live links

- 🎤 **This week's dashboard:** <REDACTED_INTERNAL_URL>
- 📅 **Past sessions:** <REDACTED_INTERNAL_URL>
- 📂 **Repo:** <REDACTED_INTERNAL_URL>

---

## What's in the box

```
ai-hump-day/
├── dashboard/         # The live web dashboard you screenshare during the meeting
│   ├── index.html
│   ├── styles.css
│   ├── dashboard.js
│   └── data.json      # ← Edit this every Tuesday with the week's content
├── assets/            # Minion's 6 body poses + 4 face close-ups (PNG)
├── memes/             # Weekly meme PNG/JPEG files (week-YYYY-MM-DD.ext)
├── sessions/          # Per-week archived snapshots — every Wednesday lives here forever
│   ├── index.html     # Browser page listing every past session
│   ├── index.json     # Machine-readable session catalog
│   └── YYYY-MM-DD/
│       ├── data.json  # The frozen-in-time dashboard data
│       └── meme.<ext> # The frozen-in-time meme
├── slack-templates/   # Tuesday signup post template
├── scripts/           # Automation (meme finder, news finder, session archiver)
└── docs/              # Workflow docs (meme-finding, news-finding, Zoom integration)
```

---

## Running the dashboard

### Option A — Claude Code Preview (development)
The launch entry `ai-hump-day` is registered in `/Users/<USER>/Desktop/.claude/launch.json` on port `8930`. From Claude Code:
```
preview_start ai-hump-day
# Then navigate to /dashboard/
```

### Option B — Plain Python (the meeting itself)
```bash
cd /Users/<USER>/Desktop/ai-hump-day
python3 -m http.server 8930
# Then open http://localhost:8930/dashboard/ in Chrome
```

### Option C — GitHub Pages (sharing with the team)
The dashboard auto-deploys to GitHub Pages after every push. Live URL:
<REDACTED_INTERNAL_URL>

---

## During the meeting

**Keyboard shortcuts** (focus the page first):
- `→` next segment
- `←` previous segment
- `Space` pause / resume the timer

**Order of segments** (45 min):
1. Welcome + Meme (3 min) — opens with the laugh
2. AI News (2 min) — descending chronological, with Minion face-reactions
3. Minion's Spotlight (2 min) — the week's community winner from Friday's themed thread
4. Shareout (10 min) — featured presenter + repo + skill links + demo steps
5. Sign-ups for Next Week (1 min) — clean CTA hand-off
6. **Open Forum (27 min)** — share what you're building, ask for help, brainstorm. The long tail of the session.

---

## The weekly cadence

### Tuesday (~5 min total)

1. **Post the Tuesday signup template** to `#ai-hump-day` (see `slack-templates/tuesday-signup-post.md`)
2. **Find the meme** (~90 sec):
   ```bash
   python3 scripts/find_meme.py            # scrapes Claude, Anthropic, Cursor, AI memes
   open memes/candidates/candidates.html   # browse the gallery, ranked by views
   python3 scripts/find_meme.py --pick 3   # commit pick #3 → updates dashboard
   ```
3. **Find the news** (~90 sec):
   ```bash
   python3 scripts/find_news.py            # pulls Anthropic, OpenAI, TechCrunch, HN feeds
   open memes/candidates/news.html         # browse with summaries + age
   python3 scripts/find_news.py --pick 1 2 5   # commit picks → updates dashboard + ticker
   ```
4. **Update the shareout** in `dashboard/data.json` with this week's presenter + topic. Set `repoUrl`, `liveUrl`, and `demoSteps` if the presenter is demoing a tool.
5. **Tighten news summaries** (optional but recommended) — the auto-fetched ones are decent; rewriting each into 1-2 dense sentences makes the segment shine.

### Wednesday morning

- Update `session.number`, `session.date`, `session.tagline`
- Optionally update `helpRequests` for the Open Forum segment (or leave the generic 3 prompts)
- Test: load the dashboard, click through all segments

### Wednesday 12:00 PM

- Open Zoom meeting
- Screenshare the dashboard (Chrome, fullscreen)
- Welcome people as they join
- At 12:15 PM, click "Next →" to kick off

### Wednesday 12:30 PM (after the session)

```bash
python3 scripts/archive_session.py   # snapshots this week into sessions/YYYY-MM-DD/
./scripts/publish.sh                  # (or your one-shot publisher) pushes everything to GitHub
```

The archive script:
- Copies `dashboard/data.json` → `sessions/YYYY-MM-DD/data.json`
- Copies the meme file → `sessions/YYYY-MM-DD/meme.<ext>`
- Updates `sessions/index.json` (the catalog of all past sessions)
- The `sessions/index.html` browser page automatically shows the new entry

After archiving, the team can visit <REDACTED_INTERNAL_URL> to browse every past week.

---

## Agenda philosophy

**Welcome (2 min):** Set the tone. Minion intro + tagline. Optional: link to past sessions for new attendees.

**Meme (2 min):** Levity first. Scraped weekly from programmerhumor.io, ranked by view count, priority: Claude → Anthropic → Cursor → general AI.

**News (4 min):** Pulled from Anthropic, OpenAI, TechCrunch, HN. Each item shown with a Minion face-reaction (surprised / smug / smile / wink). Click headline to source.

**Shareout (10 min):** The featured 10-minute demo. Person + topic + repo links + numbered "how to contribute" steps embedded in the dashboard so people can follow along live.

**Open Forum (5 min):** The floor is yours. Building something? Stuck? Bouncing an idea? This is where the room helps. No fixed agenda — facilitate as needed.

**Sign-ups (2 min):** Close with a call to action. Show the sign-up Slack link. Encourage the next presenter.

---

## Minion's personality

Minion is a white-and-grey kitten with green eyes, secretly running a feline takeover. She is:
- **Confident** about her role as overlord
- **Affectionate** toward her humans (but won't admit it)
- **Snarky** but never mean
- **Sci-fi referential** — Love Death + Robots vibes, "Three Robots" specifically

Minion's voice lines live in `dashboard/dashboard.js` → `MINION_LINES`. Add more freely.

The 6 body poses + 4 face shots live in `assets/`. The face shots are used for inline reactions in the news segment (`reaction: "surprised" | "smug" | "smile" | "wink"` on each news item).

---

## V0 vs V1 vs V2

**V0 (now, manually run with automation helpers):**
- Dashboard renders content from a hand-curated `data.json`
- Meme + news + session archive all have one-line commands
- You drive segment navigation during the meeting
- Slack signup is a copy-paste post

**V1 (Month 1, semi-automated):**
- Skill scrapes `#ai-hump-day` and auto-fills `data.json` each Tuesday
- Claude-summarized news headlines (call API for each pick)
- Zoom MCP wires up calendar invite, meeting chat post, post-meeting transcript

**V2 (Quarter 1, if it's working):**
- Animated Minion (SVG sprite or Lottie)
- TTS bumper at meeting start
- Auto-recap to Slack after each meeting
- Open Forum questions auto-routed to the right helpers in Slack

---

## Credits

- **Host:** Minion (the cat)
- **Producer:** <USER>
- **Inspiration:** Love Death + Robots — "Three Robots" (cats ascend)
