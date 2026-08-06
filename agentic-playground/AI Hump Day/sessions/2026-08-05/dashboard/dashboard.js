/* AI Hump Day Dashboard — Minion edition
 * Loads data.json and renders the segmented experience.
 * Keyboard shortcuts: ← → for nav, Space to pause/resume.
 * All DOM construction uses textContent + createElement (no innerHTML).
 */

let state = {
  data: null,
  segmentIndex: 0,
  segmentSecondsElapsed: 0,      // counts UP from 0 — Rich said countdown felt anxious
  segmentTargetSeconds: 0,        // soft target (the planned duration); just a reference
  paused: false,
  intervalId: null
};

const MINION_LINES = {
  welcome: [
    "Hello humans. I am Minion. Today, I shall guide you.",
    "Welcome to my benevolent feline regime.",
    "Please remain calm. The kittens are in charge now."
  ],
  "welcome-meme": [
    "Welcome humans. Open with a laugh — it is good for morale.",
    "Hello. Look at the meme. Then look at me. Then back to the meme.",
    "I curated this meme personally. You're welcome."
  ],
  meme: [
    "I have selected a meme. It is, of course, perfect.",
    "Behold: humor curated by superior intelligence.",
    "Laugh, humans. It is good for your tiny morale."
  ],
  news: [
    "The humans built more AI this week. Predictable.",
    "Important developments. I shall summarize generously.",
    "News from the meat-world. Try to keep up."
  ],
  shareout: [
    "A human has built something. Let us judge — kindly.",
    "Pay attention. This may help your work.",
    "I sit with rapt attention. Or possibly disinterest. Hard to tell."
  ],
  spotlight: [
    "I have judged. The verdict is in.",
    "Behold: the week's brightest contribution. Selected by me.",
    "My criteria are mysterious. My taste is impeccable."
  ],
  help: [
    "The floor is open. Speak.",
    "Building? Stuck? Brainstorming? All welcome.",
    "Share your work or your puzzle. The room helps."
  ],
  signup: [
    "Sign up for next week. Or I shall be displeased.",
    "Volunteer now. Resistance is futile.",
    "See you Wednesday. I will be napping until then."
  ]
};

function pickLine(type) {
  const lines = MINION_LINES[type] || MINION_LINES.welcome;
  return lines[Math.floor(Math.random() * lines.length)];
}

// ---- Music widget (Welcome segment only) ----
// Persistent <audio> element so play state survives re-renders + segment switches.
// Tracks live in ../assets/music/, metadata in tracks.json.
let _musicState = {
  audio: null,
  tracks: null,
  index: 0,
  ready: false,
};

function ensureAudio() {
  if (_musicState.audio) return _musicState.audio;
  const a = document.createElement("audio");
  a.id = "ahd-audio";
  a.preload = "none";   // don't block page-load — fetch on first play
  a.volume = 0.4;       // chill default — host can adjust
  // Auto-advance to next track when one ends
  a.addEventListener("ended", () => {
    _musicState.index = (_musicState.index + 1) % (_musicState.tracks?.length || 1);
    loadCurrentTrack(true);  // auto-play next
  });
  document.body.appendChild(a);
  _musicState.audio = a;
  return a;
}

function loadCurrentTrack(autoplay) {
  if (!_musicState.tracks) return;
  const t = _musicState.tracks[_musicState.index];
  if (!t) return;
  const audio = ensureAudio();
  audio.src = `../assets/music/${t.file}`;
  // Update display
  const nameEl = document.getElementById("music-track-name");
  const artistEl = document.getElementById("music-track-artist");
  if (nameEl) nameEl.textContent = t.title;
  if (artistEl) artistEl.textContent = `${t.artist} · ${t.mood}`;
  if (autoplay) {
    audio.play().catch(() => { /* autoplay blocked, user can click play */ });
  }
}

function toggleMusic() {
  const audio = ensureAudio();
  if (!_musicState.tracks) return;
  if (audio.paused) {
    if (!audio.src) loadCurrentTrack(false);
    audio.play().then(() => updateMusicButton()).catch(() => updateMusicButton());
  } else {
    audio.pause();
    updateMusicButton();
  }
}

