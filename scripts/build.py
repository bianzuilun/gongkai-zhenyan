#!/usr/bin/env python3
"""Build the static site in docs/ from content markdown."""

import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
SRC = ROOT / "src"
DOCS = ROOT / "docs"

TRANS = str.maketrans({
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "ri", "ṝ": "ri", "ḷ": "li",
    "ṅ": "n", "ñ": "n", "ṭ": "t", "ḍ": "d", "ṇ": "n",
    "ś": "sh", "ṣ": "sh", "ṃ": "m", "ṁ": "m", "ḥ": "h",
    "â": "a", "ê": "e", "î": "i", "ô": "o", "û": "u",
    "Ā": "A", "Ī": "I", "Ū": "U", "Ṛ": "Ri",
    "Ṅ": "N", "Ñ": "N", "Ṭ": "T", "Ḍ": "D", "Ṇ": "N",
    "Ś": "Sh", "Ṣ": "Sh", "Ṃ": "M", "Ḥ": "H",
    "’": "", "'": "",
})


def plain_latin(text):
    text = text.replace("ṛī", "ri").replace("ṝ", "ri")
    return text.translate(TRANS)


def parse_md(path):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        raise SystemExit(f"missing frontmatter: {path}")
    end = raw.find("\n---", 3)
    if end < 0:
        raise SystemExit(f"unclosed frontmatter: {path}")
    fm = raw[4:end]
    body = raw[end + 4:].strip()
    data = {}
    lines = fm.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("  "):
            raise SystemExit(f"orphan indent in {path}: {line}")
        key, _, rest = line.partition(":")
        rest = rest.strip()
        if rest == "|":
            i += 1
            block = []
            while i < len(lines) and (lines[i].startswith("  ") or lines[i] == ""):
                block.append(lines[i][2:] if lines[i].startswith("  ") else "")
                i += 1
            data[key.strip()] = "\n".join(block).strip("\n")
        elif rest == "":
            i += 1
            items = []
            while i < len(lines) and lines[i].startswith("  - "):
                items.append(lines[i][4:])
                i += 1
            data[key.strip()] = items
        else:
            data[key.strip()] = rest
            i += 1
    data["_body"] = body
    data["_path"] = str(path)
    return data


def load_dir(folder):
    items = []
    for path in sorted((CONTENT / folder).glob("*.md")):
        items.append(parse_md(path))
    return items


