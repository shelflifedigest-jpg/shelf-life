#!/usr/bin/env python3
"""Rebuild everything search engines and email readers see, from edition.json.
Run from the repo folder: python3 build_feed.py
Writes: feed.xml (RSS for follow.it), brief/<date>/index.html (one static page per day),
<genre>/index.html (genre hubs), sitemap.xml, robots.txt, and the recent-briefs block in index.html."""
import json, datetime, html, os, re
from email.utils import format_datetime
from xml.sax.saxutils import escape

SITE = "https://theshelfbrief.com/"
GENRES = [("romance", "Romance & romantasy", "Romance and romantasy book news"),
          ("mystery", "Mystery & thriller", "Mystery and thriller book news"),
          ("historical", "Historical fiction", "Historical fiction book news"),
          ("fantasy", "Fantasy & sci-fi", "Fantasy and sci-fi book news"),
          ("bookclub", "Book club & literary", "Book club and literary fiction news"),
          ("industry", "Publishing business", "Publishing industry news")]
GNAME = {g: n for g, n, _ in GENRES}


def e(s):
    return html.escape(str(s or ""), quote=True)


def safe_url(u):
    u = str(u or "")
    return u if u.startswith("https://") else ""


def nice_date(ds):
    d = datetime.date.fromisoformat(ds)
    return d.strftime("%A, %B ") + str(d.day) + d.strftime(", %Y")


def short_date(ds):
    d = datetime.date.fromisoformat(ds)
    return d.strftime("%b ") + str(d.day)


# ---------------- email / RSS body ----------------
def body(ed):
    out = []
    if ed.get("gist"):
        out.append(f"<p><strong>{e(ed['gist'])}</strong></p>")
    stories = ed.get("stories") or []
    for gid, gname, _ in GENRES:
        items = [s for s in stories if s.get("genre") == gid]
        if not items:
            continue
        out.append(f"<h3>{e(gname)}</h3><ul>")
        for s in items:
            u = safe_url(s.get("url"))
            head = f'<a href="{e(u)}">{e(s.get("headline"))}</a>' if u else e(s.get("headline"))
            out.append(f"<li>{head}<br>{e(s.get('summary'))}</li>")
        out.append("</ul>")
    rel = ed.get("releases") or []
    if rel:
        out.append("<h3>Out this week</h3><ul>")
        for r in rel:
            out.append(f"<li><em>{e(r.get('title'))}</em> by {e(r.get('author'))}. {e(r.get('note'))}</li>")
        out.append("</ul>")
    rn = ed.get("readNext") or []
    if rn:
        out.append("<h3>Read next</h3><ul>")
        for r in rn:
            out.append(f"<li>Loved <em>{e(r.get('because'))}</em>? Try <em>{e(r.get('title'))}</em> by {e(r.get('author'))}. {e(r.get('why'))}</li>")
        out.append("</ul>")
    w = ed.get("writers") or {}
    if w.get("prompt"):
        out.append(f"<h3>Writing prompt</h3><p>{e(w['prompt'])}</p>")
    pods = ed.get("podcasts") or []
    if pods:
        out.append("<h3>From the podcasts</h3><ul>")
        for p in pods:
            u = safe_url(p.get("url"))
            name = f"{e(p.get('show'))}: {e(p.get('episode'))}"
            out.append(f'<li><a href="{e(u)}">{name}</a></li>' if u else f"<li>{name}</li>")
        out.append("</ul>")
    out.append(f'<p><a href="{SITE}brief/{e(ed.get("date"))}/">Read the full brief on The Shelf Brief</a></p>')
    return "".join(out)


