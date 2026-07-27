#!/usr/bin/env python3
"""
add_forum_topic.py — append an async submission to forum/topics.json.

Usage:
  python3 scripts/add_forum_topic.py \
    --who "<REDACTED>" \
    --topic "How do you fight prompt drift in long agent runs?" \
    --category "help"

Categories: help / brag / idea / hallucination / struggle
"""

import argparse
import json
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TOPICS_FILE = PROJECT_ROOT / "forum" / "topics.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--who", default="anonymous")
    ap.add_argument("--topic", required=True)
    ap.add_argument("--category", default="help",
                    choices=["help", "brag", "idea", "hallucination", "struggle"])
    args = ap.parse_args()

    data = json.loads(TOPICS_FILE.read_text())
    data["topics"].insert(0, {
        "submitted_by": args.who,
        "topic": args.topic,
        "category": args.category,
        "date": date.today().isoformat(),
    })
    TOPICS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"✅ Topic added by {args.who}: {args.topic[:60]}")


if __name__ == "__main__":
    main()
