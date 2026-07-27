#!/usr/bin/env python3
"""
promote_pending_shareout.py — swap a pending shareout into the live dashboard.

When someone signs up for a future session and provides rich shareout fields
(description, links, demo steps), `process_forum_issues.py` stashes those in
`signups/pending-shareouts/session-NNN.json`. This script runs Wednesday
morning, looks at the current session number from `dashboard/data.json`, and
if there's a matching pending file, swaps it in as the live shareout.

Idempotent: deletes the pending file after promotion so it won't re-promote.

Usage:
  python3 scripts/promote_pending_shareout.py            # current session
  python3 scripts/promote_pending_shareout.py --session 3  # force a specific one
"""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "dashboard" / "data.json"
PENDING_DIR = PROJECT_ROOT / "signups" / "pending-shareouts"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", type=int, help="Force a specific session number")
    args = ap.parse_args()

    if not DATA_PATH.exists():
        print(f"❌ {DATA_PATH} not found")
        sys.exit(1)
    data = json.loads(DATA_PATH.read_text())
    target = args.session or data.get("session", {}).get("number")
    if not target:
        print("❌ Couldn't determine session number")
        sys.exit(1)

    pending_file = PENDING_DIR / f"session-{target:03d}.json"
    if not pending_file.exists():
        print(f"ℹ️  No pending shareout for session #{target} — nothing to promote.")
        return

    shareout = json.loads(pending_file.read_text())
    data["shareout"] = shareout
    DATA_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"✅ Promoted pending shareout → live for session #{target}")
    print(f"   Presenter: {shareout.get('presenter')}")
    print(f"   Topic:     {shareout.get('topic')}")

    # Archive the pending file so we don't re-promote on next run
    archive_dir = PENDING_DIR / "_promoted"
    archive_dir.mkdir(exist_ok=True)
    pending_file.rename(archive_dir / pending_file.name)
    print(f"   Archived:  {pending_file.name} → _promoted/")


if __name__ == "__main__":
    main()
