#!/usr/bin/env python3
"""Build GuidoASanchez.com.

    python3 build.py            -> dist/     the real site (one folder per page)
    python3 build.py --preview  -> preview/  all four pages in one file, for review

No dependencies beyond Python 3. Content lives in src/pages/*.html and content/*.json.
"""
import datetime
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PAGES = [  # (key, source file, output folder on the real site)
    ("home", "home.html", ""),
    ("books", "books.html", "books"),
    ("queer-mythology", "queer-mythology.html", "queermythology"),
    ("events", "events.html", "events"),
]
# Only used by --preview, where PDFs cannot be bundled: point at the copies on the current live site.
LIVE_PDFS = {
    "tuer-shen-lesson-plan-elementary.pdf": "Tuer-Shen-Lesson-Plan-Grade-Elementary.pdf",
    "athena-comparing-myths-lesson-plan.pdf": "Athena-Comparing-Myths-Lesson-Plan-Queer-Mythology.pdf",
    "rewriting-myths-lesson-plan.pdf": "Rewriting-Myths-Lesson-Plan-Queer-Mythology.pdf",
    "queer-myths-in-world-cultures-lesson-plan.pdf": "Queer-Myths-in-World-CulturesLesson-Plan-Queer-Mythology.pdf",
}
MONTHS = "January February March April May June July August September October November December".split()


def read(path):
    return Path(path).read_text(encoding="utf-8")


def fmt_date(ev):
    d = datetime.date.fromisoformat(ev["date"])
    if ev.get("end"):
        e = datetime.date.fromisoformat(ev["end"])
        if (d.year, d.month) == (e.year, e.month):
            return f"{MONTHS[d.month - 1]} {d.day}–{e.day}, {d.year}"
        return f"{MONTHS[d.month - 1]} {d.day} – {MONTHS[e.month - 1]} {e.day}, {e.year}"
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def render_events(events, empty_html):
    if not events:
        return empty_html
    rows = []
    for ev in events:
        title = html.escape(ev["title"])
        if ev.get("url"):
            title = f'<a href="{html.escape(ev["url"])}">{title}</a>'
        extra = f' <span class="where">{html.escape(ev["time"])}</span>' if ev.get("time") else ""
        rows.append(
            f'      <li><time datetime="{ev["date"]}">{fmt_date(ev)}</time>'
            f'<div><span class="what">{title}</span>'
            f'<span class="where">{html.escape(ev["place"])}</span>{extra}</div></li>'
        )
    return '    <ul class="dates">\n' + "\n".join(rows) + "\n    </ul>"


def render_acclaim(items):
    rows = [
        f'      <li><blockquote><p>“{q["quote"]}”</p><footer>{q["by"]}</footer></blockquote></li>'
        for q in items
    ]
    return '    <ul class="acclaim">\n' + "\n".join(rows) + "\n    </ul>"


def split_front(text):
    m = re.match(r"\s*<!--(.*?)-->\s*", text, re.S)
    meta = dict(
        (k.strip(), v.strip())
        for k, v in (line.split(":", 1) for line in m.group(1).strip().splitlines())
    )
    return meta, text[m.end():]


def fill(text, link, asset, pdf):
    text = re.sub(r"\{\{L:([a-z-]+)\}\}", lambda m: link(m.group(1)), text)
    text = re.sub(r"\{\{PDF:([^}]+)\}\}", lambda m: pdf(m.group(1)), text)
    return text.replace("{{A}}", asset)


def load_pages():
    events = json.loads(read(ROOT / "content" / "events.json"))
    today = datetime.date.today().isoformat()
    upcoming = sorted((e for e in events["upcoming"] if e.get("end", e["date"]) >= today), key=lambda e: e["date"])
    lapsed = [e for e in events["upcoming"] if e.get("end", e["date"]) < today]
    past = sorted(events["past"] + lapsed, key=lambda e: e["date"], reverse=True)
    empty = (
        '    <p class="empty">Nothing on the public calendar right now. To set something up, email '
        '<a href="mailto:guido@guidoasanchez.com">guido@guidoasanchez.com</a>.</p>'
    )
    subs = {
        "{{EVENTS_UPCOMING}}": render_events(upcoming, empty),
        "{{EVENTS_PAST}}": render_events(past, ""),
        "{{ACCLAIM}}": render_acclaim(json.loads(read(ROOT / "content" / "acclaim.json"))),
    }
    out = []
    for key, fname, folder in PAGES:
        meta, body = split_front(read(SRC / "pages" / fname))
        for k, v in subs.items():
            body = body.replace(k, v)
        out.append((key, folder, meta, body))
    return out


