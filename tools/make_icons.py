#!/usr/bin/env python3
"""Build the home-screen / installed-app icons in public/img/ from the 16x16
pixel-art favicon (public/img/favicon.ico, PNG data), scaled up by whole
numbers with no smoothing so the pixels stay crisp, centred on the site's
near-black.

- icon-180.png   iPad / iPhone home screen (apple-touch-icon)
- icon-192.png, icon-512.png   other installs (manifest)
- icon-maskable-512.png        smaller artwork inside Android's crop-safe zone

    python3 tools/make_icons.py   # needs Pillow
"""
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "public" / "img"
SRC = OUT / "favicon.ico"
BG = (5, 3, 2, 255)


def icon(size, fill):
    """The favicon scaled by the largest whole number that keeps it within
    `fill` of the tile, centred on the background."""
    art = Image.open(SRC).convert("RGBA")
    scale = max(1, int(size * fill) // max(art.size))
    art = art.resize((art.width * scale, art.height * scale), Image.NEAREST)
    tile = Image.new("RGBA", (size, size), BG)
    tile.alpha_composite(art, ((size - art.width) // 2, (size - art.height) // 2))
    return tile.convert("RGB")


def main():
    for size in (180, 192, 512):
        icon(size, 0.9).save(OUT / f"icon-{size}.png", optimize=True)
    icon(512, 0.75).save(OUT / "icon-maskable-512.png", optimize=True)
    print("wrote icon-180.png, icon-192.png, icon-512.png, icon-maskable-512.png to", OUT)


if __name__ == "__main__":
    main()
