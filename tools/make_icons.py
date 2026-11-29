#!/usr/bin/env python3
"""Draw the home-screen / app icons into public/img/: "GMN" in gold Space Mono
on the site's near-black, with the same scan lines as the main-page title.

Needs Pillow and Space Mono Bold (SIL OFL) at .cache/SpaceMono-Bold.ttf:
    curl -L -o .cache/SpaceMono-Bold.ttf https://github.com/google/fonts/raw/main/ofl/spacemono/SpaceMono-Bold.ttf
    python3 tools/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / ".cache" / "SpaceMono-Bold.ttf"
OUT = ROOT / "public" / "img"
BG = (5, 3, 2)
GOLD = (227, 198, 107)
RED = (192, 57, 43)
TEXT = "GMN"
BIG = 1024                     # draw large, scale down per size


def icon():
    im = Image.new("RGB", (BIG, BIG), BG)
    # faint warm lift towards the top, like the page background
    top = Image.linear_gradient("L").resize((BIG, BIG)).point(lambda v: 255 - v)
    im.paste(Image.new("RGB", (BIG, BIG), (24, 16, 11)), mask=top.point(lambda v: v // 2))

    font = ImageFont.truetype(str(FONT), 330)
    d = ImageDraw.Draw(im)
    l, t, r, b = d.textbbox((0, 0), TEXT, font=font)
    x, y = (BIG - (r - l)) // 2 - l, (BIG - (b - t)) // 2 - t

    glow = Image.new("RGB", (BIG, BIG), (0, 0, 0))
    ImageDraw.Draw(glow).text((x, y), TEXT, font=font, fill=GOLD)
    glow = glow.filter(ImageFilter.GaussianBlur(28)).point(lambda v: v * 0.45)
    im.paste(glow, mask=glow.convert("L"))                  # soft gold glow behind the letters

    d = ImageDraw.Draw(im)
    d.text((x - 10, y), TEXT, font=font, fill=RED)          # glitch split, as on the title
    d.text((x + 6, y), TEXT, font=font, fill=GOLD)
    d.text((x, y), TEXT, font=font, fill=GOLD)

    # scan lines across the whole tile
    lines = Image.new("L", (BIG, BIG), 0)
    ld = ImageDraw.Draw(lines)
    for yy in range(0, BIG, 12):
        ld.rectangle((0, yy + 8, BIG, yy + 11), fill=110)
    im.paste(Image.new("RGB", (BIG, BIG), BG), mask=lines)
    return im


def main():
    im = icon()
    for size in (180, 192, 512):
        im.resize((size, size), Image.LANCZOS).save(OUT / f"icon-{size}.png", optimize=True)
    print("wrote icon-180.png, icon-192.png, icon-512.png to", OUT)


if __name__ == "__main__":
    main()