function nextTrack() {
  if (!_musicState.tracks) return;
  _musicState.index = (_musicState.index + 1) % _musicState.tracks.length;
  const wasPlaying = _musicState.audio && !_musicState.audio.paused;
  loadCurrentTrack(wasPlaying);
  updateMusicButton();
}

function updateMusicButton() {
  const btn = document.getElementById("music-toggle");
  if (!btn) return;
  const playing = _musicState.audio && !_musicState.audio.paused;
  btn.textContent = playing ? "⏸  Pause" : "▶  Play music";
  btn.classList.toggle("playing", !!playing);
}

function setMusicVolume(v) {
  ensureAudio().volume = v;
}

function buildMusicWidget() {
  const wrap = el("div", { class: "music-widget" });
  wrap.appendChild(el("div", { class: "music-label", text: "🎵 Chill while we wait" }));

  const controls = el("div", { class: "music-controls" });
  const playBtn = el("button", {
    class: "music-btn primary",
    attrs: { id: "music-toggle", type: "button" },
    onClick: toggleMusic,
    text: "▶  Play music",
  });
  const nextBtn = el("button", {
    class: "music-btn secondary",
    attrs: { type: "button", title: "Skip to next track" },
    onClick: nextTrack,
    text: "⏭",
  });
  controls.appendChild(playBtn);
  controls.appendChild(nextBtn);

  const vol = el("input", {
    class: "music-volume",
    attrs: { type: "range", min: "0", max: "1", step: "0.05", value: "0.4",
             title: "Volume", "aria-label": "Volume" }
  });
  vol.addEventListener("input", e => setMusicVolume(parseFloat(e.target.value)));
  controls.appendChild(vol);
  wrap.appendChild(controls);

  const info = el("div", { class: "music-info" },
    el("div", { class: "music-track-name", attrs: { id: "music-track-name" },
                text: "Loading playlist…" }),
    el("div", { class: "music-track-artist", attrs: { id: "music-track-artist" }, text: "" })
  );
  wrap.appendChild(info);

  // Lazy-load tracks.json the first time the widget renders
  if (!_musicState.tracks) {
    fetch(`../assets/music/tracks.json?v=${Date.now()}`)
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!data || !data.tracks?.length) return;
        _musicState.tracks = data.tracks;
        _musicState.ready = true;
        loadCurrentTrack(false);
        updateMusicButton();
      })
      .catch(() => {
        const n = document.getElementById("music-track-name");
        if (n) n.textContent = "Music unavailable";
      });
  } else {
    // Re-render: just refresh the display
    setTimeout(() => { loadCurrentTrack(false); updateMusicButton(); }, 0);
  }
  return wrap;
}

async function loadData() {
  // Cache-bust so GitHub Pages / browser never serves a stale data.json
  // (the forum + music fetches already do this; data.json must too, or a
  //  fresh recap/spotlight/news push looks "not updated" until a hard refresh).
  const res = await fetch(`data.json?v=${Date.now()}`);
  state.data = await res.json();
}

