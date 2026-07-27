# News Finding for AI Hump Day

Every Tuesday, Minion needs fresh AI news in **three sections**: 🌍 Big News, 🔬 For Data Scientists (both external, via `find_news.py`), and 🔷 Inside Intuit (internal, via Slack browse). The dashboard renders one column per section.

## 🔷 Inside Intuit section (added 2026-06-10, suggested by <REDACTED>)

External feeds can't see Intuit-internal news, so this section is curated by browsing
these Slack channels (read-only, past 7 days) every week before the session:

| Channel | ID | What it carries |
|---|---|---|
| #team-cg-analytics | `<REDACTED_CHANNEL_ID>` | CG DS org announcements — initiatives, plugins, LnL |
| #data-science-analytics-community | `<REDACTED_CHANNEL_ID>` | Intuit-wide DS&A community — trainings, tracks, events |
| #ics-data-science-analytics | `<REDACTED_CHANNEL_ID>` | ICS DS&A — knowledge graph, capabilities, tips |
| #codeassist-tools-announcements | `<REDACTED_CHANNEL_ID>` | Claude Code / Cursor / tooling announcements |

**Picking rules** (3 items/week): org-level initiatives > action-required tooling
announcements (deadlines rank high) > new internal plugins/capabilities > tips.
Must be Intuit-native — skip posts that merely link external news.

**Item schema** — same as external news plus `"section": "Intuit"`. The `url` is the
Slack message permalink: `<REDACTED_SLACK_LINK>
Keep Intuit items LAST in the `news` array (column order = first-seen order).
Refresh the matching 🔷 lines in `tickerHeadlines`; bonus tips found while browsing
become "💡 AI nugget:" ticker lines.

**Survivability:** `find_news.py` (both `--pick` and `--auto-pick` paths) always
carries over `section == "Intuit"` items and 🔷 ticker lines — the script only owns
the external sections. So running the external refresh never wipes the Intuit column.

**Automation:** the Tuesday 3pm scheduled task `ai-hump-day-news-refresh` runs both
the external auto-pick AND the Slack browse (its prompt lives at
`~/.claude/scheduled-tasks/ai-hump-day-news-refresh/SKILL.md`). It only fires while
a Claude Code session is open — if it missed, ask Claude to "refresh the AI Hump Day
news including Inside Intuit" any time before the session.

## External sources (priority order)

| Priority | Source | Feed |
|---|---|---|
| 1️⃣ | Anthropic news | community RSS (taobojlen/anthropic-rss-feed) |
| 2️⃣ | OpenAI news | https://openai.com/news/rss.xml |
| 3️⃣ | TechCrunch — AI | https://techcrunch.com/category/artificial-intelligence/feed/ |
| 4️⃣ | Hacker News — "AI agent" | https://hnrss.org/newest?q=AI+agent |
| 5️⃣ | Hacker News — "Claude" | https://hnrss.org/newest?q=Claude |

Why this order:
- **Anthropic first** — your team uses Claude, official announcements are most relevant
- **OpenAI second** — competitor moves matter for context
- **TechCrunch third** — broader AI industry signal
- **HN fourth/fifth** — community pulse on specific Claude/agent topics

## Tuesday workflow

```bash
# 1. Pull candidates (default: ~19 items from 5 feeds)
python3 scripts/find_news.py

# 2. Browse the gallery
open memes/candidates/news.html

# 3. Pick 3-5 favorites by number
python3 scripts/find_news.py --pick 1 2 5
```

The `--pick` step:
- Replaces `dashboard/data.json` → `news` array with your picks
- Each picked item includes: headline, summary, source name + date, and the original URL
- The dashboard renders the headlines as clickable links → opens the source article in a new tab

## Output files

```
memes/candidates/
├── news.json          # machine-readable candidate list
└── news.html          # tile gallery — open in browser to pick
```

Each candidate shows:
- Source tag (color-coded, Anthropic = green, others same style)
- Title (clickable to source)
- 240-char summary
- Age ("5d ago", "12h ago")
- Exact `--pick N` command

## Caveats

- **HN summaries are noisy.** Hacker News RSS embeds "Article URL: ... Points: 3 # Comments: 7" in descriptions. The script strips these. If a picked HN item has an empty summary, the dashboard falls back to "Click to read more."
- **No image previews.** News is text-first. If you want images, you'd need to fetch each article and parse Open Graph tags — out of scope for V0.
- **Recency vs source priority.** The current ordering is `source priority → recency within source`. If you want pure recency across all sources, flip the sort in `parse_feed` and remove the per-source kept-count.

## V1 upgrades

- **Claude-summarized headlines.** Instead of using the raw RSS summary, feed each item to Claude with a system prompt: "Summarize this AI news in 12 words, focused on what changed and why it matters." Much higher signal density per item.
- **Open Graph image fetch.** For each candidate, fetch the article and parse `<meta property="og:image">` so the gallery shows thumbnails.
- **Slack auto-post on Tuesday.** Schedule `find_news.py` via cron, post the top 5 to `#ai-hump-day` as a thread for the team to react/upvote.
- **Filter by keyword.** Skip items unless they mention `Claude`, `agent`, `MCP`, or your other top-of-mind topics.
- **De-dupe by topic.** If three different sources cover the same Anthropic announcement, only show the official one.

## How the parser works

RSS and Atom feeds have very similar shape:
```xml
<item>                          OR  <entry>
  <title>...</title>                  <title>...</title>
  <link>URL</link>                    <link href="URL"/>
  <pubDate>RFC2822</pubDate>          <updated>ISO 8601</updated>
  <description>...</description>      <summary>...</summary>
</item>                              </entry>
```

The script uses a single regex per field and tries both shapes. It's stdlib-only (`urllib`, `re`, `html.parser`) so no `pip install` needed.

If a feed URL changes or 404s, the script logs the failure per source and continues with the rest — graceful degradation built-in.
