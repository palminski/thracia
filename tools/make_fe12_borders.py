#!/usr/bin/env python3
"""Draw FE12's pixel border pieces into public/fe12/img/border/.

- edge-*.png   the hand-drawn panel frame's own edges, cut from it (header
               bottom, footer top, column sides)
- texture.png  dark-navy splotch fill (Thracia's tile, tools/make_borders.py)

The translation panel's frame is hand-drawn (public/fe12/img/new-border.png)
and used as-is by the CSS; this script only reads it. Re-run after editing it.

Everything is drawn at 1px per game pixel and scaled up by SCALE; the CSS
shows it with image-rendering: pixelated.

    python3 tools/make_fe12_borders.py   # needs Pillow
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_borders  # noqa: E402  (shared splotch texture)

OUT = Path(__file__).resolve().parent.parent / "public" / "fe12" / "img" / "border"
SCALE = 2

SPRITE = OUT.parent / "new-border.png"   # hand-drawn panel frame, 1px per game pixel
MID_X, MID_Y = 13, 17                     # a column / row inside the sprite's repeating edges

# four dark-navy shades for the splotch fill (--column #060d15)
SHADES = [(0x04, 0x08, 0x0e), (0x06, 0x0d, 0x15), (0x09, 0x12, 0x1c), (0x0c, 0x17, 0x24)]

def save(im, name):
    im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST).save(OUT / name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # edge strips cut from the hand-drawn panel frame, so the header, footer
    # and column sides match it exactly (transparent pixels trimmed off)
    sprite = Image.open(SPRITE).convert("RGBA")
    w, h = sprite.size

    def trim(strip):
        return strip.crop(strip.getbbox())

    save(trim(sprite.crop((MID_X, 0, MID_X + 1, MID_Y))), "edge-top.png")          # footer top
    save(trim(sprite.crop((MID_X, MID_Y + 1, MID_X + 1, h))), "edge-bottom.png")   # header bottom
    save(trim(sprite.crop((0, MID_Y, MID_X, MID_Y + 1))), "edge-left.png")         # column sides
    save(trim(sprite.crop((MID_X + 1, MID_Y, w, MID_Y + 1))), "edge-right.png")

    save(make_borders.texture(SHADES), "texture.png")
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.png"))), "to", OUT)


if __name__ == "__main__":
    main()
