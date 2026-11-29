#!/usr/bin/env python3
"""Build the FE12 (New Mystery of the Emblem) script site: public/fe12/.

Reads source/fe12/*.html (UTF-8, saved from pegasusknight.com's /wiki/fe12/
PukiWiki walkthrough - see tools/fetch_fe12_source.py for why this game has
no clean "Master Bible" transcription like the other games, and
tools/fe12_parser.py for the page format) and writes public/fe12/index.html
+ chapters/*.html. Same mechanism as tools/build_fe4.py/build_fe6.py: no
central vocab/grammar reference pages, per-bubble study notes if present
show vocab + grammar the same way.

Two wiki sub-pages (会話イベント（男主人公関連／女主人公関連）) are index
pages linking out to individual support-conversation pages, not the
conversations themselves - that's FE12's equivalent of FE6's 143-pair
support system, a separate future pass, so they're deliberately left out
of PAGES below (their source HTML is still fetched and saved, just unused).

    python3 tools/build_fe12.py
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import en  # noqa: E402
from fe12_parser import Fe12Parser  # noqa: E402
from corner_art import write_art_js  # noqa: E402
from sidebar import render_sidebar  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "fe12"
STUDY = ROOT / "study" / "fe12"
WEB = ROOT / "public" / "fe12"
OUT = WEB / "chapters"
SOURCE_URL = "https://www.pegasusknight.com/wiki/fe12/%E7%AB%A0%E5%88%A5%E4%BC%9A%E8%A9%B1"

# (slug, Japanese label, English title)
BONUS_SLUGS = {"common", "epilogue", "afterward", "akaneia1", "akaneia2", "akaneia3", "akaneia4",
               "extra1", "extra2", "extra3"}
PAGES = [
    ("common", "全章共通", "Common to All Chapters"),
    ("prologue1", "前日編1", "Prologue 1: Encounter"),
    ("prologue2", "前日編2", "Prologue 2: The Young Knights"),
    ("prologue3", "前日編3", "Prologue 3: Training Begins"),
    ("prologue4", "前日編4", "Prologue 4: New Comrades"),
    ("prologue5", "前日編5", "Prologue 5: The March"),
    ("prologue6", "前日編6", "Prologue 6: Bonds"),
    ("prologue7", "前日編7", "Prologue 7: The Final Trial"),
    ("prologue8", "前日編8", "Prologue 8: Assassination of the Hero-King"),
    ("ch01", "第1章", "The Gruenia Expedition"),
    ("ch02", "第2章", "Rebellion in Macedon"),
    ("ch03", "第3章", "The Abducted Princess"),
    ("ch03x", "第3章外伝", "Shadows at Work"),
    ("ch04", "第4章", "Joy and Sorrow"),
    ("ch05", "第5章", "The Liberation of Gruenia"),
    ("ch06", "第6章", "Nest of Evil"),
    ("ch06x", "第6章外伝", "The Mercenary Company"),
    ("ch07", "第7章", "The Crimson Swordsman"),
    ("ch08", "第8章", "Soulful Bridge"),
    ("ch09", "第9章", "Sanctuary of Magic"),
    ("ch10", "第10章", "Two Sorcerers"),
    ("ch10x", "第10章外伝", "The Mask Laughs"),
    ("ch11", "第11章", "The Path of Anri"),
    ("ch12", "第12章", "Graveyard of the Fire Dragon"),
    ("ch13", "第13章", "Land of Ice"),
    ("ch13x", "第13章外伝", "Amidst the White Darkness"),
    ("ch14", "第14章", "The Revealed Truth"),
    ("ch15", "第15章", "The Prince's Return"),
    ("ch16", "第16章", "Retaking the Capital"),
    ("ch16x", "第16章外伝", "Reunion"),
    ("ch17", "第17章", "The Fall of Gra"),
    ("ch18", "第18章", "Battle at the Pass"),
    ("ch19", "第19章", "The Final Battle"),
    ("ch20", "第20章", "The Dark Emperor"),
    ("ch20x", "第20章外伝", "Bottom of the Deep Abyss"),
    ("ch21", "第21章", "Valley of the Wyverns"),
    ("ch22", "第22章", "Altar of the Dragon"),
    ("ch23", "第23章", "The Dark Pontifex, Again"),
    ("final", "終章", "Light and Shadow"),
    ("epilogue", "", "Epilogue"),
    ("afterward", "", "After the Credits"),
    ("akaneia1", "", "Akaneia Chronicles: The Fall of the Palace"),
    ("akaneia2", "", "Akaneia Chronicles: The Red Dracoknight"),
    ("akaneia3", "", "Akaneia Chronicles: Band of Righteous Thieves"),
    ("akaneia4", "", "Akaneia Chronicles: Where It All Began"),
    ("extra1", "", "Side Story: Wind and Thunder"),
    ("extra2", "", "Side Story: The Assassin"),
    ("extra3", "", "Side Story: Those Bound by the Sword"),
]


def sidebar(current_href, at_root):
    prefix = "chapters/" if at_root else ""
    chapters = [(f"{prefix}{slug}.html", f"{label} {title}".strip())
                for slug, label, title in PAGES if slug not in BONUS_SLUGS]
    bonus = [(f"{prefix}{slug}.html", f"{label} {title}".strip())
             for slug, label, title in PAGES if slug in BONUS_SLUGS]
    return render_sidebar(chapters, current_href, bonus=bonus)


BOX_NO = [0]


def esc(s):
    return html.escape(s, quote=True)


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
    path, out = ROOT / "translations" / "fe12" / f"{slug}.txt", {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            n, _, text = line.partition("\t")
            if n.strip().isdigit() and text.strip():
                out[int(n)] = text.strip()
    return out


CURRENT_EN = {}

TOKENS, GLOSSARY = {}, []
if (ROOT / "data" / "fe12_tokens.json").exists():
    TOKENS = json.loads((ROOT / "data" / "fe12_tokens.json").read_text(encoding="utf-8"))
    GLOSSARY = json.loads((ROOT / "data" / "fe12_glossary.json").read_text(encoding="utf-8"))
USED_GLOSS = set()


def ruby(text):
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
    return speaker.replace("（", "(").replace("）", ")").replace("/", "／").replace("?", "？")


def portrait_src(key):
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


FEMALE_PROTAG = {"主人公", "クリス"}


def render_scene(scene, portraits):
    """Most "if the protagonist is female" cond notes in this script mark a
    single swapped-out line: Kris's own (implicitly male) line, then the
    note, then Kris's female-voiced version of that same line - both shown
    one after another since the wiki transcribes every branch for
    completeness, not just the one the reader's save file would hit. We tag
    that pair with "branch-m"/"branch-f" turn classes so the client-side
    gender toggle (see js/site.js) can show only one, instead of both lines
    appearing permanently stacked.

    Deliberately narrow in scope: only the two-sided Kris-voice swap is
    tagged. A handful of messier spots elsewhere in the script (an NPC's
    *own* reaction line also changing shape across the branch, or a
    hairstyle-vanity joke with 3 variants that never actually involve Kris
    as a speaker) are left exactly as before - both/all variants always
    visible - rather than risk mis-pairing lines that don't line up 1:1.
    """
    out, i, items = [], 0, scene["items"]
    sides, last_side = {}, "r"
    branch = None       # None | "f" - applies only to the very next turn, then consumed
    protag_side = None  # side used by the most recent Kris turn
    force_side = None   # one-shot: the paired female turn must land on the same
                         # side as the male turn it replaces, not whatever side
                         # the normal same-speaker-twice-in-a-row alternation
                         # would otherwise pick (which would flip it)
    while i < len(items):
        it = items[i]
        if it["t"] == "note":
            fn = {"cond": en.cond}.get(it["kind"], en.direction)
            paired = False
            if it["kind"] == "cond":
                if "女性" in it["text"]:
                    prev = items[i - 1] if i > 0 else None
                    paired = bool(prev and prev["t"] == "box" and prev["speaker"] in FEMALE_PROTAG and out)
                    if paired:
                        out[-1] = out[-1].replace('<div class="turn ', '<div class="turn branch-m ', 1)
                        force_side = protag_side
                    branch = "f"
                elif "男性" in it["text"]:
                    branch = None
            # skip rendering the note text when it's one half of a clean
            # branch-m/branch-f pair - the toggle + portrait swap already
            # make that obvious, so the "if the protagonist is female"
            # caption would just be redundant. Edge cases that *don't* get
            # a branch tag (no toggle indicator exists for them) still show
            # their note as before - it's the only context they have.
            if not paired:
                out.append(f'<p class="note note-{it["kind"]}">{esc(tr(fn, it["text"]))}</p>')
            i += 1
            continue
        j = i
        while j < len(items) and items[j]["t"] == "box" and items[j]["speaker"] == it["speaker"]:
            j += 1
        boxes = "\n".join(box_html(b) for b in items[i:j])
        sp = it["speaker"]
        if sp is None:
            out.append(f'<div class="turn narration" lang="ja"><div class="bubbles">{boxes}</div></div>')
        else:
            if force_side is not None and sp in FEMALE_PROTAG:
                side = force_side
            else:
                side = sides.get(sp)
                if side is None or side == last_side:
                    side = "l" if last_side == "r" else "r"
            sides[sp] = last_side = side
            if sp in FEMALE_PROTAG:
                protag_side = side
            # the player-gendered avatar: show the female sprite for any
            # dialogue inside a "protagonist is female" branch (see the
            # cond-note handling above), the male one otherwise. js/site.js
            # additionally re-points *every* Kris portrait (branch or not)
            # to match the gender toggle at runtime - this build-time choice
            # only matters as the no-JS/initial-paint default.
            is_female_turn = branch == "f" and sp in FEMALE_PROTAG
            key = portrait_key(sp) + ("_f" if is_female_turn else "")
            portraits[key] = portraits.get(key, 0) + 1
            branch_cls = " branch-f" if is_female_turn else ""
            out.append(
                f'<div class="turn {side}{branch_cls}" data-speaker="{esc(sp)}">'
                f'<figure class="who"><img src="{esc(portrait_src(key))}" data-portrait="{esc(key)}" alt="" '
                f'width="96" height="128" decoding="async">'
                f'<figcaption lang="ja">{esc(sp)}</figcaption></figure>'
                f'<div class="bubbles" lang="ja">{boxes}</div></div>')
        branch = None        # one-shot: consumed (or discarded) by this turn either way, narration included
        force_side = None
        i = j
    return "\n".join(out)


PAGE = """<!DOCTYPE HTML>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | New Mystery of the Emblem Script</title>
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
  if (localStorage.getItem("krisFemale") === "1") document.documentElement.classList.add("kris-f");
}} catch (e) {{}}</script>
</head>
<body>
<header class="site">
<div class="bar">
<a class="all-games" href="{rel}../index.html">← Return to root</a>
<a class="title-group logo" href="{rel}index.html"><img src="{rel}img/Logo.png" alt="Fire Emblem: New Mystery of the Emblem (新・紋章の謎)" width="471" height="215"></a>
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
<p>Dialogue source: <a href="{source}"><span lang="ja">ファイアーエムブレム 新・紋章の謎 攻略Wiki・章別会話</span></a> (community wiki, pegasusknight.com) - not an official transcription; coverage and accuracy can vary by chapter.</p>
<p>English translations of the dialogue and chapter titles are unofficial and written for this site.</p>
<p>Fire Emblem: New Mystery of the Emblem © Nintendo / Intelligent Systems. Unofficial fan site.</p>
</footer>
</body>
</html>
"""

TOGGLES = ('<button type="button" class="furi-toggle" aria-pressed="false" '
           'title="Show readings above kanji"><span class="knob"></span>Furigana</button>'
           '<button type="button" class="en-toggle" aria-pressed="false" '
           'title="Show the English translation instead of the Japanese text">'
           '<span class="knob"></span>English</button>'
           '<button type="button" class="kris-toggle" aria-pressed="false" '
           'title="Kris is a player-named, player-gendered avatar - switch which voice lines show">'
           '<span class="knob"></span>Female Kris</button>')


def nav(idx, pages):
    lab = lambda i: pages[i][2]
    prev = f'<a class="prev" href="{pages[idx-1][0]}.html">← {lab(idx-1)}</a>' if idx else "<span></span>"
    nxt = f'<a class="next" href="{pages[idx+1][0]}.html">{lab(idx+1)} →</a>' if idx + 1 < len(pages) else "<span></span>"
    return f'<nav class="pager">{prev}<a class="up" href="../index.html">Contents</a>{nxt}</nav>'


def main():
    write_art_js(WEB)
    OUT.mkdir(parents=True, exist_ok=True)
    (WEB / "img" / "portraits").mkdir(parents=True, exist_ok=True)
    stats, studied, portraits, script_data = [], [], {}, {}
    for idx, (slug, label, title) in enumerate(PAGES):
        BOX_NO[0] = 0
        USED_GLOSS.clear()
        english = load_translations(slug)
        CURRENT_EN.clear()
        CURRENT_EN.update(english)
        raw_path = SRC / f"{slug}.html"
        if not raw_path.exists():
            print(f"MISSING source: {slug}.html")
            continue
        raw = raw_path.read_text(encoding="utf-8")
        scenes = [s for s in Fe12Parser(raw).scenes if s["items"]]
        boxes = sum(1 for s in scenes for i in s["items"] if i["t"] == "box")
        stats.append((slug, len(scenes), boxes))
        script_data[slug] = {"label": label, "title": title, "scenes": scenes}

        toc = "\n".join(f'<li><a href="#s{n}">{esc(tr(en.title, s["title"]))}</a></li>'
                         for n, s in enumerate(scenes, 1))
        h1 = f'<span class="num">{esc(label)}</span>{esc(title)}' if label else f'<span class="num">{esc(title)}</span>'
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
        slug, label, title = p
        t = f'<span class="title">{esc(title)}</span>'
        num = f'<span class="num">{esc(label)}</span>' if label else ""
        return f'<li><a href="chapters/{slug}.html">{num}{t}</a></li>'
    toc_rows = "\n".join(li(p) for p in PAGES if p[0] not in BONUS_SLUGS)
    bonus_rows = "\n".join(li(p) for p in PAGES if p[0] in BONUS_SLUGS)
    translated = sum(1 for slug, _, _ in PAGES if load_translations(slug))
    body = ('<h1><span class="num">Fire Emblem</span>New Mystery of the Emblem Japanese Script'
            '<span class="orig"><span lang="ja">ファイアーエムブレム　新・紋章の謎</span></span></h1>'
            '<p class="lead">Every chapter\'s dialogue in the original Japanese. '
            '<strong>Unlike the other games on this site, no official script archive exists for '
            'New Mystery of the Emblem</strong> - this is transcribed from a community wiki '
            '(pegasusknight.com), not a clean master transcription, so coverage and accuracy can '
            'vary by chapter; see the footer for the source. '
            f'{translated} of {len(PAGES)} pages translated so far.</p>'
            f'<ol class="chapters">{toc_rows}</ol>'
            '<h2 class="idx">Bonus</h2>'
            f'<ol class="chapters">{bonus_rows}</ol>')
    (WEB / "index.html").write_text(
        PAGE.format(title="Contents", rel="", tools="", scripts="", body=body, source=SOURCE_URL,
                    sidebar=""),  # the index already lists every chapter, no need for the sidebar too
        encoding="utf-8")

    (ROOT / "data" / "fe12_script.json").write_text(
        json.dumps(script_data, ensure_ascii=False, indent=1), encoding="utf-8")

    placeholder = WEB / "img" / "placeholder.svg"
    if not placeholder.exists():
        thracia_placeholder = ROOT / "public" / "thracia" / "img" / "placeholder.svg"
        placeholder.write_text(thracia_placeholder.read_text(encoding="utf-8"), encoding="utf-8")
    rows = sorted(portraits.items(), key=lambda kv: (-kv[1], kv[0]))
    (WEB / "img" / "portraits" / "README.txt").write_text(
        "Drop portraits here as <name>.png (3:4, e.g. 48x64 or 96x128).\n"
        "Then re-run: python3 tools/build_fe12.py\n"
        "Any missing file falls back to img/placeholder.svg.\n\n"
        "file name\ttimes used\n" + "\n".join(f"{k}.png\t{v}" for k, v in rows) + "\n", encoding="utf-8")

    for slug, scenes, boxes in stats:
        print(f"{slug:12} scenes={scenes:3} boxes={boxes:4}")
    print("hand-written vocabulary + grammar notes:", " ".join(studied) or "none")
    print(f"translated pages: {translated}/{len(PAGES)}")
    if STUDY_PROBLEMS:
        for p in STUDY_PROBLEMS:
            print("STUDY:", p)


if __name__ == "__main__":
    main()
