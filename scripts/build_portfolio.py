"""Build both portfolio editions from the casebook and season records."""

import json
import posixpath
import re
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
LANGUAGES = ("ko", "en")
COPY = {
    "ko": {
        "name": "권용민", "portfolio": "엔지니어링 포트폴리오",
        "intro": "아주대학교에서 기계공학과 미래자동차를 공부합니다. 2022년 Baja에서 시작해 Formula Student 팀 A-FA의 드라이버와 팀장으로 활동했습니다.",
        "seasons": "A-FA 시즌 기록", "cases": "설계·제작 사례",
        "ideas": "공모전·기획·콘텐츠", "highlights": "다른 프로젝트와 성과",
        "reports": "설계 자료", "detail": "세부 프로젝트", "back": "목차",
        "evidence": "사진과 결과물", "sources": "출처",
        "pdf": "상세 PDF 원본", "pdf_fallback": "PDF 열기",
        "repo": "GitHub 저장소", "skip": "본문으로 건너뛰기",
        "summary": "작업 개요", "select": "언어 선택",
        "previous": "상위 페이지", "linkedin": "LinkedIn",
    },
    "en": {
        "name": "Yongmin Kwon", "portfolio": "Engineering Portfolio",
        "intro": "I study Mechanical Engineering and Future Automotive Engineering at Ajou University. I started with Baja in 2022 and went on to drive and lead A-FA’s Formula Student team.",
        "seasons": "A-FA Season Archive", "cases": "Engineering Case Studies",
        "ideas": "Competitions, Concepts & Media", "highlights": "Projects & Achievements",
        "reports": "Design Documentation", "detail": "Project Details", "back": "Contents",
        "evidence": "Evidence & Deliverables", "sources": "Sources",
        "pdf": "Original casebook PDF in Korean", "pdf_fallback": "Open the original PDF",
        "repo": "GitHub Repository", "skip": "Skip to content",
        "summary": "Project Overview", "select": "Language Selection",
        "previous": "Parent Page", "linkedin": "LinkedIn",
    },
}
GITHUB = "https://github.com/FlyingDogPooBug/engineering-portfolio"
LINKEDIN = "https://www.linkedin.com/in/yongmin-kwon-bb807939b/"


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def write(path, content):
    destination = ROOT / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8", newline="\n")


def url_from(page, target):
    return escape(posixpath.relpath(target, posixpath.dirname(page) or "."), quote=True)


def anchor(href, title, extra=""):
    return f'<a href="{href}"{extra}>{escape(title)}</a>'


def basic_markup(markdown):
    """Render headings, lists and paragraphs found in the casebook excerpts."""
    html = []
    for block in re.split(r"\n\s*\n", markdown.strip()):
        if not block:
            continue
        lines = block.splitlines()
        if all(line.startswith(("- ", "* ")) for line in lines):
            html.append("<ul>" + "".join(f"<li>{escape(line[2:])}</li>" for line in lines) + "</ul>")
            continue
        paragraphs = []
        for line in lines:
            header = re.match(r"^#{1,5} (.+)$", line)
            if header:
                if paragraphs:
                    html.append(f"<p>{escape(' '.join(paragraphs))}</p>")
                    paragraphs = []
                html.append(f"<h2>{escape(header.group(1))}</h2>")
            elif line.strip() != "---":
                paragraphs.append(line)
        if paragraphs:
            html.append(f"<p>{escape(' '.join(paragraphs))}</p>")
    return "\n".join(html)


def render_figure(page, path, caption):
    if not (SITE / path).is_file():
        return ""
    return (
        f'<figure><img src="{url_from(page, path)}" alt="{escape(caption, quote=True)}" '
        f'loading="lazy" decoding="async"><figcaption>{escape(caption)}</figcaption></figure>'
    )


def cover_image(page, path):
    if not path or not (SITE / path).is_file():
        return ""
    return f'<img src="{url_from(page, path)}" alt="" loading="lazy" decoding="async">'


def paragraph_sections(sections, lang):
    return "".join(f'<p>{escape(p)}</p>' for section in sections for p in section["paragraphs"][lang])


