---
name: ae-context-sync
description: Daily Layer 3 context sync — scrape Slack channels + sync Google Docs into knowledge_graph/context/ with incremental watermarking
---

You are syncing fresh business context into the AE Concierge agent's Layer 3 knowledge. Run this end-to-end automatically — do NOT ask for confirmation.

## Step 1: Determine Paths

The knowledge graph lives at the repo root. Set these paths:
- **KG root:** `knowledge_graph/`
- **Context root:** `knowledge_graph/context/`
- **Slack context:** `knowledge_graph/context/slack/`
- **GDocs context:** `knowledge_graph/context/gdocs/`
- **Findings:** `knowledge_graph/context/findings/daily/`
- **Archive:** `knowledge_graph/archive/`
- **Config:** `config/`
- **Watermarks:** `config/watermarks.json`

## Step 2: Load Watermarks (Incremental Pull)

Read `config/watermarks.json`. If it doesn't exist, create it with empty state:

```json
{
  "slack": {},
  "gdocs": {},
  "last_sync": null
}
```

The watermark file tracks:
- **Slack:** `{ "CHANNEL_ID": { "last_ts": "<REDACTED_ID>.123456", "last_sync": "ISO8601" } }` — the Slack message timestamp of the last message seen per channel
- **GDocs:** `{ "DOC_ID": { "last_modified": "ISO8601", "last_sync": "ISO8601" } }` — last known modification time per document
- **last_sync:** ISO8601 timestamp of the last successful full sync

This enables **incremental pulls** — only fetch messages newer than the watermark, avoiding redundant API calls and duplicate content.

## Step 3: Archive Expired Context (1-Day Expiry)

Before writing new context, clean up stale files:

1. **Slack context:** Read all files in `context/slack/`. Any file older than yesterday → move to `archive/slack/`.
   - Keep: today's file + yesterday's file
   - Archive: everything else
   - File naming: `YYYY-MM-DD.md`

2. **Findings:** Read all files in `context/findings/daily/`. Same 2-day rule.
   - Keep: today + yesterday
   - Archive: everything older

3. **Meetings:** Read all files in `context/meetings/`. Same 1-day rule.

4. **GDocs context:** Do NOT archive — these are overwritten on each sync (always current).

To determine "today" and "yesterday": run `date +%Y-%m-%d` in the terminal.

## Step 4: Sync Slack Channels (Primary Tier)

Read `config/channels.yaml` to get the list of channels.

**Preferred method: Slack plugin commands** (faster, pre-structured output):
- Use `/slack:channel-digest` for each primary channel — it returns a structured summary (decisions, action items, key discussions) without manual extraction
- Use `/slack:find-discussions` to locate active threads with new replies since the watermark
- Fall back to raw `slack_read_channel` only if the Slack plugin is unavailable

For each **primary** channel:

1. Check the watermark for this channel in `config/watermarks.json`
2. **Option A (preferred):** Run `/slack:channel-digest` with the channel ID
   - Extracts decisions, action items, and key themes automatically
   - Map the structured output directly to the context file sections below
   - **If watermark exists:** Only process messages with `ts` > the stored `last_ts`. This avoids re-processing messages already captured in a previous sync.
   - **If no watermark (first sync):** Process last 24 hours of messages
   **Option B (fallback):** Use `slack_read_channel` with the channel ID (limit 50 messages)
   - **If watermark exists:** Only process messages with `ts` > the stored `last_ts`
   - **If no watermark (first sync):** Process last 24 hours of messages
3. Extract from each NEW message (automatic with Option A, manual with Option B):
   - **Decisions:** anything that sounds like a decision was made ("we're going to...", "confirmed that...", "approved...", "holding off on...")
   - **Program changes:** staffing changes, routing changes, IVA updates, queue changes, new features
   - **Data/metric notes:** metric corrections, data issues, table changes
   - **Experiments:** test launches, results, rollbacks
   - **Escalations:** red flags, urgent issues, stakeholder callouts
