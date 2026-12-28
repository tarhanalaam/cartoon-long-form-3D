"""Day One (Blender world): our own painted sign / paper textures (sober calendar pages, bank notice, Child Services
letter, clinic leaflet, HALE AUTO sign front + its weathered back, diner menu and sign, house number), drawn with Pillow
in the SYSTEM Python (Blender's has no Pillow) into models/assets/dayone/blender/signs/<name>.png; mats.sign() loads
them. Font: Nunito only (the one allowed font). All names are made up. Ported from the retired bl/signs.py, drawn at
a higher resolution so a full-frame 1080 insert stays sharp (>= ~4 px per mm on paper).

usage: py models/dayone/blender/signs.py [name ...]     (default: all)

Each PNG matches its prop's aspect ratio (width along the printed face's horizontal, height along its vertical).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "models", "assets", "dayone", "blender", "signs")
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


def calendar(day, scale=6):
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


def notice(scale=7):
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


def cps_letter(scale=7):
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


def leaflet(scale=9):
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


def haleauto(scale=7):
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


def menu(scale=5):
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


def dinersign(scale=6):
    """GLORIA'S DINER over the back counter, 3.0 x 0.6 m."""
    s = scale
    W, H = 300 * s, 60 * s
    im = Image.new("RGB", (W, H), "#c43a3a")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4 * s, 4 * s, W - 4 * s, H - 4 * s], 10 * s, outline="#fff4dc", width=2 * s)
    d.text((W / 2, 25 * s), "GLORIA'S", fill="#fff4dc", font=font(30 * s, 900), anchor="mm")
    d.text((W / 2, 48 * s), "DINER  \u2022  OPEN 6 TO 9", fill="#fff4dc", font=font(10 * s, 900), anchor="mm")
    return im


def haleauto_back(scale=5):
    """The back of the HALE AUTO sign (face-down on the garage floor, sc. 3-4): galvanized sheet with two rails, rivets,
    dust and a chalked 'FRANK' (Ben's father's name, written when he hung it). 3.0 x 0.6 m, same aspect as the front."""
    import random
    r = random.Random(7)
    s = scale
    W, H = 300 * s, 60 * s
    im = Image.new("RGB", (W, H), "#8c9196")
    d = ImageDraw.Draw(im)
    for k in range(900):                                                     # galvanized spangle
        x, y = r.uniform(0, W), r.uniform(0, H)
        rr = r.uniform(1.5, 5) * s
        c = r.choice(["#959aa0", "#80858b", "#9aa0a6", "#878c92"])
        d.ellipse([x - rr, y - rr * 0.7, x + rr, y + rr * 0.7], fill=c)

    for y in (14 * s, 46 * s):                                               # two mounting rails
        d.rectangle([0, y - 3 * s, W, y + 3 * s], fill="#6a6e74")
        d.line([(0, y - 3 * s), (W, y - 3 * s)], fill="#a8adb2", width=max(1, s // 2))
        for x in range(10 * s, W, 30 * s):
            d.ellipse([x - 1.6 * s, y - 1.6 * s, x + 1.6 * s, y + 1.6 * s], fill="#55595e")
    from PIL import ImageFilter
    dust = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(dust)               # faint, soft dust drifts
    for k in range(40):
        x, y = r.uniform(0, W), r.uniform(0, H)
        dd.ellipse([x - 22 * s, y - 5 * s, x + 22 * s, y + 5 * s], fill=r.randint(25, 60))
    dust = dust.filter(ImageFilter.GaussianBlur(6 * s))
    im = Image.composite(Image.new("RGB", (W, H), "#a8a294"), im, dust)
    d = ImageDraw.Draw(im)
    rotated_text(im, (W * 0.72, 30 * s), "FRANK  '98", font(13 * s, 700), "#e8e4da", -3)
    return im


def house_number(scale=20):
    """The house number plaque by the front door, 0.30 x 0.12 m: '214' in brass on dark green."""
    s = scale
    W, H = 30 * s, 12 * s
    im = Image.new("RGB", (W, H), "#2f4a3a")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1 * s, 1 * s, W - 1 * s, H - 1 * s], 2 * s, outline="#d8b45a", width=max(2, s // 3))
    d.text((W / 2, H / 2), "214", fill="#e8c46a", font=font(8.5 * s, 900), anchor="mm")
    return im


def cereal(title, sub, bg, fg, accent, scale=6):
    """a cereal box front, 0.20 x 0.30 m (made-up brand): big title, a bowl, a burst"""
    s = scale
    W, H = 200 * s, 300 * s
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 24 * s], fill=accent)
    d.text((W / 2, 12 * s), sub, fill="#ffffff", font=font(10 * s, 900), anchor="mm")
    for k, line in enumerate(title.split()):
        d.text((W / 2, (62 + 40 * k) * s), line, fill=fg, font=font(38 * s, 900), anchor="mm")
    cx, cy = W / 2, 215 * s                                                   # the bowl
    d.ellipse([cx - 62 * s, cy - 18 * s, cx + 62 * s, cy + 18 * s], fill="#f6f2ea")
    d.pieslice([cx - 62 * s, cy - 60 * s, cx + 62 * s, cy + 60 * s], 0, 180, fill="#e8eef6")
    import random
    r = random.Random(len(title))
    for k in range(18):
        x = cx + r.uniform(-50, 50) * s; y = cy + r.uniform(-14, 6) * s
        d.ellipse([x - 7 * s, y - 7 * s, x + 7 * s, y + 7 * s], fill=accent, outline=fg, width=s)
    star(d, W - 38 * s, 150 * s, 26 * s, "#ffd84a", "#c89a1a")
    d.text((W - 38 * s, 150 * s), "NEW", fill="#5a3a10", font=font(9 * s, 900), anchor="mm")
    return im


