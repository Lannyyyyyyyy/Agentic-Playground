#!/usr/bin/env python3
"""
find_meme.py — scrape programmerhumor.io for fresh AI memes.

Priority order (matches your brief):
  1. Claude memes      (programmerhumor.io/memes/claude)
  2. Anthropic memes   (programmerhumor.io/memes/anthropic)
  3. Cursor memes      (programmerhumor.io/memes/cursor)
  4. Coding-assistant  (programmerhumor.io/memes/coding-assistant)
  5. General AI memes  (programmerhumor.io/ai-memes)

Behavior:
  • Hit each tag in priority order, parse the listing HTML, extract (title,
    image_url, post_url, views) for the first N posts.
  • De-dupe by image hash.
  • Rank within each tier by view count, return top K per tier.
  • Output:
      - candidates.json  (machine-readable shortlist)
      - candidates.html  (browse-and-pick gallery — open in browser)
      - downloads/       (the actual image files, pre-saved)

Usage:
  python3 find_meme.py                 # default: 5 per tier, 3 tiers
  python3 find_meme.py --per-tier 8    # more per tier
  python3 find_meme.py --output ./out  # custom output dir
  python3 find_meme.py --pick 3        # mark item #3 as the winner → copies it
                                       # to dashboard/data.json + memes/

Dependencies: requests, beautifulsoup4. Falls back to stdlib if unavailable.
"""

import argparse
import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = PROJECT_ROOT / "memes" / "candidates"
DASHBOARD_DATA = PROJECT_ROOT / "dashboard" / "data.json"
MEMES_DIR = PROJECT_ROOT / "memes"

TIERS = [
    ("Claude memes",       "https://programmerhumor.io/memes/claude/"),
    ("Anthropic memes",    "https://programmerhumor.io/memes/anthropic/"),
    ("Cursor memes",       "https://programmerhumor.io/memes/cursor/"),
    ("Coding-assistant",   "https://programmerhumor.io/memes/coding-assistant/"),
    ("General AI memes",   "https://programmerhumor.io/ai-memes/"),
]

USER_AGENT = "Mozilla/5.0 (AI-Hump-Day-MemeBot; contact: <REDACTED_EMAIL>)"
TIMEOUT_S = 20


# ---------- HTML parsing (regex-based, matches Phoenix LiveView output) ---

# programmerhumor.io card pattern (anchored at the post-title-link):
#   <a href="/<category>/<slug>" ... class="post-title-link">
#     <h2 class="post-title">TITLE</h2>
#   </a>
#   ... <span class="post-views">N views</span> ...
#   <img src="https://i.programmerhumor.io/..." alt="TITLE">
TITLE_RE = re.compile(
    r'href="(/[a-z-]+-memes?/[a-z0-9-]+)"[^>]*class="post-title-link"\s*>\s*'
    r'<h2[^>]*class="post-title"[^>]*>([^<]+)</h2>',
    re.I | re.S,
)
VIEWS_RE = re.compile(r'<span[^>]*class="post-views"[^>]*>\s*([\d,.]+)\s*([KMB])?\s*views?\s*</span>', re.I)
IMG_RE = re.compile(r'<img\s+src="(https://i\.programmerhumor\.io/[^"]+\.(?:jpg|jpeg|png|webp|gif))"[^>]*alt="([^"]*)"', re.I)


def parse_views(num_str, suffix):
    try:
        val = float(num_str.replace(",", ""))
    except ValueError:
        return 0
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get((suffix or "").upper(), 1)
    return int(val * mult)


def extract_memes(html):
    """Walk the HTML, find each title-link, then find the next views span + img
    within a reasonable window. Returns a list of {title, url, image, views}."""
    import html as html_lib
    out = []
    cursor = 0
    while True:
        m = TITLE_RE.search(html, cursor)
        if not m:
            break
        url_path = m.group(1)
        title = html_lib.unescape(m.group(2).strip())
        # Search forward up to 4000 chars for the matching views span + img
        window = html[m.end(): m.end() + 4000]
        v = VIEWS_RE.search(window)
        i = IMG_RE.search(window)
        if i:
            out.append({
                "title": title,
                "url": "https://programmerhumor.io" + url_path,
                "image": i.group(1),
                "views": parse_views(v.group(1), v.group(2)) if v else 0,
            })
        cursor = m.end()
    # De-dupe by URL (each post appears 3x — title link, image link, etc.)
    seen = set()
    deduped = []
    for x in out:
        if x["url"] in seen:
            continue
        seen.add(x["url"])
        deduped.append(x)
    return deduped


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return r.read().decode("utf-8", errors="replace")