4. **Thread tracking:** For any message that has replies (thread_ts != ts), check if the thread has new replies since the watermark. If so, use `slack_read_thread` to pull new replies. Track up to 50 active threads per channel (drop oldest if over limit).
5. Skip: casual chat, reactions, bot messages (except KPI digest), meeting logistics
6. **Update watermark:** After processing, set `last_ts` to the highest `ts` seen in this channel

**Append** new content to today's context file `context/slack/YYYY-MM-DD.md` (create if it doesn't exist). If the file already exists from an earlier sync today, append under a `## Update — HH:MM PT` heading rather than overwriting.

Context file format:

```markdown
---
type: context
source: slack
channels_scraped:
  - <REDACTED_CHANNEL_ID>
  - <REDACTED_CHANNEL_ID>
  - <REDACTED_CHANNEL_ID>
  - <REDACTED_CHANNEL_ID>
captured: YYYY-MM-DDTHH:MM:SSZ
expires: YYYY-MM-DD (tomorrow)
watermarked: true
---

# Slack Context — YYYY-MM-DD

## Decisions
- (bullet per decision with channel and person attribution)

## Program Changes
- (bullet per change)

## Data / Metric Notes
- (bullet per note)

## Experiments
- (bullet per experiment update)

## Escalations
- (bullet per escalation)

## No Activity
(If a channel had no relevant content, note: "No relevant activity in #channel-name")
```

## Step 5: Sync Google Docs (Primary Tier)

Read `config/gdocs.yaml` to get the list of documents.

For each **primary** document:

