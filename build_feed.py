#!/usr/bin/env python3
"""Build feed.xml (RSS 2.0) from edition.json. Run from the repo folder: python3 build_feed.py"""
import json, datetime, html
from email.utils import format_datetime
from xml.sax.saxutils import escape

SITE = "https://shelflifedigest-jpg.github.io/shelf-life/"
GENRES = [("romance", "Romance & romantasy"), ("mystery", "Mystery & thriller"),
          ("historical", "Historical fiction"), ("fantasy", "Fantasy & sci-fi"),
          ("bookclub", "Book club & literary"), ("industry", "Publishing business")]

def e(s):
    return html.escape(str(s or ""), quote=True)

def safe_url(u):
    u = str(u or "")
    return u if u.startswith("https://") else ""

def body(ed):
    out = []
    if ed.get("gist"):
        out.append(f"<p><strong>{e(ed['gist'])}</strong></p>")
    stories = ed.get("stories") or []
    for gid, gname in GENRES:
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
            out.append(f'<li>{"<a href=%s>%s</a>" % (chr(34) + e(u) + chr(34), name) if u else name}</li>')
        out.append("</ul>")
    out.append(f'<p><a href="{SITE}#{e(ed.get("date"))}">Read the full brief on Shelf Life</a></p>')
    return "".join(out)

def main():
    d = json.load(open("edition.json", encoding="utf-8"))
    site = d.get("site") or {}
    eds = (d.get("editions") or [])[:20]
    now = datetime.datetime.now(datetime.timezone.utc)
    items = []
    for ed in eds:
        try:
            dt = datetime.datetime.strptime(ed["date"], "%Y-%m-%d").replace(hour=10, minute=30, tzinfo=datetime.timezone.utc)
        except Exception:
            continue
        label = dt.strftime("%A, %b ") + str(dt.day)
        title = ("Shelf Life weekly: " if ed.get("type") == "weekly" else "Shelf Life: ") + label
        link = f"{SITE}#{ed['date']}"
        items.append(
            "<item>"
            f"<title>{escape(title)}</title>"
            f"<link>{escape(link)}</link>"
            f'<guid isPermaLink="false">shelf-life-{escape(ed["date"])}</guid>'
            f"<pubDate>{format_datetime(dt)}</pubDate>"
            f"<description>{escape(body(ed))}</description>"
            "</item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
           f"<title>{escape(site.get('name') or 'Shelf Life')}</title>"
           f"<link>{SITE}</link>"
           f'<atom:link href="{SITE}feed.xml" rel="self" type="application/rss+xml"/>'
           f"<description>{escape(site.get('tagline') or 'The daily book brief for readers and writers')}</description>"
           "<language>en-us</language>"
           f"<lastBuildDate>{format_datetime(now)}</lastBuildDate>"
           + "".join(items) + "</channel></rss>\n")
    open("feed.xml", "w", encoding="utf-8").write(xml)
    print(f"feed.xml: {len(items)} items")

if __name__ == "__main__":
    main()
