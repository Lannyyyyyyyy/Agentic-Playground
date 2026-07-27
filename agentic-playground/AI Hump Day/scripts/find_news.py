#!/usr/bin/env python3
"""
find_news.py — fetch the week's top AI agent / AI news for AI Hump Day.

Strategy:
  • Pull from a small set of high-signal sources via RSS / Atom feeds
  • Rank by recency (and optionally by source priority)
  • Output a draft of 5-8 candidates in /memes/candidates/news.html (gallery)
    + news.json (machine-readable)
  • Use `--pick 1 2 5` to wire 3 chosen items into dashboard/data.json

Sources (priority order):
  1. Anthropic news     — anthropic.com/news rss
  2. OpenAI news        — openai.com/news rss
  3. The Verge - AI     — theverge.com/ai-artificial-intelligence/rss
  4. TechCrunch - AI    — techcrunch.com/category/artificial-intelligence/feed/
  5. Hacker News - AI   — hnrss.org/newest?q=AI+agent

No API keys required. All sources are public RSS/Atom.
"""

import argparse
import html as html_lib
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = PROJECT_ROOT / "memes" / "candidates"  # reuse the candidates dir
DASHBOARD_DATA = PROJECT_ROOT / "dashboard" / "data.json"

USER_AGENT = "Mozilla/5.0 (AI-Hump-Day-NewsBot; contact: <REDACTED_EMAIL>)"
TIMEOUT_S = 25

# Priority-ordered sources. Each tuple is (display_name, feed_url, item_limit).
# Anthropic has no official RSS — using community mirror by @taobojlen.
SOURCES = [
    ("Anthropic",        "https://raw.githubusercontent.com/taobojlen/anthropic-rss-feed/main/anthropic_news_rss.xml", 4),
    ("OpenAI",           "https://openai.com/news/rss.xml",                                                            4),
    ("TechCrunch — AI",  "https://techcrunch.com/category/artificial-intelligence/feed/",                              4),
    ("Hacker News — AI agents", "https://hnrss.org/newest?q=AI+agent",                                                 4),
    ("Hacker News — Claude",    "https://hnrss.org/newest?q=Claude",                                                   3),
]


# ---------- Fetch ---------------------------------------------------------

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return r.read().decode("utf-8", errors="replace")


# Browser-like UA for verification: some sites (OpenAI, TechCrunch) bot-block
# obvious script UAs with 403 even when the article exists.
VERIFY_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
             "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36")


