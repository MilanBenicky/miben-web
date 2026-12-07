#!/usr/bin/env python3
"""Generates the static site of MiBeN s. r. o. from _src/en/ (site.json plus one HTML fragment per page).

Structure of the output:
  index.html                    the company page (about, projects, contact)
  <project>/<page>.html         the pages of one project (site.json: "projects"); one folder per project
  <old>.html                    small redirect pages for the addresses that existed before the projects got their own folders
A new project is a new entry in site.json and a folder _src/en/<slug>/ with one fragment per page; nothing else changes.

Placeholders in the fragments: {{support_email}}, {{root}} (relative path to the site root, for links to /data and similar),
{{projects}} (the project cards of the company page). English only; the other languages are in git history. Run: python build.py
"""
import hashlib
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).parent
SRC = ROOT / "_src" / "en"
BASE = "https://miben.sk/"

LAYOUT = """<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{canonical}">
<link rel="stylesheet" href="{root}style.css?v={cssv}">
</head>
<body>
<header class="site">
  <div class="wrap bar">
    <a class="brand" href="{root}index.html">MiBeN</a>
    <nav aria-label="Main">
{nav}
    </nav>
  </div>
</header>
{subnav}<main class="wrap">
{body}</main>
<footer class="site">
  <div class="wrap">
    <p class="company">{name}</p>
    <p>{address}</p>
    <p>{ico}: 55611541 · {dic}: 2122061480 · {icdph}: SK2122061480 · {duns}: 983942274</p>
    <p>{managing}</p>
    <p>{phone}</p>
    <p>{register}</p>
  </div>
</footer>
</body>
</html>
"""

SUBNAV = """<div class="subnav">
  <div class="wrap bar">
    <a class="project-name" href="index.html">{name}</a>
    <nav aria-label="{name}">
{links}
    </nav>
  </div>
</div>
"""

REDIRECT = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>This page has moved</title>
<link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={relative}">
<meta name="robots" content="noindex">
</head>
<body>
<p>This page has moved to <a href="{relative}">{target}</a>.</p>
</body>
</html>
"""


def esc(text):
    return html.escape(text, quote=True)


def fill(fragment, root, site, projects_html=""):
    return (fragment.replace("{{support_email}}", esc(site["support_email"]))
            .replace("{{root}}", root).replace("{{projects}}", projects_html))


def main_nav(site, root, current):
    items = [("home", root + "index.html"), ("projects", root + "index.html#projects"), ("contact", root + "index.html#contact")]
    return "\n".join('      <a href="{}"{}>{}</a>'.format(href, ' aria-current="page"' if key == current else "", esc(site["nav"][key]))
                     for key, href in items)


def project_cards(site):
    cards = []
    for p in site["projects"]:
        badges = '<div class="badges">{}</div>'.format(
            "".join('<span class="badge">{}</span>'.format(esc(b)) for b in p["badges"]))
        cards.append(
            '      <a class="project" href="{slug}/index.html">\n        {badges}\n        <h3>{name}</h3>\n        {status}\n'
            '        <p>{summary}</p>\n        <span class="more">Learn more</span>\n      </a>'.format(
                slug=p["slug"], badges=badges, name=esc(p["name"]), status=('<span class="status">{}</span>'.format(esc(p["status"])) if p.get("status") else ""), summary=esc(p["summary"])))
    return "\n".join(cards)


def render(site, *, root, title, description, canonical, body, nav_current, subnav=""):
    f = site["footer"]
    css = (pathlib.Path(__file__).parent / "style.css").read_bytes()
    return LAYOUT.format(
        cssv=hashlib.md5(css).hexdigest()[:8], html_lang=site["html_lang"], title=esc(title), description=esc(description), canonical=canonical, root=root,
        nav=main_nav(site, root, nav_current), subnav=subnav, body=body, name=esc(f["name"]), address=esc(f["address"]),
        register=esc(f["register"]), managing=esc(f["managing"]), phone='{} <a href="tel:+421902296577">+421 902 296 577</a>'.format(esc(f["phone"])),
        ico=esc(f["ico"]), dic=esc(f["dic"]), icdph=esc(f["icdph"]), duns=esc(f["duns"]))


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def main():
    site = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
    count = 0

    company = (SRC / "index.html").read_text(encoding="utf-8")
    write(ROOT / "index.html", render(
        site, root="", title=site["company"]["title"], description=site["company"]["description"], canonical=BASE,
        body=fill(company, "", site, project_cards(site)), nav_current="home"))
    count += 1

    for project in site["projects"]:
        slug = project["slug"]
        for page in project["pages"]:
            filename = page["key"] + ".html"
            links = "\n".join(
                '      <a href="{}.html"{}>{}</a>'.format(q["key"], ' aria-current="page"' if q["key"] == page["key"] else "", esc(q["label"]))
                for q in project["pages"])
            body = fill((SRC / slug / filename).read_text(encoding="utf-8"), "../", site)
            write(ROOT / slug / filename, render(
                site, root="../", title=page["title"], description=page["description"],
                canonical="{}{}/{}".format(BASE, slug, filename), body=body, nav_current="projects",
                subnav=SUBNAV.format(name=esc(project["name"]), links=links)))
            count += 1

    for old, new in site["legacy_redirects"].items():
        write(ROOT / old, REDIRECT.format(target=BASE + new, relative=new))
        count += 1

    print("built", count, "pages")


if __name__ == "__main__":
    main()
