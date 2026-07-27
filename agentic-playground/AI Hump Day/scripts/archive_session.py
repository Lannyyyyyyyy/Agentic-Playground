#!/usr/bin/env python3
"""
archive_session.py — snapshot this week's full dashboard into sessions/<date>/.

The archive is a fully PLAYABLE mini-dashboard at sessions/<date>/dashboard/.
Each archived session has its own HTML/CSS/JS/data.json so you can click
through Welcome→Meme→News exactly as it appeared that day, even years later.

Layout after running:
  sessions/<date>/
    ├── data.json          (the data snapshot, also used by sessions/index.html cards)
    ├── meme.<ext>          (the meme file, copied locally)
    └── dashboard/
        ├── index.html      (HTML with adjusted asset paths)
        ├── styles.css      (full copy)
        ├── dashboard.js    (full copy)
        └── data.json       (symlink-like duplicate so the page works standalone)

The main `dashboard/` folder always shows the CURRENT week — this snapshot
keeps a frozen replayable copy.

Usage:
  python3 scripts/archive_session.py             # uses session.date from data.json
  python3 scripts/archive_session.py 2026-05-13  # override the date
  python3 scripts/archive_session.py --shallow   # data + meme only (legacy mode)
"""

import argparse
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
DASHBOARD_DATA = DASHBOARD_DIR / "data.json"
MEMES_DIR = PROJECT_ROOT / "memes"
SESSIONS_DIR = PROJECT_ROOT / "sessions"
INDEX_FILE = SESSIONS_DIR / "index.json"


def parse_session_date(s):
    s = s.strip()
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        pass
    if "·" in s:
        s = s.split("·", 1)[1].strip()
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse session date: {s!r}")


def adjust_html_for_archive(html, date_key):
    """Rewrite asset paths so the archived dashboard pulls assets from the
    main project (../../assets, ../../memes) rather than expecting them
    inline. Also flag visually that this is a frozen archive."""
    # ../assets/foo.png  →  ../../assets/foo.png
    html = re.sub(r'(src|href)="\.\./assets/', r'\1="../../assets/', html)
    # ../memes/foo.png   →  ../meme.png (we copy the meme local to the session)
    # We DON'T rewrite this — data.json will point to "meme.png" (sibling)
    # and the rendering JS will resolve relative to the page.

    # Inject a small "archived session" banner before the closing </body>
    banner = (
        '<style>'
        '.archive-banner { position:fixed; bottom:12px; right:12px;'
        ' background:#ff7aa6; color:white; padding:6px 12px; border-radius:8px;'
        ' font-family:system-ui,-apple-system,sans-serif; font-size:11px;'
        ' font-weight:700; letter-spacing:0.05em; text-transform:uppercase;'
        ' box-shadow:0 4px 12px rgba(0,0,0,0.15); z-index:1000;'
        ' text-decoration:none; }'
        '.archive-banner a { color:white; text-decoration:none; }'
        '.archive-banner a:hover { text-decoration:underline; }'
        '</style>'
        '<div class="archive-banner">📦 Archived session · '
        f'{date_key} · <a href="../../dashboard/">→ This week\'s dashboard</a>'
        '</div>'
    )
    html = html.replace("</body>", banner + "\n</body>")
    return html


def adjust_data_for_archive(data):
    """Rewrite the data.json paths so the archived dashboard resolves assets
    correctly when it's served from sessions/<date>/dashboard/."""
    # Meme path: was "../memes/week-2026-05-XX.png" → use sibling "../meme.<ext>"
    meme = data.get("meme", {})
    if isinstance(meme, dict) and meme.get("imageUrl"):
        # We can't know the extension here; the caller patches the dict.
        pass
    # Music tracks live at ../assets/music/ from dashboard's POV.
    # From sessions/<date>/dashboard/ they live at ../../assets/music/ — but
    # the JS uses literal `../assets/music/<file>` strings so we need a way
    # to tell it. Simplest: data.json gets a `assetBase` field that the JS
    # checks. We add it here.
    data["_assetBase"] = "../../assets/"
    return data