def verify_url(url, timeout=12):
    """Return True if the URL resolves to a real page (HTTP 2xx after redirects).

    Why this exists: hand-composed or stale feed URLs have shipped 404s to the
    dashboard before. Every URL must pass this check before it lands in
    data.json. Uses GET (not HEAD — many news sites 405 or lie on HEAD).
    Treats network errors and 4xx/5xx as failures.
    """
    req = urllib.request.Request(url, headers={"User-Agent": VERIFY_UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


# ---------- RSS / Atom parsing (stdlib only) ------------------------------

# Both RSS <item> and Atom <entry> follow similar shape:
#   <title>...</title>
#   <link>URL</link>  (RSS)  or  <link href="URL"/>  (Atom)
#   <pubDate>...</pubDate>  (RSS)  or  <updated>...</updated> / <published>  (Atom)
#   <description>...</description>  (RSS)  or  <summary>...</summary>  (Atom)

ITEM_RE = re.compile(r"<(item|entry)\b[^>]*>(.*?)</\1>", re.S | re.I)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
LINK_HREF_RE = re.compile(r'<link[^>]*\bhref="([^"]+)"', re.I)
LINK_RE = re.compile(r"<link[^>]*>([^<]+)</link>", re.S | re.I)
PUBDATE_RE = re.compile(r"<(?:pubDate|published|updated|dc:date)[^>]*>([^<]+)</", re.I)
DESC_RE = re.compile(r"<(?:description|summary|content)[^>]*>(.*?)</(?:description|summary|content)>", re.S | re.I)


def clean_html(s):
    """Strip HTML tags and decode entities; collapse whitespace."""
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = html_lib.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    # Strip Hacker News RSS boilerplate from descriptions
    s = re.sub(r"Article URL:\s*\S+\s*", "", s)
    s = re.sub(r"Comments URL:\s*\S+\s*", "", s)
    s = re.sub(r"Points:\s*\d+\s*", "", s)
    s = re.sub(r"#\s*Comments:\s*\d+\s*", "", s)
    s = s.strip()
    return s


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    # Try RFC 2822 (RSS) then ISO 8601 (Atom)
    try:
        dt = parsedate_to_datetime(s)
        if dt:
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        pass
    return None


def parse_feed(xml, source_name):
    items = []
    for m in ITEM_RE.finditer(xml):
        body = m.group(2)
        t = TITLE_RE.search(body)
        if not t:
            continue
        title = clean_html(t.group(1))
        # Link: try href= (Atom) first, then plain link (RSS)
        link_m = LINK_HREF_RE.search(body) or LINK_RE.search(body)
        link = clean_html(link_m.group(1)) if link_m else ""
        date_m = PUBDATE_RE.search(body)
        pub_dt = parse_date(date_m.group(1)) if date_m else None
        desc_m = DESC_RE.search(body)
        desc = clean_html(desc_m.group(1))[:400] if desc_m else ""
        if not title or not link:
            continue
        items.append({
            "source": source_name,
            "title": title,
            "url": link,
            "summary": desc,
            "published": pub_dt.isoformat() if pub_dt else None,
            "_dt": pub_dt or datetime.now(timezone.utc),
        })
    return items


# ---------- Output --------------------------------------------------------

def render_html(items, out_path):
    rows = []
    for i, it in enumerate(items, 1):
        dt = it.get("_dt") or datetime.now(timezone.utc)
        # "3 days ago" feel
        age = datetime.now(timezone.utc) - dt
        if age.days >= 1:
            age_str = f"{age.days}d ago"
        elif age.seconds >= 3600:
            age_str = f"{age.seconds // 3600}h ago"
        else:
            age_str = f"{age.seconds // 60}m ago"
        rows.append(f"""
        <article class="card">
          <div class="rank">#{i}</div>
          <a href="{it['url']}" target="_blank" rel="noopener">
            <h3>{escape_html(it['title'])}</h3>
          </a>
          <p>{escape_html(it['summary'][:240])}{'…' if len(it['summary']) > 240 else ''}</p>
          <div class="meta">
            <span class="source">{escape_html(it['source'])}</span>
            <span class="age">{age_str}</span>
          </div>
          <div class="cmd">Pick: <code>python3 find_news.py --pick {i}</code></div>
        </article>""")

    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>AI Hump Day — News Candidates</title>
<style>
  body {{ font-family: -apple-system, system-ui, sans-serif; background: #faf7f2;
         color: #2d2a26; padding: 32px; max-width: 1400px; margin: 0 auto; }}
  h1 {{ background: linear-gradient(90deg, #ff7aa6, #7ec850);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        font-size: 36px; margin-bottom: 6px; }}
  .sub {{ color: #9b9388; font-style: italic; margin-bottom: 24px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
           gap: 20px; }}
  .card {{ background: white; border-radius: 14px; padding: 18px 22px;
           box-shadow: 0 2px 8px rgba(0,0,0,0.06);
           display: flex; flex-direction: column; gap: 10px;
           border-left: 4px solid #7ec850; }}
  .rank {{ font-size: 12px; font-weight: 700; color: #ff7aa6; letter-spacing: 0.1em; }}
  .card a {{ text-decoration: none; color: inherit; }}
  .card h3 {{ font-size: 16px; line-height: 1.35; margin: 0; }}
  .card h3:hover {{ color: #ff7aa6; }}
  .card p {{ font-size: 13px; color: #5a544c; line-height: 1.5; margin: 0; }}
  .meta {{ display: flex; justify-content: space-between; font-size: 12px;
           color: #5a544c; margin-top: 4px; }}
  .source {{ background: rgba(126, 200, 80, 0.15); color: #5a9938;
             padding: 2px 8px; border-radius: 4px; font-weight: 600; }}
  .age {{ color: #9b9388; }}
  .cmd {{ font-size: 11px; color: #9b9388; font-family: ui-monospace, monospace;
          background: #f4f0e8; padding: 6px 8px; border-radius: 4px; }}
</style></head>
<body>
  <h1>📰 AI News Candidates</h1>
  <div class="sub">Generated {datetime.now(timezone.utc).isoformat(timespec='minutes')}
       · {len(items)} candidates · grouped by source priority, then recency</div>
  <div class="grid">{"".join(rows)}</div>
</body></html>"""
    out_path.write_text(html)


def escape_html(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------- Pick winners --------------------------------------------------

def pick(picks, candidates_path):
    candidates = json.loads(candidates_path.read_text())
    chosen = []
    for idx in picks:
        if idx < 1 or idx > len(candidates):
            print(f"❌ pick {idx} out of range (1..{len(candidates)})")
            continue
        chosen.append(candidates[idx - 1])

    if not chosen:
        print("Nothing picked.")
        return

    # URL gate — same check as auto-pick. Manual picks get a loud warning and
    # are dropped; re-run with a different index if a link is dead.
    verified = []
    for c in chosen:
        if verify_url(c.get("url", "")):
            verified.append(c)
        else:
            print(f"❌ DEAD LINK — dropped: [{c.get('source','?')}] {c['title'][:60]}")
            print(f"   {c.get('url')}")
    chosen = verified
    if not chosen:
        print("Nothing survived URL verification.")
        return

    # Sort the chosen items by publication date, newest first (descending chronological)
    chosen.sort(key=lambda c: parse_date(c.get("published")) or datetime.min.replace(tzinfo=timezone.utc),
                reverse=True)

    data = json.loads(DASHBOARD_DATA.read_text())
    # "Inside Intuit" items come from Slack curation, not the RSS feeds this
    # script owns — always carry them (and their 🔷 ticker lines) over.
    intuit_items = [n for n in (data.get("news") or []) if n.get("section") == "Intuit"]
    intuit_ticker = [t for t in (data.get("tickerHeadlines") or []) if t.startswith("🔷")]
    data["news"] = []
    for c in chosen:
        dt = parse_date(c.get("published"))
        date_str = dt.strftime("%Y-%m-%d") if dt else ""
        data["news"].append({
            "headline": c["title"],
            "summary": c["summary"][:220] or "Click to read more.",
            "source": f"{c['source']} · {date_str}".strip(" ·"),
            "url": c["url"],
        })
    data["news"].extend(intuit_items)

    # Also populate the bottom ticker with the chosen news + extra candidates,
    # so the dashboard always shows a live news ticker. Keep the share CTA last.
    all_for_ticker = list(candidates[:8])  # use the broader candidate pool
    ticker = [f"📰 {it['title']}" for it in all_for_ticker]
    ticker.extend(intuit_ticker)
    ticker.append("🎤 Want to share? Post in #ai-hump-day channel")
    data["tickerHeadlines"] = ticker

    DASHBOARD_DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"✅ Wired {len(chosen)} news items + ticker headlines into {DASHBOARD_DATA.relative_to(PROJECT_ROOT)}")
    for c in chosen:
        print(f"   • {c['source']}: {c['title'][:60]}")


# ---------- Main ----------------------------------------------------------

# Keywords that signal practitioner-useful content for a data-science team
# building agents in Claude Code. Positive scores favor "I can use this Monday";
# negative scores demote industry/financial/announcement noise.
DS_RELEVANCE_KEYWORDS = {
    # High signal — practitioner-direct
    "claude code": 6, "mcp": 6, "agent": 5, "skill": 4, "sdk": 4, "api": 4,
    "eval": 5, "benchmark": 5, "tool use": 5, "prompt": 4, "context window": 5,
    "rag": 5, "embedding": 5, "fine-tun": 4, "inference": 4,
    "dataset": 4, "pipeline": 4, "model": 3,
    "opus": 4, "sonnet": 4, "gpt-": 4, "haiku": 4,
    # Medium — pattern-level
    "sandbox": 3, "memory": 3, "training": 3, "rosalind": 2,
    "agent pattern": 6, "planning": 4, "orchestration": 4,
    "multi-agent": 5, "task planning": 5,
    "from scratch": 3, "tutorial": 3, "how to": 2, "cut the cost": 5,
    "context": 2, "long task": 4,
    # Low / negative — industry noise (more aggressive demotion)
    "ipo": -10, "s-1": -10, "sec": -5, "raise": -6, "funding": -6,
    "data center": -4, "turbine": -6, "gas": -6, "investor": -5,
    "lawsuit": -4, "doge": -5, "campus": -4, "valuation": -6,
    "wwdc": -3, "apple bets": -3,  # Apple PR is rarely useful to our team
    "small developers": -3, "woo": -3,
}


def ds_relevance_score(item):
    """Score an item for how relevant it is to a data-science team building
    agents. Returns the raw score; higher = more relevant.

    Heuristic only — pattern-matches against the title + summary. Imperfect
    but good enough to demote IPO/funding/data-center noise and surface
    agent-pattern + Claude-feature content.
    """
    haystack = (item.get("title", "") + " " + (item.get("summary") or "")).lower()
    score = 0
    for keyword, weight in DS_RELEVANCE_KEYWORDS.items():
        if keyword in haystack:
            score += weight
    return score


def auto_pick(candidates_path, max_total=3):
    """Scheduled-task picker — pick top N items by DS relevance.

    Strategy (replaces the older 1-per-source rotation):
      • Score every candidate on DS-relevance keywords (positive favors
        practitioner content; negative demotes industry noise like IPO/funding)
      • Tie-break by recency (newest first)
      • Cap each source at 1 item so we never show 3 Anthropic posts in a row
      • Assign face reactions in rotation: surprised → smug → smile

    Why this changed: the old "Anthropic + OpenAI + TechCrunch top items"
    strategy gave generic industry news. Data scientists want practitioner-
    actionable content (agent patterns, Claude features, evals) — the
    keyword scorer surfaces that automatically.
    """
    candidates = json.loads(candidates_path.read_text())

    # Score + sort: highest DS-relevance first, tie-break by recency
    def sort_key(c):
        relevance = ds_relevance_score(c)
        published = parse_date(c.get("published")) or datetime.min.replace(tzinfo=timezone.utc)
        # Higher relevance + newer is better; negate for descending sort
        return (-relevance, -published.timestamp())

    candidates.sort(key=sort_key)

    # Pick top items. Cap "Anthropic" + "OpenAI" + "TechCrunch — AI" at 1 each
    # (those are single-author sources). HN feeds are each many practitioners,
    # so allow multiple HN picks if they all score high — that often gives us
    # the most useful content.
    SINGLE_AUTHOR_SOURCES = {"Anthropic", "OpenAI", "TechCrunch — AI"}
    chosen = []
    source_counts = {}
    for c in candidates:
        src = c.get("source", "?")
        cap = 1 if src in SINGLE_AUTHOR_SOURCES else 2  # HN: up to 2
        if source_counts.get(src, 0) >= cap:
            continue
        # Also skip items with a NEGATIVE total score — they're industry noise
        if ds_relevance_score(c) < 0:
            continue
        # URL gate: never ship a link that doesn't resolve. A dead URL here
        # means the next-best candidate takes the slot instead.
        if not verify_url(c.get("url", "")):
            print(f"    ✗ dead link, skipping: [{src}] {c['title'][:55]}")
            continue
        source_counts[src] = source_counts.get(src, 0) + 1
        chosen.append(c)
        if len(chosen) >= max_total:
            break

    # Final sort: by published date descending (newest first) for the dashboard
    chosen.sort(
        key=lambda c: parse_date(c.get("published")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )

    if not chosen:
        print("⚠️  No candidates — leaving data.json alone")
        return

    # Show what we picked + why so the operator can verify
    print(f"  Picked {len(chosen)} by DS-relevance + recency:")
    for c in chosen:
        s = ds_relevance_score(c)
        print(f"    [{s:+3d}] [{c.get('source','?')}] {c['title'][:65]}")

    reactions = ["surprised", "smug", "smile"]

    # Build the news entries with rotating reactions and Claude-style tight summaries.
    # For auto-pick we use the raw summary truncated tight (no Claude API call needed).
    data = json.loads(DASHBOARD_DATA.read_text())
    # Preserve hand-curated "Inside Intuit" items + their 🔷 ticker lines —
    # this script only owns the external-feed sections.
    intuit_items = [n for n in (data.get("news") or []) if n.get("section") == "Intuit"]
    intuit_ticker = [t for t in (data.get("tickerHeadlines") or []) if t.startswith("🔷")]
    data["news"] = []
    ticker = []
    for i, c in enumerate(chosen):
        dt = parse_date(c.get("published"))
        date_str = dt.strftime("%b %-d") if dt else ""
        # Trim summary to first sentence or 200 chars, whichever is shorter.
        summary = (c["summary"] or "").strip()
        if summary:
            # Find sentence end within 200 chars
            cut = min(200, len(summary))
            for sep in [". ", "—", " — "]:
                idx = summary.find(sep, 80, cut)
                if idx > 0:
                    cut = idx + len(sep.strip())
                    break
            summary = summary[:cut].rstrip(" .—,—") + "."
        else:
            summary = "Click to read more."

        data["news"].append({
            "section": "Data scientist",
            "headline": c["title"],
            "summary": summary,
            "source": f"{c['source']} · {date_str}".strip(" ·"),
            "url": c["url"],
            "reaction": reactions[i % len(reactions)],
        })
        ticker.append(f"📰 {c['title']}")
    data["news"].extend(intuit_items)

    # Refresh ticker too — preserve any AI nuggets that don't start with 📰/🔷
    existing_nuggets = [t for t in (data.get("tickerHeadlines") or [])
                       if not t.startswith(("📰", "🔷")) and "Got an AI nugget" not in t]
    ticker.extend(intuit_ticker)
    ticker.extend(existing_nuggets[:5])  # keep up to 5 nuggets interleaved
    ticker.append("🎤 Got an AI nugget? Drop it in #ai-hump-day")
    data["tickerHeadlines"] = ticker

    DASHBOARD_DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"✅ Auto-picked {len(chosen)} news items + refreshed ticker")
    for c in chosen:
        print(f"   • {c['source']}: {c['title'][:60]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    ap.add_argument("--pick", type=int, nargs="+",
                    help="Indices to wire into dashboard/data.json, e.g. --pick 1 3 5")
    ap.add_argument("--auto-pick", action="store_true",
                    help="Scheduled-task mode: auto-pick top item from each top source")
    args = ap.parse_args()

    out_dir = args.output
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates_json = out_dir / "news.json"
    candidates_html = out_dir / "news.html"

    if args.pick:
        pick(args.pick, candidates_json)
        return

    print("📰 Fetching AI news...")
    print()

    all_items = []
    seen_urls = set()
    for source_name, feed_url, limit in SOURCES:
        print(f"=== {source_name} ===")
        print(f"  feed: {feed_url}")
        try:
            xml = fetch(feed_url)
        except Exception as e:
            print(f"  ⚠️  fetch failed: {e}")
            continue
        items = parse_feed(xml, source_name)
        # Keep top `limit` most recent
        items.sort(key=lambda x: x["_dt"], reverse=True)
        kept = []
        for it in items[:limit]:
            if it["url"] in seen_urls:
                continue
            seen_urls.add(it["url"])
            kept.append(it)
        print(f"  kept: {len(kept)}")
        all_items.extend(kept)
        print()

    # Within the combined list: sort by (source priority, recency)
    # We already added them in priority order; within each source they were
    # sorted by date. Keep stable.

    # Strip the datetime object before serializing
    for it in all_items:
        it.pop("_dt", None)

    candidates_json.write_text(json.dumps(all_items, indent=2, ensure_ascii=False) + "\n")
    # Re-read with datetimes for HTML render
    for c in all_items:
        c["_dt"] = parse_date(c.get("published")) or datetime.now(timezone.utc)
    render_html(all_items, candidates_html)

    print()
    print(f"✅ {len(all_items)} candidates → {out_dir.relative_to(PROJECT_ROOT)}")
    print(f"   Browse:  open {candidates_html}")
    print(f"   Pick:    python3 {Path(__file__).name} --pick 1 3 5")

    if args.auto_pick:
        print()
        print("=== Auto-picking (scheduled-task mode) ===")
        auto_pick(candidates_json, max_total=3)


if __name__ == "__main__":
    main()