def english_chapters(case):
    source = ROOT / case["group"] / case["id"] / "README.en.md"
    if case["group"] == "report":
        return [
            ("Frame architecture and structural checks", "The AEF-26 spaceframe design uses tube geometry and a beam model to compare torsional stiffness. The analysis result is tied to the stated load case and support conditions. The report documents frame hardpoints, tube sections and the resulting deformation."),
            ("Suspension geometry, dampers and bellcranks", "The suspension record compares front and rear motion ratios, wheel travel, spring choices and bench damper curves. Front and rear bellcrank plates were analyzed and made as distinct parts. The measured finished plates were 25 g and 28 g respectively."),
            ("Pushrods, fabrication and validation", "The build record covers pushrod buckling checks, fabrication jigs and why the fabrication approach was retained. The team used track measurements to compare suspension settings and recorded the conditions for interpreting those measurements."),
        ]
    english = source.read_text(encoding="utf-8").split("<!-- detailed-casebook -->")[0]
    sections = []
    for part in re.split(r"(?m)^## ", english)[1:]:
        title, _, body = part.partition("\n")
        body = body.split("\n---")[0].strip()
        if body:
            sections.append((title.strip(), body))
    if len(sections) > 3:
        return sections[:2] + [(sections[2][0], "\n\n".join(
            body if index == 0 else f"## {title}\n{body}"
            for index, (title, body) in enumerate(sections[2:])
        ))]
    return sections or [("Project notes", case["summary_en"])]


def case_sections(case, lang):
    if lang == "en":
        return english_chapters(case)
    return [(chapter["title"], chapter["markdown"]) for chapter in case["chapters"]]


def case_title(case, lang):
    return case["title"] if lang == "ko" else case["title_en"]


def case_summary(case, lang):
    return case["summary"] if lang == "ko" else case["summary_en"]


def record_base(entry, section):
    return f"{section}/{entry['id']}"


def cards(page, lang, entries):
    return '<div class="cards">' + "".join(
        f'<a class="card" href="{url_from(page, f"{lang}/{route}/index.html")}">'
        f'{cover_image(page, hero)}<div><h3>{escape(title)}</h3><p>{escape(description)}</p></div></a>'
        for route, title, description, hero in entries
    ) + "</div>"


def layout(page, lang, title, body, groups, route="", current=""):
    c = COPY[lang]
    other = "en" if lang == "ko" else "ko"
    active = f'{lang}/{route + "/" if route else ""}index.html'
    other_page = f'{other}/{route + "/" if route else ""}index.html'
    menu = []
    for label, entries in groups:
        links = "".join(
            f'<li>{anchor(url_from(page, f"{lang}/{item}/index.html"), label_text, " aria-current=\"page\"" if current == item else "")}</li>'
            for item, label_text, _, _ in entries
        )
        expand = " open" if any(current == item for item, *_ in entries) else ""
        menu.append(f'<details{expand}><summary>{escape(label)}</summary><ul>{links}</ul></details>')
    header = (
        f'<header class="top"><a class="wordmark" href="{url_from(page, f"{lang}/index.html")}">{escape(c["name"])}</a>'
        f'<nav aria-label="{escape(c["select"])}">{anchor(url_from(page, "index.html"), c["select"])}'
        f'{anchor(url_from(page, other_page), "English" if other == "en" else "한국어", f" hreflang=\"{other}\" lang=\"{other}\"")}</nav></header>'
    )
    data = f"""<!doctype html>
<html lang="{lang}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · {escape(c['name'])}</title>
<link rel="stylesheet" href="{url_from(page, 'portfolio.css')}">
<link rel="alternate" hreflang="{lang}" href="{url_from(page, active)}">
<link rel="alternate" hreflang="{other}" href="{url_from(page, other_page)}">
</head>
<body><a class="skip" href="#main">{escape(c['skip'])}</a>
{header}<div class="shell"><aside><nav aria-label="{escape(c['back'])}">
{anchor(url_from(page, f'{lang}/index.html'), c['back'], ' class="toc"')}
{''.join(menu)}</nav></aside>
<main id="main">{body}</main></div>
<footer>{anchor(GITHUB, c['repo'])} · {anchor(LINKEDIN, c['linkedin'])}</footer>
</body></html>
"""
    write("site/" + page, data)


def parent_link(page, lang, route):
    target = f"{lang}/{route + '/' if route else ''}index.html"
    return f'<p class="breadcrumb">← {anchor(url_from(page, target), COPY[lang]["previous"])}</p>'


def chooser():
    write("site/index.html", """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Yongmin Kwon · Engineering Portfolio</title><link rel="stylesheet" href="portfolio.css">
</head><body class="gateway"><main><div class="welcome">
<h1>Yongmin Kwon <span lang="ko">권용민</span></h1>
<p>Engineering Portfolio</p>
<nav aria-label="Choose your language">
<a href="ko/" hreflang="ko" lang="ko">한국어 <span aria-hidden="true">→</span></a>
<a href="en/" hreflang="en" lang="en">English <span aria-hidden="true">→</span></a>
</nav></div><img src="assets/chassis.webp" alt=""></main>
</body></html>
""")