def snapshot_dashboard(session_dir, date_key, data):
    """Copy HTML/CSS/JS into sessions/<date>/dashboard/ with adjusted paths."""
    dashboard_archive = session_dir / "dashboard"
    dashboard_archive.mkdir(parents=True, exist_ok=True)

    # CSS + JS: straight copy
    shutil.copy2(DASHBOARD_DIR / "styles.css", dashboard_archive / "styles.css")
    shutil.copy2(DASHBOARD_DIR / "dashboard.js", dashboard_archive / "dashboard.js")

    # HTML: copy + adjust asset paths + inject archive banner
    html_src = (DASHBOARD_DIR / "index.html").read_text()
    html_out = adjust_html_for_archive(html_src, date_key)
    (dashboard_archive / "index.html").write_text(html_out)

    # data.json: a per-dashboard copy with paths adjusted
    data_for_dashboard = adjust_data_for_archive(json.loads(json.dumps(data)))
    # Point the meme to the session-root sibling file
    meme = data_for_dashboard.get("meme") or {}
    if meme.get("imageUrl"):
        # session_dir/meme.<ext> is one level UP from dashboard/
        archived_meme = next(session_dir.glob("meme.*"), None)
        if archived_meme:
            meme["imageUrl"] = f"../{archived_meme.name}"
            data_for_dashboard["meme"] = meme
    (dashboard_archive / "data.json").write_text(
        json.dumps(data_for_dashboard, indent=2, ensure_ascii=False) + "\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?",
                    help="Override the session date (default: use session.date from data.json)")
    ap.add_argument("--shallow", action="store_true",
                    help="Legacy mode: archive only data.json + meme, skip the playable dashboard snapshot")
    args = ap.parse_args()

    data = json.loads(DASHBOARD_DATA.read_text())

    if args.date:
        session_date = parse_session_date(args.date)
    else:
        session_date = parse_session_date(data["session"]["date"])

    date_key = session_date.isoformat()
    session_dir = SESSIONS_DIR / date_key
    session_dir.mkdir(parents=True, exist_ok=True)

    # Copy the meme image
    meme_src_url = data["meme"].get("imageUrl", "")
    meme_archived_path = None
    if meme_src_url:
        meme_rel = meme_src_url[len("../"):] if meme_src_url.startswith("../") else meme_src_url
        meme_src = PROJECT_ROOT / meme_rel
        if meme_src.exists():
            meme_dest = session_dir / f"meme{meme_src.suffix}"
            shutil.copy2(meme_src, meme_dest)
            meme_archived_path = meme_dest.name
            data["meme"]["imageUrl"] = meme_archived_path

    # Write archived data.json at session root (used by sessions/index.html)
    archived_data_path = session_dir / "data.json"
    archived_data_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

    # Build the playable dashboard snapshot
    if not args.shallow:
        snapshot_dashboard(session_dir, date_key, data)

    # Update the session index
    if INDEX_FILE.exists():
        index = json.loads(INDEX_FILE.read_text())
    else:
        index = {"sessions": []}

    # Support both a single `shareout` object and a `shareouts` array (co-headline weeks).
    _shareouts = data.get("shareouts") if isinstance(data.get("shareouts"), list) else None
    if _shareouts:
        _presenter = " & ".join(s.get("presenter", "") for s in _shareouts if s.get("presenter"))
        _topic = " · ".join(s.get("topic", "") for s in _shareouts if s.get("topic"))
        # First non-empty recording drives the card's Recording link; combine recaps.
        _recording = next((s.get("recording", "") for s in _shareouts if s.get("recording")), "")
        _recap = "  ".join(
            f"{s.get('presenter','')}: {s.get('recap','').strip()}"
            for s in _shareouts if s.get("recap")
        ).strip()
    else:
        _shareout = data.get("shareout", {})
        _presenter = _shareout.get("presenter", "")
        _topic = _shareout.get("topic", "")
        _recording = _shareout.get("recording", "")
        _recap = (_shareout.get("recap") or "").strip()
    # Short teaser for the Past Sessions card; full recap lives in the playable dashboard.
    _recap_snippet = _recap if len(_recap) <= 140 else _recap[:139].rstrip() + "…"
    entry = {
        "date": date_key,
        "display_date": data["session"]["date"],
        "session_number": data["session"]["number"],
        "tagline": data["session"].get("tagline", ""),
        "shareout_topic": _topic,
        "presenter": _presenter,
        "meme_caption": data.get("meme", {}).get("caption", ""),
        "news_count": len(data.get("news", [])),
        "has_playable_dashboard": not args.shallow,
        "recording": _recording,
        "recap": _recap,
        "recap_snippet": _recap_snippet,
    }
    others = [s for s in index["sessions"] if s["date"] != date_key]
    index["sessions"] = sorted(others + [entry], key=lambda s: s["date"], reverse=True)
    INDEX_FILE.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")

    print(f"📦 Archived session {date_key}")
    print(f"   → {archived_data_path.relative_to(PROJECT_ROOT)}")
    if meme_archived_path:
        print(f"   → {(session_dir / meme_archived_path).relative_to(PROJECT_ROOT)}")
    if not args.shallow:
        print(f"   → {(session_dir / 'dashboard').relative_to(PROJECT_ROOT)}/ (playable)")
    print(f"   → {INDEX_FILE.relative_to(PROJECT_ROOT)}  ({len(index['sessions'])} total)")


if __name__ == "__main__":
    main()
