#!/usr/bin/env python3
"""Build the FE6 (Binding Blade) script site: public/fe6/.

Reads source/fe6/*.html (UTF-8, saved from pegasusknight.com's current
Master Bible pages - a newer site format than Thracia's, see fe6_parser.py)
and writes public/fe6/index.html + chapters/*.html, same spirit as
tools/build.py but intentionally lighter: no central vocab/grammar
reference pages for now (study/fe6/vocab.txt and grammar.txt exist only to
back the per-bubble popup, same as Thracia's own mechanism), no bunpro
links. Per-bubble study notes, if present, still show vocab + grammar same
as Thracia.

    python3 tools/build_fe6.py
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import en  # noqa: E402  (shared editorial-label translator; falls back to Japanese)
from fe6_parser import Fe6Parser  # noqa: E402
from build_fe6_supports import char_grid, character_entries, parse_all  # noqa: E402
from corner_art import write_art_js  # noqa: E402
from sidebar import render_sidebar  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "fe6"
STUDY = ROOT / "study" / "fe6"
WEB = ROOT / "public" / "fe6"
OUT = WEB / "chapters"
SOURCE_URL = "https://www.pegasusknight.com/mb/fe6/st_index"

# (source file stem, output slug, short label, English title)
PAGES = [
    ("st_demo", "demo", "デモ", "Demo"),
    ("st_opening", "opening", "オープニング", "Opening"),
    ("st_map1", "ch01", "第1章", "Breath of Fate"),
    ("st_map2", "ch02", "第2章", "The Princess of Bern"),
    ("st_map3", "ch03", "第3章", "The Latecomer"),
    ("st_map4", "ch04", "第4章", "Collapse of the Alliance"),
    ("st_map5", "ch05", "第5章", "The Crest of Flame"),
    ("st_map6", "ch06", "第6章", "The Trap is Set"),
    ("st_map7", "ch07", "第7章", "The Ostia Rebellion"),
    ("st_map8", "ch08", "第8章", "Reunion"),
    ("st_map8x", "ch08x", "第8章外伝", "The Blazing Blade"),
    ("st_map9", "ch09", "第9章", "The Mist-Shrouded Isle"),
    ("st_map10a", "ch10a", "第10章A", "Those Who Resist"),
    ("st_map10b", "ch10b", "第10章B", "Caught Between Conflict"),
    ("st_map11a", "ch11a", "第11章A", "Hero of the West"),
    ("st_map11b", "ch11b", "第11章B", "Escape to Freedom"),
    ("st_map12", "ch12", "第12章", "The True Enemy"),
    ("st_map12x", "ch12x", "第12章外伝", "The Thunder Axe"),
    ("st_map13", "ch13", "第13章", "Rescue Operation"),
    ("st_map14", "ch14", "第14章", "Utopia"),
    ("st_map14x", "ch14x", "第14章外伝", "The Reason of Hellfire"),
    ("st_map15", "ch15", "第15章", "Daughter of the Dragon"),
    ("st_map16", "ch16", "第16章", "Reclaiming the Capital"),
    ("st_map16x", "ch16x", "第16章外伝", "The Supreme Light"),
    ("st_map17a", "ch17a", "第17章A", "Teachings of the Priest"),
    ("st_map18a", "ch18a", "第18章A", "The Law of Sacae"),
    ("st_map19a", "ch19a", "第19章A", "The Battle for Bulgar"),
    ("st_map20a", "ch20a", "第20章A", "The Grey Wolf"),
    ("st_map20xa", "ch20xa", "第20章外伝A", "The Gale Bow"),
    ("st_map17b", "ch17b", "第17章B", "The Sea Route"),
    ("st_map18b", "ch18b", "第18章B", "The Frozen River"),
    ("st_map19b", "ch19b", "第19章B", "General Winter"),
    ("st_map20b", "ch20b", "第20章B", "Liberation of Ilia"),
    ("st_map20xb", "ch20xb", "第20章外伝B", "The Ice Lance"),
    ("st_map21", "ch21", "第21章", "The Binding Blade"),
    ("st_map21x", "ch21x", "第21章外伝", "Darkness of Revelation"),
    ("st_map22", "ch22", "第22章", "An Unending Dream"),
    ("st_map23", "ch23", "第23章", "The Ghost of Bern"),
    ("st_map24", "ch24", "第24章", "The Truth of Legend"),
    ("st_map25", "ch25", "終章", "Beyond the Darkness"),
    ("st_death", "death", "散り際の台詞", "Death Quotes"),
    ("st_ending1", "ending1", "エンディング", "Ending (after the Final Chapter)"),
    ("st_ending2", "ending2", "エンディング", "Ending (after Chapter 22)"),
]
BONUS_SLUGS = {"demo", "opening", "death", "ending1", "ending2"}


def sidebar(current_href, at_root):
    prefix = "chapters/" if at_root else ""
    chapters = [(f"{prefix}{slug}.html", f"{label} {title}") for stem, slug, label, title in PAGES if slug not in BONUS_SLUGS]
    bonus = [(f"{prefix}{slug}.html", f"{label} {title}") for stem, slug, label, title in PAGES if slug in BONUS_SLUGS]
    supports_href = "supports/index.html" if at_root else "../supports/index.html"
    return render_sidebar(chapters, current_href, bonus=bonus, extra=(supports_href, "Support Conversations"))


BOX_NO = [0]


def esc(s):
    return html.escape(s, quote=True)


def jp(s):
    return f'<span lang="ja">{esc(s)}</span>'


def tr(fn, text):
    try:
        return fn(text)
    except en.Unknown:
        return text


def load_table(name, width=3):
    path, out = STUDY / f"{name}.txt", {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = [p.strip() for p in line.split("|")]
            if len(parts) == width and not line.startswith("#"):
                out[parts[0]] = parts[1:]
    return out


VOCAB = load_table("vocab")
GRAMMAR = load_table("grammar", 4)
STUDY_PROBLEMS = []


def load_study(slug, texts):
    path = STUDY / f"{slug}.txt"
    if not path.exists():
        return None
    boxes, vocab, grammar = {}, {}, {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("|")
        if len(parts) != 3 or not parts[0].strip().isdigit():
            continue
        n = int(parts[0])
        words = []
        for item in filter(None, (w.strip() for w in parts[1].split(","))):
            surface, _, key = item.partition(">")
            key = key or surface
            if key not in VOCAB:
                STUDY_PROBLEMS.append(f"{slug} #{n}: no vocab entry for {key}")
                continue
            if surface.split("#")[0] not in texts.get(n, ""):
                STUDY_PROBLEMS.append(f"{slug} #{n}: {surface} is not in the bubble text")
            vocab[key] = [key.split("#")[0]] + VOCAB[key]
            words.append([surface.split("#")[0], key])
        points = []
        for gid in filter(None, (g.strip() for g in parts[2].split(","))):
            if gid not in GRAMMAR:
                STUDY_PROBLEMS.append(f"{slug} #{n}: no grammar entry for {gid}")
                continue
            grammar[gid] = GRAMMAR[gid]
            points.append(gid)
        boxes[n] = [words, points]
    return {"v": vocab, "g": grammar, "b": boxes}


def load_translations(slug):
    path, out = ROOT / "translations" / "fe6" / f"{slug}.txt", {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            n, _, text = line.partition("\t")
            if n.strip().isdigit() and text.strip():
                out[int(n)] = text.strip()
    return out


CURRENT_EN = {}

# Word analysis made by tools/analyze_fe6.py (optional: without it, pages have plain text).
TOKENS, GLOSSARY = {}, []
if (ROOT / "data" / "fe6_tokens.json").exists():
    TOKENS = json.loads((ROOT / "data" / "fe6_tokens.json").read_text(encoding="utf-8"))
    GLOSSARY = json.loads((ROOT / "data" / "fe6_glossary.json").read_text(encoding="utf-8"))
USED_GLOSS = set()


def ruby(text):
    """Script text with each word wrapped for lookup and <ruby> readings on kanji."""
    words = TOKENS.get(text)
    if not words:
        return esc(text)
    out = []
    for surface, segs, gid in words:
        inner = esc(surface) if not segs else "".join(
            f"<ruby>{esc(s)}<rt>{esc(r)}</rt></ruby>" if r else esc(s) for s, r in segs)
        if gid is None:
            out.append(inner)
        else:
            USED_GLOSS.add(gid)
            out.append(f'<span class="w" data-g="{gid}">{inner}</span>')
    return "".join(out)


def portrait_key(speaker):
    """File name (without .png) looked up in img/portraits/ for a speaker."""
    return speaker.replace("（", "(").replace("）", ")").replace("/", "／").replace("?", "？")


def portrait_src(key):
    """Portrait if img/portraits/<key>.png exists at build time, else the placeholder."""
    if (WEB / "img" / "portraits" / f"{key}.png").exists():
        return f"../img/portraits/{key}.png"
    return "../img/placeholder.svg"


def render_lines(lines):
    out = []
    for line in lines:
        buf = "".join(ruby(v) for _, v in line)
        out.append(f'<span class="ln">{buf}</span>')
    return "<br>\n".join(out)


def box_html(b):
    BOX_NO[0] += 1
    etext = CURRENT_EN.get(BOX_NO[0])
    en_html = f'<span class="box-en" lang="en">{esc(etext)}</span>' if etext else ""
    return (f'<p class="box" data-n="{BOX_NO[0]}" tabindex="0">'
            f'<span class="jp">{render_lines(b["lines"])}</span>{en_html}</p>')


def render_scene(scene, portraits):
    out, i, items = [], 0, scene["items"]
    sides, last_side = {}, "r"
    while i < len(items):
        it = items[i]
        if it["t"] == "note":
            fn = {"cond": en.cond}.get(it["kind"], en.direction)
            out.append(f'<p class="note note-{it["kind"]}">{esc(tr(fn, it["text"]))}</p>')
            i += 1
            continue
        # gather consecutive windows from the same speaker into one turn
        j = i
        while j < len(items) and items[j]["t"] == "box" and items[j]["speaker"] == it["speaker"]:
            j += 1
        boxes = "\n".join(box_html(b) for b in items[i:j])
        sp = it["speaker"]
        if sp is None:
            out.append(f'<div class="turn narration" lang="ja"><div class="bubbles">{boxes}</div></div>')
        else:
            side = sides.get(sp)
            if side is None or side == last_side:
                side = "l" if last_side == "r" else "r"
            sides[sp] = last_side = side
            key = portrait_key(sp)
            portraits[key] = portraits.get(key, 0) + 1
            out.append(
                f'<div class="turn {side}" data-speaker="{esc(sp)}">'
                f'<figure class="who"><img src="{esc(portrait_src(key))}" data-portrait="{esc(key)}" alt="" '
                f'width="96" height="128" decoding="async">'
                f'<figcaption lang="ja">{esc(sp)}</figcaption></figure>'
                f'<div class="bubbles" lang="ja">{boxes}</div></div>')
        i = j
    return "\n".join(out)


PAGE = """<!DOCTYPE HTML>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Binding Blade Script</title>
<link rel="stylesheet" href="{rel}css/style.css">
<link rel="icon" type="image/png" href="{rel}../img/favicon.ico">
<link rel="manifest" href="{rel}../manifest.webmanifest">
<link rel="apple-touch-icon" href="{rel}../img/icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="apple-mobile-web-app-title" content="Njörun">
<meta name="theme-color" content="#050302">
<script>try {{
  if (localStorage.getItem("furigana") === "1") document.documentElement.classList.add("furi");
  if (localStorage.getItem("english") === "1") document.documentElement.classList.add("eng");
}} catch (e) {{}}</script>
</head>
<body>
<header class="site">
<div class="bar">
<a class="all-games" href="{rel}../index.html">← Return to root</a>
<a class="title-group logo" href="{rel}index.html"><img src="{rel}img/logo.png" alt="Fire Emblem: The Binding Blade (封印の剣)" width="1200" height="532"></a>
<nav class="tools">{tools}</nav>
</div>
</header>
<div class="layout">
{sidebar}
<div class="main-col">
{body}
</div>
</div>
{scripts}
<script src="{rel}js/art.js"></script>
<footer class="site">
<p>Dialogue source: <a href="{source}"><span lang="ja">ファイアーエムブレム 封印の剣・マスターバイブル 会話集</span></a> (Pegasus Knight).</p>
<p>English translations of the dialogue and chapter titles are unofficial and written for this site.</p>
<p>Fire Emblem: The Binding Blade © Nintendo / Intelligent Systems. Unofficial fan site.</p>
</footer>
</body>
</html>
"""

TOGGLES = ('<button type="button" class="furi-toggle" aria-pressed="false" '
           'title="Show readings above kanji"><span class="knob"></span>Furigana</button>'
           '<button type="button" class="en-toggle" aria-pressed="false" '
           'title="Show the English translation instead of the Japanese text">'
           '<span class="knob"></span>English</button>')


def nav(idx, pages):
    lab = lambda i: pages[i][3]
    prev = f'<a class="prev" href="{pages[idx-1][1]}.html">← {lab(idx-1)}</a>' if idx else "<span></span>"
    nxt = f'<a class="next" href="{pages[idx+1][1]}.html">{lab(idx+1)} →</a>' if idx + 1 < len(pages) else "<span></span>"
    return f'<nav class="pager">{prev}<a class="up" href="../index.html">Contents</a>{nxt}</nav>'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write_art_js(WEB)
    (WEB / "img" / "portraits").mkdir(parents=True, exist_ok=True)
    stats, studied, portraits, script_data = [], [], {}, {}
    for idx, (stem, slug, label, title) in enumerate(PAGES):
        BOX_NO[0] = 0
        USED_GLOSS.clear()
        english = load_translations(slug)
        CURRENT_EN.clear()
        CURRENT_EN.update(english)
        raw_path = SRC / f"{stem}.html"
        if not raw_path.exists():
            print(f"MISSING source: {stem}.html")
            continue
        raw = raw_path.read_text(encoding="utf-8")
        scenes = [s for s in Fe6Parser(raw).scenes if s["items"]]
        boxes = sum(1 for s in scenes for i in s["items"] if i["t"] == "box")
        stats.append((slug, len(scenes), boxes))
        script_data[slug] = {"label": label, "title": title, "scenes": scenes}

        toc = "\n".join(f'<li><a href="#s{n}">{esc(tr(en.title, s["title"]))}</a></li>'
                         for n, s in enumerate(scenes, 1))
        h1 = f'<span class="num">{esc(label)}</span>{esc(title)}'
        parts = [nav(idx, PAGES), f"<h1>{h1}</h1>",
                 f'<details class="toc"><summary>Scenes ({len(scenes)})</summary><ol>{toc}</ol></details>',
                 "<main>"]
        for n, s in enumerate(scenes, 1):
            parts.append(f'<section class="scene" id="s{n}">')
            if s["title"]:
                parts.append(f'<h2><a href="#s{n}">{esc(tr(en.title, s["title"]))}</a></h2>')
            parts.append(render_scene(s, portraits))
            parts.append("</section>")
        parts += ["</main>", nav(idx, PAGES),
                  '<div class="gloss-backdrop" hidden></div>'
                  '<aside class="gloss" aria-live="polite" hidden><div class="gloss-head"><span>Translation</span>'
                  '<button type="button" class="gloss-close" aria-label="Close">×</button></div>'
                  '<div class="gloss-body"><p class="gloss-hint">Click a speech bubble to see its '
                  'translation and vocabulary.</p></div></aside>']

        texts, k = {}, 0
        for s in scenes:
            for it in s["items"]:
                if it["t"] == "box":
                    k += 1
                    texts[k] = "".join(v for line in it["lines"] for _, v in line)
        study = load_study(slug, texts)
        if study:
            studied.append(slug)

        (OUT / "gloss").mkdir(exist_ok=True)
        (OUT / "gloss" / f"{slug}.js").write_text(
            "window.GLOSS=" + json.dumps({g: GLOSSARY[g] for g in sorted(USED_GLOSS)},
                                         ensure_ascii=False, separators=(",", ":")) + ";\n"
            "window.EN=" + json.dumps(english, ensure_ascii=False, separators=(",", ":")) + ";\n"
            + ("window.STUDY=" + json.dumps(study, ensure_ascii=False, separators=(",", ":")) + ";\n"
               if study else ""),
            encoding="utf-8")
        scripts = f'<script src="gloss/{slug}.js"></script>\n<script src="../js/site.js"></script>'
        (OUT / f"{slug}.html").write_text(
            PAGE.format(title=title, rel="../", tools=TOGGLES, scripts=scripts,
                        body="\n".join(parts), source=SOURCE_URL,
                        sidebar=sidebar(f"{slug}.html", at_root=False)),
            encoding="utf-8")

    def li(p):
        stem, slug, label, title = p
        return (f'<li><a href="chapters/{slug}.html"><span class="num">{esc(label)}</span>'
                f'<span class="title">{esc(title)}</span></a></li>')
    toc_rows = "\n".join(li(p) for p in PAGES if p[1] not in BONUS_SLUGS)
    bonus_rows = "\n".join(li(p) for p in PAGES if p[1] in BONUS_SLUGS)
    owners, char_scenes, _pairs = parse_all()
    support_entries = character_entries(owners, char_scenes, href_prefix="supports/")
    support_grid = char_grid(support_entries, base_rel=0)
    body = ('<h1><span class="num">Fire Emblem</span>Binding Blade Japanese Script'
            '<span class="orig"><span lang="ja">ファイアーエムブレム　封印の剣</span></span></h1>'
            '<p class="lead">Every chapter\'s dialogue in the original Japanese. '
            'Hand-written study notes and English translations are in progress, chapter by chapter.</p>'
            f'<ol class="chapters">{toc_rows}</ol>'
            '<h2 class="idx">Bonus</h2>'
            f'<ol class="chapters">{bonus_rows}</ol>'
            '<h2 class="idx">Support Conversations</h2>'
            '<p class="lead">All 54 characters\' support conversations '
            '<span lang="ja">（支援会話）</span>. Click a character to see their support partners.</p>'
            f'{support_grid}')
    (WEB / "index.html").write_text(
        PAGE.format(title="Contents", rel="", tools="", scripts="", body=body, source=SOURCE_URL,
                    sidebar=""),  # the index already lists every chapter + the support grid, no need for the sidebar too
        encoding="utf-8")

    (ROOT / "data" / "fe6_script.json").write_text(
        json.dumps(script_data, ensure_ascii=False, indent=1), encoding="utf-8")

    placeholder = WEB / "img" / "placeholder.svg"
    if not placeholder.exists():
        thracia_placeholder = ROOT / "public" / "thracia" / "img" / "placeholder.svg"
        placeholder.write_text(thracia_placeholder.read_text(encoding="utf-8"), encoding="utf-8")
    rows = sorted(portraits.items(), key=lambda kv: (-kv[1], kv[0]))
    (WEB / "img" / "portraits" / "README.txt").write_text(
        "Drop portraits here as <name>.png (3:4, e.g. 48x64 or 96x128).\n"
        "Then re-run: python3 tools/build_fe6.py\n"
        "Any missing file falls back to img/placeholder.svg.\n\n"
        "file name\ttimes used\n" + "\n".join(f"{k}.png\t{v}" for k, v in rows) + "\n", encoding="utf-8")

    for slug, scenes, boxes in stats:
        print(f"{slug:10} scenes={scenes:3} boxes={boxes:4}")
    print("hand-written vocabulary + grammar notes:", " ".join(studied) or "none")
    if STUDY_PROBLEMS:
        for p in STUDY_PROBLEMS:
            print("STUDY:", p)


if __name__ == "__main__":
    main()
