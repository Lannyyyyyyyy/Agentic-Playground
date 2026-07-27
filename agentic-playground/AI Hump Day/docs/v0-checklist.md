# V0 Launch Checklist — Session 1

## Pre-launch (before first Wednesday)

- [x] Dashboard scaffolded (HTML/CSS/JS)
- [x] Minion mascot — 6 poses (wave, laughing, presenting, listening, thinking, paw)
- [x] `data.json` template with all 6 segment types
- [x] Slack signup template ready
- [x] README with weekly cadence
- [x] Zoom integration plan documented (V1/V2 paths)
- [ ] `#ai-hump-day` Slack channel created ✅ (you already did this)
- [ ] Recurring Zoom invite created (Wednesdays 12:05-12:30 PT, weekly)
- [ ] First-session presenter decided (probably you for session 1)
- [ ] Test screenshare from your laptop in a dry-run Zoom

## Tuesday before Session 1

- [ ] Post Tuesday signup message to `#ai-hump-day` from template
- [ ] **Find a meme** — `python3 scripts/find_meme.py && open memes/candidates/candidates.html && python3 scripts/find_meme.py --pick N`
- [ ] Pull 3 AI news items for the week (Anthropic blog, TechCrunch, your news feed of choice)
- [ ] Confirm any Help & Learn questions in the thread
- [ ] Update `dashboard/data.json`:
  - `session.number` → 1
  - `session.date` → "Wed · May 13, 2026" (or whenever it is)
  - `session.tagline` → "Episode I: The Feline Awakens"
  - `meme.imageUrl` → `../memes/session-001-meme.png`
  - `meme.caption` → 1-line context
  - `news` → array of 3 items
  - `shareout` → your presentation details
  - `helpRequests` → from Slack thread
  - `tickerHeadlines` → fun bottom-bar items
  - `nextSessionDate` → "Wed · May 20, 2026 · 12:05 PM PT"
  - `signupLink` → permalink to `#ai-hump-day` channel

## Wednesday morning of Session 1

- [ ] 11:55 AM — Start the dashboard server: `cd /Users/<USER>/Desktop/ai-hump-day && python3 -m http.server 8930`
- [ ] 11:56 AM — Open `http://localhost:8930/dashboard/` in Chrome
- [ ] 11:57 AM — Fullscreen the browser (F11) so chrome doesn't show
- [ ] 11:58 AM — Click through every segment once to confirm no bugs
- [ ] 11:59 AM — Reset to Welcome segment (click "Welcome" in left rail)
- [ ] 12:00 PM — Join Zoom, start screenshare
- [ ] 12:05 PM — Click "Next →" to start the meeting

## During Session 1

- Welcome (2 min) — chat about Minion, the format, ask people what they want from this forum
- Meme (2 min) — react and laugh, Minion sets the tone
- News (4 min) — 30 sec per item, rapid-fire
- Shareout (10 min) — you go first to set the bar; demo whatever's most impressive in your work
- Help & Learn (5 min) — open the floor: "Anyone stuck on something AI-related?"
- Sign-ups (2 min) — show the 🎤 emoji nomination flow, ask for next week's volunteer

## Post Session 1

- [ ] Post recap to `#ai-hump-day`: meme link, news summary, presenter shoutout, sign-up call-to-action
- [ ] Note feedback in `docs/session-001-notes.md`
- [ ] If session 2 presenter committed live, lock them in
- [ ] If not, follow up by Friday EOD

## Session 1 success metrics (informal)

- 5+ people show up live
- 1+ person volunteers for session 2 by Friday
- At least 1 person says "that was fun" or "I'd come again" unprompted
- No technical failures during screenshare

If you hit all 4 → keep going. If you hit 0 → reconsider format.
