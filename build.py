#!/usr/bin/env python3
"""Render index.html from data/site.json. Standard library only.

Usage: python3 build.py
"""
import json
import re
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
NEWS_SHOWN = 6        # remaining news items go behind "Earlier news"
LATEST_SHOWN = 2      # newest items repeated beside the About text
AUTHORS_SHOWN = 4     # longer author lists collapse behind "N more authors"


def rich(text):
    """Escape text, then turn **bold** into <strong> and [text](url) into links."""
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text))
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', html)


def live(items):
    return [i for i in items if not i.get("draft")]


def month_year(iso):
    y, m = iso.split("-")[:2]
    return f"{MONTHS[int(m) - 1]} {y}"


def link_list(links, cls="links"):
    items = [f'<a href="{escape(l["url"])}">{escape(l["label"])}</a>' for l in links if l.get("url")]
    if not items:
        return ""
    return f'<p class="{cls}">' + '<span aria-hidden="true"> · </span>'.join(items) + "</p>"


# 24×24 glyphs for the profile icon row, keyed by link label.
ICONS = {
    "Email": '<path d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 4-8 5-8-5V6l8 5 8-5v2z"/>',
    "Google Scholar": '<path d="M12 3 1 9l11 6 9-4.91V17h2V9L12 3zM5.18 12.18v4L12 20l6.82-3.82v-4L12 16l-6.82-3.82z"/>',
    "GitHub": '<path d="M12 .3a12 12 0 0 0-3.8 23.38c.6.11.82-.26.82-.58v-2.04c-3.34.73-4.04-1.61-4.04-1.61-.55-1.39-1.33-1.76-1.33-1.76-1.09-.74.08-.73.08-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.83 2.8 1.3 3.49 1 .11-.78.42-1.3.76-1.6-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.14-.3-.54-1.52.1-3.18 0 0 1.01-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.28-1.55 3.29-1.23 3.29-1.23.64 1.66.24 2.88.12 3.18a4.65 4.65 0 0 1 1.23 3.22c0 4.61-2.8 5.62-5.48 5.92.43.37.82 1.1.82 2.22v3.29c0 .32.21.7.82.58A12 12 0 0 0 12 .3"/>',
    "LinkedIn": '<path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45z"/>',
    "X": '<path d="M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.24 6.93 6.07-6.93zm-1.29 19.5h2.04L6.49 3.24H4.3l13.31 17.41z"/>',
    "CV": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z"/>',
}


def icon_links(links):
    items = [
        f'<li><a class="icon-link" href="{escape(l["url"])}" aria-label="{escape(l["label"])}" title="{escape(l["label"])}">'
        f'<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false">{ICONS[l["label"]]}</svg></a></li>'
        for l in links if l.get("url") and l["label"] in ICONS
    ]
    return f'<ul class="icon-links">{"".join(items)}</ul>' if items else ""


MARKS = "*†‡§"


def author(name):
    base = name.rstrip(MARKS)
    sup = f'<sup>{escape(name[len(base):])}</sup>' if len(base) < len(name) else ""
    shown = f'<span class="me">{escape(base)}</span>' if "Panescu" in base else escape(base)
    return shown + sup


def join_names(names):
    if len(names) == 1:
        return author(names[0])
    return ", ".join(author(n) for n in names[:-1]) + ", and " + author(names[-1])


def authors(names):
    if len(names) <= 10:
        return f'<div class="authors">{join_names(names)}</div>'
    me = next(i for i, n in enumerate(names) if "Panescu" in n)
    if me < AUTHORS_SHOWN:
        head = ", ".join(author(n) for n in names[:AUTHORS_SHOWN])
        hidden = len(names) - AUTHORS_SHOWN
    else:  # keep order: first few, an ellipsis, then Antonia
        head = ", ".join(author(n) for n in names[:3]) + ", …, " + author(names[me])
        hidden = len(names) - 4
    return (
        '<div class="authors">'
        f'<span class="authors-short">{head}, and '
        f'<button type="button" class="more-authors">{hidden} more authors</button></span>'
        f'<span class="authors-full" hidden>{join_names(names)}</span></div>'
    )


def marks_legend(marks):
    if not marks:
        return ""
    items = [f"{escape(sym)} {escape(text)}" for sym, text in marks.items()]
    return '<p class="marks">' + '<span aria-hidden="true"> · </span>'.join(items) + "</p>"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


