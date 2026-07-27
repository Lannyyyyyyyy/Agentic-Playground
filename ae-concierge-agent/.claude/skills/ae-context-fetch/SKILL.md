---
name: ae-context-fetch
description: Pull shared Layer 3 context (Slack scrapes, GDocs, findings) from the <TEAM_REPO> live-context branch into local knowledge_graph/context/ — for reader-role installs only
---

You are pulling shared Layer 3 context from a writer install's GitHub branch into this install's local `knowledge_graph/context/`. This skill exists because Layer 3 is gitignored, so a teammate who clones the agent repo gets Layers 1 and 2 but no live context. Running this skill on session start populates Layer 3 from the shared `live-context` branch on `<ORG>/<TEAM_REPO>` so the agent has fresh business context without scraping Slack independently.

**This skill is for reader-role installs only.** The writer install never runs this — it publishes via `ae-context-sync` Step 5.5.

## Step 1: Read Configuration

Read `config/shared_context.yaml`. If the file doesn't exist, **exit silently** — this install isn't configured for shared context yet. Do not error.

Extract config fields under `shared_backend:`:
- `host`, `owner`, `repo`, `branch`, `path_prefix`
- `role` — must be `"reader"` for this skill to do anything

Behavior by role:
- `"writer"` → exit silently. Writers don't fetch. They publish.
- `"off"` → exit silently. This install opted out.
- `"reader"` → proceed.
- Anything else → exit with warning: `Unknown role: <value>. Expected writer/reader/off.`

If any of `host`, `owner`, `repo`, `branch`, `path_prefix` is empty:
- Print: `Shared fetch: skipped — shared_backend config incomplete in config/shared_context.yaml.`
- Exit.

## Step 2: Read the Manifest

Use `gh api` Contents API to fetch `MANIFEST.json` from the branch:

```bash
gh api --hostname "$host" \
  "repos/$owner/$repo/contents/$path_prefix/MANIFEST.json?ref=$branch" \
  | python3 -c "import json,sys,base64; d=json.loads(sys.stdin.read()); print(base64.b64decode(d['content']).decode())"
```

The `gh api` Contents API returns the file metadata + base64-encoded content. Decode the `content` field to get the JSON.

If the manifest is not found (HTTP 404):
- Print: `Shared fetch: MANIFEST.json not found in <owner>/<repo>:<branch>/<path_prefix>. Either the writer hasn't run yet or you don't have read access.`
- Exit. Continue session with Layer 1+2 only.

If `gh` returns 401/403:
- Print: `Shared fetch: gh auth failed. Run 'gh auth login --hostname <host>' and retry.`
- Exit.

Parse the manifest — the writer-published format is:
```json
{
  "last_published_at": "ISO 8601 UTC",
  "writer": "username",
  "audience": "<ORG>/<TEAM_REPO> readers (Internal GHE)",
  "backend": {...},
  "files": [{"path": "slack/YYYY-MM-DD.md", "size": N, "sha": "...", "updated_at": "ISO 8601"}],
  "expires": {...}
}
```

## Step 3: Compare to Local Watermark

Read `<REDACTED_TABLE>` from `config/shared_context.yaml`.

- If `last_fetched_manifest == manifest.last_published_at` → **everything in sync, skip download**. Print: `Shared fetch: up to date (last published <relative time>).` Exit.
- If `last_fetched_manifest is null` → first fetch ever. Download every file in the manifest.
- Otherwise → download only files whose `updated_at` is newer than `last_fetched_manifest`.

## Step 4: Staleness Warning

Compute the age of the manifest's `last_published_at` vs current UTC.

- If age > 24 hours: print a warning before downloading: `Shared fetch: manifest is <N> hours old — writer install may be offline. Local context may be stale.`
- If age > 72 hours: print a stronger warning. Suggest the user manually run `ae-context-sync` locally if they have writer-equivalent auth, otherwise proceed with stale.
- If age <= 24 hours: no warning, proceed silently.

## Step 5: Download Files

For each file in the download set:

1. Compute the local target path: `knowledge_graph/context/<manifest.files[i].path>`
   - e.g., `slack/2026-05-08.md` → `knowledge_graph/context/slack/2026-05-08.md`
2. Compute the branch source path: `<path_prefix>/<manifest.files[i].path>`
   - e.g., `live-context/slack/2026-05-08.md`