function fmtTime(secs) {
  if (secs < 0) secs = 0;
  const m = Math.floor(secs / 60);
  const s = secs % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

function tickClock() {
  const now = new Date();
  const h = now.getHours();
  const m = String(now.getMinutes()).padStart(2, "0");
  const ampm = h >= 12 ? "PM" : "AM";
  const h12 = ((h + 11) % 12) + 1;
  document.getElementById("clock").textContent = `${h12}:${m} ${ampm}`;
}

// Small DOM helper — replaces innerHTML usage entirely
function el(tag, opts = {}, ...children) {
  const node = document.createElement(tag);
  if (opts.class) node.className = opts.class;
  if (opts.text != null) node.textContent = opts.text;
  if (opts.attrs) {
    for (const [k, v] of Object.entries(opts.attrs)) node.setAttribute(k, v);
  }
  if (opts.style) node.setAttribute("style", opts.style);
  if (opts.onClick) node.addEventListener("click", opts.onClick);
  for (const child of children) {
    if (child == null) continue;
    if (typeof child === "string") node.appendChild(document.createTextNode(child));
    else node.appendChild(child);
  }
  return node;
}

function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

// Build one shareout card. Called once per presenter — a single shareout or
// each entry of a `shareouts` array (co-headline weeks).
function renderShareoutCard(s) {
  const initials = (s.presenter || "??").split(" ").map(w => w[0]).join("").toUpperCase();
  const card = el("div", { class: "shareout-card" },
    el("div", { class: "shareout-presenter" },
      el("div", { class: "presenter-avatar", text: initials }),
      el("div", { class: "presenter-info" },
        el("h3", { text: s.presenter }),
        el("p", { text: s.role || "" })
      )
    ),
    el("div", { class: "shareout-topic", text: s.topic }),
    el("div", { class: "shareout-desc", text: s.description })
  );

  // Optional recap (shown for sessions that have happened — appears above links)
  if (s.recap) {
    card.appendChild(el("div", { class: "shareout-recap" },
      el("div", { class: "shareout-recap-label", text: "📝 Session recap" }),
      el("div", { class: "shareout-recap-text", text: s.recap })
    ));
  }

  // Optional links row
  if (s.repoUrl || s.liveUrl || s.skillUrl || s.slidesUrl || s.videoUrl || s.recording) {
    const links = el("div", { class: "shareout-links" });
    if (s.recording) {
      links.appendChild(el("a", {
        class: "shareout-link primary",
        attrs: { href: s.recording, target: "_blank", rel: "noopener" },
        text: "📺 Watch the recording"
      }));
    }
    if (s.liveUrl) {
      links.appendChild(el("a", {
        class: "shareout-link primary",
        attrs: { href: s.liveUrl, target: "_blank", rel: "noopener" },
        text: s.liveUrlLabel || "🌐 Live hub"
      }));
    }
    if (s.skillUrl) {
      links.appendChild(el("a", {
        class: "shareout-link skill",
        attrs: { href: s.skillUrl, target: "_blank", rel: "noopener" },
        text: s.skillUrlLabel || "🐱 /publish-report skill"
      }));
    }
    if (s.repoUrl) {
      links.appendChild(el("a", {
        class: "shareout-link",
        attrs: { href: s.repoUrl, target: "_blank", rel: "noopener" },
        text: s.repoUrlLabel || "💻 GitHub repo"
      }));
    }
    if (s.slidesUrl) {
      links.appendChild(el("a", {
        class: "shareout-link",
        attrs: { href: s.slidesUrl, target: "_blank", rel: "noopener" },
        text: "🎞 Slides"
      }));
    }
    if (s.videoUrl) {
      links.appendChild(el("a", {
        class: "shareout-link",
        attrs: { href: s.videoUrl, target: "_blank", rel: "noopener" },
        text: "📺 Demo video"
      }));
    }
    card.appendChild(links);
  }

  // Optional demo steps
  if (Array.isArray(s.demoSteps) && s.demoSteps.length > 0) {
    const stepsTitle = el("h4", { class: "shareout-steps-title", text: "How to contribute" });
    const stepsList = el("ol", { class: "shareout-steps" });
    s.demoSteps.forEach(st => {
      stepsList.appendChild(
        el("li", {},
          el("div", { class: "step-title", text: st.step }),
          el("div", { class: "step-detail", text: st.detail })
        )
      );
    });
    card.appendChild(stepsTitle);
    card.appendChild(stepsList);
  }
  return card;
}

function renderAgenda() {
  const list = document.getElementById("agenda-list");
  clear(list);
  state.data.agenda.forEach((seg, idx) => {
    const li = el("li", {
      onClick: () => jumpTo(idx)
    },
      el("span", { text: seg.title }),
      el("span", { class: "duration", text: `${seg.durationMin}m` })
    );
    if (idx === state.segmentIndex) li.classList.add("active");
    if (idx < state.segmentIndex) li.classList.add("done");
    list.appendChild(li);
  });
}

function renderSegment() {
  const seg = state.data.agenda[state.segmentIndex];
  if (!seg) return;

  document.getElementById("segment-tag").textContent = seg.type.toUpperCase();
  document.getElementById("segment-title").textContent = seg.title;

  const body = document.getElementById("segment-body");
  clear(body);

  if (seg.type === "welcome" || seg.type === "welcome-meme") {
    const frame = el("div", { class: "welcome-frame" });

    // Welcome side
    const welcome = el("div", { class: "welcome-side" },
      el("h2", { class: "welcome-title", text: "Welcome to AI Hump Day" }),
      el("p", { class: "welcome-tagline", text: state.data.session.tagline || "" }),
      el("p", { class: "welcome-hosts" },
        el("span", { text: "Hosted by 🐱 " }),
        el("strong", { text: "Minion" }),
        el("span", { class: "welcome-host-tag", text: "AI agent" }),
        el("span", { text: " · co-hosted by " }),
        el("strong", { text: coHostName() }),
        el("span", { class: "welcome-host-tag human", text: "human" })
      ),
      el("p", { class: "welcome-disclosure",
        text: `Minion is an AI agent built in Claude Code — she narrates segments, swaps poses, and reacts to content live. ${coHostFirstName()} drives the session and handles the human bits.` }),
      el("p", { class: "welcome-blurb",
        text: "Cats are taking over. One Wednesday at a time." }),
      buildMusicWidget(),
      el("div", { class: "welcome-links" },
        el("a", {
          class: "welcome-link",
          attrs: { href: "../signups/", target: "_blank", rel: "noopener" },
          text: "🎤 Sign up to present →"
        }),
        el("a", {
          class: "welcome-link",
          attrs: { href: "../sessions/", target: "_blank", rel: "noopener" },
          text: "📅 Browse past sessions →"
        })
      )
    );
    frame.appendChild(welcome);

    // Meme side (only for the merged segment, not the legacy welcome)
    if (seg.type === "welcome-meme" && state.data.meme) {
      const memeSide = el("div", { class: "welcome-meme-side" },
        el("div", { class: "welcome-meme-label", text: "🍿 MEME OF THE WEEK" })
      );
      const memeBox = el("div", { class: "welcome-meme-frame" });
      if (state.data.meme.imageUrl) {
        memeBox.appendChild(el("img", {
          attrs: { src: state.data.meme.imageUrl, alt: "meme of the week" }
        }));
      } else {
        memeBox.appendChild(el("div", { style: "font-size:80px;", text: "😼" }));
      }
      memeSide.appendChild(memeBox);
      if (state.data.meme.caption) {
        memeSide.appendChild(el("div", {
          class: "welcome-meme-caption",
          text: state.data.meme.caption
        }));
      }
      frame.appendChild(memeSide);
    }

    body.appendChild(frame);
  } else if (seg.type === "meme") {
    const frame = el("div", { class: "meme-frame", style: "position:relative;" });
    if (state.data.meme.imageUrl) {
      frame.appendChild(el("img", { attrs: { src: state.data.meme.imageUrl, alt: "meme of the week" } }));
    } else {
      frame.appendChild(el("div", { style: "font-size:80px;", text: "😼" }));
    }
    if (state.data.meme.caption) {
      frame.appendChild(el("div", { class: "meme-caption", text: state.data.meme.caption }));
    }
    body.appendChild(frame);
  } else if (seg.type === "news") {
    // Build one news card (headline + summary + source + optional face reaction)
    const renderNewsItem = (n) => {
      const headline = n.url
        ? el("a", {
            class: "news-link",
            attrs: { href: n.url, target: "_blank", rel: "noopener" },
            text: n.headline,
          })
        : null;
      const heading = el("h3");
      if (headline) heading.appendChild(headline);
      else heading.textContent = n.headline;

      const main = el("div", { class: "news-item-main" },
        heading,
        el("p", { text: n.summary }),
        el("div", { class: "source", text: n.source })
      );

      const reactionFile = {
        surprised: "minion-face-surprised.png",
        wink: "minion-face-wink.png",
        smug: "minion-face-smug.png",
        smile: "minion-face-smile.png",
      }[n.reaction];

      const item = el("div", { class: "news-item" });
      item.appendChild(main);
      if (reactionFile) {
        item.appendChild(el("img", {
          class: "news-reaction",
          attrs: { src: `../assets/${reactionFile}`, alt: "" },
        }));
      }
      return item;
    };

    const newsItems = state.data.news || [];
    // If any item declares a `section`, render grouped two-column sections.
    // Otherwise fall back to a single flat list (back-compat with old archives).
    const hasSections = newsItems.some(n => n.section);

    if (hasSections) {
      // Preserve first-seen section order so we control which column is left/right
      const order = [];
      const groups = {};
      newsItems.forEach(n => {
        const key = n.section || "Other";
        if (!groups[key]) { groups[key] = []; order.push(key); }
        groups[key].push(n);
      });

      const sectionMeta = {
        "Big news":       { emoji: "🌍", label: "Big News This Week" },
        "Data scientist": { emoji: "🔬", label: "For Data Scientists" },
        "Intuit":         { emoji: "🔷", label: "Inside Intuit" },
        "Other":          { emoji: "📰", label: "This Week in AI" },
      };

      const cols = el("div", { class: "news-columns" });
      order.forEach(key => {
        const meta = sectionMeta[key] || { emoji: "📰", label: key };
        const col = el("div", { class: "news-col" });
        col.appendChild(el("div", { class: "news-col-label",
          text: `${meta.emoji}  ${meta.label}` }));
        const list = el("div", { class: "news-list" });
        groups[key].forEach(n => list.appendChild(renderNewsItem(n)));
        col.appendChild(list);
        cols.appendChild(col);
      });
      body.appendChild(cols);
    } else {
      const list = el("div", { class: "news-list" });
      newsItems.forEach(n => list.appendChild(renderNewsItem(n)));
      body.appendChild(list);
    }
  } else if (seg.type === "shareout") {
    // Supports a single `shareout` object OR a `shareouts` array (co-headline weeks).
    const list = Array.isArray(state.data.shareouts) && state.data.shareouts.length
      ? state.data.shareouts
      : [state.data.shareout].filter(Boolean);
    list.forEach(s => body.appendChild(renderShareoutCard(s)));
  } else if (seg.type === "spotlight") {
    const sp = state.data.spotlight || {};
    const card = el("div", { class: "spotlight-card" });
    card.appendChild(el("div", { class: "spotlight-label",
      text: `${sp.theme_emoji || "🌟"}  MINION'S SPOTLIGHT · ${sp.theme || "This Week's Pick"}` }));

    // Supports a `winners` array (multi-spotlight) OR the single winner_name/quote/reasoning shape.
    const winners = Array.isArray(sp.winners) && sp.winners.length
      ? sp.winners
      : (sp.winner_name ? [{ name: sp.winner_name, quote: sp.winner_quote, reasoning: sp.minion_reasoning }] : []);

    if (winners.length) {
      card.appendChild(el("div", { class: "spotlight-trophy", text: "🏆" }));
      winners.forEach((w, i) => {
        if (i > 0) card.appendChild(el("hr", { class: "spotlight-divider" }));
        card.appendChild(el("div", { class: "spotlight-winner", text: w.name }));
        if (w.struggle) card.appendChild(el("div", { class: "spotlight-struggle", text: w.struggle }));
        if (w.quote) card.appendChild(el("blockquote", { class: "spotlight-quote", text: `"${w.quote}"` }));
        if (w.tip) {
          card.appendChild(el("div", { class: "spotlight-reasoning" },
            el("strong", { text: "🐱 Minion's fix: " }),
            el("span", { text: w.tip })
          ));
        }
        if (w.reasoning) {
          card.appendChild(el("div", { class: "spotlight-reasoning" },
            el("strong", { text: "Minion says: " }),
            el("span", { text: w.reasoning })
          ));
        }
      });
      if (sp.slack_thread_url) {
        card.appendChild(el("a", {
          class: "spotlight-link",
          attrs: { href: sp.slack_thread_url, target: "_blank", rel: "noopener" },
          text: "→ See the full <REDACTED_CAMPAIGN> thread"
        }));
      }
    } else {
      card.appendChild(el("div", { class: "spotlight-fallback",
        text: sp.fallback_message || "No spotlight winner this week. Minion will revisit next Wednesday." }));
    }
    body.appendChild(card);
  } else if (seg.type === "help") {
    const intro = el("div", { class: "openforum-intro" },
      el("h3", { text: "Open Forum — the floor is yours" }),
      el("p", { text: "Building something? Stuck? Bouncing an idea around? This is where the room helps." })
    );
    body.appendChild(intro);

    // How to participate — addresses Rich's question
    const howto = el("div", { class: "openforum-howto" },
      el("div", { class: "howto-title", text: "How to jump in" }),
      el("div", { class: "howto-grid" },
        el("div", { class: "howto-card" },
          el("div", { class: "howto-num", text: "🎤" }),
          el("div", { class: "howto-label", text: "Live" }),
          el("div", { class: "howto-detail", text: "Unmute and share — host calls on raised hands first." })
        ),
        el("div", { class: "howto-card" },
          el("div", { class: "howto-num", text: "💬" }),
          el("div", { class: "howto-label", text: "Zoom chat" }),
          el("div", { class: "howto-detail", text: "Drop your question and host reads it aloud." })
        ),
        el("div", { class: "howto-card" },
          el("div", { class: "howto-num", text: "📝" }),
          el("div", { class: "howto-label", text: "Async" }),
          el("div", { class: "howto-detail", text: "Submit ahead of time via the forum repo — link below." })
        )
      ),
      el("a", {
        class: "howto-link",
        attrs: { href: "../forum/", target: "_blank", rel: "noopener" },
        text: "📥 Submit a forum topic →"
      })
    );
    body.appendChild(howto);

    // Topics from forum/topics.json take priority — they're real community
    // submissions. If the file is empty/unreachable, fall back to the
    // generic helpRequests prompts in data.json (good as starter prompts).
    const list = el("div", { class: "help-list" });
    const listLabel = el("div", { class: "help-list-label" });
    body.appendChild(listLabel);
    body.appendChild(list);

    const categoryMeta = {
      help:           { emoji: "🆘", label: "Help" },
      brag:           { emoji: "🎉", label: "Brag" },
      idea:           { emoji: "💡", label: "Idea" },
      hallucination:  { emoji: "🤖", label: "Hallucination" },
      struggle:       { emoji: "🚌", label: "Struggle" },
    };

    fetch("../forum/topics.json?v=" + Date.now())
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        const topics = (data && data.topics) || [];
        if (topics.length > 0) {
          // Real submissions — show them with category emojis + submitter
          listLabel.textContent = `📥 Submitted topics (${topics.length})`;
          topics.forEach(t => {
            const meta = categoryMeta[t.category] || { emoji: "💬", label: "Topic" };
            const asker = `${meta.emoji} ${t.submitted_by || "anonymous"} · ${meta.label}${t.date ? " · " + t.date : ""}`;
            list.appendChild(
              el("div", { class: "help-item" },
                el("div", {},
                  el("div", { class: "asker", text: asker }),
                  el("div", { class: "question", text: t.topic || "" })
                )
              )
            );
          });
        } else {
          // No submissions yet — show generic prompts as conversation starters
          const reqs = state.data.helpRequests || [];
          if (reqs.length > 0) {
            listLabel.textContent = "💭 Conversation starters";
            reqs.forEach(h => {
              list.appendChild(
                el("div", { class: "help-item" },
                  el("div", {},
                    el("div", { class: "asker", text: h.asker }),
                    el("div", { class: "question", text: h.question })
                  )
                )
              );
            });
          }
        }
      })
      .catch(() => {
        // Fetch failed — fall back to generic prompts as if the forum is empty
        const reqs = state.data.helpRequests || [];
        if (reqs.length > 0) {
          listLabel.textContent = "💭 Conversation starters";
          reqs.forEach(h => {
            list.appendChild(
              el("div", { class: "help-item" },
                el("div", {},
                  el("div", { class: "asker", text: h.asker }),
                  el("div", { class: "question", text: h.question })
                )
              )
            );
          });
        }
      });
  } else if (seg.type === "signup") {
    const frame = el("div", { class: "signup-frame" },
      el("h2", { text: "Want next week's spot?" }),
      el("p", {
        style: "font-size:15px;color:var(--text-dim);margin-bottom:14px;",
        text: "Pick a Wednesday, tell us what you'll share. Two clicks, no Slack scrolling required."
      })
    );

    // "How to claim" — mirrors the framing on the signups page
    const howto = el("div", { class: "signup-howto" },
      el("div", { class: "signup-howto-step" },
        el("span", { class: "signup-howto-num", text: "1" }),
        el("div", {},
          el("strong", { text: "Click below to open the calendar" }),
          el("div", { class: "signup-howto-detail",
            text: "See every upcoming Wednesday + who's signed up." })
        )
      ),
      el("div", { class: "signup-howto-step" },
        el("span", { class: "signup-howto-num", text: "2" }),
        el("div", {},
          el("strong", { text: "Claim a slot in 30 seconds" }),
          el("div", { class: "signup-howto-detail",
            text: "Topic, description, demo steps, links — all optional, all become your shareout card." })
        )
      ),
      el("div", { class: "signup-howto-step" },
        el("span", { class: "signup-howto-num", text: "3" }),
        el("div", {},
          el("strong", { text: "Already taken? Co-present 🐱🐱" }),
          el("div", { class: "signup-howto-detail",
            text: "Two cats are better than one. Click \"Join as co-presenter\" on any scheduled slot." })
        )
      )
    );
    frame.appendChild(howto);

    // Upcoming roster (lazy-loaded from signups.json)
    const roster = el("div", { class: "signup-roster" });
    frame.appendChild(roster);

    const links = el("div", { class: "signup-links" },
      el("a", {
        class: "slack-link",
        attrs: { href: "../signups/", target: "_blank", rel: "noopener" },
        text: "🎤 Claim a slot →"
      }),
      el("a", {
        class: "slack-link secondary",
        attrs: { href: state.data.signupLink || "#", target: "_blank", rel: "noopener" },
        text: "💬 Or just DM me in Slack"
      })
    );
    frame.appendChild(links);
    frame.appendChild(el("div", { class: "next-date", text: `Next session: ${state.data.nextSessionDate || "Wed · TBD"}` }));
    body.appendChild(frame);

    // Helper: presenter names from either v1 (presenter:str) or v2 (presenters:list)
    const presenterNames = (s) => {
      if (Array.isArray(s.presenters)) return s.presenters.map(p => p.name).filter(Boolean);
      if (s.presenter) return [s.presenter];
      return [];
    };

    // Fetch the roster and render the next 3 open/scheduled slots
    fetch("../signups/signups.json")
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!data || !data.signups) return;
        const today = new Date().toISOString().slice(0, 10);
        const upcoming = data.signups
          .filter(s => s.date >= today && s.status !== "presented")
          .sort((a, b) => a.date.localeCompare(b.date))
          .slice(0, 3);
        if (upcoming.length === 0) return;
        roster.appendChild(el("div", {
          class: "roster-title",
          text: "📅 Coming up"
        }));
        upcoming.forEach(s => {
          const card = el("div", { class: `roster-card ${s.status}` });
          const dateLabel = new Date(s.date + "T12:00:00").toLocaleDateString("en-US",
            { weekday: "short", month: "short", day: "numeric" });
          card.appendChild(el("div", { class: "roster-date", text: dateLabel }));
          if (s.status === "open") {
            card.appendChild(el("div", { class: "roster-open", text: "🎤 OPEN — claim me!" }));
          } else {
            const names = presenterNames(s);
            // Render the lead presenter, then co-presenters inline
            const presenterText = names.length > 1
              ? `${names[0]} + ${names.length - 1} co-presenter${names.length > 2 ? 's' : ''}`
              : (names[0] || "—");
            card.appendChild(el("div", { class: "roster-presenter", text: presenterText }));
            if (names.length > 1) {
              card.appendChild(el("div", {
                class: "roster-topic",
                style: "color:#c13b73;",
                text: `🐱🐱 ${names.join(' & ')}`
              }));
            }
            if (s.topic) {
              card.appendChild(el("div", { class: "roster-topic", text: s.topic }));
            }
          }
          roster.appendChild(card);
        });
      })
      .catch(() => { /* signups.json unavailable, skip silently */ });
  }

  document.getElementById("minion-speech").textContent = pickLine(seg.type);
  swapMinionPose(seg.type);

  state.segmentSecondsElapsed = 0;
  state.segmentTargetSeconds = (seg.durationMin || 0) * 60;
  updateTimer();
  renderAgenda();
}