def build_feed(site, eds):
    now = datetime.datetime.now(datetime.timezone.utc)
    items = []
    for ed in eds[:20]:
        try:
            dt = datetime.datetime.strptime(ed["date"], "%Y-%m-%d").replace(hour=10, minute=30, tzinfo=datetime.timezone.utc)
        except Exception:
            continue
        title = ("The Shelf Brief weekly: " if ed.get("type") == "weekly" else "The Shelf Brief: ") + dt.strftime("%A, %b ") + str(dt.day)
        link = f"{SITE}brief/{ed['date']}/"
        items.append("<item>"
                     f"<title>{escape(title)}</title><link>{escape(link)}</link>"
                     f'<guid isPermaLink="false">shelf-life-{escape(ed["date"])}</guid>'
                     f"<pubDate>{format_datetime(dt)}</pubDate>"
                     f"<description>{escape(body(ed))}</description></item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
           f"<title>{escape(site.get('name') or 'The Shelf Brief')}</title><link>{SITE}</link>"
           f'<atom:link href="{SITE}feed.xml" rel="self" type="application/rss+xml"/>'
           f"<description>{escape(site.get('tagline') or 'The daily book brief for readers and writers')}</description>"
           f"<language>en-us</language><lastBuildDate>{format_datetime(now)}</lastBuildDate>"
           + "".join(items) + "</channel></rss>\n")
    open("feed.xml", "w", encoding="utf-8").write(xml)
    return len(items)


# ---------------- static pages ----------------
CSS = """:root{--ink:#111;--soft:#555;--line:#ddd;--red:#e0281e;--bg:#fff;--tint:#fbf1ef}
@media (prefers-color-scheme:dark){:root{--ink:#f2ede6;--soft:#b9b1a8;--line:#333;--red:#ff4a3d;--bg:#141414;--tint:#2a1a18}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.6 "Newsreader",Georgia,serif}
a{color:inherit}header{background:#111;color:#f5f0e8;padding:18px 20px;border-top:6px solid #ff4a3d}
header a{text-decoration:none;font:800 28px "Archivo",Arial,sans-serif;color:#f5f0e8}header p{margin:2px 0 0;color:#bdb5ab;font:15px "Archivo",Arial,sans-serif}
nav{display:flex;gap:16px;flex-wrap:wrap;padding:10px 20px;border-bottom:1px solid var(--line);font:600 15px "Archivo",Arial,sans-serif}
nav a{text-decoration:none;min-height:32px;display:inline-flex;align-items:center}
main{max-width:760px;margin:0 auto;padding:24px 20px 48px}h1{font:800 34px/1.15 "Archivo",Arial,sans-serif;margin:0 0 6px}
h2{font:800 22px "Archivo",Arial,sans-serif;margin:34px 0 8px;padding-top:10px;border-top:3px solid var(--ink)}
h3{font:700 20px/1.3 "Archivo",Arial,sans-serif;margin:18px 0 4px}.meta{color:var(--soft);font:15px "Archivo",Arial,sans-serif}
.gist{font-size:21px;font-weight:600}.why{color:var(--soft)}.src{font:14px "Archivo",Arial,sans-serif}
.cta{display:inline-flex;align-items:center;min-height:44px;padding:0 20px;border-radius:999px;background:var(--red);color:#fff;text-decoration:none;font:800 16px "Archivo",Arial,sans-serif;margin-top:8px}
ul{padding-left:20px}li{margin:6px 0}footer{border-top:1px solid var(--line);padding:20px;color:var(--soft);font:14px "Archivo",Arial,sans-serif;text-align:center}"""


def head(title, desc, canonical, extra_ld=None):
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "The Shelf Brief", "url": SITE}]
    if extra_ld:
        ld.append(extra_ld)
    ld_txt = json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}"><link rel="alternate" type="application/rss+xml" title="The Shelf Brief" href="{SITE}feed.xml">
