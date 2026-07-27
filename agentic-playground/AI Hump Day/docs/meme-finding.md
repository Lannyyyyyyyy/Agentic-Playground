# Meme Finding for AI Hump Day

Every Tuesday, Minion needs a fresh meme. The `find_meme.py` script makes this a 90-second job.

## How it works

The script scrapes [programmerhumor.io](https://programmerhumor.io) in **priority order**, matching what's most relevant to your team:

| Priority | Tag | URL |
|---|---|---|
| 1️⃣ | Claude memes | https://programmerhumor.io/memes/claude/ |
| 2️⃣ | Anthropic memes | https://programmerhumor.io/memes/anthropic/ |
| 3️⃣ | Cursor memes | https://programmerhumor.io/memes/cursor/ |
| 4️⃣ | Coding-assistant memes | https://programmerhumor.io/memes/coding-assistant/ |
| 5️⃣ | General AI memes | https://programmerhumor.io/ai-memes/ |

Within each tier, candidates are ranked by **view count** (a reliable proxy for relatability).

## Tuesday workflow

```bash
# 1. Pull candidates (default: 5 per tier, ~25 total)
python3 scripts/find_meme.py

# Optional: more candidates per tier
python3 scripts/find_meme.py --per-tier 8

# 2. Browse the gallery
open memes/candidates/candidates.html

# 3. Pick your favorite by number
python3 scripts/find_meme.py --pick 3
```

The `--pick` step:
- Copies the image to `memes/week-YYYY-MM-DD.jpeg`
- Updates `dashboard/data.json` with the new `meme.imageUrl` and a caption containing the source link
- The dashboard now shows it the next time you load `/dashboard/`

## What you get

Each run writes:
```
memes/candidates/
├── candidates.json     # machine-readable ranked list
├── candidates.html     # tile gallery — open in browser to pick
└── downloads/          # locally cached image files
    ├── meme-01.jpg
    ├── meme-02.png
    └── ...
```

The HTML gallery shows:
- Visual preview of every candidate
- Tier badge (so you can prioritize Claude/Anthropic memes over generic AI ones)
- View count (popularity signal)
- The exact `--pick N` command to grab it
- Click-through link to the original programmerhumor.io post

## Caveats and etiquette

- **Attribution.** The dashboard caption includes the source URL so the audience can see where the meme came from. If you publish recap notes to Slack, link the original post too.
- **Re-use risk.** programmerhumor.io aggregates from Reddit, Twitter, etc. Most posts there are fair-use sharing of internet humor. If something looks freshly stolen from an identifiable creator, skip it.
- **Refresh cadence.** The site updates daily. If you forget Tuesday, run it Wednesday morning — fresh memes will still be there.
- **Fallback.** If the site is down or the layout changes, the script gracefully fails and prints an error per tier. You can always paste a meme manually:
  ```bash
  cp ~/Downloads/funny.png memes/week-2026-05-13.png
  # then edit dashboard/data.json → meme.imageUrl manually
  ```

## V1 upgrades (when we get there)

Future versions of the meme-finder could:
- Pull from **Reddit JSON API** (e.g., `reddit.com/r/ClaudeAI/top.json?t=week`) — even more direct source
- Pull from **Twitter/X** via a saved-search API (requires auth)
- Generate Minion-themed memes using image-gen API (Stable Diffusion / DALL-E)
- Auto-pick based on freshness + view-velocity (newest viral meme)
- Drop the candidate gallery into Slack so the team votes via emoji reactions

## Programmer-humor parsing notes

The site uses Phoenix LiveView. Each meme card looks like:
```html
<a href="/ai-memes/title-slug-xx" class="post-title-link">
  <h2 class="post-title">TITLE</h2>
</a>
<span class="post-views">1.2M views</span>
<img src="https://i.programmerhumor.io/2026/05/HASH.jpeg" alt="TITLE">
```

If the site's HTML changes, update the three regexes near the top of `scripts/find_meme.py`:
- `TITLE_RE` — captures the post URL and title
- `VIEWS_RE` — parses view counts ("1.2M views")
- `IMG_RE` — captures the full image URL