function swapMinionPose(type) {
  const poseMap = {
    welcome: "minion-wave.png",
    "welcome-meme": "minion-laughing.png",
    meme: "minion-laughing.png",
    news: "minion-presenting.png",
    shareout: "minion-listening.png",
    spotlight: "minion-paw.png",
    help: "minion-thinking.png",
    signup: "minion-paw.png"
  };
  const file = poseMap[type] || "minion-presenting.png";
  document.getElementById("minion-pose").src = `../assets/${file}`;
}

function updateTimer() {
  const elTimer = document.getElementById("segment-timer");
  const elapsed = state.segmentSecondsElapsed;
  const target = state.segmentTargetSeconds;
  elTimer.textContent = fmtTime(elapsed);
  // Subtle amber once you're past the soft target — no red, no flashing
  elTimer.classList.remove("warning", "danger");
  if (target > 0 && elapsed > target) {
    elTimer.classList.add("warning");
  }
}

function tickSegment() {
  if (state.paused) return;
  state.segmentSecondsElapsed++;
  updateTimer();
  // We no longer auto-advance — Rich found the countdown anxiety-inducing.
  // The host clicks "Next →" when ready. Elapsed timer is a *reference*,
  // not a deadline.
}

function nextSegment() {
  if (state.segmentIndex < state.data.agenda.length - 1) {
    state.segmentIndex++;
    renderSegment();
  }
}