def fetch_binary(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return r.read()


def parse_tier(tier_name, tier_url, per_tier=5):
    print(f"  fetching: {tier_url}")
    try:
        html = fetch(tier_url)
    except Exception as e:
        print(f"    ⚠️  fetch failed: {e}")
        return []
    items = extract_memes(html)
    # Rank by views desc, then keep top per_tier
    items.sort(key=lambda x: x.get("views") or 0, reverse=True)
    items = items[:per_tier]
    for it in items:
        it["tier"] = tier_name
        it["title"] = it["title"] or it["url"].rstrip("/").split("/")[-1].replace("-", " ").title()
    return items


# ---------- Output rendering ---------------------------------------------

def render_html(candidates, out_path):
    """Tile gallery so you can pick visually."""
    rows = []
    for i, c in enumerate(candidates, 1):
        views = c.get("views") or 0
        views_str = (
            f"{views/1_000_000:.1f}M" if views >= 1_000_000
            else f"{views/1_000:.1f}K" if views >= 1_000
            else str(views)
        )
        rows.append(f"""
        <article class="card">
          <div class="rank">#{i}</div>
          <a href="{c['url']}" target="_blank" rel="noopener">
            <img src="{c['local_image']}" alt="" loading="lazy" />
          </a>
          <h3>{escape_html(c['title'])}</h3>
          <div class="meta">
            <span class="tier">{escape_html(c['tier'])}</span>
            <span class="views">👀 {views_str}</span>
          </div>
          <div class="cmd">To pick: <code>python3 find_meme.py --pick {i}</code></div>
        </article>""")

    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>AI Hump Day — Meme Candidates</title>
<style>
  body {{ font-family: -apple-system, system-ui, sans-serif; background: #faf7f2;
         color: #2d2a26; padding: 32px; max-width: 1400px; margin: 0 auto; }}
  h1 {{ background: linear-gradient(90deg, #ff7aa6, #7ec850);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        font-size: 36px; margin-bottom: 6px; }}
  .sub {{ color: #9b9388; font-style: italic; margin-bottom: 24px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
           gap: 20px; }}
  .card {{ background: white; border-radius: 14px; padding: 16px;
           box-shadow: 0 2px 8px rgba(0,0,0,0.06);
           display: flex; flex-direction: column; gap: 10px; }}
  .rank {{ font-size: 12px; font-weight: 700; color: #ff7aa6; letter-spacing: 0.1em; }}
  .card img {{ width: 100%; height: 240px; object-fit: contain;
               background: #f4f0e8; border-radius: 8px; }}
  .card h3 {{ font-size: 15px; margin: 0; }}
  .meta {{ display: flex; justify-content: space-between; font-size: 12px;
           color: #5a544c; }}
  .tier {{ background: rgba(126, 200, 80, 0.15); color: #5a9938;
           padding: 2px 8px; border-radius: 4px; }}
  .cmd {{ font-size: 11px; color: #9b9388; font-family: ui-monospace, monospace;
          background: #f4f0e8; padding: 6px 8px; border-radius: 4px;
          word-break: break-all; }}
</style></head>
<body>
  <h1>🐱 Meme Candidates for AI Hump Day</h1>
  <div class="sub">Generated {datetime.now(timezone.utc).isoformat(timespec='minutes')}
       · {len(candidates)} candidates · ranked within tier by view count</div>
  <div class="grid">{"".join(rows)}</div>
</body></html>"""
    out_path.write_text(html)


def escape_html(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------- Pick a winner -------------------------------------------------

def pick(idx, candidates_path):
    candidates = json.loads(candidates_path.read_text())
    if idx < 1 or idx > len(candidates):
        print(f"❌ pick {idx} out of range (1..{len(candidates)})")
        return
    chosen = candidates[idx - 1]
    print(f"✅ Picked #{idx}: {chosen['title']} ({chosen['tier']})")

    # Copy image into memes/
    src = Path(chosen["local_image"])
    if not src.is_absolute():
        src = candidates_path.parent / src
    week = datetime.now().strftime("%Y-%m-%d")
    ext = src.suffix or ".jpg"
    dest = MEMES_DIR / f"week-{week}{ext}"
    shutil.copy2(src, dest)
    print(f"   → copied to {dest.relative_to(PROJECT_ROOT)}")

    # Update dashboard/data.json
    data = json.loads(DASHBOARD_DATA.read_text())
    data["meme"] = {
        "imageUrl": f"../memes/{dest.name}",
        "caption": f"{chosen['title']} · {chosen['tier']}",
        "source": chosen["url"],
    }
    DASHBOARD_DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"   → updated {DASHBOARD_DATA.relative_to(PROJECT_ROOT)}")


# ---------- Main ----------------------------------------------------------

def auto_pick(candidates_path):
    """Scheduled-task picker — pick the top Claude-tier meme automatically.

    Claude > Anthropic > Cursor in terms of audience resonance for this team.
    Highest-views in the Claude tier wins. If no Claude memes, fall through
    to Anthropic, then Cursor.
    """
    candidates = json.loads(candidates_path.read_text())
    # Filter to top tiers in order; pick the highest-viewed in the first non-empty tier
    tier_order = ["Claude memes", "Anthropic memes", "Cursor memes", "Coding-assistant"]
    chosen = None
    for tier in tier_order:
        in_tier = [c for c in candidates if c.get("tier") == tier]
        if in_tier:
            chosen = max(in_tier, key=lambda c: c.get("views") or 0)
            break
    if chosen is None and candidates:
        # Last resort: highest-viewed from any tier
        chosen = max(candidates, key=lambda c: c.get("views") or 0)
    if chosen is None:
        print("⚠️  No candidates found — leaving meme alone")
        return

    print(f"✅ Auto-picked: {chosen['title']} ({chosen['tier']})")
    # Apply the same logic as pick() but without the index argument
    src = Path(chosen["local_image"])
    if not src.is_absolute():
        src = candidates_path.parent / src
    week = datetime.now().strftime("%Y-%m-%d")
    ext = src.suffix or ".jpg"
    dest = MEMES_DIR / f"week-{week}{ext}"
    shutil.copy2(src, dest)
    print(f"   → copied to {dest.relative_to(PROJECT_ROOT)}")

    data = json.loads(DASHBOARD_DATA.read_text())
    data["meme"] = {
        "imageUrl": f"../memes/{dest.name}",
        "caption": f"{chosen['title']} · {chosen['tier']}",
        "source": chosen["url"],
    }
    DASHBOARD_DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"   → updated {DASHBOARD_DATA.relative_to(PROJECT_ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-tier", type=int, default=5)
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    ap.add_argument("--pick", type=int, help="Pick the Nth candidate and wire it into the dashboard")
    ap.add_argument("--auto-pick", action="store_true",
                    help="Scheduled-task mode: auto-pick the top Claude-tier meme")
    args = ap.parse_args()

    out_dir = args.output
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates_json = out_dir / "candidates.json"
    candidates_html = out_dir / "candidates.html"
    downloads_dir = out_dir / "downloads"
    downloads_dir.mkdir(exist_ok=True)

    if args.pick is not None:
        pick(args.pick, candidates_json)
        return

    print("🐱 Hunting for memes...")
    print()

    all_candidates = []
    seen_images = set()
    for tier_name, tier_url in TIERS:
        print(f"=== {tier_name} ===")
        items = parse_tier(tier_name, tier_url, per_tier=args.per_tier)
        kept = []
        for it in items:
            if it["image"] in seen_images:
                continue
            seen_images.add(it["image"])
            kept.append(it)
        print(f"  kept: {len(kept)}")
        all_candidates.extend(kept)
        print()

    # Download images locally so they survive Slack/Drive moves
    print("=== Downloading images ===")
    for i, c in enumerate(all_candidates, 1):
        url = c["image"]
        ext = Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
        local = downloads_dir / f"meme-{i:02d}{ext}"
        # ALWAYS re-download: slot names (meme-NN) are positional and get
        # reused across runs for different candidates — a cached file from a
        # previous run silently mismatches today's title (--pick then installs
        # the wrong image). Overwriting keeps slot N == candidate N.
        try:
            local.write_bytes(fetch_binary(url))
            print(f"  ↓ {local.name}")
        except Exception as e:
            print(f"  ⚠️  {url}: {e}")
            continue
        c["local_image"] = f"downloads/{local.name}"

    candidates_json.write_text(json.dumps(all_candidates, indent=2) + "\n")
    render_html(all_candidates, candidates_html)

    print()
    print(f"✅ {len(all_candidates)} candidates → {out_dir.relative_to(PROJECT_ROOT)}")
    print(f"   Browse:  open {candidates_html}")

    if args.auto_pick:
        print()
        print("=== Auto-picking (scheduled-task mode) ===")
        auto_pick(candidates_json)
    print(f"   Pick:    python3 {Path(__file__).name} --pick <N>")


if __name__ == "__main__":
    main()
