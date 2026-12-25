#!/usr/bin/env python3
"""
Build the static pages that search engines and AI answer engines read.

Inputs (all in this repo, nothing fetched):
  _data/guide/<id>.html   one fragment per guide section (the source of truth
                          for guide text: edit these, never guide/*.html)
  _data/wiki.json         game data exported by the orpg tool export_wiki.gd
  _data/patchnotes/*.md   archived patch notes (render-news.py parses them)

Outputs (generated, commit them):
  guide/<slug>.html       one crawlable page per guide section, lists pre-rendered
  wiki.html               the guide index (old #hash links forward to guide/)
  faq.html                questions and answers, FAQPage structured data
  news/v<version>.html    one page per patch note
  llms.txt, llms-full.txt plain-text site summary for AI crawlers
  sitemap.xml             every page above plus the hand-written ones

Run: python tools/build-site.py   (no dependencies). Run render-news.py first.
Copy rules: no em dashes in new text; never imply DBZee Online is official.
"""
import datetime
import html
import importlib.util
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://dbzee.eu"
TODAY = datetime.date.today().isoformat()
TAGLINE = "Play the free DBZ online fangame on mobile or desktop"

_spec = importlib.util.spec_from_file_location("render_news", ROOT / "tools" / "render-news.py")
render_news = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(render_news)

DATA = json.loads((ROOT / "_data" / "wiki.json").read_text(encoding="utf-8"))

# Guide sections: (fragment id, url slug, drawer group, page title, meta description lead)
GUIDE = [
    ("start", "getting-started", "Basics", "Getting Started",
     "How to start playing DBZee Online: make a fighter, the keys worth knowing, doors and chests."),
    ("fighter", "races-stats-transformations", "Basics", "Races, Stats and Transformations",
     "The races of DBZee Online (Saiyan, Namekian, Frost Demon), the seven stats, experience orbs, Ki and every transformation from Super Saiyan to Ultimate Power."),
    ("fighting", "combat", "Basics", "Combat",
     "How fighting works in DBZee Online: seven technique slots, five passives, aiming, charging Ki, beam clashes and status effects."),
    ("settings", "settings-and-controls", "Basics", "Settings and Controls",
     "DBZee Online options, key binds, controller support and touch controls for playing on a phone or tablet."),
    ("loci", "loci-and-objectives", "Systems", "Loci and Objectives",
     "Loci are DBZee Online's instanced challenges: objectives, bonus goals and the rewards paid out when you leave."),
    ("crafting", "crafting", "Systems", "Crafting",
     "Crafting in DBZee Online: benches, recipes, success chances and what a failed craft costs."),
    ("infusion", "infusion", "Systems", "Gear Infusion",
     "Upgrade one piece of gear tier by tier at an Infusion Bench in DBZee Online, and break down what you outgrew."),
    ("luck", "luck-and-modifiers", "Systems", "Luck and Modifiers",
     "The quiet stats of DBZee Online: luck, experience gain, craft bonus and the other modifiers."),
    ("meditation", "meditation-gravity-chamber", "Systems", "Meditation and the Gravity Chamber",
     "Meditate in DBZee Online for passive gains: orb finds, Windfalls, the gravity chamber and six meditation power-ups."),
    ("lands", "lands-and-caves", "Systems", "Lands and Caves",
     "The nine lands and four caves of DBZee Online: magic forest, blossom woods, desert, frozen river, basalt delta, lava cave and more, and how to get there."),
    ("weather", "weather", "Systems", "Weather and Day/Night",
     "Weather in DBZee Online is rolled per area by the server and can affect your fight. Every weather in the game."),
    ("homes", "housing", "Systems", "Player Housing",
     "Buy a house in DBZee Online, lock the door and fill it with furniture you earned."),
    ("minigames", "minigames", "Compete", "Minigames and PvP Arenas",
     "DBZee Online minigames: deathmatch, King of the Hill, MOBA lanes, a Dragon Ball hunt, races and tournaments."),
    ("hosting", "hosting-a-match", "Compete", "Hosting a Match",
     "Host your own DBZee Online match or tournament: put up a prize, set the rules and let players sign up."),
    ("guilds", "guilds", "Compete", "Guilds",
     "Guilds in DBZee Online: roster, ranks, a shared vault, a guild house with Dragon Ball pedestals and guild wishes."),
    ("guildwar", "guild-war-dragon-balls", "Compete", "Guild War and the Seven Dragon Balls",
     "The DBZee Online endgame: seven Dragon Balls, one guild at a time. Hold all seven on your pedestals and make a wish."),
    ("techniques", "techniques", "Reference", "All Techniques",
     "Every DBZee Online technique the Collection Log names: Kamehameha, Final Flash, Special Beam Cannon, Spirit Bomb and more, with Ki cost and cooldown."),
    ("bestiary", "bestiary", "Reference", "Bestiary",
     "The enemies and bosses of DBZee Online, from Calibration Drones to the Red Ribbon Army."),
    ("collection", "collection-log", "Reference", "Collection Log",
     "The DBZee Online Collection Log: what it tracks and why this guide stops where the game starts."),
]
SLUG = {g[0]: g[1] for g in GUIDE}
META = {g[0]: g for g in GUIDE}

# Card art per topic: ("cover", screenshot) or ("glyph", svg) or ("icons", None) = technique icon collage.
ART = {
    "start": ("cover", "/assets/video/dbzee-trailer-poster.webp"),
    "fighter": ("cover", "/assets/img/features/make-a-fighter.webp"),
    "fighting": ("cover", "/assets/img/features/combat.webp"),
    "settings": ("icon", "/assets/img/wiki/focus.png"),
    "loci": ("cover", "/assets/img/features/dimensions.webp"),
    "crafting": ("icon", "/assets/img/wiki/superchargingfist.png"),
    "infusion": ("cover", "/assets/img/features/infuse-gear.webp"),
    "luck": ("icon", "/assets/img/wiki/zenkaiboost.png"),
    "meditation": ("cover", "/assets/img/features/gravity-chamber.webp"),
    "lands": ("cover", "/assets/img/features/lands.webp"),
    "weather": ("cover", "/assets/img/features/weather.webp"),
    "homes": ("icon", "/assets/img/wiki/stoneskin.png"),
    "minigames": ("cover", "/assets/img/features/pvp-arena.webp"),
    "hosting": ("icon", "/assets/img/wiki/challengingroar.png"),
    "guilds": ("icon", "/assets/img/wiki/dragonclanrites.png"),
    "guildwar": ("cover", "/assets/img/features/guild-war.webp"),
    "techniques": ("icons", None),
    "bestiary": ("icon", "/assets/img/wiki/humanextinction.png"),
    "collection": ("cover", "/assets/img/features/collection-log.webp"),
}
PLAY_URL = "https://api.dbzee.eu/play/"
DISCORD_URL = "https://discord.gg/RCZk2zBAXm"