def inline(text, depth):
    s = html.escape(text)

    def fig(m):
        slug, label = m.group(1), m.group(2)
        href = "../" * depth + f"figures/{slug}.html"
        return f'<a href="{href}">{html.escape(label)}</a>'

    def man(m):
        slug, label = m.group(1), m.group(2)
        href = "../" * depth + f"mantras/{slug}.html"
        return f'<a href="{href}">{html.escape(label)}</a>'

    s = re.sub(r"\[\[figure:([a-z0-9-]+)\|(.+?)\]\]", fig, s)
    s = re.sub(r"\[\[mantra:([a-z0-9-]+)\|(.+?)\]\]", man, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def render_md(text, depth):
    if not text.strip():
        return ""
    parts = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        if lines[0].startswith("## "):
            parts.append(f"<h2>{inline(lines[0][3:], depth)}</h2>")
            lines = lines[1:]
            if not lines:
                continue
        if lines and all(line.startswith("- ") for line in lines):
            items = "".join(f"<li>{inline(line[2:], depth)}</li>" for line in lines)
            parts.append(f"<ul>{items}</ul>")
        else:
            parts.append("<p>" + "<br>".join(inline(line, depth) for line in lines) + "</p>")
    return "\n".join(parts)


def pre_block(text):
    return "<p>" + "<br>".join(html.escape(line) if line else "" for line in text.splitlines()) + "</p>"


def page(title, depth, current, body, extra_head=""):
    base = "../" * depth
    nav = [
        ("mantras/index.html", "咒", "mantras"),
        ("figures/index.html", "佛菩萨与护法", "figures"),
        ("guide.html", "读法", "guide"),
        ("structure.html", "结构", "structure"),
        ("roadmap.html", "路线", "roadmap"),
    ]
    links = []
    for href, label, key in nav:
        cur = ' aria-current="page"' if key == current else ""
        links.append(f'<a href="{base}{href}"{cur}>{label}</a>')
    return f"""<!DOCTYPE html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · 公开真言</title>
<link rel="stylesheet" href="{base}assets/site.css">
<script>
try {{
  var savedTheme = localStorage.getItem("theme");
  if (savedTheme === "light" || savedTheme === "dark") {{
    document.documentElement.setAttribute("data-theme", savedTheme);
  }}
}} catch (e) {{}}
</script>
{extra_head}
</head>
<body data-base="{base}">
<header class="top">
  <a class="brand" href="{base}index.html">公开真言<small>普传 · 结缘</small></a>
  <nav class="nav">{''.join(links)}<button type="button" class="theme" id="theme-toggle">纸本</button></nav>
  <form class="search" role="search" action="#" onsubmit="return false">
    <input type="search" placeholder="搜咒名、佛菩萨或转写" autocomplete="off" enterkeyhint="search">
    <div class="results" hidden></div>
  </form>
</header>
{body}
<footer class="foot"><div class="wrap">咒文取自公开经典和汉传课诵。罗马转写用来跟汉字对读。本站不写需要灌顶的修法。</div></footer>
<script src="{base}assets/chinese-variants.js"></script>
<script src="{base}assets/search.js"></script>
<script>
(function () {{
  var root = document.documentElement;
  var button = document.getElementById("theme-toggle");
  function paint() {{
    var theme = root.getAttribute("data-theme") === "light" ? "light" : "dark";
    if (button) button.textContent = theme === "light" ? "夜读" : "纸本";
  }}
  paint();
  var meaningButton = document.querySelector(".meaning-toggle");
  if (meaningButton) {{
    meaningButton.addEventListener("click", function () {{
      var meanings = document.querySelectorAll(".meaning, .meaning-source");
      var expanded = meaningButton.getAttribute("aria-expanded") === "true";
      meanings.forEach(function (item) {{ item.hidden = expanded; }});
      meaningButton.setAttribute("aria-expanded", String(!expanded));
      meaningButton.textContent = expanded ? "显示参考意译" : "隐藏参考意译";
    }});
  }}
  if (!button) return;
  button.addEventListener("click", function () {{
    var next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
    root.setAttribute("data-theme", next);
    try {{ localStorage.setItem("theme", next); }} catch (e) {{}}
    paint();
  }});
}})();
</script>
</body>
</html>
"""


def write(rel, text):
    path = DOCS / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def mantra_page(m, figures):
    fig = figures.get(m.get("figure", ""))
    who = ""
    if fig:
        who = f'<p class="meta">所属 <a href="../figures/{fig["slug"]}.html">{html.escape(fig["title"])}</a></p>'
    aliases = m.get("aliases") or []
    alias_html = ""
    if aliases:
        chips = "".join(f"<span>{html.escape(a)}</span>" for a in aliases)
        alias_html = f'<p class="aliases">其他叫法 {chips}</p>'
    iast = m["iast"].strip()
    zh_lines = [ln.strip() for ln in m["text"].splitlines() if ln.strip()]
    ia_lines = [ln.strip() for ln in iast.splitlines() if ln.strip()]
    if len(zh_lines) != len(ia_lines):
        raise SystemExit(
            f'{m["slug"]}: {len(zh_lines)} Chinese lines, {len(ia_lines)} roman lines'
        )
    meaning_lines = (m.get("meaning_lines") or "").splitlines()
    if meaning_lines and len(meaning_lines) != len(ia_lines):
        raise SystemExit(f'{m["slug"]}: meaning lines do not match mantra lines')
    rows = []
    for index, (zh, ia) in enumerate(zip(zh_lines, ia_lines)):
        line_meaning = (
            f'<p class="meaning" hidden>{html.escape(meaning_lines[index])}</p>'
            if meaning_lines and meaning_lines[index].strip() not in ("", "—") else ""
        )
        rows.append(
            '<div class="pline">'
            f'<p class="zh">{html.escape(zh)}</p>'
            f'<div class="roman-line"><p class="la">{html.escape(plain_latin(ia))}</p>{line_meaning}</div>'
            "</div>"
        )
    def sheet(label, text):
        text = (text or "").strip()
        if not text:
            return ""
        return (
            f'<aside class="sheet"><p class="block-label">{html.escape(label)}</p>'
            f'<div class="prose">{render_md(text, 1)}</div></aside>'
        )

    alternate = ""
    if m.get("alternate_text") and m.get("alternate_roman"):
        alternate = (
            '<h2 class="version-title">藏传诵读本 · 药师佛心咒</h2>'
            '<div class="mantra-block"><p class="block-label">汉字记音</p>'
            '<p class="block-label">罗马字记音</p><div class="pline">'
            f'<p class="zh">{html.escape(m["alternate_text"])}</p>'
            f'<p class="la">{html.escape(m["alternate_roman"])}</p></div></div>\n'
        )
    version_title = '<h2 class="version-title">汉传课诵本 · 药师灌顶真言</h2>' + "\n" if alternate else ""

    meaning_button = (
        '<button type="button" class="meaning-toggle" aria-expanded="false" '
        'aria-controls="mantra-block">显示参考意译</button>\n'
    ) if meaning_lines else ""
    meaning_source = (m.get("meaning_source") or "").strip()
    meaning_source_html = (
        f'<div class="meaning-source prose" hidden>{render_md(meaning_source, 1)}</div>\n'
    ) if meaning_source else ""

    note = (m.get("_body") or "").strip()
    note_html = f'<div class="prose note">{render_md(note, 1)}</div>' if note else ""
    body = f"""
<main class="page"><article class="wrap">
  <p class="kicker">{html.escape(m["kind"])}</p>
  <h1>{html.escape(m["title"])}</h1>
{version_title}{meaning_button}  <div class="mantra-block" id="mantra-block">
    <p class="block-label">汉字</p>
    <p class="block-label">罗马转写</p>
    {''.join(rows)}
  </div>
{meaning_source_html}{alternate}
  {sheet("出处", m.get("source"))}
  {sheet("作用", m.get("use"))}
  {sheet("缘起", m.get("origin"))}
  {alias_html}
  {who}
  {note_html}
</article></main>
"""
    write(f"mantras/{m['slug']}.html", page(m["title"], 1, "mantras", body))


def figure_page(fig, mantras):
    related = [m for m in mantras if m.get("figure") == fig["slug"]]
    related.sort(key=lambda m: int(m.get("order", "0")))
    links = "".join(
        f'<a href="../mantras/{m["slug"]}.html"><span class="kind">{html.escape(m["kind"])}</span> {html.escape(m["title"])}</a>'
        for m in related
    )
    block = f'<h2>{html.escape(fig["title"])}真言</h2><div class="related">{links}</div>' if links else ""
    sans = f'<p class="sanskrit">{html.escape(fig["sanskrit"])}</p>' if fig.get("sanskrit") else ""
    bday = fig.get("birthday", "").strip()
    bday_html = f'\n  <p class="bday">圣诞 {html.escape(bday)}（农历）</p>' if bday else ""
    body = f"""
<main class="page"><article class="narrow">
  <p class="kicker">{html.escape(fig.get("kind", "佛菩萨"))}</p>
  <h1>{html.escape(fig["title"])}</h1>
  {sans}{bday_html}
  <div class="prose">{render_md(fig["_body"], 1)}{block}</div>
</article></main>
"""
    write(f"figures/{fig['slug']}.html", page(fig["title"], 1, "figures", body))


def main():
    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()
    (DOCS / "assets").mkdir()
    shutil.copy(SRC / "site.css", DOCS / "assets" / "site.css")
    shutil.copy(SRC / "search.js", DOCS / "assets" / "search.js")
    shutil.copy(SRC / "chinese-variants.js", DOCS / "assets" / "chinese-variants.js")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")

    figures = load_dir("figures")
    mantras = load_dir("mantras")
    figures.sort(key=lambda f: int(f.get("order", "0")))
    mantras.sort(key=lambda m: int(m.get("order", "0")))
    fig_by = {f["slug"]: f for f in figures}

    for m in mantras:
        if m.get("figure") and m["figure"] not in fig_by:
            raise SystemExit(f'{m["slug"]} points at unknown figure {m["figure"]}')
        if not (m.get("iast") or "").strip():
            raise SystemExit(f'{m["slug"]} is missing romanization')
        if not (m.get("source") or "").strip():
            raise SystemExit(f'{m["slug"]} is missing a source')
        mantra_page(m, fig_by)
    for f in figures:
        figure_page(f, mantras)

    structure = parse_md(CONTENT / "结构.md")
    write("structure.html", page("结构", 0, "structure", f"""
<main class="page"><article class="narrow">
  <p class="kicker">结构</p>
  <h1>{html.escape(structure["title"])}</h1>
  <div class="prose">{render_md(structure["_body"], 0)}</div>
</article></main>
"""))

    guide = parse_md(CONTENT / "guide.md")
    write("guide.html", page("读法", 0, "guide", f"""
<main class="page"><article class="narrow">
  <p class="kicker">读法</p>
  <h1>{html.escape(guide["title"])}</h1>
  <div class="prose">{render_md(guide["_body"], 0)}</div>
</article></main>
"""))

    roadmap_text = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
    roadmap_text = re.sub(r"^# .+\n+", "", roadmap_text)
    write("roadmap.html", page("路线", 0, "roadmap", f"""
<main class="page"><article class="narrow">
  <p class="kicker">路线</p>
  <h1>怎么往下做</h1>
  <div class="prose">{render_md(roadmap_text, 0)}</div>
</article></main>
"""))

    def row(m, depth):
        fig = fig_by.get(m.get("figure", ""))
        who = html.escape(fig["title"]) if fig else ""
        href = "../" * depth + f"mantras/{m['slug']}.html"
        return (
            f'<a class="row" href="{href}">'
            f'<span class="kind">{html.escape(m["kind"])}</span>'
            f'<span><span class="row-title">{html.escape(m["title"])}</span><br>'
            f'<small>{html.escape(m["summary"])}</small></span>'
            f'<span class="who">{who}</span></a>'
        )

    def groups_html(depth):
        out = []
        for kind in ("名号", "心咒", "陀罗尼"):
            chunk = [m for m in mantras if m["kind"] == kind]
            if not chunk:
                continue
            out.append(
                f'<p class="section-label">{kind}</p><div class="list">'
                + "".join(row(m, depth) for m in chunk) + "</div>"
            )
        return "".join(out)

    seals = []
    for f in figures:
        seals.append(
            f'<a class="seal-card" href="figures/{f["slug"]}.html">'
            f'<span class="seal">{html.escape(f.get("seal", f["title"][:1]))}</span>'
            f'<span><strong>{html.escape(f["title"])}</strong>'
            f'<span>{html.escape(f["summary"])}</span></span></a>'
        )
    home = f"""
<main>
  <div class="wrap hero">
    <h1>公开真言</h1>
    <p class="lede">普传、可以结缘的咒，和这些咒所属的佛菩萨。每条咒左边是汉字，右边是罗马转写。</p>
    <a class="today" id="today" href="mantras/{mantras[0]["slug"]}.html">
      <span class="seal">今</span>
      <span><span class="kind">今日</span><strong class="row-title"></strong><p></p></span>
    </a>
    <p class="section-label">从佛菩萨、护法走进去</p>
    <div class="seals">{''.join(seals)}</div>
    {groups_html(0)}
  </div>
</main>
<script id="today-data" type="application/json">{json.dumps([{"slug": m["slug"], "title": m["title"], "summary": m["summary"]} for m in mantras], ensure_ascii=False)}</script>
<script>
(function () {{
  var data = JSON.parse(document.getElementById("today-data").textContent);
  var start = new Date(2026, 0, 1);
  var now = new Date();
  var day = Math.floor((now - start) / 86400000);
  var item = data[((day % data.length) + data.length) % data.length];
  var a = document.getElementById("today");
  a.href = "mantras/" + item.slug + ".html";
  a.querySelector(".row-title").textContent = item.title;
  a.querySelector("p").textContent = item.summary;
}})();
</script>
"""
    write("index.html", page("公开真言", 0, "", home))

    list_body = f"""
<main class="page"><div class="wrap">
  <p class="kicker">咒</p>
  <h1>全部公开咒</h1>
  {groups_html(1)}
</div></main>
"""
    write("mantras/index.html", page("全部公开咒", 1, "mantras", list_body))

    fig_rows = {}
    for f in figures:
        n = sum(1 for m in mantras if m.get("figure") == f["slug"])
        kind = f.get("kind", "佛菩萨")
        fig_rows.setdefault(kind, []).append(
            f'<a class="seal-card" href="{f["slug"]}.html">'
            f'<span class="seal">{html.escape(f.get("seal", f["title"][:1]))}</span>'
            f'<span><strong>{html.escape(f["title"])}</strong>'
            f'<span>{html.escape(f["summary"])} · {n} 条</span></span></a>'
        )
    kind_order = ["佛", "菩萨", "佛顶", "法", "护法", "天女", "天王", "财神"]
    groups = []
    for kind in kind_order:
        if kind not in fig_rows:
            continue
        groups.append(
            f'<p class="section-label">{html.escape(kind)}</p>'
            f'<div class="seals">{"".join(fig_rows[kind])}</div>'
        )
    write("figures/index.html", page("佛菩萨与护法", 1, "figures", f"""
<main class="page"><div class="wrap">
  <p class="kicker">佛菩萨与护法</p>
  <h1>从一位走进去</h1>
  <p class="lede">咒所属的佛、菩萨，以及同列在这些咒里的护法、天众、财神。</p>
  {''.join(groups)}
</div></main>
"""))

    index = []
    for m in mantras:
        fig = fig_by.get(m.get("figure", ""))
        iast = m.get("iast") or ""
        blob = " ".join([
            m["title"], m["summary"], m.get("text", ""), plain_latin(iast), iast,
            m.get("alternate_text", ""), m.get("alternate_roman", ""),
            " ".join(m.get("aliases") or []),
            fig["title"] if fig else "", m["kind"],
        ])
        index.append({
            "title": m["title"],
            "kind": m["kind"],
            "url": f"mantras/{m['slug']}.html",
            "blob": blob,
        })
    for f in figures:
        index.append({
            "title": f["title"],
            "kind": f.get("kind", "佛菩萨"),
            "url": f"figures/{f['slug']}.html",
            "blob": " ".join([f["title"], f.get("summary", ""), f.get("sanskrit", ""), f.get("kind", "")]),
        })
    (DOCS / "assets" / "index.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8"
    )

    print(f"figures {len(figures)}  mantras {len(mantras)}  index {len(index)}")


if __name__ == "__main__":
    main()
