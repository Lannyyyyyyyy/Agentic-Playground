# Zoom Integration Plan

V0 is **screenshare-only** — Zoom needs to know nothing about this dashboard. That's intentional.

This doc captures the V1 / V2 integration paths so we know what's possible when we want to upgrade.

---

## V1 — Zoom MCP for async automation

### Setup (one-time, ~30 min)

1. Go to https://marketplace.zoom.us → "Develop" → "Build App"
2. Choose **"Server-to-Server OAuth"** (internal use, no marketplace listing needed)
3. Configure the app:
   - **Name:** AI Hump Day Producer (Minion)
   - **Scopes needed:**
     - `meeting:read:admin` — list meetings
     - `meeting:write:admin` — create/update meetings
     - `chat_message:write:admin` — post to meeting chat
     - `cloud_recording:read:admin` — pull recordings/transcripts
4. Save the **Account ID**, **Client ID**, **Client Secret**
5. Store credentials securely:
   ```bash
   mkdir -p ~/.zoom-credentials
   cat > ~/.zoom-credentials/aihumpday.env <<EOF
   ZOOM_ACCOUNT_ID=...
   ZOOM_CLIENT_ID=...
   ZOOM_CLIENT_SECRET=...
   EOF
   chmod 600 ~/.zoom-credentials/aihumpday.env
   ```
6. Install the Zoom MCP server — community versions exist at:
   - `github.com/zoom/zoom-mcp-server` (official, when published)
   - Community alternatives via npm: `npx -y @zoom/mcp-server`
7. Wire into Claude Code config (`~/.claude/settings.json` or via `/mcp` command)
8. Test: ask Claude "list my Zoom meetings this week"

### What V1 automation does

| Trigger | Action |
|---|---|
| **Tuesday 9 AM** (cron) | Minion checks last week's transcript, drafts an agenda, DMs <USER> |
| **Tuesday 3 PM** (cron) | Minion posts the signup message to `#ai-hump-day` |
| **Wednesday 12:00 PM** (cron) | Minion posts the meme + dashboard link to the Zoom meeting chat |
| **Wednesday 12:35 PM** (cron) | Minion pulls transcript, summarizes, posts recap to `#ai-hump-day`, files any help requests to a Google Sheet |

### What V1 does NOT do
- Join the call as a participant
- Speak/listen in real-time
- Render visuals into the meeting (we still screenshare the dashboard)

---

## V2 — AI joins as a Zoom participant (high effort)

If we want Minion to actually appear as a participant in the call:

### Components needed
1. **Meeting bot framework** — `Recall.ai` is the path of least resistance (their SDK handles audio capture + replay)
2. **TTS pipeline** — ElevenLabs voice clone with a cat-themed voice profile
3. **Virtual camera** — OBS or NDI feeding rendered Minion frames into the Zoom call
4. **STT (optional)** — if Minion needs to react to spoken questions

### Estimated effort
- **2-4 weeks** of integration work for a basic working bot
- **Ongoing:** API costs (Recall.ai ~$30/meeting, ElevenLabs ~$5/hr of generated audio)

### Recommendation
**Don't do this in V2.** A small-team internal meeting works better with a human host (you) + an on-screen mascot (Minion). The AI-bot-in-call pattern is novel for one session, then becomes uncanny. Save the budget for V1 automation that actually saves your time.

### Compromise: pre-rendered Minion intro bumper
- Record a 10-second TTS intro: "Welcome humans, to AI Hump Day. I am Minion. Today's agenda awaits."
- Play it via screenshare at 12:15 PM as the meeting starts
- One-time effort, recurring novelty, no live infrastructure

---

## Why screenshare wins V0

- Works in any video conferencing tool (Zoom, Teams, Meet, Webex)
- Zero integration complexity — iterate on the dashboard freely
- Audience sees a coherent experience: human host (you) + co-host (Minion on screen)
- Easy to record (Zoom records your screen, so the dashboard is captured)
- Easy to share post-meeting (publish the dashboard to GitHub Pages, link in recap)

---

## Open questions for V1 planning

- Does the org allow Server-to-Server Zoom apps without marketplace approval? (probably yes for internal)
- Do we want recordings auto-published, or kept private?
- What's the Slack workspace ID and channel ID for `#ai-hump-day`?
- Who has admin access to grant the Zoom OAuth scopes?
