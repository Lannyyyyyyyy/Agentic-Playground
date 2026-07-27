#!/usr/bin/env python3
"""
draft_weekly_theme.py — print the right themed-post for the current Friday.

Rotates through 6 themes:
  1. Prompt-Off
  2. AI Nugget Exchange
  3. <REDACTED_CAMPAIGN>
  4. Hallucination of the Week
  5. Personas & Roleplay
  6. Fun Experiments

The rotation is *deterministic* from the ISO week number, so re-running it
the same week always gives the same theme. Cycle: week_number % 6.

Usage:
  python3 scripts/draft_weekly_theme.py             # current week's theme
  python3 scripts/draft_weekly_theme.py --next      # next Friday's theme
  python3 scripts/draft_weekly_theme.py --week 3    # force specific theme (1-6)
  python3 scripts/draft_weekly_theme.py --copy      # also pbcopy on macOS

Output: Slack-ready markdown to stdout. Review, then paste to #ai-hump-day.
"""

import argparse
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = PROJECT_ROOT / "slack-templates" / "weekly-themes"

THEMES = [
    ("Prompt-Off Challenge",    "theme-01-prompt-off.md",     "🏆 Prompt-Off"),
    ("AI Nugget Exchange",      "theme-02-ai-nugget.md",      "💡 AI Nugget Exchange"),
    ("<REDACTED_CAMPAIGN>",            "theme-03-struggle-bus.md",   "🚌 <REDACTED_CAMPAIGN>"),
    ("Hallucination of the Week","theme-04-hallucination.md", "🤖 Hallucination of the Week"),
    ("Personas & Roleplay",     "theme-05-personas.md",       "🎭 Personas"),
    ("Fun Experiments",         "theme-06-experiments.md",    "🧪 Fun Experiments"),
]
SEED_FILE = THEMES_DIR / "seed-content.md"


def friday_of_week(d):
    """Return the Friday of the ISO week containing d."""
    # weekday(): Mon=0, Fri=4
    return d + timedelta(days=(4 - d.weekday()))


def pick_theme_index(d):
    """ISO week % 6 → 0..5. Stable per week."""
    iso_week = d.isocalendar().week
    return iso_week % len(THEMES)


def extract_seed(theme_marker):
    """Pull the seed example block for a given theme from seed-content.md.

    Section format:
      ## 🚌 <REDACTED_CAMPAIGN>

      > I'll start. ...

      ---
    """
    if not SEED_FILE.exists():
        return None
    text = SEED_FILE.read_text()
    # Find the section header (e.g. "## 🚌 <REDACTED_CAMPAIGN>")
    pattern = re.compile(rf"^##\s+{re.escape(theme_marker)}\s*$(.*?)(?=^---|^##|\Z)",
                          re.M | re.S)
    m = pattern.search(text)
    if not m:
        return None
    body = m.group(1).strip()
    # Strip leading "> " quote markers, keep blank lines
    lines = []
    for line in body.split("\n"):
        if line.startswith("> "):
            lines.append(line[2:])
        elif line.strip() == ">":
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--next", action="store_true", help="Use next Friday")
    ap.add_argument("--week", type=int, help="Force theme 1-6")
    ap.add_argument("--copy", action="store_true", help="Pipe to pbcopy (macOS)")
    ap.add_argument("--seed", action="store_true",
                    help="Print only the seed reply (for posting as a thread reply)")
    args = ap.parse_args()

    today = date.today()
    target = friday_of_week(today)
    if args.next:
        target = target + timedelta(days=7)

    if args.week is not None:
        idx = (args.week - 1) % len(THEMES)
    else:
        idx = pick_theme_index(target)

    name, filename, theme_marker = THEMES[idx]

    if args.seed:
        seed = extract_seed(theme_marker)
        if seed:
            print(seed)
            if args.copy and sys.platform == "darwin":
                try:
                    subprocess.run(["pbcopy"], input=seed, text=True, check=True)
                    print("# ✅ Seed copied to clipboard.", file=sys.stderr)
                except Exception:
                    pass
        else:
            print(f"# ⚠️ No seed found for theme: {theme_marker}", file=sys.stderr)
        return

    body = (THEMES_DIR / filename).read_text()
    body = body.replace("{{WEEK_OF}}", target.strftime("%b %-d"))

    # Strip the heading + first horizontal rule (those are doc-only)
    # The actual post starts after the first `---`
    post = body.split("---", 1)[1].strip()
    post = post.split("---")[0].strip()  # ignore "why it works" trailer

    print(f"# Theme {idx + 1}/6: {name}")
    print(f"# Target Friday: {target.isoformat()}")
    print(f"# Source: {filename}")
    print()
    print(post)
    print()

    if args.copy and sys.platform == "darwin":
        try:
            subprocess.run(["pbcopy"], input=post, text=True, check=True)
            print("# ✅ Copied to clipboard.", file=sys.stderr)
        except Exception as e:
            print(f"# ⚠️ pbcopy failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