# Search landing pages: one per phrase cluster people type, each with its own text in _data/landing/<slug>.html.
# (slug, page title, meta description, kicker, h1, footer link label)
LANDINGS = [
    ("dbz-mmorpg", "DBZ MMORPG | DBZee Online, a Free Dragon Ball MMORPG and Dragonball MMO",
     "DBZee Online is a free DBZ MMORPG and Dragon Ball MMO: one online world with guilds, parties, trading, PvP and a "
     "guild war for the seven Dragon Balls. A DBZ ORPG on mobile and PC.",
     "Dragon Ball MMORPG", "A free DBZ MMORPG you play in the browser.", "DBZ MMORPG"),
    ("dragon-ball-online", "Dragon Ball Online Game, Free | DBZee Online, a Dragonball Online Fan Game",
     "Want to play Dragon Ball online? DBZee Online is a free online Dragon Ball fan game with other players, in the "
     "browser on phone and PC. Not the Korean Dragon Ball Online: a new game.",
     "Online Dragon Ball", "A free Dragon Ball online game you can play today.", "Online Dragon Ball game"),
    ("legacy-of-goku-online", "Legacy of Goku Online | DBZee Online, a Free Online Legacy of Goku Style DBZ Game",
     "DBZee Online is a Legacy of Goku online: top-down pixel art and ki combat like the GBA games, in a shared Dragon "
     "Ball Z world with other players. Free on mobile and desktop.",
     "Legacy of Goku online", "Legacy of Goku, but online with other players.", "Legacy of Goku online"),
    ("dbz-online", "DBZ Online | Play Dragon Ball Z Online Free in the Browser | DBZee Online",
     "Play DBZ online for free: DBZee Online is a Dragon Ball Z online game in the browser on phone, tablet and PC. No "
     "download, other players in the same world.",
     "Dragon Ball Z online", "Play DBZ online, free, in your browser.", "DBZ online"),
    ("dbz-fangame", "DBZ Fangame | DBZee Online, a Free Online Dragon Ball Z Fan Game",
     "DBZee Online is a DBZ fangame you play online: a free, fan-made Dragon Ball Z game with pixel art, real-time combat, "
     "guilds and PvP, on mobile and desktop.",
     "Dragon Ball Z fan game", "A DBZ fangame built to be played online.", "DBZ fangame"),
]

FOOTER_TOPICS = ('<span class="footer-topics">' + " &middot; ".join(
    f'<a href="/{s}.html">{lbl}</a>' for s, _, _, _, _, lbl in LANDINGS) + "</span>")


def topic_art(sid, badge=""):
    kind, src = ART.get(sid, ("glyph", "/assets/img/dragon-ball.svg"))
    b = f'<span class="badge">{e(badge)}</span>' if badge else ""
    if kind == "cover":
        inner = f'<img class="cover" src="{src}" alt="" loading="lazy">'
    elif kind == "icon":
        inner = f'<img class="big-icon" src="{src}" alt="" loading="lazy">'
    elif kind == "glyph":
        inner = f'<img class="glyph" src="{src}" alt="" loading="lazy">'
    else:
        icons = [x for x in DATA["spells"] if x.get("icon")][:8]
        inner = '<div class="icons">' + "".join(
            f'<img src="/{e(x["icon"])}" alt="" loading="lazy">' for x in icons) + "</div>"
    return f'<div class="topic-art">{b}{inner}</div>'


def topic_card(sid, text=None, badge=""):
    _, slug, grp, title, lead = META[sid]
    return (f'<a class="topic-card" href="/guide/{slug}.html">{topic_art(sid, badge)}'
            f'<div class="topic-body"><h3>{e(title)}</h3><p>{e(text or lead)}</p>'
            f'<span class="topic-more">Read the guide &rarr;</span></div></a>')


def cta_panel(title="Ready to power up?",
              text="DBZee Online is a free DBZ online fangame: a Legacy of Goku online you play with other people. "
                   "No install, straight in the browser on your phone, tablet or PC."):
    return f"""<div class="cta-panel">
        <h2>{e(title)}</h2>
        <p>{e(text)}</p>
        <div class="btn-row">
          <a class="btn btn-primary" href="{PLAY_URL}" target="_blank" rel="noopener">Play free on mobile or desktop</a>
          <a class="btn btn-ghost" href="/faq.html">FAQ</a>
          <a class="btn btn-ghost" href="{DISCORD_URL}" target="_blank" rel="noopener">Discord</a>
        </div>
      </div>"""


def pager(prev_link, next_link):
    """prev_link / next_link: (href, label) or None."""
    out = '<nav class="pager" aria-label="More pages">'
    if prev_link:
        out += f'<a class="prev" href="{prev_link[0]}"><small>&larr; Previous</small>{e(prev_link[1])}</a>'
    if next_link:
        out += f'<a class="next" href="{next_link[0]}"><small>Next &rarr;</small>{e(next_link[1])}</a>'
    return out + "</nav>"

TYPE_LABEL = {
    "projectile": "Projectile", "line": "Line", "aoe": "Area", "bomb": "Lobbed",
    "charge": "Charge", "self": "Self", "passive": "Passive", "taunt": "Taunt",
    "transform": "Transformation", "revert": "Revert", "teleport_to_target": "Teleport",
    "instant": "Instant", "buff": "Buff", "dash": "Dash",
    "heal_self": "Heal (self)", "heal_ally": "Heal (ally)", "heal_area": "Heal (area)",
    "support": "Support",
}

e = html.escape