def publication(p):
    pid = slug(p.get("short") or p["title"])
    figure = ""
    if p.get("image"):
        figure = (
            f'<img class="pub-thumb" src="{escape(p["image"])}" '
            f'alt="{escape(p.get("image_alt", "Figure from " + p["title"]))}" loading="lazy">'
        )
    summary = p.get("abstract") or p.get("description")
    buttons = []
    if summary:
        buttons.append(
            f'<button type="button" class="btn abs-btn" aria-expanded="false" '
            f'aria-controls="abs-{pid}">Abs</button>'
        )
    buttons += [f'<a class="btn" href="{escape(l["url"])}">{escape(l["label"])}</a>'
                for l in p.get("links", []) if l.get("url")]
    panel = f'<div class="abs-panel" id="abs-{pid}" hidden><p>{escape(summary)}</p></div>' if summary else ""
    return f"""
      <article class="pub" id="{pid}">
        <div class="pub-side">
          <span class="badge">{escape(p.get("badge") or p["kind"])}</span>
          {figure}
        </div>
        <div class="pub-body">
          <h3 class="pub-title">{escape(p["title"])}</h3>
          {authors(p["authors"])}
          {marks_legend(p.get("marks"))}
          <p class="venue">{escape(p["venue"])}</p>
          <div class="btns">{"".join(buttons)}</div>
          {panel}
        </div>
      </article>"""


def news_item(n):
    when = n.get("display_date") or month_year(n["date"])
    return f"""
        <li class="news-item">
          <time datetime="{escape(n["date"])}">{escape(when)}</time>
          <div>
            <p>{rich(n["text"])}</p>
            {link_list(n.get("links", []))}
          </div>
        </li>"""


def talk(t):
    buttons = "".join(f'<a class="btn" href="{escape(l["url"])}">{escape(l["label"])}</a>'
                      for l in t.get("links", []) if l.get("url"))
    return f"""
        <li class="news-item talk">
          <time datetime="{escape(t["date"])}">{escape(month_year(t["date"]))}</time>
          <div>
            <h3 class="pub-title">{escape(t["title"])}</h3>
            <p class="venue">{escape(t["event"])}</p>
            {f'<div class="btns">{buttons}</div>' if buttons else ""}
          </div>
        </li>"""


def logo(entry):
    if not entry.get("logo"):
        return ""
    return f'<img src="{escape(entry["logo"])}" alt="{escape(entry["where"])} logo" loading="lazy">'


def timeline(key, title, items):
    if not items:
        return ""
    rows = "".join(
        f'<li><span class="exp-when">{escape(e["when"])}</span>'
        f'<span class="exp-logo">{logo(e)}</span>'
        f'<div><p class="exp-what">{escape(e["what"])}</p>'
        f'<p class="exp-where">{escape(e["where"])}{(" — " + rich(e["detail"])) if e.get("detail") else ""}</p></div></li>'
        for e in items
    )
    return f"""
    <section id="{key}" class="section" aria-labelledby="{key}-h">
      <h2 id="{key}-h" class="section-title">{escape(title)}</h2>
      <ol class="exp-list">{rows}</ol>
    </section>"""


