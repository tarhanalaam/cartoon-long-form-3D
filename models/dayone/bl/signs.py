"""Day One: our own painted sign / paper textures (sober calendar pages, bank notice, Child Services letter, clinic
leaflet, HALE AUTO sign, diner menu and sign), drawn with Pillow in the SYSTEM Python (not Blender's), into
models/assets/dayone/signs/<name>.png. Blender loads the PNGs as images; three.js loads them with
staticFile("dayone/signs/<name>.png"). Font: Nunito only (the one allowed font). All names are made up.

usage: py models/dayone/bl/signs.py [name ...]     (default: all)

A sign piece in layout.py has tex = <name> and face = the axis its printed side faces ("+y" lying face up with its top
edge toward -z, "+z", ...). Each PNG matches its piece's aspect ratio (width along the face's horizontal, height along
y, or along z for "+y").
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "models", "assets", "dayone", "signs")
FONT = os.path.join(ROOT, "models", "assets", "fonts", "Nunito.ttf")
INK = "#2a2030"


def font(px, weight=None):
    f = ImageFont.truetype(FONT, int(px))
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def rotated_text(im, xy, text, fnt, fill, angle):
    """paste text rotated by angle degrees, centred on xy (hand-written look)"""
    w = int(fnt.getlength(text) + fnt.size); h = int(fnt.size * 1.6)
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((w / 2, h / 2), text, fill=fill, font=fnt, anchor="mm")
    t = t.rotate(angle, resample=Image.BICUBIC, expand=True)
    im.paste(t, (int(xy[0] - t.width / 2), int(xy[1] - t.height / 2)), t)


def star(d, cx, cy, r, fill, outline=None):
    import math
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)


def calendar(day, scale=4):
    """The sober-days chart on the fridge, 0.30 x 0.40 m: 'DAY N' in black marker, 30 numbered boxes, Rosie's gold
    star in each day done, a magnet at the top, a crayon heart in the corner (Rosie's)."""
    s = scale
    W, H = 300 * s, 400 * s
    im = Image.new("RGB", (W, H), "#fbf8ef")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline="#c8bfa8", width=2 * s)
    d.ellipse([W / 2 - 16 * s, 6 * s, W / 2 + 16 * s, 26 * s], fill="#d8402a")             # magnet
    rotated_text(im, (W / 2, 70 * s), f"DAY {day}", font(70 * s, 900), "#1a1a22", 2)
    d.line([(40 * s, 112 * s), (W - 40 * s, 108 * s)], fill="#1a1a22", width=3 * s)
    gx0, gy0, cw, ch = 18 * s, 130 * s, (W - 36 * s) / 5, 40 * s
    fn = font(13 * s, 800)
    for i in range(30):
        r, c = divmod(i, 5)
        x, y = gx0 + cw * c, gy0 + ch * r
        d.rectangle([x, y, x + cw, y + ch], outline="#8a8072", width=max(2, s // 2 + 1))
        d.text((x + 4 * s, y + 3 * s), str(i + 1), fill="#5a5060", font=fn)
        if i < day:
            star(d, x + cw / 2 + 3 * s, y + ch / 2 + 3 * s, 15 * s, "#f2b81e", "#b07a10")
    # Rosie's crayon heart, bottom right
    hx, hy = W - 44 * s, H - 24 * s
    d.ellipse([hx - 14 * s, hy - 12 * s, hx, hy + 2 * s], fill="#e85a8a")
    d.ellipse([hx - 2 * s, hy - 12 * s, hx + 12 * s, hy + 2 * s], fill="#e85a8a")
    d.polygon([(hx - 14 * s, hy - 3 * s), (hx + 12 * s, hy - 3 * s), (hx - 1 * s, hy + 14 * s)], fill="#e85a8a")
    return im


def notice(scale=5):
    """The red bank notice on the counter (sc. 2, 6), 0.21 x 0.28 m: $4,200.00 past due on the garage loan by the 30th."""
    s = scale
    W, H = 210 * s, 280 * s
    im = Image.new("RGB", (W, H), "#f6f3ec")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 54 * s], fill="#c8302a")
    d.text((W / 2, 27 * s), "FINAL NOTICE", fill="#ffffff", font=font(25 * s, 900), anchor="mm")
    d.text((14 * s, 64 * s), "MILLBROOK SAVINGS & LOAN", fill=INK, font=font(11 * s, 900))
    d.text((14 * s, 80 * s), "Business loan: HALE AUTO", fill="#4a4050", font=font(9 * s, 700))
    d.text((14 * s, 92 * s), "Borrower: Frank Hale", fill="#4a4050", font=font(9 * s, 700))
    for k in range(2):
        y = (110 + 8 * k) * s
        d.line([(14 * s, y), ((170 - 40 * k) * s, y)], fill="#b8b0a8", width=2 * s)
    d.text((14 * s, 132 * s), "PAST DUE", fill="#4a4050", font=font(11 * s, 900))
    d.text((14 * s, 144 * s), "$4,200.00", fill="#c8302a", font=font(38 * s, 900))
    d.text((14 * s, 196 * s), "PAY BY THE 30th", fill=INK, font=font(17 * s, 900))
    d.rectangle([12 * s, 226 * s, W - 12 * s, 266 * s], outline="#c8302a", width=2 * s)
    d.text((W / 2, 239 * s), "If we don't hear from you by the", fill="#c8302a", font=font(8.5 * s, 800), anchor="mm")
    d.text((W / 2, 253 * s), "30th, the loan goes to collection.", fill="#c8302a", font=font(8.5 * s, 800), anchor="mm")
    return im