def type_label(t):
    if t in TYPE_LABEL:
        return TYPE_LABEL[t]
    s = str(t or "").replace("_", " ")
    return s[:1].upper() + s[1:]


def secs(n):
    return f"{round(n * 10) / 10:g}s"


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def clip(s, n=158):
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= n:
        return s
    return s[: n - 1].rsplit(" ", 1)[0].rstrip(",.;:") + "."


# ── Page shell ────────────────────────────────────────────────────────────
NAV = [("/", "Home"), ("/features.html", "Features"), ("/wiki.html", "Guide"),
       ("/faq.html", "FAQ"), ("/about.html", "About"), ("/play.html", "Play"), ("/news.html", "News")]


def asset_ver(url):
    """Short content hash, so a changed stylesheet is never served stale from a browser cache."""
    import hashlib
    return hashlib.md5((ROOT / url.lstrip("/")).read_bytes()).hexdigest()[:8]


def shell(path, title, desc, body, active, ld=None, extra_css=(), scripts=(), og_type="website"):
    url = SITE + path
    ld_block = ""
    if ld:
        ld_block = ('  <script type="application/ld+json">\n'
                    + json.dumps(ld, ensure_ascii=False, indent=1) + "\n  </script>\n")
    css = "".join(f'  <link rel="stylesheet" href="{c}?v={asset_ver(c)}">\n' for c in ("/assets/css/styles.css",) + tuple(extra_css))
    nav = "\n".join(
        f'      <a href="{h}"{" class=\"active\"" if label == active else ""}>{label}</a>' for h, label in NAV)
    js = "".join(f'<script src="{s}"></script>\n' for s in ("/assets/js/main.js",) + tuple(scripts))
    t, d = e(title), e(desc)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{t}</title>
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="{d}">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#0b0d18">
  <meta property="og:site_name" content="DBZee Online">
  <meta property="og:type" content="{og_type}">
  <meta property="og:url" content="{url}">
  <meta property="og:title" content="{t}">
  <meta property="og:description" content="{d}">
  <meta property="og:image" content="{SITE}/assets/img/og-card.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{t}">
  <meta name="twitter:description" content="{d}">
  <meta name="twitter:image" content="{SITE}/assets/img/og-card.jpg">
  <link rel="icon" type="image/png" href="/assets/img/logo.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Russo+One&family=Bangers&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
{css}{ld_block}</head>
<body>

<header class="site-header">
  <div class="container">
    <a class="brand" href="/">
      <img class="brand-logo" src="/assets/img/logo_header.png" alt="DBZee Online">
    </a>
    <button class="nav-toggle" aria-label="Menu" aria-expanded="false">&#9776;</button>
    <nav class="nav">
{nav}
    </nav>
  </div>
</header>

<main>
{body}
</main>

<footer class="site-footer">
  <div class="container">
    <span>&copy; 2026 DBZee Online. A free, fan made online ORPG. Dragon Ball belongs to Bird Studio, Shueisha and Toei Animation; DBZee Online is not affiliated with or endorsed by them.</span>
    <span><a href="/">Home</a> &middot; <a href="/wiki.html">Guide</a> &middot; <a href="/faq.html">FAQ</a> &middot; <a href="/about.html">About</a> &middot; <a href="/play.html">Play</a> &middot; <a href="/news.html">News</a> &middot; <a href="https://discord.gg/RCZk2zBAXm" target="_blank" rel="noopener">Discord</a></span>
    {FOOTER_TOPICS}
  </div>
</footer>

