#!/usr/bin/env python3
"""
process_forum_issues.py — apply open forum/signup issues from GitHub to the repo.

Polls GitHub Enterprise for open issues labeled `forum-topic` or `signup-claim`,
parses each one's body, applies it via the appropriate CLI script, then closes
the issue with a comment linking the applied entry.

Designed to be run by:
  - Manual command:  `python3 scripts/process_forum_issues.py`
  - Scheduled task:  Tuesday/Friday mornings (or hourly during high-activity weeks)

Idempotency: tracks processed issue numbers in `~/.ai-hump-day-processed.json`
so re-running won't duplicate entries even if GitHub state is stale.

Usage:
  python3 scripts/process_forum_issues.py                    # default: process all
  python3 scripts/process_forum_issues.py --dry-run          # show what would happen
  python3 scripts/process_forum_issues.py --only forum       # forum topics only
  python3 scripts/process_forum_issues.py --only signup      # signup claims only
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "<USER>/<USER>-agentic-playground"
HOST = "<REDACTED_INTERNAL_HOST>"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_LOG = Path.home() / ".ai-hump-day-processed.json"

CATEGORIES = {"help", "brag", "idea", "hallucination", "struggle"}


def gh_api(path, method="GET", fields=None):
    """Call GitHub Enterprise API via gh."""
    args = ["gh", "api", "--hostname", HOST]
    if method != "GET":
        args.extend(["-X", method])
    args.append(path)
    if fields:
        for f in fields:
            args.extend(["-f", f])
    out = subprocess.run(args, capture_output=True, text=True, check=False)
    if out.returncode != 0:
        raise RuntimeError(f"gh api {path}: {out.stderr.strip()}")
    return json.loads(out.stdout) if out.stdout.strip() else None


def load_processed():
    if not PROCESSED_LOG.exists():
        return {}
    try:
        return json.loads(PROCESSED_LOG.read_text())
    except Exception:
        return {}


def save_processed(processed):
    PROCESSED_LOG.write_text(json.dumps(processed, indent=2))


def parse_forum_issue(body):
    """Extract who / topic / category from a forum-topic issue body."""
    who = re.search(r"\*\*Submitted by:\*\*\s*(.+?)$", body, re.M)
    cat = re.search(r"\*\*Category:\*\*\s*(?:[^\w]*\s)?(\w+)", body)
    # Topic is in a blockquote following "Topic / question:"
    topic_m = re.search(r"\*\*Topic\s*/\s*question:\*\*\s*\n>\s*(.+?)(?:\n\n|\nRun)", body, re.S)
    if not topic_m:
        topic_m = re.search(r"\*\*Topic\s*/\s*question:\*\*\s*\n>\s*(.+)", body)
    return {
        "who": who.group(1).strip() if who else "anonymous",
        "category": (cat.group(1).strip().lower() if cat else "help"),
        "topic": (topic_m.group(1).strip().replace("\n> ", " ") if topic_m else ""),
    }


def parse_signup_issue(title, body):
    """Extract presenter info + optional shareout enrichment from a signup-claim issue body."""
    session = re.search(r"Session\s+(\d+)", title)
    fields = {
        "session_number": session.group(1) if session else None,
        "date": None,
        "presenter": None,
        "ldap": None,
        "role": None,
        "topic": None,
        "description": None,
        "repo_url": None,
        "live_url": None,
        "slides_url": None,
        "video_url": None,
        "steps": [],
    }
    for key, label in [
        ("date", "Date"),
        ("presenter", "Presenter"),
        ("ldap", "LDAP"),
        ("role", "Role"),
        ("topic", "Topic"),
        ("description", "Description"),
        ("repo_url", "Repo URL"),
        ("live_url", "Live URL"),
        ("slides_url", "Slides URL"),
        ("video_url", "Video URL"),
    ]:
        m = re.search(rf"\*\*{re.escape(label)}:\*\*\s*(.+?)$", body, re.M)
        if m:
            val = m.group(1).strip()
            if val and val != "(not provided)":
                fields[key] = val

    # Parse demo steps section
    steps_section = re.search(r"\*\*Demo steps:\*\*\s*\n((?:\d+\.\s+.+\n?)+)", body)
    if steps_section:
        for line in steps_section.group(1).strip().split("\n"):
            m = re.match(r"^\d+\.\s+(.+)$", line.strip())
            if m:
                fields["steps"].append(m.group(1).strip())
    return fields


def apply_forum(parsed, dry_run=False):
    cat = parsed["category"]
    if cat not in CATEGORIES:
        cat = "help"
    cmd = [
        "python3", str(PROJECT_ROOT / "scripts" / "add_forum_topic.py"),
        "--who", parsed["who"],
        "--topic", parsed["topic"] or "(no topic)",
        "--category", cat,
    ]
    if dry_run:
        print("  DRY: " + " ".join(repr(a) for a in cmd))
        return True
    out = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if out.returncode != 0:
        print(f"  ❌ add_forum_topic failed: {out.stderr}")
        return False
    return True


def apply_signup(parsed, dry_run=False):
    if not parsed["session_number"] or not parsed["presenter"] or not parsed["ldap"]:
        print(f"  ❌ signup issue missing required fields: {parsed}")
        return False
    cmd = [
        "python3", str(PROJECT_ROOT / "scripts" / "manage_signups.py"),
        "claim", parsed["session_number"],
        "--presenter", parsed["presenter"],
        "--ldap", parsed["ldap"],
    ]
    if parsed.get("topic"):
        cmd.extend(["--topic", parsed["topic"]])
    if parsed.get("role"):
        cmd.extend(["--role", parsed["role"]])
    if dry_run:
        print("  DRY: " + " ".join(repr(a) for a in cmd))
        return True
    out = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if out.returncode != 0:
        print(f"  ❌ manage_signups failed: {out.stderr}")
        return False
    # Optional enrichment: if richer fields were provided, also write the
    # shareout block in data.json for this presenter's session date.
    has_enrichment = any([
        parsed.get("description"), parsed.get("repo_url"), parsed.get("live_url"),
        parsed.get("slides_url"), parsed.get("video_url"), parsed.get("steps"),
    ])
    if has_enrichment:
        enrich_shareout(parsed)
    return True


def enrich_shareout(parsed):
    """Write the parsed shareout info into dashboard/data.json under `shareout`.

    Only does this when the new presenter's session date matches the CURRENT
    session in data.json — otherwise stores it in a side file
    (`signups/pending-shareouts/<session_number>.json`) for later swap-in.
    """
    data_path = PROJECT_ROOT / "dashboard" / "data.json"
    data = json.loads(data_path.read_text())
    current_session_num = data.get("session", {}).get("number")

    shareout = {
        "presenter": parsed["presenter"],
        "role": parsed.get("role") or "",
        "topic": parsed["topic"] or "",
        "description": parsed.get("description") or "",
    }
    if parsed.get("repo_url"):
        shareout["repoUrl"] = parsed["repo_url"]
    if parsed.get("live_url"):
        shareout["liveUrl"] = parsed["live_url"]
    if parsed.get("slides_url"):
        shareout["slidesUrl"] = parsed["slides_url"]
    if parsed.get("video_url"):
        shareout["videoUrl"] = parsed["video_url"]
    if parsed.get("steps"):
        shareout["demoSteps"] = [
            {"step": f"{i + 1}.", "detail": s}
            for i, s in enumerate(parsed["steps"])
        ]

    target_session = int(parsed["session_number"])
    if target_session == current_session_num:
        # Live session — update the dashboard now
        data["shareout"] = shareout
        data_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        print(f"  ✨ Enriched current session #{target_session} shareout block")
    else:
        # Future session — stash for later
        pending_dir = PROJECT_ROOT / "signups" / "pending-shareouts"
        pending_dir.mkdir(exist_ok=True)
        out_file = pending_dir / f"session-{target_session:03d}.json"
        out_file.write_text(json.dumps(shareout, indent=2, ensure_ascii=False) + "\n")
        print(f"  📦 Stashed shareout enrichment for session #{target_session} → {out_file.name}")


def comment_and_close(issue_num, comment, dry_run=False):
    if dry_run:
        print(f"  DRY: would comment + close #{issue_num}")
        return
    gh_api(f"repos/{REPO}/issues/{issue_num}/comments", method="POST",
           fields=[f"body={comment}"])
    gh_api(f"repos/{REPO}/issues/{issue_num}", method="PATCH",
           fields=["state=closed"])


def publish():
    """Republish the dashboard so the new entries hit GitHub Pages.

    Uses the in-repo scripts/publish.sh (permanent). The old /tmp location
    got wiped on every reboot, silently breaking this step — kept only as
    a legacy fallback.
    """
    candidates_paths = [
        PROJECT_ROOT / "scripts" / "publish.sh",
        Path("/tmp/publish-aihumpday.sh"),
    ]
    publish_script = next((p for p in candidates_paths if p.exists()), None)
    if publish_script is None:
        print("  ⚠️  no publish script found — changes applied locally but NOT pushed")
        return
    out = subprocess.run(["bash", str(publish_script)], capture_output=True, text=True)
    if out.returncode != 0:
        print(f"  ⚠️  publish failed: {out.stderr[-200:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", choices=["forum", "signup"],
                    help="Only process this label (default: both)")
    args = ap.parse_args()

    # Issues are sorted by intent — first by label (works when labels are applied),
    # then by title prefix as a fallback (catches submissions that didn't get labeled).
    # This makes the processor robust to GHE Enterprise's silent label-drop behavior.
    intent_groups = []
    if args.only != "signup":
        intent_groups.append(("forum-topic", "[forum:", "forum"))
    if args.only != "forum":
        intent_groups.append(("signup-claim", "[claim]", "signup"))

    processed = load_processed()
    any_applied = False

    # Pull all open issues once and bucket them by intent
    all_open = gh_api(f"repos/{REPO}/issues?state=open&per_page=50") or []

    for label, title_prefix, kind in intent_groups:
        # Match by either label OR title prefix — whichever came through
        matching = []
        for issue in all_open:
            issue_labels = [l["name"] for l in issue.get("labels", [])]
            title = issue.get("title") or ""
            if label in issue_labels or title.startswith(title_prefix):
                matching.append(issue)

        print(f"\n=== Open issues for '{kind}' (label='{label}' OR title startswith '{title_prefix}') ===")
        if not matching:
            print("  (none)")
            continue

        # Auto-apply missing labels so the next pass sees them, and so the issue list view is clean
        for issue in matching:
            issue_labels = [l["name"] for l in issue.get("labels", [])]
            if label not in issue_labels:
                if not args.dry_run:
                    try:
                        gh_api(f"repos/{REPO}/issues/{issue['number']}/labels",
                               method="POST", fields=[f"labels[]={label}"])
                        print(f"  + applied missing '{label}' label to #{issue['number']}")
                    except Exception as e:
                        print(f"  ⚠️  could not label #{issue['number']}: {e}")

        for issue in matching:
            num = issue["number"]
            key = str(num)
            if processed.get(key):
                print(f"  #{num} skipped (already processed at {processed[key]})")
                continue
            print(f"  #{num} {issue['title']}")
            if kind == "forum":
                parsed = parse_forum_issue(issue["body"] or "")
                print(f"    → {parsed}")
                ok = apply_forum(parsed, args.dry_run)
                comment = (
                    f"Applied via `add_forum_topic.py`. The topic now lives in "
                    f"[`forum/topics.json`](https://{HOST}/{REPO}/blob/master/"
                    f"AI%20Hump%20Day/forum/topics.json) and will appear on the "
                    f"[Open Forum page](https://{HOST}/pages/{REPO}/"
                    f"AI%20Hump%20Day/forum/) within ~60s."
                )
            else:
                parsed = parse_signup_issue(issue["title"], issue["body"] or "")
                print(f"    → {parsed}")
                ok = apply_signup(parsed, args.dry_run)
                comment = (
                    f"Applied via `manage_signups.py`. You're on the schedule! "
                    f"See the [Sign-up Calendar](https://{HOST}/pages/{REPO}/"
                    f"AI%20Hump%20Day/signups/) for confirmation."
                )
            if ok:
                comment_and_close(num, comment, args.dry_run)
                from datetime import datetime, timezone
                processed[key] = datetime.now(timezone.utc).isoformat()
                any_applied = True

    if not args.dry_run:
        save_processed(processed)

    if any_applied and not args.dry_run:
        print("\n=== Publishing ===")
        publish()
        print("\n✅ Done. Pages will reflect changes in ~30-60s.")
    elif args.dry_run:
        print("\n✅ Dry run complete. No changes made.")
    else:
        print("\n✅ Nothing new to apply.")


if __name__ == "__main__":
    main()