def carton(scale=6):
    """the six-pack carrier side, 0.27 x 0.12 m: COPPER CREEK LAGER (made up)"""
    s = scale
    W, H = 270 * s, 120 * s
    im = Image.new("RGB", (W, H), "#2a5a8a")
    d = ImageDraw.Draw(im)
    d.rectangle([0, H - 26 * s, W, H], fill="#d89a3a")
    d.text((W / 2, 40 * s), "COPPER CREEK", fill="#f6ecd2", font=font(30 * s, 900), anchor="mm")
    d.text((W / 2, 74 * s), "LAGER", fill="#f2c060", font=font(24 * s, 900), anchor="mm")
    d.text((W / 2, H - 13 * s), "6 BOTTLES", fill="#2a2030", font=font(11 * s, 900), anchor="mm")
    return im


def rosie_drawing(scale=6):
    """Rosie's crayon drawing on the fridge, 0.21 x 0.15 m: the house, a big sun, three figures holding hands, a dog."""
    import random
    r = random.Random(3)
    s = scale
    W, H = 210 * s, 150 * s
    im = Image.new("RGB", (W, H), "#fbfaf4")
    d = ImageDraw.Draw(im)

    def crayon(pts, col, w=3):
        for a, b in zip(pts, pts[1:]):
            for k in range(3):
                j = lambda v: v + r.uniform(-1.2, 1.2) * s
                d.line([(j(a[0] * s), j(a[1] * s)), (j(b[0] * s), j(b[1] * s))], fill=col, width=w * s // 2)
    crayon([(0, 128), (210, 126)], "#5aa040", 4)                              # grass
    crayon([(20, 126), (20, 76), (60, 50), (100, 76), (100, 126)], "#c8503a")  # house
    crayon([(20, 76), (100, 76)], "#c8503a")
    crayon([(52, 126), (52, 100), (68, 100), (68, 126)], "#6a4a2a")             # door
    d.ellipse([160 * s, 12 * s, 196 * s, 48 * s], outline="#f0b020", width=3 * s)  # sun
    for k in range(8):
        import math
        a = k * math.pi / 4
        crayon([(178 + 22 * math.cos(a), 30 + 22 * math.sin(a)), (178 + 30 * math.cos(a), 30 + 30 * math.sin(a))], "#f0b020", 2)
    for x, hgt, col in ((122, 44, "#3a6ac8"), (146, 40, "#c84a8a"), (166, 28, "#8a4ac8")):  # dad, mum, Rosie
        top = 124 - hgt
        d.ellipse([(x - 6) * s, (top - 12) * s, (x + 6) * s, top * s], outline=col, width=2 * s)
        crayon([(x, top), (x, top + hgt * 0.55)], col, 2)
        crayon([(x, top + hgt * 0.55), (x - 6, 124)], col, 2); crayon([(x, top + hgt * 0.55), (x + 6, 124)], col, 2)
        crayon([(x - 12, top + 10), (x + 12, top + 10)], col, 2)
    rotated_text(im, (60 * s, 18 * s), "ROSIE", font(14 * s, 900), "#8a4ac8", 6)
    return im


def quilt(scale=12):
    """Rosie's patchwork quilt top, 1.0 x 1.4 m: pastel squares, some with little stars/hearts, stitched seams"""
    import random
    r = random.Random(11)
    s = scale
    n, m = 7, 10
    cw = 100 * s // n * 1.0
    W, H = 100 * s, 140 * s
    im = Image.new("RGB", (W, H), "#f6efe2")
    d = ImageDraw.Draw(im)
    cols = ["#f4b6c2", "#b8d8f0", "#f8e0a0", "#c8e6c0", "#e0c8f0", "#fbd0b0", "#f6efe2"]
    ch = H / m
    for i in range(n):
        for j in range(m):
            c = cols[(i * 3 + j * 2 + r.randint(0, 1)) % len(cols)]
            x0, y0 = i * cw, j * ch
            d.rectangle([x0, y0, x0 + cw, y0 + ch], fill=c)
            if r.random() < 0.3:
                star(d, x0 + cw / 2, y0 + ch / 2, cw * 0.28, "#fff6dc")
            elif r.random() < 0.2:
                d.ellipse([x0 + cw * 0.3, y0 + ch * 0.3, x0 + cw * 0.7, y0 + ch * 0.7], fill="#ffffff")
    for i in range(n + 1):                                                  # dashed stitches on the seams
        for y in range(0, H, 5 * s):
            d.line([(i * cw, y), (i * cw, y + 2.5 * s)], fill="#9a8a7a", width=max(1, s // 2))
    for j in range(m + 1):
        for x in range(0, W, 5 * s):
            d.line([(x, j * ch), (x + 2.5 * s, j * ch)], fill="#9a8a7a", width=max(1, s // 2))
    return im


def plate(text, scale=20, col="#f2eee0", ink="#2a3a6a"):
    """a licence plate, 0.30 x 0.15 m, made-up state line 'MILLBROOK COUNTY'"""
    s = scale
    W, H = 30 * s, 15 * s
    im = Image.new("RGB", (W, H), col)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([s // 2, s // 2, W - s // 2, H - s // 2], 1.2 * s, outline=ink, width=max(2, s // 4))
    d.text((W / 2, 2.6 * s), "MILLBROOK COUNTY", fill="#a8402a", font=font(1.9 * s, 900), anchor="mm")
    d.text((W / 2, 8.9 * s), text, fill=ink, font=font(5.6 * s, 900), anchor="mm")
    for x in (3 * s, W - 3 * s):
        d.ellipse([x - 0.5 * s, 2.0 * s, x + 0.5 * s, 3.0 * s], fill="#8a8a8a")
    return im


def truck_door(scale=8):
    """the tow truck's door panel, 1.0 x 0.5 m: HALE AUTO / TOWING & REPAIR / 555-0187, slightly faded"""
    s = scale
    W, H = 100 * s, 50 * s
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4 * s, 3 * s, W - 4 * s, H - 3 * s], fill="#2e3460", outline="#f6e8c0", width=2 * s)
    d.text((W / 2, 19 * s), "HALE AUTO", fill="#f6e8c0", font=font(11.5 * s, 900), anchor="mm")
    d.text((W / 2, 31 * s), "TOWING & REPAIR", fill="#e8a840", font=font(6.5 * s, 900), anchor="mm")
    d.text((W / 2, 40 * s), "555-0187", fill="#f6e8c0", font=font(6 * s, 800), anchor="mm")
    a = np.asarray(im).astype(np.float32)
    rr = np.random.default_rng(5)
    fade = 0.82 + 0.18 * rr.random(a.shape[:2])
    a[..., 3] *= fade
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def parts_calendar(scale=6):
    """an old parts-supplier wall calendar in the garage, 0.30 x 0.45 m: a drawn pickup, MAY 1998 grid (made-up firm)"""
    s = scale * 7                                     # px per cm while drawing (downsampled at the end)
    W, H = 30 * s, 45 * s
    im = Image.new("RGB", (W, H), "#f2ead6")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 4 * s], fill="#a8402a")
    d.text((W / 2, 2 * s), "RIDGEVILLE PARTS SUPPLY", fill="#fff4dc", font=font(1.9 * s, 900), anchor="mm")
    d.rectangle([2 * s, 6 * s, W - 2 * s, 22 * s], fill="#8ab8d8")                    # the picture: sky, road, pickup
    d.rectangle([2 * s, 17 * s, W - 2 * s, 22 * s], fill="#7a9a5a")
    d.rounded_rectangle([8 * s, 12 * s, 22 * s, 17.5 * s], s, fill="#c8402a")
    d.rounded_rectangle([9 * s, 9.5 * s, 15 * s, 13 * s], s, fill="#c8402a")
    d.rectangle([10 * s, 10.2 * s, 14 * s, 12.4 * s], fill="#dcecf4")
    for x in (11 * s, 19 * s):
        d.ellipse([x - 1.8 * s, 16 * s, x + 1.8 * s, 19.6 * s], fill="#2a2a2e")
    d.text((W / 2, 25 * s), "MAY 1998", fill="#2a2a2e", font=font(2.6 * s, 900), anchor="mm")
    for j in range(5):
        for i in range(7):
            x0, y0 = 2 * s + i * (W - 4 * s) / 7, 28 * s + j * 3.2 * s
            d.rectangle([x0, y0, x0 + (W - 4 * s) / 7, y0 + 3.2 * s], outline="#8a8070", width=max(1, s // 6))
            k = j * 7 + i - 4
            if 1 <= k <= 31:
                d.text((x0 + 0.5 * s, y0 + 0.4 * s), str(k), fill="#4a4a4a", font=font(1.1 * s, 700))
    return im.resize((W // 3, H // 3), Image.LANCZOS)


def oilcan(scale=8):
    """a motor-oil can wrap, 0.30 x 0.14 m (made-up TRUGRADE 10W-30)"""
    s = scale
    W, H = 30 * s, 14 * s
    im = Image.new("RGB", (W, H), "#2a5a9a")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 3 * s, W, 11 * s], fill="#f2c43a")
    d.text((W / 2, 6 * s), "TRUGRADE", fill="#2a5a9a", font=font(4 * s, 900), anchor="mm")
    d.text((W / 2, 9.4 * s), "10W-30", fill="#c8402a", font=font(2.6 * s, 900), anchor="mm")
    return im


def open_sign(scale=12):
    """the diner's door sign, 0.30 x 0.15 m: OPEN, red on cream"""
    s = scale
    W, H = 30 * s, 15 * s
    im = Image.new("RGB", (W, H), "#fff4dc")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([s, s, W - s, H - s], 2 * s, outline="#c43a3a", width=s)
    d.text((W / 2, H / 2), "OPEN", fill="#c43a3a", font=font(8 * s, 900), anchor="mm")
    return im


def chalk(scale=4):
    """Rosie's sidewalk-chalk drawing on the driveway, 1.4 x 1.0 m, RGBA: a sun, a tow truck, a heart, hopscotch"""
    s = scale * 10
    W, H = 140 * s // 10, 100 * s // 10
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = W / 140
    w = max(2, int(2.2 * u))
    d.ellipse([10 * u, 8 * u, 32 * u, 30 * u], outline=(255, 214, 90, 230), width=w)                   # sun
    import math as _m
    for k in range(10):
        a = k * _m.pi / 5
        d.line([(21 * u + 14 * u * _m.cos(a), 19 * u + 14 * u * _m.sin(a)), (21 * u + 20 * u * _m.cos(a), 19 * u + 20 * u * _m.sin(a))], fill=(255, 214, 90, 230), width=w)
    d.rectangle([50 * u, 40 * u, 92 * u, 58 * u], outline=(240, 160, 200, 230), width=w)                # truck
    d.rectangle([92 * u, 30 * u, 110 * u, 58 * u], outline=(240, 160, 200, 230), width=w)
    d.line([(60 * u, 40 * u), (50 * u, 22 * u)], fill=(240, 160, 200, 230), width=w)
    for x in (62 * u, 100 * u):
        d.ellipse([x - 7 * u, 52 * u, x + 7 * u, 66 * u], outline=(150, 200, 255, 230), width=w)
    hc = (255, 130, 130, 230)                                                                       # heart
    d.arc([108 * u, 8 * u, 120 * u, 20 * u], 140, 360, fill=hc, width=w); d.arc([120 * u, 8 * u, 132 * u, 20 * u], 180, 40, fill=hc, width=w)
    d.line([(109 * u, 17 * u), (120 * u, 30 * u), (131 * u, 17 * u)], fill=hc, width=w)
    num = 0
    for j, n in enumerate((1, 2, 1, 2, 1)):                                                         # hopscotch
        for i in range(n):
            num += 1
            x0 = 20 * u + (i - (n - 1) / 2) * 14 * u
            d.rectangle([x0 - 7 * u, 36 * u + j * 12 * u, x0 + 7 * u, 48 * u + j * 12 * u], outline=(255, 255, 255, 220), width=w)
            d.text((x0, 42 * u + j * 12 * u), str(num), fill=(255, 255, 255, 220), font=font(8 * u, 900), anchor="mm")
    a = np.asarray(im).astype(np.float32)
    a[..., 3] *= 0.55 + 0.45 * np.random.default_rng(3).random(a.shape[:2])                          # chalk grain
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def oil_stain(scale=4):
    """a dark oil stain for the driveway, 1.0 x 1.0 m RGBA (grey-black, never red)"""
    W = 100 * scale
    rr = np.random.default_rng(9)
    yy, xx = np.mgrid[0:W, 0:W] / W - 0.5
    from scipy.ndimage import gaussian_filter as gf
    n = gf(rr.standard_normal((W, W)), W / 20)
    n = (n - n.min()) / (n.max() - n.min())
    r = np.sqrt(xx ** 2 + (yy * 1.3) ** 2) + (n - 0.5) * 0.25
    a = np.clip((0.36 - r) / 0.12, 0, 1) * 0.55
    rgb = np.zeros((W, W, 4), np.float32); rgb[..., :3] = (38, 36, 34); rgb[..., 3] = a * 255
    return Image.fromarray(rgb.astype(np.uint8))


def hale_photo(scale=40):
    """an old snapshot pinned on the garage pegboard, 0.15 x 0.10 m: the HALE AUTO garage in its day, the tow truck
    out front, a man in coveralls beside it (shapes only, no face), sepia with a white border"""
    s = scale
    W, H = 15 * s, 10 * s
    im = Image.new("RGB", (W, H), "#f2ecdc")
    d = ImageDraw.Draw(im)
    b = int(0.6 * s)
    d.rectangle([b, b, W - b, H - b], fill="#d8c8a0")                                         # sky
    d.rectangle([b, int(6.6 * s), W - b, H - b], fill="#a89070")                              # driveway
    d.rectangle([int(1.6 * s), int(2.4 * s), int(9.4 * s), int(6.6 * s)], fill="#b8a07a")     # the garage
    d.rectangle([int(2.4 * s), int(4.0 * s), int(8.6 * s), int(6.6 * s)], fill="#8a7458")
    d.rectangle([int(2.6 * s), int(2.7 * s), int(8.4 * s), int(3.6 * s)], fill="#5a4a3a")
    d.text((5 * s, 3.15 * s), "HALE AUTO", fill="#efe2c4", font=font(0.75 * s, 900), anchor="mm")
    d.rounded_rectangle([int(6.2 * s), int(5.6 * s), int(12.6 * s), int(7.6 * s)], int(0.3 * s), fill="#6a5640")   # truck body
    d.rounded_rectangle([int(10.2 * s), int(4.6 * s), int(12.0 * s), int(6.0 * s)], int(0.3 * s), fill="#6a5640")  # cab
    d.rectangle([int(10.5 * s), int(4.9 * s), int(11.7 * s), int(5.6 * s)], fill="#cbbb98")
    d.line([(int(7.0 * s), int(5.6 * s)), (int(6.2 * s), int(4.0 * s))], fill="#4a3a2a", width=int(0.25 * s))      # boom
    for x in (7.4, 11.4):
        d.ellipse([int((x - 0.75) * s), int(6.9 * s), int((x + 0.75) * s), int(8.4 * s)], fill="#3a2e24")
    d.ellipse([int(13.0 * s), int(4.2 * s), int(13.8 * s), int(5.0 * s)], fill="#5a4636")                          # the man: head
    d.rounded_rectangle([int(12.9 * s), int(5.0 * s), int(13.9 * s), int(7.0 * s)], int(0.3 * s), fill="#5a4636")
    d.rectangle([int(13.0 * s), int(7.0 * s), int(13.3 * s), int(8.3 * s)], fill="#5a4636")
    d.rectangle([int(13.5 * s), int(7.0 * s), int(13.8 * s), int(8.3 * s)], fill="#5a4636")
    a = np.asarray(im).astype(np.float32)
    rr = np.random.default_rng(11)
    a *= (0.93 + 0.07 * rr.random(a.shape[:2]))[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def shopsign(text, sub, bg, fg, scale=6):
    """a storefront fascia across the street from the diner, 3.0 x 0.5 m (made-up shops)"""
    s = scale
    W, H = 300 * s, 50 * s
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    d.rectangle([3 * s, 3 * s, W - 3 * s, H - 3 * s], outline=fg, width=s)
    d.text((W / 2, 22 * s), text, fill=fg, font=font(26 * s, 900), anchor="mm")
    d.text((W / 2, 42 * s), sub, fill=fg, font=font(8 * s, 800), anchor="mm")
    return im


def jukebox(scale=8):
    """the diner jukebox's title strip window, 0.5 x 0.25 m: rows of song cards (made-up titles)"""
    s = scale
    W, H = 50 * s, 25 * s
    im = Image.new("RGB", (W, H), "#f6ecd2")
    d = ImageDraw.Draw(im)
    titles = ["MILLBROOK MOON", "ROUTE 9 RAMBLE", "PIE & COFFEE", "CHROME HEART", "SATURDAY TOW", "BLUE BOOTH BLUES",
              "SLOW DOWN SUE", "PANCAKE STOMP"]
    for i, t in enumerate(titles):
        col, row = divmod(i, 4)
        x0, y0 = 2 * s + col * 24 * s, 2 * s + row * 5.5 * s
        d.rectangle([x0, y0, x0 + 22 * s, y0 + 4.8 * s], fill="#fffaf0", outline="#c8a060", width=max(1, s // 4))
        d.text((x0 + 11 * s, y0 + 2.4 * s), t, fill="#3a4a7a" if i % 2 else "#a8503a", font=font(1.9 * s, 800), anchor="mm")
    return im


SIGNS = {"calendar_day1": lambda: calendar(1), "calendar_day2": lambda: calendar(2), "calendar_day3": lambda: calendar(3),
         "notice": notice, "cps_letter": cps_letter, "leaflet": leaflet, "haleauto": haleauto, "menu": menu,
         "dinersign": dinersign, "haleauto_back": haleauto_back, "house_number": house_number,
         "cereal_a": lambda: cereal("SUNNY O'S", "WHOLE GRAIN", "#f2c43a", "#c8402a", "#2a6ab8"),
         "cereal_b": lambda: cereal("CRUNCH FLAKES", "FAMILY SIZE", "#3a8a5a", "#fff4dc", "#e07a2a"),
         "carton": carton, "rosie_drawing": rosie_drawing, "quilt": quilt,
         "plate_gloria": lambda: plate("GLO-627"), "plate_jen": lambda: plate("4KJ-219"),
         "plate_truck": lambda: plate("HALE-1", col="#f6e8a0"), "truck_door": truck_door,
         "parts_calendar": parts_calendar, "oilcan": oilcan, "open_sign": open_sign, "chalk": chalk,
         "oil_stain": oil_stain, "hale_photo": hale_photo,
         "shop_hardware": lambda: shopsign("MILLBROOK HARDWARE", "KEYS  \u2022  PAINT  \u2022  TOOLS", "#2f5a4a", "#f6ecd2"),
         "shop_bakery": lambda: shopsign("SUNRISE BAKERY", "BREAD  \u2022  PIES  \u2022  CAKES", "#f2c4a8", "#7a3a2a"),
         "shop_books": lambda: shopsign("PAGE & PINE BOOKS", "NEW  \u2022  USED", "#3a4a7a", "#f6ecd2"),
         "jukebox": jukebox}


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