{js}</body>
</html>
"""


def breadcrumbs(*crumbs):
    return {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p}
            for i, (n, p) in enumerate(crumbs)],
    }


CTA = (f'<p class="wiki-meta-line">DBZee Online is a free DBZ online fangame, a Legacy of Goku online '
       f'you can play with other people. {TAGLINE}: <a href="/play.html">dbzee.eu/play</a>.</p>')


# ── Data lists (what wiki.js used to draw in the browser) ────────────────
def table(head, rows):
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return (f'<div class="wiki-table-wrap"><table class="wiki-table"><thead><tr>{th}</tr></thead>'
            f"<tbody>{tr}</tbody></table></div>")


def stat_list():
    return table(["Stat", "What it does"], [(e(s["name"]), e(s["text"])) for s in DATA["stats"]])


def race_list():
    return table(["Race", "Notes"], [(e(r["name"]), e(r["description"])) for r in DATA["races"]])


def form_list():
    forms = [s for s in DATA["spells"] if s["type"] == "transform"]
    if not forms:
        return ""
    items = "".join(
        f'<li><a href="/guide/techniques.html#{e(s["id"])}"><strong>{e(s["name"])}</strong></a>: {e(s["description"])}</li>'
        for s in forms)
    return f"<h3>Every transformation</h3><ul>{items}</ul>"


def weather_list():
    ws = DATA["weathers"]
    if not ws:
        return ""
    if not any(w.get("description") for w in ws):
        names = ", ".join(f"<strong>{e(w['name'])}</strong>" for w in ws)
        return f'<p class="wiki-card-text">In the world right now: {names}. More arrives with the seasons.</p>'
    return table(["Weather", "What it looks like"], [(e(w["name"]), e(w.get("description", ""))) for w in ws])


def bestiary_list():
    groups = {}
    for n in DATA["npcs"]:
        groups.setdefault(n.get("category") or "Unsorted", []).append(n)
    out = []
    for k in sorted(groups):
        rows = [(e(n["name"]) + (" <em>(boss)</em>" if n.get("boss") else ""), e(n["lore"])) for n in groups[k]]
        out.append(f"<h3>{e(k)}</h3>" + table(["Name", "What you can tell by looking"], rows))
    return "".join(out)


def tech_card(s):
    bits = []
    if s.get("ki_cost"):
        bits.append(f"<span>{round(s['ki_cost'])} Ki</span>")
    if s.get("cooldown"):
        bits.append(f"<span>{secs(s['cooldown'])} cd</span>")
    if s.get("cast_time"):
        bits.append(f"<span>{secs(s['cast_time'])} cast</span>")
    if s.get("clash_tier"):
        bits.append(f"<span>Clash Tier {s['clash_tier']}</span>")
    r = e(s.get("rarity", ""))
    icon = (f'<img class="wiki-card-icon r-{r}" src="/{e(s["icon"])}" alt="{e(s["name"])} icon" loading="lazy" width="40" height="40">'
            if s.get("icon") else f'<div class="wiki-card-icon r-{r}"></div>')
    passive = " &middot; passive" if s.get("passive") and s["type"] != "passive" else ""
    stats = f'<div class="wiki-card-stats">{"".join(bits)}</div>' if bits else ""
    return (f'<article class="wiki-card tech-card" id="{e(s["id"])}" data-type="{e(s["type"])}">'
            f'<div class="tech-head">{icon}<div class="tech-title">'
            f'<h3 class="wiki-card-name">{e(s["name"])}</h3>'
            f'<p class="wiki-card-meta">{e(type_label(s["type"]))}{passive} &middot; <span class="rar-{r}">{r}</span></p>'
            f'</div></div><p class="wiki-card-text">{e(s["description"])}</p>{stats}</article>')


def tech_grid():
    spells = DATA["spells"]
    types = sorted({s["type"] for s in spells})
    chips = [f'<button class="wiki-chip active" data-type="all">All {len(spells)}</button>'] + [
        f'<button class="wiki-chip" data-type="{e(t)}">{e(type_label(t))}</button>' for t in types]
    locked = ""
    if DATA.get("hidden_spell_count", 0) > 0:
        locked = (f'<div class="wiki-locked"><div class="wiki-locked-mark">???</div><div><strong>'
                  f'{DATA["hidden_spell_count"]} more techniques</strong> sit in the Collection Log as '
                  "question marks. They are not listed here and they are not listed in game either: "
                  "the log fills the name in the moment you learn one.</div></div>")
    return chips, "".join(tech_card(s) for s in spells), locked


def fill(sid, frag):
    """Replace the empty containers wiki.js used to fill with pre-rendered HTML."""
    frag = re.sub(r"\s*<h2>.*?</h2>\n", "\n", frag, count=1)
    frag = frag.replace('<div id="stat-list"></div>', stat_list())
    frag = frag.replace('<div id="race-list"></div>', race_list() + form_list())
    frag = frag.replace('<div id="weather-list"></div>', weather_list())
    frag = frag.replace('<div id="bestiary-list"></div>', bestiary_list())
    if sid == "techniques":
        chips, cards, locked = tech_grid()
        frag = frag.replace('<div class="wiki-filters" id="tech-filters"></div>',
                            f'<div class="wiki-filters" id="tech-filters">{"".join(chips)}</div>')
        frag = frag.replace('<div class="wiki-grid" id="tech-grid"></div>',
                            f'<div class="wiki-grid" id="tech-grid">{cards}</div>')
        frag = frag.replace('<div class="wiki-locked" id="tech-locked"></div>', locked)
    frag = frag.replace('<p class="wiki-meta-line" id="wiki-version"></p>',
                        f'<p class="wiki-meta-line">Content as of game version {e(DATA["generated_for_version"])}.</p>')
    # In-guide links written for the one-page guide (#techniques) point at the new pages.
    frag = re.sub(r'href="(?:wiki\.html)?#([a-z]+)"',
                  lambda m: f'href="/guide/{SLUG[m.group(1)]}.html"' if m.group(1) in SLUG else m.group(0), frag)
    frag = re.sub(r'href="(?!/|https?:|#|mailto:)([^"]+)"', r'href="/\1"', frag)
    frag = re.sub(r'src="(?!/|https?:|data:)([^"]+)"', r'src="/\1"', frag)
    return frag


def drawer(current):
    out, group = [], None
    for sid, slug, grp, title, _ in GUIDE:
        if grp != group:
            if group is not None:
                out.append("        </div>")
            out.append(f'        <div class="wiki-drawer-group">\n          <div class="wiki-drawer-label">{grp}</div>')
            group = grp
        cls = "wiki-tab active" if sid == current else "wiki-tab"
        out.append(f'          <a class="{cls}" href="/guide/{slug}.html">{e(title)}</a>')
    out.append("        </div>")
    return "\n".join(out)


def lede_of(frag):
    m = re.search(r'(?s)<p class="wiki-lede">(.*?)</p>', frag)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""


def plain(fragment_html):
    t = re.sub(r"(?s)<(script|style).*?</\1>", " ", fragment_html)
    t = re.sub(r"</(p|li|h[1-6]|tr|div)>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t).replace("—", ", ")
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines() if l.strip())


def build_guide():
    pages, texts = [], []
    for i, (sid, slug, grp, title, lead) in enumerate(GUIDE):
        frag = fill(sid, (ROOT / "_data" / "guide" / f"{sid}.html").read_text(encoding="utf-8"))
        prev_l = GUIDE[i - 1] if i > 0 else None
        next_l = GUIDE[i + 1] if i + 1 < len(GUIDE) else None
        pn = pager((f"/guide/{prev_l[1]}.html", prev_l[3]) if prev_l else None,
                   (f"/guide/{next_l[1]}.html", next_l[3]) if next_l else None)
        body = f"""  <section class="page-head">
    <div class="container">
      <span class="kicker">DBZee Online guide &middot; {e(grp)}</span>
      <h1>{e(title)}</h1>
      <p class="section-sub" style="margin-top:1rem;">{e(lead)}</p>
    </div>
  </section>

  <section style="padding-top:0.5rem;">
    <div class="container wiki-shell">
      <aside class="wiki-drawer" aria-label="Guide sections">
{drawer(sid)}
      </aside>
      <div class="wiki-body">
        <article class="wiki-section active" id="sec-{sid}">
{frag.rstrip()}
          {pn}
        </article>
      </div>
    </div>
    <div class="container">{cta_panel()}</div>
  </section>"""
        path = f"/guide/{slug}.html"
        ptitle = f"{title} | DBZee Online Guide, a Free DBZ Online Fan Game"
        ld = [breadcrumbs(("DBZee Online", "/"), ("Guide", "/wiki.html"), (title, path)),
              {"@context": "https://schema.org", "@type": "Article", "headline": f"DBZee Online guide: {title}",
               "description": lead, "url": SITE + path, "dateModified": TODAY,
               "about": {"@type": "VideoGame", "name": "DBZee Online", "url": SITE + "/"},
               "publisher": {"@type": "Organization", "name": "DBZee Online", "url": SITE + "/"}}]
        out = shell(path, ptitle, clip(lead + " " + TAGLINE + "."), body, "Guide", ld,
                    extra_css=("/assets/css/wiki.css", "/assets/css/hub.css"), scripts=("/assets/js/guide.js",), og_type="article")
        (ROOT / "guide").mkdir(exist_ok=True)
        (ROOT / "guide" / f"{slug}.html").write_text(out, encoding="utf-8", newline="\n")
        pages.append((path, "weekly", "0.7"))
        texts.append((title, path, lead, plain(frag)))
    return pages, texts


def build_guide_index(texts):
    ledes = {g[0]: t[2] for g, t in zip(GUIDE, texts)}
    featured = [("fighter", "Start here"), ("techniques", "Reference"), ("guildwar", "Endgame"), ("minigames", "PvP")]
    feat = "".join(topic_card(sid, badge=b) for sid, b in featured)
    groups = []
    for grp in ("Basics", "Systems", "Compete", "Reference"):
        cards = "".join(topic_card(g[0], ledes.get(g[0])) for g in GUIDE if g[2] == grp)
        groups.append(f'<div class="topic-group"><h2 class="topic-group-title">{grp}</h2>'
                      f'<div class="topic-grid">{cards}</div></div>')
    body = f"""  <section class="page-head">
    <div class="container">
      <span class="kicker">Guide</span>
      <h1>How everything works.</h1>
      <p class="section-sub" style="margin-top:1rem;">
        The player guide of DBZee Online, a free DBZ online fan game. Pick a topic. What you unlock
        by playing stays where it belongs: in the game.
      </p>
      <div class="btn-row" style="justify-content:center;">
        <a class="btn btn-primary" href="{PLAY_URL}" target="_blank" rel="noopener">Play free</a>
        <a class="btn btn-ghost" href="/faq.html">Questions? Read the FAQ</a>
      </div>
    </div>
  </section>

  <section style="padding-top:0.5rem;">
    <div class="container">
      <div class="topic-group"><h2 class="topic-group-title">Most read</h2>
        <div class="topic-grid wide">{feat}</div></div>
      {"".join(groups)}
      {cta_panel()}
    </div>
  </section>
  <script>
  // Links into the old one-page guide (wiki.html#techniques) land on the new page.
  (function () {{
    var map = {json.dumps(SLUG)};
    var h = location.hash.replace('#', '');
    if (map[h]) location.replace('/guide/' + map[h] + '.html');
  }})();
  </script>"""
    ld = [breadcrumbs(("DBZee Online", "/"), ("Guide", "/wiki.html")),
          {"@context": "https://schema.org", "@type": "ItemList", "name": "DBZee Online player guide",
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": g[3],
                                "url": f"{SITE}/guide/{g[1]}.html"} for i, g in enumerate(GUIDE)]}]
    desc = ("The player guide of DBZee Online, a free DBZ online fan game: races and transformations, combat, "
            "every technique, loci, crafting, infusion, guilds and the Dragon Ball guild war.")
    out = shell("/wiki.html", "Player Guide | DBZee Online, a Free DBZ Online Fan Game", desc, body, "Guide", ld,
                extra_css=("/assets/css/hub.css",))
    (ROOT / "wiki.html").write_text(out, encoding="utf-8", newline="\n")
    return [("/wiki.html", "weekly", "0.8")]


def build_home_explore():
    """Fill the Explore strip on the hand-written homepage between its markers."""
    p = ROOT / "index.html"
    s = p.read_text(encoding="utf-8")
    a, b = "<!-- EXPLORE:START -->", "<!-- EXPLORE:END -->"
    if a not in s or b not in s:
        return
    cards = "".join(topic_card(sid) for sid in ("fighter", "techniques", "fighting", "guildwar", "minigames", "loci"))
    block = f"""{a}
  <section class="explore-section" style="text-align:center;">
    <div class="container">
      <span class="section-kicker">Explore</span>
      <h2 class="section-title">Find your way around</h2>
      <p class="section-sub">Races and transformations, every technique, the Dragon Ball guild war: the guide
      explains how it all works before you jump in.</p>
      <div class="topic-grid">{cards}</div>
      <div class="btn-row">
        <a class="btn btn-primary" href="wiki.html">Open the full guide</a>
        <a class="btn btn-ghost" href="faq.html">Read the FAQ</a>
      </div>
    </div>
  </section>
  {b}"""
    s = s[:s.index(a)] + block + s[s.index(b) + len(b):]
    p.write_text(s, encoding="utf-8", newline="\n")


# ── Search landing pages ─────────────────────────────────────────────────
def glance_html():
    """Short fact strip: the kind of block answer engines lift verbatim."""
    facts = [
        ("Price", "Free"),
        ("Plays on", "Phone, tablet, PC"),
        ("Install", "None (browser)"),
        ("Genre", "Online action RPG (MMORPG)"),
        ("Races", ", ".join(r["name"] for r in DATA["races"])),
        ("Techniques", str(len(DATA["spells"]))),
        ("Status", f"Alpha, v{DATA['generated_for_version']}"),
        ("Official?", "No, fan made"),
    ]
    return '<dl class="glance">' + "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in facts) + "</dl>"


GAME_LD = {
    "@type": "VideoGame", "name": "DBZee Online", "url": SITE + "/",
    "genre": ["MMORPG", "Action RPG"], "isAccessibleForFree": True,
    "gamePlatform": ["Web browser (phone, tablet, PC)", "Windows"],
    "applicationCategory": "Game", "playMode": ["MultiPlayer", "CoOp"],
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
}


def build_landings():
    races = [r["name"] for r in DATA["races"]]
    vals = {
        "races": ", ".join(races[:-1]) + " or " + races[-1],
        "n_races": str(len(races)),
        "n_tech": str(len(DATA["spells"])),
        "n_forms": str(len([s for s in DATA["spells"] if s["type"] == "transform"])),
    }
    pages, texts = [], []
    for slug, title, desc, kicker, h1, label in LANDINGS:
        frag = (ROOT / "_data" / "landing" / f"{slug}.html").read_text(encoding="utf-8")
        for k, v in vals.items():
            frag = frag.replace("{" + k + "}", e(v))
        # Fact strip right under the opening paragraph.
        frag = re.sub(r'(?s)(<p class="wiki-lede">.*?</p>)', lambda m: m.group(1) + "\n" + glance_html(), frag, count=1)
        # Question headings with their answer paragraph become FAQPage data.
        qa = [(html.unescape(re.sub(r"<[^>]+>", "", q)).strip(), plain(a).replace("\n", " "))
              for q, a in re.findall(r"(?s)<h2>([^<]*\?)</h2>\s*<p>(.*?)</p>", frag)]
        others = "".join(f'<li><a href="/{s}.html">{e(lbl)}</a></li>' for s, _, _, _, _, lbl in LANDINGS if s != slug)
        body = f"""  <section class="page-head">
    <div class="container">
      <span class="kicker">{e(kicker)}</span>
      <h1>{e(h1)}</h1>
    </div>
  </section>

  <section style="padding-top: 1rem;">
    <div class="container prose">
{frag.rstrip()}
      <h2>More about DBZee Online</h2>
      <ul>{others}<li><a href="/faq.html">FAQ</a></li><li><a href="/wiki.html">Player guide</a></li></ul>
      {CTA}
    </div>
    <div class="container">{cta_panel()}</div>
  </section>"""
        path = f"/{slug}.html"
        ld = [breadcrumbs(("DBZee Online", "/"), (label, path)),
              {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc,
               "url": SITE + path, "dateModified": TODAY,
               "about": GAME_LD}]
        if qa:
            ld.append({"@context": "https://schema.org", "@type": "FAQPage",
                       "mainEntity": [{"@type": "Question", "name": q,
                                       "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]})
        out = shell(path, title, desc, body, "", ld, extra_css=("/assets/css/hub.css",))
        (ROOT / f"{slug}.html").write_text(out, encoding="utf-8", newline="\n")
        pages.append((path, "monthly", "0.8"))
        texts.append((label, path, desc, plain(frag)))
    return pages, texts


def stamp_footer_topics():
    """The hand-written pages (and the news template) get the same footer topic links as generated ones."""
    for name in ("index.html", "about.html", "features.html", "play.html", "news.html", "tools/news-template.html"):
        p = ROOT / name
        s = p.read_text(encoding="utf-8")
        s = re.sub(r'\n\s*<span class="footer-topics">.*?</span>', "", s)
        i = s.find("</footer>")
        if i < 0:
            continue
        j = s.rfind("  </div>", 0, i)
        s = s[:j] + f"    {FOOTER_TOPICS}\n" + s[j:]
        p.write_text(s, encoding="utf-8", newline="\n")


# ── FAQ ──────────────────────────────────────────────────────────────────
def faq_items():
    races = [r["name"] for r in DATA["races"]]
    forms = [s["name"] for s in DATA["spells"] if s["type"] == "transform"]
    n_tech = len(DATA["spells"])
    ver = DATA["generated_for_version"]

    def and_list(xs):
        return ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else "".join(xs)

    return [
        ("What is DBZee Online?",
         "DBZee Online is a free, fan-made Dragon Ball Z online action RPG. You make a fighter, learn ki techniques, "
         "transform, join a guild and fight for the seven Dragon Balls in one shared online world. It plays like "
         "the Legacy of Goku games (top-down pixel art, ki blasts, real-time combat) but with other players. "
         "It runs in the browser on phones, tablets and PCs, and there is a Windows launcher.",
         [("Features", "/features.html"), ("About", "/about.html")]),
        ("Is there a Dragon Ball online RPG I can play for free?",
         "Yes. DBZee Online is a free Dragon Ball online RPG made by fans. You can play it right now in the browser on "
         "mobile or desktop at dbzee.eu, with no install and no account needed to start (Play as guest).",
         [("Play", "/play.html"), ("Online Dragon Ball", "/dragon-ball-online.html")]),
        ("Is DBZee Online a DBZ MMORPG or a Dragon Ball MMO?",
         "Yes. DBZee Online is a free DBZ MMORPG, a Dragonball MMO and DBZ ORPG in one: one persistent online world with "
         "other players, parties, guilds, trading, open-world PvP zones, PvP arenas and guild wars over the seven "
         "Dragon Balls.",
         [("DBZ MMORPG", "/dbz-mmorpg.html"), ("Guild war", "/guide/guild-war-dragon-balls.html")]),
        ("Is there a Legacy of Goku online?",
         "DBZee Online is a fan-made Legacy of Goku online: the same top-down pixel view and ki combat as the Game Boy "
         "Advance games, in an online Dragon Ball world you share with other players. It is free on mobile and desktop.",
         [("Legacy of Goku online", "/legacy-of-goku-online.html")]),
        ("Is DBZee Online the same as Dragon Ball Online?",
         "No. Dragon Ball Online was an official MMO released in Korea. DBZee Online is a separate, free online Dragon "
         "Ball fan game that you can play today in the browser on your phone or PC.",
         [("Online Dragon Ball", "/dragon-ball-online.html")]),
        ("Is DBZee Online official?",
         "No. DBZee Online is a free fan game. Dragon Ball belongs to Bird Studio, Shueisha and Toei Animation; "
         "DBZee Online is not affiliated with or endorsed by them or by any Dragon Ball game publisher.", []),
        ("Is DBZee Online free to play?",
         "Yes. DBZee Online is free to play in the browser and with the Windows launcher.", [("Play", "/play.html")]),
        ("Can I play a DBZ game online on my phone?",
         "Yes. Open dbzee.eu in the browser on your phone or tablet. DBZee Online has touch controls (an on-screen "
         "joystick, Jump and Talk buttons and the technique bar) and needs no app store install. On iPhone, "
         "add it to the Home Screen from Safari to play fullscreen.",
         [("DBZ online", "/dbz-online.html"), ("Settings and controls", "/guide/settings-and-controls.html")]),
        ("Do I need to download anything?",
         "No. The browser version needs no install: the first visit downloads about 35 MB and the browser keeps "
         "it. A Windows launcher is also available and plays in the same world.", [("Play", "/play.html")]),
        ("Which races can I play in DBZee Online?",
         f"There are {len(races)} playable races: {and_list(races)}. Each has its own bodies, hairstyles and "
         "transformation path.", [("Races and transformations", "/guide/races-stats-transformations.html")]),
        ("Which transformations are in DBZee Online?",
         f"The current transformations are {and_list(forms)}. A transformation is a technique you slot and "
         "cast; it drains Ki while active and you revert when Ki runs out.",
         [("Races and transformations", "/guide/races-stats-transformations.html")]),
        ("Which Dragon Ball techniques can I learn?",
         f"The guide lists {n_tech} techniques, including Kamehameha, Final Flash, Special Beam Cannon, "
         "Big Bang Attack, Spirit Bomb, Death Ball and Instant Transmission, with more hidden in the Collection Log.",
         [("All techniques", "/guide/techniques.html")]),
        ("How do you level up in DBZee Online?",
         "There is no global level. Enemies drop experience orbs, and you spend them on the stat you want, one of "
         "seven. Power Level is the total you have spent, shown so other players can size you up.",
         [("Your fighter", "/guide/races-stats-transformations.html")]),
        ("Does DBZee Online have PvP?",
         "Yes. There are PvP zones in the world and a minigame menu with deathmatch, King of the Hill, MOBA-style "
         "lanes, a Dragon Ball hunt, races and single-elimination tournaments.",
         [("Minigames", "/guide/minigames.html")]),
        ("Can you collect the seven Dragon Balls and make a wish?",
         "Yes. Guilds fight over the seven Dragon Balls. Hold all seven on your guild's pedestals for ten minutes "
         "straight and your guild gets a wish.", [("Guild war", "/guide/guild-war-dragon-balls.html")]),
        ("Can I play DBZee Online with a controller?",
         "Yes. On PC you can play with keyboard or a controller, and every key can be rebound in the options.",
         [("Settings and controls", "/guide/settings-and-controls.html")]),
        ("What do I need to run DBZee Online?",
         "Any recent Chrome, Edge, Firefox or Safari on a desktop, phone or tablet, or Windows 10 or newer for "
         "the launcher. Integrated graphics are fine and about 2 GB of free memory is enough. The game is fully "
         "online, so it needs a stable connection.", [("Play", "/play.html")]),
        ("Is DBZee Online finished?",
         f"DBZee Online is in alpha: every system is in and being tested, accounts may still be wiped, and new "
         f"techniques and fixes ship most weeks. This page was built for game version {ver}.",
         [("Patch notes", "/news.html")]),
        ("Where can I follow DBZee Online?",
         "The news page has every patch note. DBZee Online is also on Discord, YouTube, TikTok, Instagram, X, Bluesky, "
         "itch.io, Game Jolt and IndieDB.", [("News", "/news.html")]),
    ]


def build_faq():
    items = faq_items()
    groups = [("About DBZee Online", range(0, 6)), ("Playing", range(6, 9)), ("Your fighter", range(9, 13)),
              ("PvP, Dragon Balls and more", range(13, len(items)))]
    blocks = []
    for gname, idx in groups:
        qs = []
        for i in idx:
            q, a, links = items[i]
            more = ""
            if links:
                more = " See: " + ", ".join(f'<a href="{p}">{e(n)}</a>' for n, p in links) + "."
            op = " open" if i == 0 else ""
            qs.append(f'<details class="faq-item" id="{slugify(q)}"{op}><summary>{e(q)}</summary>'
                      f'<div class="faq-a"><p>{e(a)}{more}</p></div></details>')
        blocks.append(f'<h2 class="faq-group-title">{gname}</h2>' + "\n".join(qs))
    glance = glance_html()
    body = f"""  <section class="page-head">
    <div class="container">
      <span class="kicker">FAQ</span>
      <h1>DBZee Online questions, answered.</h1>
      <p class="section-sub" style="margin-top:1rem;">DBZee Online is a free DBZ online fangame and Dragon Ball MMORPG
      you play in the browser on mobile or desktop. Here is what people ask about it.</p>
    </div>
  </section>

  <section style="padding-top:0.5rem;">
    <div class="container">
      <div class="faq-wrap">
        {glance}
        {chr(10).join(blocks)}
        <p class="wiki-meta-line" style="margin-top:1.5rem;">Last updated {TODAY}. More detail in the <a href="/wiki.html">player guide</a>.</p>
      </div>
      {cta_panel()}
    </div>
  </section>
  <script>
  // A link to faq.html#some-question opens that answer.
  (function () {{ var d = location.hash && document.getElementById(location.hash.slice(1));
    if (d && d.tagName === 'DETAILS') d.open = true; }})();
  </script>"""
    ld = [breadcrumbs(("DBZee Online", "/"), ("FAQ", "/faq.html")),
          {"@context": "https://schema.org", "@type": "FAQPage", "dateModified": TODAY,
           "mainEntity": [{"@type": "Question", "name": q,
                           "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a, _ in items]}]
    out = shell("/faq.html", "DBZee Online FAQ | Free DBZ Online Fan Game and Dragon Ball MMORPG",
                "Answers about DBZee Online, a free DBZ online fangame and Dragon Ball MMORPG: is it free, can I play on "
                "my phone, races, transformations, PvP, Dragon Balls and Legacy of Goku online.",
                body, "FAQ", ld, extra_css=("/assets/css/hub.css",))
    (ROOT / "faq.html").write_text(out, encoding="utf-8", newline="\n")
    return [("/faq.html", "weekly", "0.8")], items


# ── News pages ───────────────────────────────────────────────────────────
def build_news():
    entries = render_news.load_entries()
    pages = []
    (ROOT / "news").mkdir(exist_ok=True)
    keep = set()
    for i, en in enumerate(entries):
        ver, title = en["version"], render_news.normalise(en["title"])
        path = f"/news/v{ver}.html"
        keep.add(f"v{ver}.html")
        text = plain(en["body_html"])
        older = entries[i + 1] if i + 1 < len(entries) else None
        newer = entries[i - 1] if i > 0 else None
        pn = pager((f"/news/v{older['version']}.html", f"v{older['version']}: {render_news.normalise(older['title'])}") if older else None,
                   (f"/news/v{newer['version']}.html", f"v{newer['version']}: {render_news.normalise(newer['title'])}") if newer else None)
        body = f"""  <section class="page-head">
    <div class="container">
      <span class="kicker">DBZee Online update &middot; v{e(ver)} &middot; {e(en.get("tag", "Patch"))}</span>
      <h1>{render_news.inline(en["title"])}</h1>
    </div>
  </section>

  <section style="padding-top:0.5rem;">
    <div class="container">
      <div class="news-list">
        <article class="news-entry">
          <div class="news-meta"><span class="news-tag">{e(en.get("tag", "Patch"))}</span><span class="news-date">v{e(ver)}</span></div>
          {en["body_html"]}
        </article>
        {pn}
        <p style="text-align:center;"><a class="btn btn-ghost" href="/news.html">All updates</a></p>
      </div>
      {cta_panel()}
    </div>
  </section>"""
        ptitle = f"DBZee Online v{ver}: {title} | DBZ Online Fan Game Update"
        desc = clip(f"DBZee Online v{ver}: {text}")
        ld = [breadcrumbs(("DBZee Online", "/"), ("News", "/news.html"), (f"v{ver}", path)),
              {"@context": "https://schema.org", "@type": "Article", "headline": clip(f"DBZee Online v{ver}: {title}", 110),
               "url": SITE + path, "about": {"@type": "VideoGame", "name": "DBZee Online", "url": SITE + "/"},
               "publisher": {"@type": "Organization", "name": "DBZee Online", "url": SITE + "/"}}]
        out = shell(path, ptitle, desc, body, "News", ld, extra_css=("/assets/css/hub.css",), og_type="article")
        (ROOT / "news" / f"v{ver}.html").write_text(out, encoding="utf-8", newline="\n")
        pages.append((path, "yearly", "0.4"))
    for old in (ROOT / "news").glob("v*.html"):
        if old.name not in keep:
            old.unlink()
    return pages, entries


# ── llms.txt, sitemap, robots ────────────────────────────────────────────
def build_llms(guide_texts, faq, news_entries, landing_texts=()):
    head = f"""# DBZee Online