<meta property="og:type" content="article"><meta property="og:site_name" content="The Shelf Brief"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{SITE}og.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{SITE}og.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;800&family=Newsreader:opsz,wght@6..72,400;6..72,600&display=swap" rel="stylesheet">
<style>{CSS}</style>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-9K6CG5FJ09"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','G-9K6CG5FJ09');</script>
<script type="application/ld+json">{ld_txt}</script></head><body>
<header><a href="{SITE}">The Shelf Brief</a><p>The daily book brief for readers and writers</p></header>
<nav><a href="{SITE}">Today</a>{''.join(f'<a href="{SITE}{g}/">{e(n.split(" &")[0])}</a>' for g, n, _ in GENRES[:5])}<a href="{SITE}#writers">For writers</a></nav>
<main>"""


FOOT = f"""</main><footer>The Shelf Brief is an independent daily digest of public book news. Summaries are original; facts and quotes belong to the linked sources. <a href="{SITE}#about">About</a> · <a href="{SITE}feed.xml">RSS</a> · <a href="{SITE}unsubscribe/">Unsubscribe</a></footer></body></html>
"""


def story_html(s, level="h3"):
    u = safe_url(s.get("url"))
    out = [f"<{level}>{e(s.get('headline'))}</{level}>"]
    if s.get("cat"):
        out.append(f'<div class="meta">{e(s.get("cat"))}</div>')
    out.append(f"<p>{e(s.get('summary'))}</p>")
    if s.get("why"):
        out.append(f'<p class="why">{e(s.get("why"))}</p>')
    if u:
        out.append(f'<p class="src">Source: <a href="{e(u)}" rel="noopener">{e(s.get("source") or "original report")}</a></p>')
    return "".join(out)


def brief_page(ed, prev_ed, next_ed):
    ds = ed["date"]
    stories = ed.get("stories") or []
    heads = [s.get("headline", "") for s in stories[:3]]
    title = f"Book news for {short_date(ds)}, {ds[:4]}: " + "; ".join(heads)
    title = title if len(title) <= 95 else title[:92].rsplit(" ", 1)[0] + "..."
    desc = ed.get("gist") or "Today's book news by genre."
    desc = desc if len(desc) <= 158 else desc[:155].rsplit(" ", 1)[0] + "..."
    canon = f"{SITE}brief/{ds}/"
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": title[:110], "description": desc,
          "datePublished": ds, "dateModified": ds, "url": canon, "image": f"{SITE}og.png",
          "publisher": {"@type": "Organization", "name": "The Shelf Brief", "url": SITE},
          "author": {"@type": "Organization", "name": "The Shelf Brief"},
          "about": [s.get("headline", "") for s in stories][:8]}
    out = [head(title, desc, canon, ld)]
    out.append(f'<div class="meta">{"Weekly edition" if ed.get("type") == "weekly" else "Daily brief"} · {nice_date(ds)}</div>')
    out.append(f"<h1>Book news for {e(nice_date(ds))}</h1>")
    if ed.get("gist"):
        out.append(f'<p class="gist">{e(ed["gist"])}</p>')
    for gid, gname, _ in GENRES:
        items = [s for s in stories if s.get("genre") == gid]
        if not items:
            continue
        out.append(f'<h2><a href="{SITE}{gid}/" style="text-decoration:none">{e(gname)}</a></h2>')
        out.extend(story_html(s) for s in items)
    rel = ed.get("releases") or []
    if rel:
        out.append("<h2>Out this week</h2><ul>")
        for r in rel:
            u = safe_url(r.get("url"))
            t = f'<a href="{e(u)}" rel="noopener"><em>{e(r.get("title"))}</em></a>' if u else f"<em>{e(r.get('title'))}</em>"
            out.append(f"<li>{t} by {e(r.get('author'))} ({e(GNAME.get(r.get('genre'), ''))}). {e(r.get('note'))}</li>")
        out.append("</ul>")
    rn = ed.get("readNext") or []
    if rn:
        out.append("<h2>Read next</h2><ul>")
        for r in rn:
            out.append(f"<li>Loved <em>{e(r.get('because'))}</em>? Try <em>{e(r.get('title'))}</em> by {e(r.get('author'))}. {e(r.get('why'))}</li>")
        out.append("</ul>")
    w = ed.get("writers") or {}
    if w.get("craft") or w.get("prompt"):
        out.append("<h2>For writers</h2>")
        c = w.get("craft") or {}
        if c.get("title"):
            u = safe_url(c.get("url"))
            out.append(f"<h3>{e(c.get('title'))}</h3><div class=\"meta\">From {e(c.get('author'))}, {e(c.get('source'))}</div><ul>")
            out.extend(f"<li>{e(p)}</li>" for p in (c.get("points") or []))
            out.append("</ul>")
            if u:
                out.append(f'<p class="src"><a href="{e(u)}" rel="noopener">Read the original</a></p>')
        if w.get("prompt"):
            out.append(f"<h3>Writing prompt</h3><p>{e(w['prompt'])}</p>")
    pods = ed.get("podcasts") or []
    if pods:
        out.append("<h2>From the podcasts</h2>")
        for p in pods:
            u = safe_url(p.get("url"))
            out.append(f"<h3>{e(p.get('show'))}: {e(p.get('episode'))}</h3><p>{e(p.get('summary'))}</p>")
            if u:
                out.append(f'<p class="src"><a href="{e(u)}" rel="noopener">Listen</a></p>')
    out.append(f'<p><a class="cta" href="{SITE}#{e(ds)}">Open the full The Shelf Brief site</a></p>')
    nav = []
    if next_ed:
        nav.append(f'<a href="{SITE}brief/{next_ed["date"]}/">← {e(short_date(next_ed["date"]))}</a>')
    if prev_ed:
        nav.append(f'<a href="{SITE}brief/{prev_ed["date"]}/">{e(short_date(prev_ed["date"]))} →</a>')
    if nav:
        out.append('<p class="meta">' + " · ".join(nav) + "</p>")
    out.append(FOOT)
    return "".join(out)


def genre_page(gid, gname, gdesc, eds):
    canon = f"{SITE}{gid}/"
    title = f"{gname} book news: the latest, updated every weekday | The Shelf Brief"
    rows = [(ed["date"], s) for ed in eds for s in (ed.get("stories") or []) if s.get("genre") == gid][:40]
    desc = f"{gdesc}: bestsellers, series news, screen adaptations and awards, summarized every weekday morning."
    out = [head(title, desc, canon, {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": canon, "description": desc})]
    out.append(f"<h1>{e(gname)} book news</h1><p class=\"meta\">{e(desc)}</p>")
    if not rows:
        out.append("<p>No stories yet. Check back tomorrow.</p>")
    last = None
    for ds, s in rows:
        if ds != last:
            out.append(f'<h2><a href="{SITE}brief/{ds}/" style="text-decoration:none">{e(nice_date(ds))}</a></h2>')
            last = ds
        out.append(story_html(s))
    out.append(f'<p><a class="cta" href="{SITE}#{gid}">Open {e(gname)} on The Shelf Brief</a></p>')
    out.append(FOOT)
    return "".join(out)


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def main():
    d = json.load(open("edition.json", encoding="utf-8"))
    site = d.get("site") or {}
    eds = [ed for ed in (d.get("editions") or []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(ed.get("date", "")))]
    n = build_feed(site, eds)
    for i, ed in enumerate(eds):
        write(f"brief/{ed['date']}/index.html", brief_page(ed, eds[i + 1] if i + 1 < len(eds) else None, eds[i - 1] if i > 0 else None))
    for gid, gname, gdesc in GENRES:
        write(f"{gid}/index.html", genre_page(gid, gname, gdesc, eds))
    today = eds[0]["date"] if eds else datetime.date.today().isoformat()
    urls = [(SITE, today, "daily", "1.0")] + [(f"{SITE}{g}/", today, "daily", "0.8") for g, _, _ in GENRES] + \
           [(f"{SITE}brief/{ed['date']}/", ed["date"], "never", "0.6") for ed in eds]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{escape(u)}</loc><lastmod>{lm}</lastmod><changefreq>{cf}</changefreq><priority>{p}</priority></url>" for u, lm, cf, p in urls]
    sm.append("</urlset>\n")
    write("sitemap.xml", "\n".join(sm))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    # recent briefs block in index.html (static links search engines can follow)
    if os.path.exists("index.html"):
        ih = open("index.html", encoding="utf-8").read()
        links = "".join(f'<li><a href="brief/{ed["date"]}/">Book news for {e(nice_date(ed["date"]))}</a></li>' for ed in eds[:14])
        genres = " · ".join(f'<a href="{g}/">{e(n)}</a>' for g, n, _ in GENRES[:5])
        block = f'<!--BRIEFS--><section class="static-briefs" aria-label="Recent briefs"><h2>Recent briefs</h2><ul>{links}</ul><p>By genre: {genres}</p></section><!--/BRIEFS-->'
        if "<!--BRIEFS-->" in ih:
            ih = re.sub(r"<!--BRIEFS-->.*?<!--/BRIEFS-->", lambda m: block, ih, flags=re.S)
            open("index.html", "w", encoding="utf-8").write(ih)
    print(f"feed.xml: {n} items; {len(eds)} brief pages; {len(GENRES)} genre pages; sitemap {len(urls)} urls")


if __name__ == "__main__":
    main()
