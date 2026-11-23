#!/usr/bin/env python3
"""Draw FE12's pixel border strips and window texture into
public/fe12/img/border/, fully procedurally (no hand-drawn frame.png needed
yet - reuses Thracia's own corner-ornament/edge-stripe/splotch-texture
approach from tools/make_borders.py, just in FE12's own darker-blue palette).
If a hand-drawn public/fe12/img/frame.png shows up later, switch this game
over to the FE4/FE6-style script (derive edges/texture from it) instead.

    python3 tools/make_fe12_borders.py   # needs Pillow
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_borders  # noqa: E402  (shared corner ornament + splotch texture)

OUT = Path(__file__).resolve().parent.parent / "public" / "fe12" / "img" / "border"
make_borders.OUT = OUT
SCALE = 2

# deep midnight-blue stripes (darker/cooler than FE4's navy), near-black gaps
K, P, G, M = (0, 0, 0), (0x16, 0x22, 0x34), (0x6a, 0x8f, 0xc2), (0x22, 0x30, 0x46)
make_borders.STRIPE = [K, P, G, M, P, K, P]
make_borders.W = len(make_borders.STRIPE)

# four dark-navy shades for the splotch fill (--column #060d15)
SHADES = [(0x04, 0x08, 0x0e), (0x06, 0x0d, 0x15), (0x09, 0x12, 0x1c), (0x0c, 0x17, 0x24)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    make_borders.SCALE = SCALE

    h = make_borders.Image.new("RGB", (1, make_borders.W))
    for y, c in enumerate(reversed(make_borders.STRIPE)):
        h.putpixel((0, y), c)
    make_borders.save(h, "edge-bottom.png")
    make_borders.save(h.transpose(make_borders.Image.FLIP_TOP_BOTTOM), "edge-top.png")

    left = make_borders.Image.new("RGB", (make_borders.W, 1))
    for x, c in enumerate(make_borders.STRIPE):
        left.putpixel((x, 0), c)
    make_borders.save(left, "edge-left.png")
    make_borders.save(left.transpose(make_borders.Image.FLIP_LEFT_RIGHT), "edge-right.png")

    C = make_borders.W + make_borders.OUT_PX
    n = 2 * C + 1
    frame = make_borders.Image.new("RGBA", (n, n), make_borders.CLEAR)
    make_borders.CODES = {".": make_borders.CLEAR, "K": K + (255,), "P": P + (255,),
                           "G": G + (255,), "M": M + (255,)}
    c = make_borders.corner()
    frame.paste(c, (0, 0))
    frame.paste(c.transpose(make_borders.Image.FLIP_LEFT_RIGHT), (C + 1, 0))
    frame.paste(c.transpose(make_borders.Image.FLIP_TOP_BOTTOM), (0, C + 1))
    frame.paste(c.transpose(make_borders.Image.ROTATE_180), (C + 1, C + 1))
    for i, col in enumerate(make_borders.STRIPE, start=make_borders.OUT_PX):
        for xy in ((C, i), (C, n - 1 - i), (i, C), (n - 1 - i, C)):
            frame.putpixel(xy, col + (255,))
    if not (OUT / "frame.png").exists():
        make_borders.save(frame, "frame.png")
    make_borders.save(make_borders.texture(shades=SHADES), "texture.png")
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.png"))), "to", OUT)


if __name__ == "__main__":
    main()