> DBZee Online is a free, fan-made Dragon Ball Z online action RPG (a DBZ MMORPG and DBZ online fangame) in the
> spirit of Legacy of Goku. Top-down pixel art, real-time ki combat, transformations, guilds and guild wars
> for the seven Dragon Balls, in one shared online world. Plays in the browser on phones, tablets and PCs with
> no install, plus a Windows launcher. Not affiliated with Bird Studio, Shueisha, Toei Animation or any
> Dragon Ball publisher. Status: alpha, updated most weeks. Website: {SITE}/

## Main pages
- [Home]({SITE}/): what DBZee Online is
- [Play]({SITE}/play.html): play free in the browser or download the Windows launcher
- [Features]({SITE}/features.html): every system in the game
- [FAQ]({SITE}/faq.html): short answers (free? mobile? races? transformations? PvP?)
- [About]({SITE}/about.html): who it is for and the project status
- [News]({SITE}/news.html): patch notes for every version
{"".join(f"- [{t}]({SITE}{p}): {l}{chr(10)}" for t, p, l, _ in landing_texts)}
## Player guide
"""
    guide = "".join(f"- [{t}]({SITE}{p}): {l}\n" for t, p, l, _ in guide_texts)
    recent = "".join(f"- [v{n['version']}: {render_news.normalise(n['title'])}]({SITE}/news/v{n['version']}.html)\n"
                     for n in news_entries[:10])
    links = """
