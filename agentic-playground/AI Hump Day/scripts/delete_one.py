#!/usr/bin/env python3
"""Delete a file from a GitHub Enterprise repo via Contents API."""

import json
import subprocess
import sys


def main():
    if len(sys.argv) != 5:
        print("usage: delete_one.py <repo> <branch> <remote-path> <message>", file=sys.stderr)
        sys.exit(2)
    repo, branch, remote_path, message = sys.argv[1:]
    host = "<REDACTED_INTERNAL_HOST>"

    sha = None
    try:
        out = subprocess.run(
            ["gh", "api", f"repos/{repo}/contents/{remote_path}?ref={branch}",
             "--hostname", host, "--jq", ".sha"],
            capture_output=True, text=True, check=True,
        )
        sha = out.stdout.strip() or None
    except subprocess.CalledProcessError:
        print(f"SKIP (not found): {remote_path}")
        return

    if not sha:
        print(f"SKIP (no sha): {remote_path}")
        return

    payload = {"message": message, "branch": branch, "sha": sha}
    result = subprocess.run(
        ["gh", "api", "-X", "DELETE", f"repos/{repo}/contents/{remote_path}",
         "--hostname", host, "--input", "-", "--jq", ".commit.html_url"],
        input=json.dumps(payload), text=True, capture_output=True,
    )
    if result.returncode != 0:
        print(f"❌ delete failed: {remote_path}")
        print(result.stderr.strip(), file=sys.stderr)
        sys.exit(1)
    print(f"DELETE: {remote_path} ... {result.stdout.strip()}")


if __name__ == "__main__":
    main()