def group_cards(lang, cases, project_data, artwork):
    c = COPY[lang]
    options = []
    for label, key, entries in [
        (c["seasons"], "seasons", project_data["seasons"]),
        (c["highlights"], "work", project_data["highlights"]),
    ]:
        options.append((label, [
            (record_base(entry, key), entry["title"][lang], entry["summary"][lang],
             artwork.get(entry["id"], {}).get("cover"))
            for entry in entries
        ]))
    for label, key in [(c["cases"], "projects"), (c["ideas"], "ideas"), (c["reports"], "report")]:
        options.append((label, [
            (record_base(case, "cases"), case_title(case, lang), case_summary(case, lang),
             artwork.get(case["id"], {}).get("cover"))
            for case in cases if case["group"] == key
        ]))
    return options


def language_home(lang, groups):
    c = COPY[lang]
    page = f"{lang}/index.html"
    header = f'<div class="pagehead"><h1>{escape(c["portfolio"])}</h1><p>{escape(c["intro"])}</p></div>'
    sections = "".join(
        f"<section><h2>{escape(label)}</h2>{cards(page, lang, entries)}</section>"
        for label, entries in groups
    )
    layout(page, lang, c["portfolio"], header + sections, groups)


def evidence_pdf(page, lang, path):
    if not (SITE / path).is_file():
        return ""
    c = COPY[lang]
    href = url_from(page, path)
    return (
        f'<section><h2>{escape(c["pdf"])}</h2>'
        f'<details class="pdf"><summary>{escape(c["pdf_fallback"])}</summary>'
        f'<p>{anchor(href, c["pdf_fallback"])}</p>'
        f'<object data="{href}" type="application/pdf" aria-label="{escape(c["pdf"])}">'
        f'{anchor(href, c["pdf_fallback"])}</object></details></section>'
    )


def case_pages(lang, groups, cases, assets, artwork):
    c = COPY[lang]
    for case in cases:
        case_id = case["id"]
        route = record_base(case, "cases")
        page = f"{lang}/{route}/index.html"
        title = case_title(case, lang)
        body = f'<h1>{escape(title)}</h1><p class="lede">{escape(case_summary(case, lang))}</p>'
        facts = case.get("facts" if lang == "ko" else "facts_en", [])
        body += '<dl class="facts">' + "".join(
            f"<div><dt>{escape(value)}</dt><dd>{escape(caption)}</dd></div>" for value, caption in facts
        ) + "</dl>"
        chapters = case_sections(case, lang)
        chapter_links = []
        for number, (heading, text) in enumerate(chapters, 1):
            subroute = f"{route}/{number}"
            subpage = f"{lang}/{subroute}/index.html"
            chapter_links.append(f'<li>{anchor(url_from(page, subpage), heading)}</li>')
            member = case["chapters"][number - 1]
            keys = member.get("asset_ids", [])
            if lang == "ko":
                captions = {key: assets[key]["caption"] for key in keys if key in assets}
            else:
                captions = {
                    key: artwork.get(key, {}).get("caption", {}).get("en", "Figure from the original project record")
                    for key in keys if key in assets
                }
            gallery = "".join(render_figure(subpage, assets[key]["src"], caption) for key, caption in captions.items())
            if gallery:
                gallery = f'<section><h2>{escape(c["evidence"])}</h2><div class="gallery">{gallery}</div></section>'
            chapter_nav = '<nav class="chapter-nav">' + " · ".join(
                anchor(url_from(subpage, f"{lang}/{route}/{n}/index.html"), name)
                for n, (name, _) in enumerate(chapters, 1) if n != number
            ) + "</nav>"
            block = parent_link(subpage, lang, route) + f"<h1>{escape(heading)}</h1>{basic_markup(text)}{gallery}{chapter_nav}"
            layout(subpage, lang, heading, block, groups, subroute, route)
        body += f'<section><h2>{escape(c["detail"])}</h2><ol class="children">{"".join(chapter_links)}</ol></section>'
        hero = artwork.get(case_id, {}).get("cover")
        if hero:
            body += render_figure(page, hero, artwork.get(case_id, {}).get("caption", {}).get(lang, title))
        videos = "".join(
            f'<figure><video controls preload="metadata" poster="{url_from(page, item["poster"])}">'
            f'<source src="{url_from(page, item["src"])}" type="video/mp4"></video><figcaption>{escape(item[lang])}</figcaption></figure>'
            for item in case.get("media", [])
        )
        if videos:
            body += f'<section><h2>{escape(c["evidence"])}</h2><div class="gallery">{videos}</div></section>'
        body += evidence_pdf(page, lang, f"downloads/{case_id}.pdf")
        layout(page, lang, title, body, groups, route, route)