## Elsewhere
- itch.io: https://dbzee.itch.io/dbzee
- Game Jolt: https://gamejolt.com/games/dbzee/1126542
- IndieDB: https://www.indiedb.com/games/dbzee
- YouTube: https://www.youtube.com/@DBZEETHEGAME
- Discord: https://discord.gg/RCZk2zBAXm

## Optional
- [Full text for language models]({SITE}/llms-full.txt)
""".replace("{SITE}", SITE)
    (ROOT / "llms.txt").write_text(head + guide + "\n## Recent updates\n" + recent + links,
                                   encoding="utf-8", newline="\n")

    full = [head.split("## Main pages")[0].strip(), "", "## FAQ"]
    for q, a, _ in faq:
        full += [f"### {q}", a, ""]
    for t, p, l, txt in landing_texts:
        full += [f"## {t} ({SITE}{p})", txt, ""]
    full.append("## Player guide")
    for t, p, l, txt in guide_texts:
        full += [f"### {t} ({SITE}{p})", txt, ""]
    full.append("## Recent updates")
    for n in news_entries[:10]:
        full += [f"### v{n['version']}: {render_news.normalise(n['title'])} ({SITE}/news/v{n['version']}.html)",
                 plain(n["body_html"]), ""]
    (ROOT / "llms-full.txt").write_text("\n".join(full) + "\n", encoding="utf-8", newline="\n")


def build_sitemap(pages):
    fixed = [("/", "weekly", "1.0"), ("/play.html", "monthly", "0.9"), ("/features.html", "monthly", "0.8"),
             ("/about.html", "monthly", "0.6"), ("/news.html", "weekly", "0.7")]
    rows = "".join(
        f"  <url><loc>{SITE}{p}</loc><lastmod>{TODAY}</lastmod><changefreq>{c}</changefreq><priority>{pr}</priority></url>\n"
        for p, c, pr in fixed + pages)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + rows + "</urlset>\n", encoding="utf-8", newline="\n")


def main():
    build_home_explore()
    stamp_footer_topics()
    lpages, ltexts = build_landings()
    gpages, gtexts = build_guide()
    ipages = build_guide_index(gtexts)
    fpages, faq = build_faq()
    npages, entries = build_news()
    build_llms(gtexts, faq, entries, ltexts)
    build_sitemap(lpages + ipages + gpages + fpages + npages)
    print(f"landing {len(lpages)}, guide {len(gpages)}, faq 1, news {len(npages)}, "
          f"sitemap {5 + len(lpages + ipages + gpages + fpages + npages)} urls")


if __name__ == "__main__":
    main()