def build():
    data = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    prof = data["profile"]
    pubs = sorted(live(data["publications"]), key=lambda p: p["date"], reverse=True)
    featured = [p for p in pubs if p.get("featured")]
    scholar = next((l["url"] for l in prof["links"] if l["label"] == "Google Scholar" and l.get("url")), None)
    full_list = (
        f'<p class="full-list"><a href="{escape(scholar)}">Complete publications list</a></p>'
        if scholar else ""
    )
    news = sorted(live(data["news"]), key=lambda n: n["date"], reverse=True)
    talks = sorted(live(data.get("talks", [])), key=lambda t: t["date"], reverse=True)
    experience = live(data.get("experience", []))
    education = live(data.get("education", []))
    awards = live(data.get("awards", []))

    about = "\n".join(f"<p>{rich(p)}</p>" for p in prof["about"])
    portrait = ""
    if prof.get("portrait"):
        portrait = (
            f'<figure class="portrait"><img src="{escape(prof["portrait"])}" '
            f'alt="{escape(prof["portrait_alt"])}" width="640" height="800"></figure>'
        )
    og_image = (
        f'<meta property="og:image" content="{escape(prof["url"].rstrip("/") + prof["portrait"])}">'
        if prof.get("portrait") else ""
    )
    # schema.org profile so search engines can tie the page to the same person's other profiles.
    person = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": prof["name"],
        "url": prof["url"],
        "jobTitle": "PhD student",
        "affiliation": {"@type": "CollegeOrUniversity", "name": "Yale University"},
        "sameAs": [l["url"] for l in prof["links"]
                   if l.get("url") and l["url"].startswith("https://") and l["label"] != "CV"],
    }
    if prof.get("portrait"):
        person["image"] = prof["url"].rstrip("/") + prof["portrait"]
    json_ld = json.dumps(person, ensure_ascii=False).replace("</", "<\\/")
    latest = "".join(
        f'<li><time datetime="{escape(n["date"])}">{escape(n.get("display_date") or month_year(n["date"]))}</time>'
        f'<span>{rich(n["text"])}</span></li>'
        for n in news[:LATEST_SHOWN]
    )
    themes = "".join(
        f'<li><span class="theme-num">{i:02d}</span><h3>{escape(t["title"])}</h3><p>{escape(t["text"])}</p></li>'
        for i, t in enumerate(data.get("themes", []), 1)
    )
    news_main = "".join(news_item(n) for n in news[:NEWS_SHOWN])
    news_rest = "".join(news_item(n) for n in news[NEWS_SHOWN:])
    earlier = (
        f'<details class="earlier"><summary>Earlier news</summary><ol class="news-list">{news_rest}</ol></details>'
        if news_rest else ""
    )
    talks_section = (
        f"""<section id="talks" class="section" aria-labelledby="talks-h">
      <h2 id="talks-h" class="section-title">Invited Talks</h2>
      <ol class="news-list">{"".join(talk(t) for t in talks)}</ol>
    </section>
""" if talks else ""
    )
    sections = (("experience", "Experience", experience), ("education", "Education", education), ("awards", "Awards", awards))
    exp_section = "".join(timeline(*sec) for sec in sections)
    nav_exp = "".join(
        f'<li><a href="#{key}">{label}</a></li>'
        for key, label, items in sections
        if items
    )

    html = f"""<!doctype html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(prof["title"])}</title>
  <meta name="description" content="{escape(prof["description"])}">
  <link rel="canonical" href="{escape(prof["url"])}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(prof["title"])}">
  <meta property="og:description" content="{escape(prof["description"])}">
  <meta property="og:url" content="{escape(prof["url"])}">
  {og_image}
  <meta name="twitter:card" content="summary">
  <script type="application/ld+json">{json_ld}</script>
  <meta name="theme-color" content="#ffffff">
  <link rel="icon" href="/assets/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
  <link rel="icon" type="image/png" sizes="16x16" href="/assets/favicon-16.png">
  <link rel="icon" type="image/png" sizes="192x192" href="/assets/favicon-192.png">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <link rel="preload" href="/assets/fonts/bodoni-moda.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="/assets/fonts/jost.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/assets/css/site.css">
  <script src="/assets/js/site.js" defer></script>
  <noscript><style>.abs-panel[hidden], .authors-full[hidden] {{ display: inline; }} .abs-panel[hidden] {{ display: block; }} .abs-btn, .authors-short {{ display: none; }}</style></noscript>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="topbar">
    <div class="wrap topbar-inner">
      <a class="wordmark" href="/" aria-label="{escape(prof["name"])}, home">
        <img src="/assets/favicon-48.png" alt="" width="22" height="22">
        <span>{escape(prof["name"])}</span>
      </a>
      <nav aria-label="Sections">
        <ul>
          <li><a href="#about">About</a></li>
          <li><a href="#research">Research</a></li>
          {'<li><a href="#talks">Talks</a></li>' if talks else ""}
          <li><a href="#news">News</a></li>
          {nav_exp}
        </ul>
      </nav>
    </div>
  </header>

  <main id="main" class="wrap">
    <section id="about" class="intro" aria-labelledby="name-h">
      <div class="intro-head">
        <h1 id="name-h" class="name">{escape(prof["name"])}</h1>
        <p class="affiliation">{escape(prof["affiliation"])}</p>
      </div>
      <div class="identity">
        {portrait}
        {icon_links(prof["links"])}
      </div>
      <div class="bio">{about}</div>
      <aside class="latest" aria-label="Latest news">
        <p class="eyebrow">Latest</p>
        <ul>{latest}</ul>
        <a class="more" href="#news">All news</a>
      </aside>
    </section>

    <section id="research" class="section" aria-labelledby="research-h">
      <h2 id="research-h" class="section-title">Research</h2>
      <p class="lede">How can machine learning move biology from prediction towards understanding, design and control?</p>
      <ol class="themes">{themes}</ol>

      <h3 class="sub-title">Selected work</h3>
      <div class="pub-list">{"".join(publication(p) for p in featured)}</div>
      {full_list}
    </section>

    {talks_section}
    <section id="news" class="section" aria-labelledby="news-h">
      <h2 id="news-h" class="section-title">News</h2>
      <ol class="news-list">{news_main}</ol>
      {earlier}
    </section>
    {exp_section}
  </main>

  <footer class="footer">
    <div class="wrap footer-inner">
      <p>&copy; {date.today().year} {escape(prof["name"])}</p>
      {link_list(prof["links"], "footer-links")}
    </div>
  </footer>
</body>
</html>
"""
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{escape(prof["url"])}</loc><lastmod>{date.today().isoformat()}</lastmod></url>\n'
        '</urlset>\n',
        encoding="utf-8",
    )
    print(f"Wrote index.html — {len(pubs)} publications, {len(news)} news items")


if __name__ == "__main__":
    build()