def record_pages(lang, group, groups, entries, artwork):
    c = COPY[lang]
    for entry in entries:
        route = record_base(entry, group)
        page = f"{lang}/{route}/index.html"
        title = entry["title"][lang]
        body = f'<h1>{escape(title)}</h1><p class="lede">{escape(entry["summary"][lang])}</p>'
        section_links = []
        for number, section in enumerate(entry["sections"], 1):
            heading = section["title"][lang]
            subroute = f"{route}/{number}"
            subpage = f"{lang}/{subroute}/index.html"
            section_links.append(f'<li>{anchor(url_from(page, subpage), heading)}</li>')
            content = parent_link(subpage, lang, route) + f'<h1>{escape(heading)}</h1>{paragraph_sections([section], lang)}'
            if section.get("videos"):
                links = " · ".join(
                    anchor(escape(video["url"], quote=True), video["title"][lang])
                    for video in section["videos"]
                )
                content += f'<p>{links}</p>'
            details = artwork.get(entry["id"], {}).get("sections", {}).get(str(number), [])
            content += "".join(render_figure(subpage, item["path"], item["caption"][lang]) for item in details)
            layout(subpage, lang, heading, content, groups, subroute, route)
        body += f'<section><h2>{escape(c["detail"])}</h2><ol class="children">{"".join(section_links)}</ol></section>'
        for item in artwork.get(entry["id"], {}).get("figures", []):
            body += render_figure(page, item["path"], item["caption"][lang])
        if entry.get("sources"):
            outer_links = "".join(
                f'<li>{anchor(escape(src["url"], quote=True), src["title"][lang])}</li>'
                for src in entry["sources"]
            )
            body += f'<section><h2>{escape(c["sources"])}</h2><ul>{outer_links}</ul></section>'
        layout(page, lang, title, body, groups, route, route)


def github_editions(lang, groups, project_data, artwork, case_groups):
    c = COPY[lang]
    filename = f"README.{lang}.md"
    other = "en" if lang == "ko" else "ko"
    navigation = f'[{"English" if other == "en" else "한국어"}](README.{other}.md) · [{c["linkedin"]}]({LINKEDIN})'
    content = [f'# {c["name"]} | {c["portfolio"]}', navigation, c["intro"]]
    for label, entries in groups:
        content.append(f"## {label}")
        for route, title, description, _ in entries:
            group, identifier = route.split("/")
            if group == "cases":
                parent = "docs" if identifier == "afa-design" else case_groups[identifier]
                link = f"{parent}/{identifier}/README{'.en' if lang == 'en' else ''}.md"
            else:
                link = f"docs/portfolio/{lang}/{identifier}.md"
            content.append(f"- [{title}]({link}) · {description}")
    write(filename, "\n\n".join(content) + "\n")
    for entry in project_data["seasons"] + project_data["highlights"]:
        identifier = entry["id"]
        text = [
            f'# {entry["title"][lang]}',
            f'[{c["back"]}](../../../{filename}) · [{"English" if other == "en" else "한국어"}](../{other}/{identifier}.md)',
            entry["summary"][lang],
        ]
        for item in artwork.get(identifier, {}).get("figures", []):
            text.append(f'![{item["caption"][lang]}](../../../site/{item["path"]})')
        text.append(f'## {c["detail"]}')
        for number, section in enumerate(entry["sections"], 1):
            heading = section["title"][lang]
            text.append(f'- [{heading}]({identifier}/{number}.md)')
            chapter = [
                f"# {heading}",
                f'[{c["previous"]}](../{identifier}.md) · '
                f'[{"English" if other == "en" else "한국어"}](../../{other}/{identifier}/{number}.md)',
                *section["paragraphs"][lang],
            ]
            if section.get("videos"):
                chapter.append(" · ".join(
                    f'[{video["title"][lang]}]({video["url"]})' for video in section["videos"]
                ))
            figures = artwork.get(identifier, {}).get("sections", {}).get(str(number), [])
            chapter += [
                f'![{item["caption"][lang]}](../../../../site/{item["path"]})'
                for item in figures
            ]
            write(f"docs/portfolio/{lang}/{identifier}/{number}.md", "\n\n".join(chapter) + "\n")
        if entry.get("sources"):
            text.append(f'## {c["sources"]}')
            text += [f'- [{src["title"][lang]}]({src["url"]})' for src in entry["sources"]]
        write(f"docs/portfolio/{lang}/{identifier}.md", "\n\n".join(text) + "\n")


if __name__ == "__main__":
    manifest = read_json("content/casebook.json")
    project_data = read_json("content/portfolio-history.json")
    artwork = read_json("content/portfolio-media.json")
    case_groups = {case["id"]: case["group"] for case in manifest["cases"]}
    chooser()
    for lang in LANGUAGES:
        groups = group_cards(lang, manifest["cases"], project_data, artwork)
        language_home(lang, groups)
        case_pages(lang, groups, manifest["cases"], manifest["assets"], artwork)
        record_pages(lang, "seasons", groups, project_data["seasons"], artwork)
        record_pages(lang, "work", groups, project_data["highlights"], artwork)
        github_editions(lang, groups, project_data, artwork, case_groups)
