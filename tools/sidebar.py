"""Left-hand chapter/bonus navigation sidebar, shared by every game's build
script so the markup lives in one place instead of being hand-copied per game.

    from sidebar import render_sidebar
    render_sidebar(
        chapters=[("ch01.html", "Chapter 1"), ("ch02.html", "Chapter 2"), ...],
        bonus=[("shop.html", "Shops"), ("grammar.html", "Grammar", "hidden-wip"), ...],
        current_href="ch02.html",                      # this page's own link, for highlighting
        extra=("../supports/index.html", "Support Conversations"),  # FE6 only
    )

Each chapters/bonus entry is (href, label) or (href, label, extra_li_class) - the
third, optional element adds a class to that <li> (e.g. "hidden-wip" to keep an
entry in the markup but hide it via CSS without deleting it from the build).

Every href is passed in already resolved relative to the page being built -
this module just renders markup, it knows nothing about any game's folder
layout.
"""
import html


def esc(s):
    return html.escape(s, quote=True)


def render_sidebar(chapters, current_href, bonus=None, extra=None, extra_current=False):
    def li(entry):
        href, label = entry[0], entry[1]
        classes = (["current"] if href == current_href else []) + list(entry[2:])
        cls = f' class="{esc(" ".join(classes))}"' if classes else ""
        return f'<li{cls}><a href="{esc(href)}">{esc(label)}</a></li>'

    parts = ['<nav class="side-nav" aria-label="Chapters">']
    if chapters:
        parts.append('<h2>Chapters</h2><ol>' + "".join(li(e) for e in chapters) + "</ol>")
    if bonus:
        parts.append('<h2>Bonus</h2><ol>' + "".join(li(e) for e in bonus) + "</ol>")
    if extra:
        href, label = extra
        cls = "side-extra current" if extra_current else "side-extra"
        parts.append(f'<a class="{cls}" href="{esc(href)}">{esc(label)} →</a>')
    parts.append("</nav>")
    return "".join(parts)