def cps_letter(scale=5):
    """The Child Services letter (sc. 13), 0.21 x 0.28 m: a home visit within 14 days. Made-up county office."""
    s = scale
    W, H = 210 * s, 280 * s
    im = Image.new("RGB", (W, H), "#fafaf6")
    d = ImageDraw.Draw(im)
    d.ellipse([14 * s, 12 * s, 44 * s, 42 * s], fill="#2f5f8a")                                # seal
    d.ellipse([20 * s, 18 * s, 38 * s, 36 * s], fill="#fafaf6")
    d.text((52 * s, 14 * s), "MILLBROOK COUNTY", fill="#2f5f8a", font=font(11 * s, 900))
    d.text((52 * s, 28 * s), "Child & Family Services", fill="#2f5f8a", font=font(9.5 * s, 800))
    d.line([(14 * s, 50 * s), (W - 14 * s, 50 * s)], fill="#2f5f8a", width=2 * s)
    d.text((W / 2, 70 * s), "NOTICE OF", fill=INK, font=font(15 * s, 900), anchor="mm")
    d.text((W / 2, 90 * s), "HOME VISIT", fill="#b8302a", font=font(24 * s, 900), anchor="mm")
    d.text((14 * s, 112 * s), "Dear Mr. and Mrs. Hale,", fill=INK, font=font(9 * s, 700))
    y = 130
    for w in (170, 182, 150):
        d.line([(14 * s, y * s), (w * s, y * s)], fill="#b8b8b8", width=2 * s); y += 9
    d.text((14 * s, 162 * s), "A caseworker will visit", fill=INK, font=font(13 * s, 900))
    d.text((14 * s, 180 * s), "your home within", fill=INK, font=font(13 * s, 900))
    d.text((14 * s, 196 * s), "14 DAYS.", fill="#b8302a", font=font(22 * s, 900))
    y = 230
    for w in (176, 160):
        d.line([(14 * s, y * s), (w * s, y * s)], fill="#b8b8b8", width=2 * s); y += 9
    rotated_text(im, (150 * s, 260 * s), "M. Ortega", font(11 * s, 600), "#2f3f8a", 4)
    return im


def leaflet(scale=6):
    """The clinic leaflet (sc. 6), 0.14 x 0.21 m. Made-up clinic; 555-01xx is a fictional number range."""
    s = scale
    W, H = 140 * s, 210 * s
    im = Image.new("RGB", (W, H), "#eaf4f2")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 46 * s], fill="#2a8a7a")
    d.text((W / 2, 15 * s), "MILLBROOK", fill="#ffffff", font=font(12 * s, 900), anchor="mm")
    d.text((W / 2, 32 * s), "COMMUNITY CLINIC", fill="#ffffff", font=font(10 * s, 900), anchor="mm")
    d.text((W / 2, 64 * s), "Quitting alcohol?", fill=INK, font=font(12 * s, 900), anchor="mm")
    d.text((W / 2, 82 * s), "Don't do it alone.", fill="#2a8a7a", font=font(12 * s, 900), anchor="mm")
    cx, cy = W / 2, 118 * s                                                                       # icon tile
    d.rounded_rectangle([cx - 22 * s, cy - 22 * s, cx + 22 * s, cy + 22 * s], 8 * s, fill="#ffffff", outline="#2a8a7a", width=2 * s)
    hx, hy = cx, cy - 4 * s                                    # a heart (never a red cross: a protected emblem)
    d.ellipse([hx - 15 * s, hy - 10 * s, hx + 1 * s, hy + 6 * s], fill="#e0703a")
    d.ellipse([hx - 1 * s, hy - 10 * s, hx + 15 * s, hy + 6 * s], fill="#e0703a")
    d.polygon([(hx - 14.5 * s, hy + 1 * s), (hx + 14.5 * s, hy + 1 * s), (hx, hy + 17 * s)], fill="#e0703a")
    d.text((W / 2, 154 * s), "SUPERVISED DETOX", fill=INK, font=font(10 * s, 900), anchor="mm")
    d.text((W / 2, 168 * s), "Shakes and sweats can start", fill="#4a4a50", font=font(7.5 * s, 700), anchor="mm")
    d.text((W / 2, 178 * s), "within a day. We can help.", fill="#4a4a50", font=font(7.5 * s, 700), anchor="mm")
    d.text((W / 2, 196 * s), "555-0142", fill="#2a8a7a", font=font(14 * s, 900), anchor="mm")
    return im