1. Check the watermark for this document in `config/watermarks.json`
2. Check `last_modified` using Google Drive MCP (`drive_get_file_info`)
3. **Skip if unchanged:** If Drive's `modifiedTime` matches the watermark's stored `last_modified`, skip this doc entirely (no API read needed) AND print `Skipped: {doc_name} (unchanged since {date})` to stdout — the visible log is what makes silent-skip bugs detectable.
4. If modified since last sync (or no watermark exists): read the document. On read failure (auth, 5xx, MCP error), DO NOT advance the watermark — leave it untouched so the next run retries, and print `FAILED to read: {doc_name} — {error}` to stdout. This is the bug-fix for the May 2026 silent-skip incident (Step 8.5 is the safety net that catches it).
5. Extract key facts, decisions, and data points relevant to concierge performance
6. Write/overwrite to `context/gdocs/{slugified-name}.md`
7. **Update watermark:** Set `last_modified` (to Drive's `modifiedTime`, not now) and `last_sync` (to now) for this document. **Only advance the watermark if the file write in step 6 succeeded** — otherwise the silent-skip bug returns.

```markdown
---
type: context
source: gdocs
document_id: "{id}"
document_name: "{name}"
document_type: "{spreadsheet|presentation|document}"
last_modified: "YYYY-MM-DDTHH:MM:SSZ"
synced_at: "YYYY-MM-DDTHH:MM:SSZ"
---

# {Document Name}

## Key Facts
- (extracted facts relevant to concierge)

## Recent Changes
- (what changed since last sync, if detectable)

## Metrics / Data Points
- (any numbers, targets, or metrics mentioned)
```

## Step 5.5: Publish to Shared GitHub Branch (Writer Role Only)

After Steps 4 (Slack) and 5 (GDocs) finish writing local files, fan out to the shared GitHub branch so reader installs can pick up the same context.

**Backend:** `gh api` Contents API against the `live-context` branch in `<ORG>/<TEAM_REPO>`. Configuration lives in `config/shared_context.yaml` under the `shared_backend:` block.

### Step 5.5.1: Gate on configuration

1. Read `config/shared_context.yaml`. If the file is missing, or `<REDACTED_TABLE>` is `"off"` or `"reader"`, **skip this entire step** — only `role: "writer"` publishes. Print `Shared publish: skipped (role=<role>)` and continue to Step 6.

2. Validate that `<REDACTED_TABLE>`, `owner`, `repo`, `branch`, and `path_prefix` are all non-empty. If any is missing, print a warning and skip:
   `Shared publish: skipped — shared_backend config incomplete. See SETUP block in config/shared_context.yaml.`

3. Confirm `gh` is authenticated to the host:
   ```bash
   gh auth status --hostname <REDACTED_INTERNAL_HOST>
   ```
   If not authenticated, print: `Shared publish: skipped — gh CLI not authenticated to <REDACTED_INTERNAL_HOST>.` and skip.

### Step 5.5.2: Build the publish set

Collect every file written or modified during this run:
- Today's `context/slack/YYYY-MM-DD.md`
- Every file in `context/gdocs/` whose watermark was updated this run
- Today's `context/findings/daily/YYYY-MM-DD.md` (if it exists)
- Today's `context/meetings/*.md` files (if any)

Skip files that did not change this run — the goal is fanout of new content, not republishing yesterday's data. (Manifest is always rewritten regardless of file changes — readers need to see a fresh `last_published_at`.)

### Step 5.5.3: Stamp audience into frontmatter

Before uploading each file, ensure its YAML frontmatter contains:
```yaml
shared_audience: "<ORG>/<TEAM_REPO> readers (Internal GHE)"
shared_publish_at: "<UTC ISO 8601 of this publish>"
```
If the file already has those fields, update them. This makes the disclosure scope visible to anyone reading the file in the GitHub UI.

### Step 5.5.4: Upload via gh api Contents API

For each file in the publish set:

1. **Compute the target path** in the branch:
   `<path_prefix>/<relative-path-from-context-root>`
   - e.g., local `context/slack/2026-05-08.md` → branch path `live-context/slack/2026-05-08.md`

2. **Check if the file already exists** on the branch (need its sha to update):
   ```bash
   sha=$(gh api --hostname "$host" \
     "repos/$owner/$repo/contents/<branch-path>?ref=$branch" \
     2>/dev/null | python3 -c "import json,sys; d=json.loads(sys.stdin.read()); print(d['sha']) if isinstance(d, dict) and 'sha' in d else print('')")
   ```
   If `sha` is empty, the file is new (no `-f sha` arg in the PUT below). If non-empty, include it.

3. **Base64-encode the local file:**
   ```bash
   b64=$(base64 -i "<local-file>" | tr -d '\n')
   ```

4. **PUT the file:**
   ```bash
   gh api --hostname "$host" --method PUT \
     "/repos/$owner/$repo/contents/<branch-path>" \
     -f message="Shared sync: <filename> $(date -u +%Y-%m-%dT%H:%MZ)" \
     -f content="$b64" \
     [-f sha="$sha"  # only if file existed] \
     -f branch="$branch"
   ```

5. **Failure mode — file unchanged:** GitHub returns HTTP 422 if the file content matches what's already on the branch. This is fine; treat it as "skipped, already current." Don't error out.

### Step 5.5.5: Delete expired files from the branch

The local archive step (Step 3) removes today-minus-2 files locally. Apply the same expiry to the branch:

1. List `live-context/slack/` and `live-context/findings/daily/` and `live-context/meetings/` via:
   ```bash
   gh api --hostname "$host" \
     "repos/$owner/$repo/contents/$path_prefix/slack?ref=$branch"
   ```
2. For any file whose date in the filename is older than yesterday (slack/meetings) or older than 2 days ago (findings/daily), DELETE it:
   ```bash
   gh api --hostname "$host" --method DELETE \
     "/repos/$owner/$repo/contents/$path_prefix/<sub>/<filename>" \
     -f message="Expire: <filename>" \
     -f sha="<sha-from-list>" \
     -f branch="$branch"
   ```

This keeps the branch lean and prevents readers from accidentally picking up stale files if the manifest references them.

### Step 5.5.6: Write `MANIFEST.json` to the branch

This is the single file readers poll to detect new content. Format:
```json
{
  "last_published_at": "2026-05-08T16:05:00Z",
  "writer": "<USER>",
  "audience": "<ORG>/<TEAM_REPO> readers (Internal GHE)",
  "backend": {
    "type": "github",
    "host": "<REDACTED_INTERNAL_HOST>",
    "owner": "<ORG>",
    "repo": "<TEAM_REPO>",
    "branch": "live-context",
    "path_prefix": "live-context"
  },
  "files": [
    {"path": "slack/2026-05-08.md", "size": 4231, "sha": "<git-blob-sha>", "updated_at": "2026-05-08T16:04:55Z"},
    {"path": "gdocs/activate-experts-exec-dash-ty25.md", "size": 2104, "sha": "<sha>", "updated_at": "2026-05-08T16:05:01Z"},
    {"path": "findings/daily/2026-05-08.md", "size": 891, "sha": "<sha>", "updated_at": "2026-05-08T16:05:02Z"}
  ],
  "expires": {
    "slack": "1 day",
    "findings": "2 days",
    "gdocs": "overwritten on each sync",
    "meetings": "1 day"
  }
}
```

Write the manifest as `live-context/MANIFEST.json` via the same PUT pattern. Manifest is always overwritten on each publish — readers compare `last_published_at` to their local `last_fetched_manifest` to decide whether to fetch.

### Step 5.5.7: Update local watermark

Set `<REDACTED_TABLE>` in `config/shared_context.yaml` to the same `last_published_at` value you wrote into the manifest.

### Step 5.5.8: Audience drift check

If the writer install's `<REDACTED_TABLE>` value differs from what's currently in the published `MANIFEST.json`, prefer the local config value and overwrite the manifest. Print a warning: `Shared publish: audience label changed from <old> to <new>.`

### Failure handling

- **Single file upload fails:** Log the error but continue with the rest. Do NOT abort the run.
- **Manifest write fails:** Hard failure for this step — print an error and exit Step 5.5 (readers will see stale manifest until next run).
- **gh rate limits:** Standard GHE limits are 5000 req/hr per token. Each daily run uses ~10–30 requests. Far below the limit. If a 403 appears anyway, back off 60 seconds and retry once.
- **Branch protection unexpectedly enabled:** If a PUT returns 409 with "PR required", the live-context branch was protected mid-flight. Hard failure — print error and ask user to investigate.

### Print summary

At end of step:
```
Shared publish: <N> files uploaded to GitHub
  Branch: <owner>/<repo>:<branch>
  Path:   <path_prefix>/
  - slack: <count>
  - gdocs: <count> (modified only)
  - findings: <count>
  - meetings: <count>
  Expired (deleted): <count>
  Manifest updated at <UTC timestamp>
  View: <REDACTED_INTERNAL_URL><owner>/<repo>/tree/<branch>/<path_prefix>
```

## Step 6: Sync Slack Channels (Monitor Tier — Weekly Only)

Check the day of the week. If it's **Monday**, also scrape the **monitor** tier channels from `config/channels.yaml`. Same extraction logic as Step 4 (including watermarking), but append to the same `context/slack/YYYY-MM-DD.md` file under a `## Monitor Channels` section.

If it's not Monday, skip monitor channels entirely.

## Step 7: Sync Google Docs (Monitor Tier — Weekly Only)

Same Monday-only rule. Check monitor tier docs from `config/gdocs.yaml`. Only read if modified since the watermark (or last 7 days if no watermark).

## Step 8: Save Watermarks + Log

1. Write the updated `config/watermarks.json` with all new timestamps
2. Print a brief summary to stdout:

```
Layer 3 sync complete — YYYY-MM-DD
  Slack: scraped N primary channels, M new messages (K decisions extracted)
  Slack threads: refreshed T active threads
  GDocs: synced N/M primary docs (K modified, J skipped — unchanged)
  Archived: X slack files, Y findings files
  Monitor: (skipped — not Monday) OR (scraped N channels, M docs)
  Watermark: updated config/watermarks.json
  Shared publish: N files uploaded (writer role) | skipped (role=<reader|off>)
```

## Step 8.5: GDocs Staleness Alarm (Silent-Skip Detection)

**Why this exists:** The Step 5 "skip if unchanged" short-circuit is efficient but can mask failures. If the Drive API returns a `modifiedTime` newer than the watermark but the read/write step silently fails (auth issue, MCP hiccup, transient 5xx), the watermark never advances and every subsequent run continues to short-circuit. This step is the safety net that catches that drift.

### Step 8.5.1: Build the staleness report

After Step 8 finishes, for each doc listed in `config/gdocs.yaml` (primary tier, and monitor tier if it's Monday):

1. Look up the doc's current watermark `last_modified` in `config/watermarks.json`
2. Call `<REDACTED_GDOC_ID>` to get Drive's current `modifiedTime`
3. Compute `drift_days = (today_utc - watermark.last_sync) / 86400`
4. Compute `drive_newer = (drive.modifiedTime > watermark.last_modified)`
5. Classify:
   - **OK:** `drift_days < 7` OR `drive_newer == false` (watermark fresh or doc legitimately untouched)
   - **STALE:** `drift_days >= 7` AND `drive_newer == true` (Drive has newer content the agent missed)
   - **MISSING:** doc is in `gdocs.yaml` but absent from watermarks (never synced)

### Step 8.5.2: Force-refresh STALE docs in-line

For each doc classified STALE:
1. Re-fetch its content via `slides_read` / `read_document` / `sheets_read` (whichever matches `type`)
2. Re-extract Key Facts and overwrite the context file in `context/gdocs/`
3. Update the watermark `last_modified` to Drive's `modifiedTime` and `last_sync` to now
4. Re-publish to the shared GitHub branch (Step 5.5 logic) for STALE docs only

**Why force-refresh inline rather than queue for next run?** Because the next run would short-circuit the same way unless the watermark advances. The only way to break the loop is to actually pull new content during the staleness recovery.

### Step 8.5.3: DM <USER> on alarm

If any docs were classified STALE or MISSING this run, send a Slack DM via `slack_send_message` to `<REDACTED_CHANNEL_ID>` (<USER>'s self-DM) with:

```
⚠️ GDocs Staleness Alarm — YYYY-MM-DD HH:MM PT

The daily Layer 3 sync detected docs where Drive has newer content than the watermark, suggesting the previous sync's GDocs step silently skipped them.

Stale docs auto-refreshed this run:
- {doc_name} (watermark {N} days old, Drive modified {DATE})
- ...

Missing from watermarks (initial sync run):
- {doc_name}
- ...

All flagged docs have been force-refreshed and watermarks updated.
If this alarm fires on consecutive days, escalate — there may be a Drive MCP auth or rate-limit issue.
```

**Rate limit:** Send at most one alarm DM per 24-hour window. If a prior alarm DM exists in the last 24h (search the DM for "GDocs Staleness Alarm"), skip the send and just log to stdout.

### Step 8.5.4: Add to Step 8 summary

Append to the Step 8 stdout summary:
```
  Staleness: N STALE force-refreshed, M MISSING initial-synced, K OK
```

## Error Handling

- If a Slack channel returns no messages: note "No activity" in the context file, don't fail
- If a Google Doc can't be read (auth error): skip it, log the error, continue with others
- If `config/channels.yaml` or `config/gdocs.yaml` doesn't exist: warn and exit
- If `context/` directories don't exist: create them
- If `config/watermarks.json` is corrupted: rename to `watermarks.json.bak`, create fresh, log warning

## Notes

- This task is designed to run as a Claude Code scheduled task (daily at ~7:00 AM PT, before the KPI digest at 9:00 AM)
- It can also be run manually: "run context sync" or "sync Layer 3"
- The 1-day expiry means the agent always has a clean, fresh context window
- Important discoveries should be promoted to Layer 2 via `KG_PENDING_COMMITS.md` — this task does NOT auto-promote
- **Incremental mode:** When run multiple times per day, the watermark ensures only new content is fetched. This makes mid-day re-syncs fast and non-duplicative.
- **Full re-sync:** Delete `config/watermarks.json` to force a full re-sync of all channels and docs
