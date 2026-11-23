"""Parser for FE12's (New Mystery of the Emblem) dialogue source pages -
pegasusknight.com's /wiki/fe12/ PukiWiki walkthrough, 章別会話 ("chapter
conversations") section. See tools/fetch_fe12_source.py for why this is the
source (no clean "Master Bible" transcription exists for this game) and its
caveats (community-edited prose, not structured per-speaker HTML).

Page shape, from inspecting a fetched page's raw HTML:
  <div id="body">
  <p><a href="...">章別会話</a></p>                  <- breadcrumb, dropped
  <h2 id="content_N_0">HEADING<a class="anchor_super" ...>&dagger;</a></h2>
  <div class="contents"> ... </div>                  <- page TOC, ONLY after
                                                          the first heading; dropped
  <div class="jumpmenu">...</div>                     <- "back to top", dropped
  <h2/h3/h4 id="content_N_M">HEADING<a class="anchor_super"...>...</h2>  <- scene boundary
  <p>（場所）<br />narration text...▼<br />more...▼<br /></p>   <- narration, optionally
                                                          with a leading "(place)" stage
                                                          direction on the same paragraph
  <dl class="list1 list-indent1">
    <dt>[Speaker]</dt><dd>line one<br />line two...▼<br />next window...▼</dd>
    <dt>[Other]</dt><dd>...</dd>
  </dl>
  ...
  <h2 id="content_N_K">コメント...</h2>                <- reader comments start here;
                                                          everything from here on is dropped
  </div>

Window boundaries are marked with "▼" (the game's "press a button to
continue" glyph) inline in the text, at the end of a line - not a dedicated
tag like other games' <span class="keywait">, so it's handled as part of
add_text() itself rather than the tag dispatcher. "[ナレーション]" as a <dt>
speaker is narration written in dialogue-block form; treated the same as an
unattributed <p>.
"""
import html
import re

TOKEN = re.compile(r"<[^>]*>|[^<]+")
TAG = re.compile(r"<\s*(/?)\s*([A-Za-z0-9]+)([^>]*)>")
CLASS = re.compile(r'class="([^"]*)"')
ID = re.compile(r'''id=["']?([^"'\s>]+)''')
PLACE = re.compile(r"^（([^）]+)）\s*")   # leading "（place）"
KEYWAIT = "▼"                                     # ▼


class Fe12Parser:
    def __init__(self, text):
        self.scenes = []
        self.scene = None
        self.speaker = None
        self.lines = []
        self.buf = []
        self.capture = None       # (label, [text pieces]) for h2/h3/h4/dt
        self.in_p = False
        self.expect_place = True  # only checked for the first text in a <p>
        self.skip_depth = 0       # >0 while skipping (page TOC, script chrome, region-plugin labels - see tag())
        self.skip_tag = None      # which tag name's close decrements skip_depth
        self.in_dagger = False    # inside a heading's <a class="anchor_super">...</a> permalink, ignore its text
        self.run(self._extract_body(text))
        self.flush_window()

    @staticmethod
    def _extract_body(text):
        start = text.find('id="body"')
        if start == -1:
            return ""
        start = text.find(">", start) + 1
        # reader comments close out every page; nothing after this is game content
        m = re.search(r'<h[234][^>]*>\s*コメント', text[start:])
        end = start + m.start() if m else len(text)
        return text[start:end]

    # ------------------------------------------------------------- content --
    def new_scene(self, title):
        self.flush_window()
        self.scene = {"title": title, "sub": "", "items": []}
        self.scenes.append(self.scene)
        self.speaker = None

    def emit(self, item):
        if self.scene is None:
            return   # stray content before the page's first real heading (breadcrumb, jumpmenu stubs): drop it
        self.scene["items"].append(item)

    def flush_line(self):
        if self.buf:
            self.lines.append(self.buf)
            self.buf = []

    def flush_window(self):
        self.flush_line()
        lines = [l for l in self.lines if any(v.strip() for _, v in l)]
        self.lines = []
        if lines:
            self.emit({"t": "box", "speaker": self.speaker, "tag": "", "lines": lines})

    def add_text(self, text):
        text = text.replace("\r", "").replace("\n", "")
        if self.in_p and self.expect_place:
            self.expect_place = False
            m = PLACE.match(text)
            if m:
                place = m.group(1).strip()
                if place:
                    self.emit({"t": "note", "kind": "dir", "text": f"（{place}）"})
                text = text[m.end():]
        while KEYWAIT in text:
            before, text = text.split(KEYWAIT, 1)
            if before.strip():
                self.buf.append(("text", before))
            self.flush_window()
        if text:
            self.buf.append(("text", text))

    def run(self, body):
        for tok in TOKEN.findall(body):
            if tok.startswith("<"):
                m = TAG.match(tok)
                if not m:
                    continue
                closing, name, attrs = m.group(1) == "/", m.group(2).lower(), m.group(3)
                self.tag(name, closing, attrs)
            else:
                if self.skip_depth:
                    continue
                text = html.unescape(tok)
                if self.capture is not None:
                    if not self.in_dagger:
                        self.capture[1].append(text)
                else:
                    self.add_text(text)

    def tag(self, name, closing, attrs):
        if self.skip_depth:
            if name == self.skip_tag:
                self.skip_depth += -1 if closing else 1
            return

        cls = (CLASS.search(attrs) or [None, None])[1]
        tid = (ID.search(attrs) or [None, None])[1]
        if name == "div" and not closing and cls and ("contents" in cls.split() or "jumpmenu" in cls.split()):
            self.skip_depth, self.skip_tag = 1, "div"
            return
        if name == "script" and not closing:
            self.skip_depth, self.skip_tag = 1, "script"
            return
        # PukiWiki's #region (collapsible branch text) plugin: its toggle
        # button is pure UI chrome (skip it), but its collapsed-state label
        # (rgn_summary) is the actual branch condition (e.g. "if the
        # protagonist is female") - worth keeping as a note, not discarding.
        # rgn_content* (the nested real dialogue) is NOT matched here, so it
        # parses normally.
        if not closing and tid and re.match(r"rgn_(button|bracket)\d*$", tid):
            self.skip_depth, self.skip_tag = 1, name
            return
        if not closing and tid and re.match(r"rgn_summary\d*$", tid):
            self.flush_window()
            self.capture = ("td", [])
            return

        if self.capture is not None:
            label = self.capture[0]
            if label in ("h2", "h3", "h4") and name == "a" and not closing and cls and "anchor_super" in cls.split():
                self.in_dagger = True
                return
            if label in ("h2", "h3", "h4") and name == "a" and closing and self.in_dagger:
                self.in_dagger = False
                return
            if closing and name == label:
                text = "".join(self.capture[1]).strip()
                self.capture = None
                if label in ("h2", "h3", "h4"):
                    self.new_scene(text)
                elif label == "dt":
                    name_ = text.strip("[]")
                    self.speaker = None if name_ == "ナレーション" else name_
                elif label == "td" and text:
                    self.emit({"t": "note", "kind": "cond", "text": text})
            return

        if name in ("h2", "h3", "h4") and not closing:
            self.flush_window()
            self.capture = (name, [])
        elif name == "dt" and not closing:
            self.flush_window()
            self.capture = ("dt", [])
        elif name == "dd" and not closing:
            self.flush_window()
        elif name == "p" and not closing:
            self.flush_window()
            self.in_p, self.expect_place = True, True
        elif name == "p" and closing:
            self.flush_window()
            self.in_p = False
        # div/ul/li/dl/a (outside the special cases above), hr, span: no-op.
