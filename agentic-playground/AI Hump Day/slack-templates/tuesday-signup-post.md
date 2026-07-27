# Tuesday Signup Post — drop in #ai-hump-day

Post this every Tuesday at ~3 PM PT. Edit the date and presenter shoutouts as needed.

**Channel invite link** (for new joiners): <REDACTED_SLACK_LINK>

---

🐱 **AI Hump Day — tomorrow @ 12:15 PM PT**

Minion wants you. Here's what's cooking for Session {SESSION_NUMBER}:

📺 **Shareout slot** — {PRESENTER_NAME or "🎤 OPEN — who wants it?"}
📰 **News** — Minion is summarizing the week's top 3-5 AI stories
💬 **Open Forum** — share what you're building, get help on a challenge, brainstorm wild ideas. Drop yours in this thread or save it for live.
🎤 **Next week** — react with 🎤 if you'd like to share something you've built

**To sign up to present (5-10 min):**
React with 🎤 below, or DM me directly. Topics that work great:
- Something useful you built with Claude Code / Cursor
- A Claude / Cursor workflow that saved you time
- An MCP integration that's working well
- A failure that taught you something
- A wild prompt experiment

New to the team? Join us 👉 <REDACTED_SLACK_LINK>

See you Wednesday. Minion has selected an excellent meme.

---

## Wednesday morning checklist (5 min)

- [ ] Confirm shareout presenter from 🎤 reactions
- [ ] Refresh news: `python3 scripts/find_news.py && open memes/candidates/news.html && python3 scripts/find_news.py --pick 1 2 5`
- [ ] Refresh meme: `python3 scripts/find_meme.py && open memes/candidates/candidates.html && python3 scripts/find_meme.py --pick 1`
- [ ] Update shareout in `dashboard/data.json` (presenter, topic, optional repoUrl/liveUrl/demoSteps)
- [ ] Scan Open Forum thread for raised questions, add to `data.json` → `helpRequests` (optional)
- [ ] Update `session.number`, `session.date`, `session.tagline`
- [ ] Update `nextSessionDate`
- [ ] Test run: open the dashboard, click through all 6 segments
- [ ] At 12:00 PM, screenshare the dashboard in Zoom and hit play

## After the session

- [ ] `python3 scripts/archive_session.py` — snapshot this week into `sessions/YYYY-MM-DD/`
- [ ] `/tmp/publish-aihumpday.sh` — push everything to GitHub
- [ ] Optional: post the recap link to `#ai-hump-day`: <REDACTED_INTERNAL_URL>
