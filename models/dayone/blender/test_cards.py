"""Grey silhouette test cards (until the lead drops real ones in video_1/tmp/coord/test_cards/): the cast's design
space (600x1000, soles at (300, 975), crown at y = 25), adult ~3.2 heads, child ~2.85, thick plum outline.

usage: py models/dayone/blender/test_cards.py      (writes video_1/tmp/world/cards/sil_{man,woman,child}.png)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TMP  # noqa: E402

INK = (36, 23, 38, 255)


def figure(kind):
    S = 2
    im = Image.new("RGBA", (600 * S, 1000 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    heads = 3.2 if kind != "child" else 2.85
    hh = 950 / heads
    top = 25
    wid = {"man": 1.0, "woman": 0.9, "child": 1.0}[kind]
    body = (150, 152, 164, 255); skin = (196, 196, 204, 255); dark = (120, 122, 136, 255)
    lw = int(12 * S)

    def E(box, fill):
        d.ellipse([v * S for v in box], fill=fill, outline=INK, width=lw)

    def Rr(box, fill, r=20):
        d.rounded_rectangle([v * S for v in box], radius=r * S, fill=fill, outline=INK, width=lw)
    hw = hh * 0.42 * (1.05 if kind == "child" else 1.0)
    # legs
    leg_top = top + hh * (1.95 if kind != "child" else 1.85)
    Rr([300 - 70 * wid, leg_top, 300 - 8, 945], dark, 10)
    Rr([300 + 8, leg_top, 300 + 70 * wid, 945], dark, 10)
    E([300 - 95 * wid, 925, 300 - 5, 975], (80, 80, 92, 255))
    E([300 + 5, 925, 300 + 95 * wid, 975], (80, 80, 92, 255))
    # torso
    Rr([300 - 105 * wid, top + hh * 1.05, 300 + 105 * wid, leg_top + 30], body, 26)
    # arms
    for sx in (-1, 1):
        x0 = 300 + sx * 105 * wid
        Rr([min(x0, x0 + sx * 40), top + hh * 1.08, max(x0, x0 + sx * 40), top + hh * 2.2], body, 20)
        E([x0 + sx * 20 - 26, top + hh * 2.15, x0 + sx * 20 + 26, top + hh * 2.15 + 52], skin)
    # neck + head
    Rr([300 - 26, top + hh * 0.85, 300 + 26, top + hh * 1.12], skin, 6)
    E([300 - hw, top, 300 + hw, top + hh], skin)
    d.chord([(300 - hw) * S, top * S, (300 + hw) * S, (top + hh * 0.8) * S], 180, 360, fill=dark, outline=INK, width=lw)
    for sx in (-1, 1):   # eyes, so a facing direction reads
        d.ellipse([(300 + sx * hw * 0.38 - 9) * S, (top + hh * 0.55 - 12) * S, (300 + sx * hw * 0.38 + 9) * S, (top + hh * 0.55 + 12) * S], fill=INK)
    return im.resize((600, 1000), Image.LANCZOS)


def main():
    out = TMP / "cards"
    out.mkdir(parents=True, exist_ok=True)
    for k in ("man", "woman", "child"):
        p = out / f"sil_{k}.png"
        figure(k).save(p)
        print("wrote", p)


if __name__ == "__main__":
    main()