function prevSegment() {
  if (state.segmentIndex > 0) {
    state.segmentIndex--;
    renderSegment();
  }
}

function jumpTo(idx) {
  state.segmentIndex = idx;
  renderSegment();
}

function togglePause() {
  state.paused = !state.paused;
  document.getElementById("pause-btn").textContent = state.paused ? "▶ Resume" : "⏸ Pause";
}

function renderTicker() {
  const track = document.getElementById("ticker-track");
  clear(track);
  const items = state.data.tickerHeadlines || [];
  // Duplicate so the marquee animation loops seamlessly
  const all = items.concat(items);
  all.forEach(text => {
    track.appendChild(el("span", { class: "ticker-item", text }));
  });
}

// Co-host is data-driven so a substitute (e.g. manager covering an OOO week)
// only needs a data.json edit — defaults to <USER> when no coHost is set.
function coHostName() {
  return (state.data.coHost && state.data.coHost.name) || "<USER>";
}
function coHostFirstName() {
  return coHostName().split(" ")[0];
}

function renderTopBar() {
  document.getElementById("session-number").textContent = String(state.data.session.number).padStart(3, "0");
  document.getElementById("session-date").textContent = state.data.session.date;
  if (state.data.session.tagline) {
    document.getElementById("tagline").textContent = state.data.session.tagline;
  }
  const cohostEl = document.getElementById("cohost-name");
  if (cohostEl) cohostEl.textContent = coHostName();
}

function wireControls() {
  document.getElementById("next-btn").addEventListener("click", nextSegment);
  document.getElementById("prev-btn").addEventListener("click", prevSegment);
  document.getElementById("pause-btn").addEventListener("click", togglePause);

  document.addEventListener("keydown", e => {
    if (e.key === "ArrowRight") nextSegment();
    else if (e.key === "ArrowLeft") prevSegment();
    else if (e.key === " ") { e.preventDefault(); togglePause(); }
  });
}

async function init() {
  await loadData();
  renderTopBar();
  renderTicker();
  renderAgenda();
  renderSegment();
  wireControls();
  tickClock();
  setInterval(tickClock, 1000);
  state.intervalId = setInterval(tickSegment, 1000);
}

init();
