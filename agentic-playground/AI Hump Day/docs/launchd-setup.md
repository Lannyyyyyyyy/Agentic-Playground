# launchd auto-processor — fully background forum/signup automation

Runs the AI Hump Day forum + signup processor every 30 minutes via macOS launchd. Server-side enough that you don't need Claude Code open. Survives reboots. Quiet when there's nothing to do.

## Why launchd (and not GitHub Actions or Claude scheduled tasks)

| Approach | Why we didn't use it |
|---|---|
| **GitHub Actions** | Intuit GHE disables Actions at the org level — can't enable per-repo. |
| **Claude Code scheduled tasks (MCP)** | Only fires when Claude Code is open. Approval dialog gated behind interactive mode that some sessions can't surface. |
| **macOS launchd** ✅ | Native to the OS, runs whenever Mac is awake, no UI gates. |

## What it does

Every 30 minutes:
1. Scans `<USER>/<USER>-agentic-playground` for open issues matching `forum-topic`/`signup-claim` labels OR `[forum:`/`[claim]` title prefixes
2. Auto-applies missing labels (GHE drops them sometimes)
3. For forum topics → appends to `forum/topics.json` via `add_forum_topic.py`
4. For signup claims → updates `signups/signups.json` via `manage_signups.py claim`, optionally enriches `dashboard/data.json` shareout block
5. Comments on the issue with a link, closes it
6. Runs `/tmp/publish-aihumpday.sh` to push changes
7. GitHub Pages rebuilds → live forum/calendar updates within ~60s

## Quick install (<USER>'s Mac)

```bash
cd /Users/<USER>/Desktop/ai-hump-day
./scripts/install-launchd.sh install
```

That's it. The script copies the wrapper to `~/Library/Application Support/ai-hump-day/`, installs the plist to `~/Library/LaunchAgents/`, and bootstraps the job. First fire happens immediately (RunAtLoad), then every 30 min.

## Daily management

```bash
./scripts/install-launchd.sh status     # is it loaded? what was the last exit code?
./scripts/install-launchd.sh logs       # tail recent runs from ~/.ai-hump-day-processor.log
./scripts/install-launchd.sh test       # fire one manually (good for testing fixes)
./scripts/install-launchd.sh uninstall  # turn it off completely
```

## What the files do

| File | Purpose |
|---|---|
| `scripts/install-launchd.sh` | install/uninstall/status/logs/test CLI |
| `scripts/run-forum-processor.sh` | Wrapper that sets PATH, runs the Python processor, captures output to log |
| `scripts/com.user.ai-hump-day-forum.plist` | launchd job definition |
| `~/Library/Application Support/ai-hump-day/run-forum-processor.sh` | **Copy** of the wrapper, in a launchd-FDA-safe location |
| `~/Library/LaunchAgents/com.user.ai-hump-day-forum.plist` | **Installed** copy of the plist (where launchd reads from) |
| `~/.ai-hump-day-processor.log` | Rolling log of every run (auto-rotates at 2000 lines) |
| `~/.ai-hump-day-launchd.{out,err}` | launchd's own stdout/stderr capture (mostly empty, useful for diagnosing install errors) |

## The Full Disk Access trap

macOS Sonoma/Sequoia restricts launchd-spawned processes from launching binaries that live in `~/Desktop`, `~/Documents`, `~/Downloads`. If you put the wrapper script in `~/Desktop/ai-hump-day/scripts/`, the job will load but **immediately fail** with:

```
shell-init: error retrieving current directory: getcwd: cannot access parent directories: Operation not permitted
/bin/bash: ...: Operation not permitted
```

**The fix**: The wrapper script must live somewhere launchd can access — `~/Library/Application Support/` works. The `install-launchd.sh` script handles this automatically: it copies the wrapper from `scripts/` to `~/Library/Application Support/ai-hump-day/` and points the plist at the copy.

The Python script it runs (and the rest of the project) can stay in `~/Desktop/` — once the wrapper is running, *it* can `cd` into Desktop because the user's normal file permissions apply, not launchd's restricted context.

## For a different contributor's Mac

If another teammate wants to run this on their own machine:

1. Clone the repo
2. Edit `scripts/com.user.ai-hump-day-forum.plist`:
   - Change `com.user.ai-hump-day-forum` → `com.<yourldap>.ai-hump-day-forum`
   - Change `/Users/<USER>/...` paths to `/Users/<yourldap>/...`
3. Rename the plist file to match the new label
4. Update `LABEL=` and `SRC_PLIST=` at the top of `scripts/install-launchd.sh`
5. Run `./scripts/install-launchd.sh install`

Long term we could write a `setup.sh` that does the sed-replace automatically — for now this is a 60-second manual edit.

## Troubleshooting

**"Job loaded but never fires"** → check `~/.ai-hump-day-launchd.err` for FDA errors. If present, the wrapper script isn't in an FDA-safe location. Re-run `install` (it re-copies).

**"exit=126 in launchctl list"** → the wrapper script isn't executable. Run `chmod +x ~/Library/Application\ Support/ai-hump-day/run-forum-processor.sh`.

**"exit=127"** → `python3` or `gh` not on PATH. The wrapper exports `/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin` — add yours if needed.

**"Job fires but nothing reaches GitHub"** → run `./scripts/install-launchd.sh test` to see the live output. Usually it's a `gh auth` token expiry — run `gh auth status` and re-login if needed.

**"Want to stop it temporarily without uninstalling"** → `launchctl bootout gui/$(id -u)/com.user.ai-hump-day-forum`. To re-enable: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.user.ai-hump-day-forum.plist`.

## Why every 30 minutes (and not faster)

- **Pages rebuild rate-limit**: GitHub Pages aggressively coalesces builds. Pushing every 5 min would just queue.
- **GitHub API rate limits**: 5000 calls/hr for authenticated users. 30-min cadence uses ~5 calls per run → 240/hr → well within budget.
- **Human expectation**: submitters get an auto-comment on their issue when the next poll catches it. 30 min feels "automated" without being aggressive.
- **Battery friendly**: 48 runs/day × ~2 sec each = under 2 min of CPU/network usage per day.

Faster cadences (every 5 min, every 15 min) would all work — just edit `StartInterval` in the plist and reinstall. Slower (hourly) also works.
