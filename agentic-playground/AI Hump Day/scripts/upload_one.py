#!/usr/bin/env python3
"""
Upload a single file to a GitHub Enterprise repo via the Contents API.
Designed for use from publish-aihumpday.sh — much safer than `jq -n` for
large files (no shell-arg size limits, no jq OOMs on base64 payloads).

Usage:
  python3 scripts/upload_one.py <repo> <branch> <local-path> <remote-path> <message>
"""

import base64
import json
import os
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 6:
        print("usage: upload_one.py <repo> <branch> <local-path> <remote-path> <message>",
              file=sys.stderr)
        sys.exit(2)

    repo, branch, local_path, remote_path, message = sys.argv[1:]
    host = "<REDACTED_INTERNAL_HOST>"

    local = Path(local_path)
    if not local.is_file():
        print(f"SKIP (missing): {local_path}")
        return

    # Read + base64-encode
    content_b64 = base64.b64encode(local.read_bytes()).decode("ascii")

    # Get existing sha if any (so we update instead of create)
    sha = None
    try:
        out = subprocess.run(
            ["gh", "api", f"repos/{repo}/contents/{remote_path}?ref={branch}",
             "--hostname", host, "--jq", ".sha"],
            capture_output=True, text=True, check=True,
        )
        sha = out.stdout.strip() or None
    except subprocess.CalledProcessError:
        sha = None

    payload = {
        "message": message,
        "content": content_b64,
        "branch": branch,
    }
    if sha:
        payload["sha"] = sha
        verb = "UPDATE"
    else:
        verb = "CREATE"

    # PUT via stdin to avoid arg-size limits
    result = subprocess.run(
        ["gh", "api", "-X", "PUT", f"repos/{repo}/contents/{remote_path}",
         "--hostname", host, "--input", "-", "--jq", ".content.html_url"],
        input=json.dumps(payload), text=True, capture_output=True,
    )
    if result.returncode != 0:
        print(f"❌ {verb} failed: {remote_path}")
        print(result.stderr.strip(), file=sys.stderr)
        sys.exit(1)

    url = result.stdout.strip()
    print(f"{verb}: {remote_path} ... {url}")


if __name__ == "__main__":
    main()