def haleauto(scale=4):
    """The HALE AUTO sign, 3.0 x 0.6 m: cream letters on navy, REPAIR - TOWING. (Neon border = layout geometry.)"""
    s = scale
    W, H = 300 * s, 60 * s
    im = Image.new("RGB", (W, H), "#2e3460")
    d = ImageDraw.Draw(im)
    d.rectangle([4 * s, 4 * s, W - 4 * s, H - 4 * s], outline="#f2e2b8", width=2 * s)
    d.text((W / 2, 26 * s), "HALE AUTO", fill="#f6e8c0", font=font(36 * s, 900), anchor="mm")
    d.text((W / 2, 50 * s), "REPAIR  \u2022  TOWING", fill="#e8a840", font=font(10 * s, 900), anchor="mm")
    for x in (26 * s, W - 26 * s):                                                                # little wrench marks
        d.rounded_rectangle([x - 12 * s, 26 * s, x + 12 * s, 32 * s], 3 * s, fill="#e8a840")
        d.ellipse([x + 8 * s, 22 * s, x + 18 * s, 36 * s], fill="#e8a840")
        d.ellipse([x + 11 * s, 26 * s, x + 15 * s, 32 * s], fill="#2e3460")
    return im


def menu(scale=3):
    """Gloria's menu board, 3.8 x 1.0 m: a chalkboard with prices."""
    s = scale
    W, H = 380 * s, 100 * s
    im = Image.new("RGB", (W, H), "#2c3430")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline="#8a5a3a", width=5 * s)
    d.text((W / 2, 16 * s), "MENU", fill="#f6f0e0", font=font(17 * s, 900), anchor="mm")
    items = [("COFFEE", "1.50"), ("PANCAKES", "4.95"), ("EGGS & TOAST", "5.50"),
             ("GRILLED CHEESE", "4.25"), ("PIE OF THE DAY", "3.75"), ("HOT COCOA", "1.75")]
    f = font(11 * s, 800)
    for i, (n, pr) in enumerate(items):
        col, row = divmod(i, 3)
        x0 = 20 * s + col * 180 * s
        y = 38 * s + row * 20 * s
        d.text((x0, y), n, fill="#f6f0e0", font=f, anchor="lm")
        d.text((x0 + 160 * s, y), "$" + pr, fill="#f2c86a", font=f, anchor="rm")
    return im


def dinersign(scale=4):
    """GLORIA'S DINER over the back counter, 3.0 x 0.6 m."""
    s = scale
    W, H = 300 * s, 60 * s
    im = Image.new("RGB", (W, H), "#c43a3a")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4 * s, 4 * s, W - 4 * s, H - 4 * s], 10 * s, outline="#fff4dc", width=2 * s)
    d.text((W / 2, 25 * s), "GLORIA'S", fill="#fff4dc", font=font(30 * s, 900), anchor="mm")
    d.text((W / 2, 48 * s), "DINER  \u2022  OPEN 6 TO 9", fill="#fff4dc", font=font(10 * s, 900), anchor="mm")
    return im


SIGNS = {"calendar_day1": lambda: calendar(1), "calendar_day2": lambda: calendar(2), "calendar_day3": lambda: calendar(3),
         "notice": notice, "cps_letter": cps_letter, "leaflet": leaflet, "haleauto": haleauto, "menu": menu,
         "dinersign": dinersign}


def main(names):
    os.makedirs(OUT, exist_ok=True)
    for n in names or SIGNS:
        im = SIGNS[n]()
        p = os.path.join(OUT, n + ".png")
        im.save(p, optimize=True)
        print("sign", n, im.size, p)


if __name__ == "__main__":
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__); sys.exit(0)
    main(sys.argv[1:])