def copy_assets(dest, with_pdfs):
    shutil.copytree(ROOT / "static" / "assets", dest, ignore=None if with_pdfs else shutil.ignore_patterns("lessons", "*.txt"))
    shutil.copy(SRC / "styles.css", dest / "styles.css")


def build_site():
    dist = ROOT / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    dist.mkdir()
    copy_assets(dist / "assets", with_pdfs=True)
    if (ROOT / "static" / "files").exists():  # standalone downloads, served at /files/
        shutil.copytree(ROOT / "static" / "files", dist / "files")
    folders = {key: folder for key, _, folder in PAGES}
    link = lambda k: "/" + (folders[k] + "/" if folders[k] else "")
    pdf = lambda n: "/assets/lessons/" + n
    base, header, footer = read(SRC / "base.html"), read(SRC / "header.html"), read(SRC / "footer.html")
    footer = footer.replace("{{YEAR}}", str(datetime.date.today().year))
    for key, folder, meta, body in load_pages():
        head = header.replace(f'data-nav="{key}"', f'data-nav="{key}" aria-current="page"')
        page = (
            base.replace("{{TITLE}}", html.escape(meta["title"]))
            .replace("{{DESCRIPTION}}", html.escape(meta["description"], quote=True))
            .replace("{{PATH}}", meta["path"])
            .replace("{{HEADER}}", head)
            .replace("{{FOOTER}}", footer)
            .replace("{{BODY}}", body)
        )
        page = fill(page, link, "/assets/", pdf)
        target = dist / folder / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
    meta, body = split_front(read(SRC / "pages" / "404.html"))
    page = (
        base.replace("{{TITLE}}", html.escape(meta["title"]))
        .replace("{{DESCRIPTION}}", html.escape(meta["description"], quote=True))
        .replace('<link rel="canonical" href="https://www.guidoasanchez.com{{PATH}}">', '<meta name="robots" content="noindex">')
        .replace("{{PATH}}", meta["path"])
        .replace("{{HEADER}}", header)
        .replace("{{FOOTER}}", footer)
        .replace("{{BODY}}", body)
    )
    (dist / "404.html").write_text(fill(page, link, "/assets/", pdf), encoding="utf-8")
    print("built", dist)


PREVIEW_SCRIPT = """<script>
(function () {
  var names = ['home', 'books', 'queer-mythology', 'events'];
  function show() {
    var want = location.hash.replace('#', '');
    if (names.indexOf(want) < 0) { if (want) return; want = 'home'; }
    names.forEach(function (n) { document.getElementById('view-' + n).hidden = n !== want; });
    document.querySelectorAll('[data-nav]').forEach(function (a) {
      if (a.getAttribute('data-nav') === want) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', show);
  show();
})();
</script>"""


def build_preview():
    out = ROOT / "preview"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    copy_assets(out / "assets", with_pdfs=False)
    link = lambda k: "#" + k
    pdf = lambda n: "https://www.guidoasanchez.com/wp-content/uploads/2025/01/" + LIVE_PDFS[n]
    header, footer = read(SRC / "header.html"), read(SRC / "footer.html")
    footer = footer.replace("{{YEAR}}", str(datetime.date.today().year))
    views = "\n".join(
        f'<div id="view-{key}">\n{body}\n</div>' for key, _, _, body in load_pages()
    ).replace(' id="main"', "")
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GuidoASanchez.com rebuild preview</title>
<meta name="claude:search" content="Preview of a rebuilt author website with four views: a home page, a books page, a page about one book with reviews and lesson plans, and an events page. Use the menu at the top to move between views. Teal, red and gold with large display lettering and arch-framed photos.">
<link rel="stylesheet" href="assets/styles.css">
</head>
<body>
{header}
<main id="main">
{views}
</main>
{footer}
{PREVIEW_SCRIPT}
</body>
</html>
"""
    (out / "index.html").write_text(fill(doc, link, "assets/", pdf), encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    build_preview() if "--preview" in sys.argv else build_site()