3. Create the parent directory locally if it doesn't exist.
4. Download via gh api:
   ```bash
   gh api --hostname "$host" \
     "repos/$owner/$repo/contents/$branch_path?ref=$branch" \
     | python3 -c "import json,sys,base64; d=json.loads(sys.stdin.read()); print(base64.b64decode(d['content']).decode())" \
     > "<local-path>"
   ```
5. If a download fails, log the error and continue with the rest. Don't abort on a single file failure — but do NOT update the watermark in Step 7 if any file failed (so next run retries).

## Step 6: Local Expiry (Same Rules as ae-context-sync)

After downloading, run the same archive/expiry rules that `ae-context-sync` Step 3 runs locally:

- `context/slack/`: keep today + yesterday only, archive older.
- `context/findings/daily/`: keep today + yesterday, archive older.
- `context/meetings/`: keep today only.
- `context/gdocs/`: do NOT archive (overwritten on each sync).

This ensures readers don't accumulate stale files even if the writer's manifest still references files older than the expiry window.

## Step 7: Update Watermark

If all files in the download set succeeded, write back to `config/shared_context.yaml`:
- `<REDACTED_TABLE>`: set to the manifest's `last_published_at` value.

If any file failed, leave the watermark unchanged so the next fetch retries.

## Step 8: Print Summary

```
Shared fetch complete
  Branch: <owner>/<repo>:<branch>
  Manifest age: <N> minutes/hours
  Writer: <username>
  Audience: <scope>
  Downloaded: <count> files (slack=<n>, gdocs=<n>, findings=<n>, meetings=<n>)
  Skipped (already current): <count>
  Failed: <count>
  Local context now reflects: <last_published_at>
```

## When to Run This Skill

- **On agent session start** if `<REDACTED_TABLE> == "reader"`. This is wired via the `SessionStart` hook in `.claude/settings.json`, which calls `scripts/session-start-fetch.sh` to surface the reminder.
- **On demand** when a reader notices their context is stale: "fetch shared context", "pull latest concierge context".
- **Not on a cron** — sessions are bursty enough that on-session-start fetching is sufficient. Cron-based fetch would burn API quota with no benefit.

## What This Skill Does NOT Do

- **Does NOT scrape Slack or GDocs directly.** That's `ae-context-sync`'s job (writer only). Readers get pre-scraped content.
- **Does NOT modify `config/watermarks.json`.** That tracks Slack/GDoc API watermarks for the writer's own scraping. Readers don't scrape, so they don't touch it.
- **Does NOT publish or write to the branch.** Reader-only — read access to the branch is sufficient.
- **Does NOT clone the repo or run git commands.** Uses `gh api` Contents API only — no working tree changes, no `.git` mutations.
- **Does NOT fall back to local Slack scraping if the manifest is missing.** That would defeat the purpose. If the shared store is broken, the reader is told and continues with Layer 1+2.

## Failure Modes & Recovery

| Mode | Symptom | Resolution |
|---|---|---|
| gh auth expired | `gh api` returns 401 | Print "Run gh auth login --hostname <host>" and exit. Reader's session continues with Layer 1+2. |
| Branch removed / repo permissions revoked | 404 on manifest path | Print explanation, exit. |
| Manifest malformed JSON | JSON parse error | Print error, exit. Don't write to local context. |
| Download partially fails | Some files 404, others succeed | Continue with successful downloads. Don't update watermark — next fetch will retry the failures. |
| Audience label changed | Manifest's `audience` field differs from last fetch | Print informational note: `Audience scope changed: <old> → <new>`. Continue fetching. |
| Disk full | Local write fails | Print error, leave watermark unchanged, exit. |
| Branch protection enabled on live-context | n/a for reads — protection only affects writes | No effect on this skill. |

<LINE REDACTED FOR PUBLIC CLONE>

The files this skill downloads contain Layer 3 context that was scraped from Slack channels including `#cg-concierge-alerts` and `#ae-data-team` — channels with tax-prep operational data. The manifest's `audience` field documents the disclosure scope. The actual access boundary is the `<TEAM_REPO>` repo's `internal` visibility on Intuit GHE — anyone with read access on the repo can read these files via the GitHub UI or `gh api`.

If you're a reader and you don't recognize the audience label, or believe you shouldn't have access, stop using this skill and contact <USER>.
