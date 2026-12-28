"""Our own texture images for the Day One world (numpy + Pillow + scipy, system Python; nothing downloaded).

Stylised, readable at 1080 in a waist-up single: clean printed motifs, planks with per-board tone and drawn grain,
woven fabric, tile with grout, scuffed concrete. Every tile wraps seamlessly (motifs drawn at the 9 wrap offsets,
noise filtered with mode='wrap'). The shaders (mats.py) map them in metres and add a large-scale mottle on top, so
repeats don't show.

usage: py models/dayone/blender/textures.py [name ...]     (default: all; writes models/assets/dayone/blender/tex/)
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import TEX, hexrgb  # noqa: E402

SS = 2  # supersampling for drawn shapes


def rng(seed):
    return np.random.default_rng(seed)


def rgb255(h):
    return tuple(int(round(c * 255)) for c in hexrgb(h))


def jitter(h, r, amt=0.06, sat=0.0):
    """hex -> RGB255 with a brightness jitter (and optional saturation jitter)"""
    c = np.array(hexrgb(h))
    k = 1 + r.uniform(-amt, amt)
    g = c.mean()
    c = g + (c - g) * (1 + r.uniform(-sat, sat))
    return tuple(int(v) for v in np.clip(c * k * 255, 0, 255))


def wrap_noise(shape, sigma, seed):
    """smooth tileable noise in 0..1"""
    n = gaussian_filter(rng(seed).standard_normal(shape), sigma, mode='wrap')
    n -= n.min()
    return n / (n.max() + 1e-9)


def save(im, name):
    TEX.mkdir(parents=True, exist_ok=True)
    p = TEX / (name + ".png")
    im.save(p, optimize=True)
    print("wrote", p, im.size)


def down(im, size):
    return im.resize(size, Image.LANCZOS)


def tiled(draw_fn, W, H):
    """call draw_fn(dx, dy) at the 9 wrap offsets (so shapes crossing an edge wrap)"""
    for dx in (-W, 0, W):
        for dy in (-H, 0, H):
            draw_fn(dx, dy)


def mul_noise(im, amt, sigma, seed):
    """multiply an RGB image by (1 +- amt) smooth wrapped noise"""
    a = np.asarray(im).astype(np.float32)
    n = wrap_noise(a.shape[:2], sigma, seed)[..., None]
    a *= 1 - amt + 2 * amt * n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ wood
def planks(name, size_m=2.4, px=2048, board=0.145, base="#8a5634", spread=0.13, seed=1, worn=0.0):
    """A floor tile size_m square: boards along u, staggered butt joints, per-board tone, drawn grain, knots, seams."""
    r = rng(seed)
    W = px * SS
    s = W / size_m
    im = Image.new("RGB", (W, W), rgb255(base))
    d = ImageDraw.Draw(im)
    rows = int(round(size_m / board))
    bh = W / rows
    for j in range(rows):
        y0 = j * bh
        x = r.uniform(0, W)
        start = x
        while x < start + W:
            ln = r.uniform(0.7, 2.0) * s
            col = jitter(base, r, spread, 0.15)
            dark = tuple(int(c * 0.80) for c in col)
            light = tuple(min(255, int(c * 1.07)) for c in col)

            def board_fn(dx, dy, x=x, ln=ln, col=col, dark=dark, light=light, y0=y0, rs=int(r.integers(1 << 30))):
                rr = rng(rs)
                d.rectangle([x + dx, y0 + dy, x + ln + dx, y0 + bh + dy], fill=col)
                # grain: long gently waving lines, a few darker
                for g in range(int(rr.integers(4, 8))):
                    gy = y0 + rr.uniform(0.12, 0.88) * bh
                    amp = rr.uniform(0.02, 0.10) * bh
                    ph = rr.uniform(0, 6.28)
                    fr = rr.uniform(1.5, 4) / ln
                    pts = [(x + dx + u, gy + dy + amp * math.sin(ph + u * fr * 6.28)) for u in np.linspace(0, ln, 40)]
                    d.line(pts, fill=dark if rr.random() < 0.6 else light, width=max(1, int(rr.uniform(1, 2.6) * SS)))
                if rr.random() < 0.18:  # a knot with rings
                    kx = x + dx + rr.uniform(0.2, 0.8) * ln; ky = y0 + dy + rr.uniform(0.3, 0.7) * bh
                    for k in range(3):
                        rw = (0.10 + 0.08 * k) * bh; rh = (0.05 + 0.04 * k) * bh
                        d.ellipse([kx - rw * 2.2, ky - rh, kx + rw * 2.2, ky + rh], outline=dark, width=SS)
                # butt joint + bevel highlight on the top edge
                d.line([(x + dx, y0 + dy), (x + dx, y0 + bh + dy)], fill=(40, 24, 18), width=2 * SS)
                d.line([(x + dx, y0 + dy + 2 * SS), (x + ln + dx, y0 + dy + 2 * SS)], fill=light, width=SS)
            tiled(board_fn, W, W)
            x += ln
        d.line([(0, y0), (W, y0)], fill=(38, 22, 16), width=2 * SS)   # row seam
    im = down(im, (px, px))
    im = mul_noise(im, 0.05 + worn, 120, seed + 7)
    if worn:  # a lighter worn path through the middle (traffic), tileable along u
        a = np.asarray(im).astype(np.float32)
        v = np.linspace(0, 1, px)[:, None, None]
        a *= 1 + worn * np.exp(-((v - 0.5) / 0.22) ** 2) * wrap_noise((px, px), 40, seed)[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    save(im, name)


def grain(name, px=1024, seed=3):
    """furniture wood grain, greyscale multiplier around 1 (mapped 0.6 m), u = along the grain"""
    r = rng(seed)
    W = px * SS
    im = Image.new("L", (W, W), 225)
    d = ImageDraw.Draw(im)
    for g in range(70):
        gy = r.uniform(0, W)
        amp = r.uniform(4, 30) * SS
        ph = r.uniform(0, 6.28)
        k = r.integers(1, 4)
        v = int(r.uniform(150, 205))

        def fn(dx, dy, gy=gy, amp=amp, ph=ph, k=k, v=v):
            pts = [(u + dx, gy + dy + amp * math.sin(ph + u / W * 6.2832 * k)) for u in np.linspace(-10, W + 10, 80)]
            d.line(pts, fill=v, width=int(r.uniform(1, 3) * SS))
        tiled(fn, W, W)
    im = down(im, (px, px)).filter(ImageFilter.GaussianBlur(0.6))
    save(im.convert("RGB"), name)


# ------------------------------------------------------------------ wallpaper
def sprig(d, cx, cy, sc, petal, leaf, stem, centre):
    """a small stylised flower sprig (printed motif), centred, sc = px per motif unit"""
    d.line([(cx, cy + 0.15 * sc), (cx - 0.05 * sc, cy + 0.75 * sc)], fill=stem, width=max(1, int(0.05 * sc)))
    for sgn in (-1, 1):
        lx = cx + sgn * 0.20 * sc; ly = cy + 0.48 * sc
        d.polygon([(cx - 0.02 * sc, ly + 0.08 * sc), (lx, ly - 0.10 * sc), (lx + sgn * 0.14 * sc, ly - 0.02 * sc),
                   (lx - sgn * 0.02 * sc, ly + 0.10 * sc)], fill=leaf)
    for k in range(5):
        a = k * 2 * math.pi / 5 - math.pi / 2
        px_, py_ = cx + 0.16 * sc * math.cos(a), cy + 0.16 * sc * math.sin(a)
        d.ellipse([px_ - 0.11 * sc, py_ - 0.11 * sc, px_ + 0.11 * sc, py_ + 0.11 * sc], fill=petal)
    d.ellipse([cx - 0.07 * sc, cy - 0.07 * sc, cx + 0.07 * sc, cy + 0.07 * sc], fill=centre)


def wallpaper_sprig(name, bg, petal, leaf, stem, centre, dot, px=1024, n=3, seed=5, fade=0.0, stripe=None):
    """half-drop repeat of flower sprigs with a dot lattice between; optional faint vertical stripe pair; fade
    washes the print toward the ground colour (old, sun-faded paper)."""
    W = px * SS
    im = Image.new("RGB", (W, W), rgb255(bg))
    d = ImageDraw.Draw(im)
    cell = W / n
    if stripe:
        for i in range(n):
            x = i * cell
            for off, wd in ((0.0, 0.035), (0.06, 0.012)):
                d.rectangle([x + off * cell, 0, x + (off + wd) * cell, W], fill=rgb255(stripe))
    P = [rgb255(c) for c in (petal, leaf, stem, centre, dot)]
    for i in range(n):
        for j in range(n):
            cx = (i + 0.5) * cell
            cy = (j + 0.5 + (0.5 if i % 2 else 0)) * cell
            tiled(lambda dx, dy, cx=cx, cy=cy: sprig(d, cx + dx, cy + dy, cell * 0.42, *P[:4]), W, W)
            for (ox, oy) in ((0.0, 0.0), (0.5, 0.5)):
                qx = (i + ox) * cell; qy = (j + oy + (0.5 if i % 2 else 0)) * cell
                r_ = cell * 0.022
                tiled(lambda dx, dy, qx=qx, qy=qy: d.ellipse([qx + dx - r_, qy + dy - r_, qx + dx + r_, qy + dy + r_], fill=P[4]), W, W)
    im = down(im, (px, px))
    if fade:
        a = np.asarray(im).astype(np.float32); g = np.array(rgb255(bg), np.float32)
        a = a + (g - a) * fade
        im = Image.fromarray(a.astype(np.uint8))
    im = mul_noise(im, 0.03, 60, seed)
    save(im, name)


def star_pts(cx, cy, r1, r2, k=5, rot=-math.pi / 2):
    return [(cx + (r1 if i % 2 == 0 else r2) * math.cos(rot + i * math.pi / k),
             cy + (r1 if i % 2 == 0 else r2) * math.sin(rot + i * math.pi / k)) for i in range(2 * k)]


def wallpaper_stars(name, bg, star1, star2, cloud, dot, px=1024, n=3, seed=9):
    """Rosie's room: stars, little clouds and dots on a warm ground, half-drop"""
    r = rng(seed)
    W = px * SS
    im = Image.new("RGB", (W, W), rgb255(bg))
    d = ImageDraw.Draw(im)
    cell = W / n
    for i in range(n):
        for j in range(n):
            cx = (i + 0.5) * cell; cy = (j + 0.5 + (0.5 if i % 2 else 0)) * cell
            sc = cell * r.uniform(0.17, 0.22)
            col = rgb255(star1 if (i + j) % 2 else star2)
            rot = r.uniform(-0.3, 0.3)
            tiled(lambda dx, dy, cx=cx, cy=cy, sc=sc, col=col, rot=rot:
                  d.polygon(star_pts(cx + dx, cy + dy, sc, sc * 0.45, rot=-math.pi / 2 + rot), fill=col), W, W)
            qx = (i + 0.0) * cell; qy = (j + 0.0 + (0.5 if i % 2 else 0)) * cell
            cw = cell * 0.16

            def cl(dx, dy, qx=qx, qy=qy):
                c = rgb255(cloud)
                for (ox, oy, rr_) in ((-0.9, 0.2, 0.55), (0, -0.1, 0.75), (0.9, 0.2, 0.55)):
                    d.ellipse([qx + dx + ox * cw - rr_ * cw, qy + dy + oy * cw - rr_ * cw,
                               qx + dx + ox * cw + rr_ * cw, qy + dy + oy * cw + rr_ * cw], fill=c)
                d.rectangle([qx + dx - 0.9 * cw, qy + dy + 0.1 * cw, qx + dx + 0.9 * cw, qy + dy + 0.75 * cw], fill=c)
            tiled(cl, W, W)
            for k in range(3):
                ox, oy = r.uniform(0, cell), r.uniform(0, cell)
                rd = cell * 0.018
                tiled(lambda dx, dy, ox=ox, oy=oy: d.ellipse([i * cell + ox + dx - rd, j * cell + oy + dy - rd,
                                                              i * cell + ox + dx + rd, j * cell + oy + dy + rd], fill=rgb255(dot)), W, W)
    im = mul_noise(down(im, (px, px)), 0.025, 60, seed)
    save(im, name)


def wallpaper_stripe(name, bg, s1, s2, px=1024, seed=11):
    """kitchen/diner-style ticking stripe: broad band, two pinstripes, a tiny diamond chain in the broad band"""
    W = px * SS
    im = Image.new("RGB", (W, W), rgb255(bg))
    d = ImageDraw.Draw(im)
    n = 4
    cw = W / n
    for i in range(n):
        x = i * cw
        d.rectangle([x, 0, x + 0.30 * cw, W], fill=rgb255(s1))
        d.rectangle([x + 0.42 * cw, 0, x + 0.45 * cw, W], fill=rgb255(s2))
        d.rectangle([x + 0.52 * cw, 0, x + 0.55 * cw, W], fill=rgb255(s2))
        for k in range(8):
            cy = (k + 0.5) * W / 8; cx = x + 0.15 * cw; rr = 0.07 * cw
            d.polygon([(cx, cy - rr), (cx + rr * 0.7, cy), (cx, cy + rr), (cx - rr * 0.7, cy)], fill=rgb255(bg))
    im = mul_noise(down(im, (px, px)), 0.03, 60, seed)
    save(im, name)


# ------------------------------------------------------------------ rugs
def rug_geo(name, w_m, h_m, cols, ppm=700, seed=13, worn=0.0):
    """a geometric rug (whole rug, not a tile): border bands, a zigzag band, a diamond lattice field, a medallion.
    cols = dict(field, border, band, motif, accent, light)."""
    r = rng(seed)
    W, H = int(w_m * ppm) * SS // 2 * 2, int(h_m * ppm) * SS // 2 * 2
    C = {k: rgb255(v) for k, v in cols.items()}
    im = Image.new("RGB", (W, H), C["border"])
    d = ImageDraw.Draw(im)
    u = min(W, H) / 20.0
    d.rectangle([u * 0.6, u * 0.6, W - u * 0.6, H - u * 0.6], fill=C["light"])
    d.rectangle([u * 1.0, u * 1.0, W - u * 1.0, H - u * 1.0], fill=C["band"])
    # zigzag band
    zz = []
    y_top, y_bot = u * 1.25, u * 2.35
    step = u * 0.9
    for side in ("top", "bot"):
        pts = []
        x = u * 1.0
        k = 0
        while x <= W - u * 1.0 + 1:
            pts.append((x, y_top if k % 2 == 0 else y_bot) if side == "top" else (x, H - (y_top if k % 2 == 0 else y_bot)))
            x += step; k += 1
        d.line(pts, fill=C["accent"], width=int(u * 0.28))
    for side in ("l", "r"):
        pts = []
        y = u * 1.0; k = 0
        while y <= H - u * 1.0 + 1:
            xx = y_top if k % 2 == 0 else y_bot
            pts.append((xx, y) if side == "l" else (W - xx, y))
            y += step; k += 1
        d.line(pts, fill=C["accent"], width=int(u * 0.28))
    # field
    f0 = u * 2.9
    d.rectangle([f0, f0, W - f0, H - f0], fill=C["field"])
    dw = u * 1.6
    nx = int((W - 2 * f0) / dw) + 2; ny = int((H - 2 * f0) / dw) + 2
    for i in range(nx):
        for j in range(ny):
            cx = f0 + i * dw; cy = f0 + j * dw
            if cx > W - f0 or cy > H - f0:
                continue
            rr = dw * 0.32
            d.polygon([(cx, cy - rr), (cx + rr, cy), (cx, cy + rr), (cx - rr, cy)], fill=C["motif"])
            d.polygon([(cx, cy - rr * 0.4), (cx + rr * 0.4, cy), (cx, cy + rr * 0.4), (cx - rr * 0.4, cy)], fill=C["light"])
    # medallion
    cx, cy = W / 2, H / 2
    for k, (sz, c) in enumerate(((0.36, "border"), (0.30, "accent"), (0.22, "light"), (0.14, "band"), (0.06, "accent"))):
        rr = min(W, H) * sz
        d.polygon([(cx, cy - rr), (cx + rr * 1.35, cy), (cx, cy + rr), (cx - rr * 1.35, cy)], fill=C[c])
    d.rectangle([f0, f0, W - f0, H - f0], outline=C["border"], width=int(u * 0.2))
    im = down(im, (W // SS, H // SS))
    a = np.asarray(im).astype(np.float32)
    # knotted-pile speckle + wear in the middle
    a *= (0.94 + 0.12 * r.random(a.shape[:2]))[..., None]
    if worn:
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        e = np.exp(-(((xx / a.shape[1] - 0.5) / 0.3) ** 2 + ((yy / a.shape[0] - 0.55) / 0.3) ** 2))
        g = a.mean(2, keepdims=True)
        a = a + (g * 1.05 - a) * (worn * e)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    save(im, name)


def runner(name, w_m, h_m, cols, ppm=700, seed=17):
    """a hall runner: long stripes of chevrons between border bands (u = length)"""
    W, H = int(w_m * ppm) * SS, int(h_m * ppm) * SS
    C = {k: rgb255(v) for k, v in cols.items()}
    im = Image.new("RGB", (W, H), C["field"])
    d = ImageDraw.Draw(im)
    u = H / 12
    for y0, y1, c in ((0, u, "border"), (H - u, H, "border"), (u * 1.4, u * 1.8, "accent"), (H - u * 1.8, H - u * 1.4, "accent")):
        d.rectangle([0, y0, W, y1], fill=C[c])
    step = u * 2.2
    x = -step
    k = 0
    while x < W + step:
        c = C["motif"] if k % 2 == 0 else C["light"]
        d.polygon([(x, u * 2.4), (x + step * 0.5, H / 2), (x, H - u * 2.4), (x + step * 0.35, H - u * 2.4),
                   (x + step * 0.85, H / 2), (x + step * 0.35, u * 2.4)], fill=c)
        x += step; k += 1
    im = down(im, (W // SS, H // SS))
    a = np.asarray(im).astype(np.float32)
    a *= (0.94 + 0.12 * rng(seed).random(a.shape[:2]))[..., None]
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), name)


# ------------------------------------------------------------------ fabric, tile, concrete, plaster
def weave(name, px=512, threads=16, seed=19):
    """plain-weave fabric multiplier (grey around 0.9), one tile = `threads` threads each way (mapped ~6 cm)"""
    W = px * SS
    im = Image.new("L", (W, W), 200)
    d = ImageDraw.Draw(im)
    c = W / threads
    r = rng(seed)
    for i in range(threads):
        for j in range(threads):
            over = (i + j) % 2 == 0
            x0, y0 = i * c, j * c
            v = int(r.uniform(205, 240))
            if over:   # warp over: a vertical capsule
                d.rounded_rectangle([x0 + c * 0.12, y0 - c * 0.05, x0 + c * 0.88, y0 + c * 1.05], radius=c * 0.3, fill=v)
                d.line([(x0 + c * 0.5, y0 + c * 0.1), (x0 + c * 0.5, y0 + c * 0.9)], fill=v - 25, width=max(1, int(c * 0.06)))
            else:      # weft over: a horizontal capsule
                d.rounded_rectangle([x0 - c * 0.05, y0 + c * 0.12, x0 + c * 1.05, y0 + c * 0.88], radius=c * 0.3, fill=v - 12)
    im = down(im, (px, px)).filter(ImageFilter.GaussianBlur(0.5))
    save(im.convert("RGB"), name)


def tiles(name, tile_m, n, cols, grout, px=1024, seed=23, gw=0.08, bevel=True, checker=False):
    """n x n square tiles (one image = n tiles each way), per-tile colour from cols, grout lines, a soft bevel"""
    r = rng(seed)
    W = px * SS
    im = Image.new("RGB", (W, W), rgb255(grout))
    d = ImageDraw.Draw(im)
    c = W / n
    g = c * gw
    for i in range(n):
        for j in range(n):
            base = cols[(i + j) % 2] if checker else (cols[int(r.integers(len(cols)))] if len(cols) > 1 else cols[0])
            col = jitter(base, r, 0.04)
            x0, y0 = i * c + g / 2, j * c + g / 2
            d.rounded_rectangle([x0, y0, x0 + c - g, y0 + c - g], radius=g * 0.6, fill=col)
            if bevel:
                hl = tuple(min(255, int(v * 1.08)) for v in col)
                sh = tuple(int(v * 0.9) for v in col)
                d.line([(x0 + g, y0 + g * 0.6), (x0 + c - 2 * g, y0 + g * 0.6)], fill=hl, width=int(g * 0.5))
                d.line([(x0 + c - g * 1.6, y0 + g), (x0 + c - g * 1.6, y0 + c - 2 * g)], fill=sh, width=int(g * 0.5))
    im = mul_noise(down(im, (px, px)), 0.03, 40, seed)
    save(im, name)


def concrete(name, size_m=4.0, px=2048, seed=29):
    """garage floor: grey mottle, a saw-cut joint grid, scuffs, tyre arcs, dark (never red) oil stains, hairline cracks"""
    r = rng(seed)
    a = np.zeros((px, px, 3), np.float32) + np.array(rgb255("#8e8b86"), np.float32)
    m = wrap_noise((px, px), 90, seed) * 0.6 + wrap_noise((px, px), 18, seed + 1) * 0.3 + r.random((px, px)) * 0.1
    a *= (0.86 + 0.24 * m)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    W = px * SS
    big = im.resize((W, W), Image.BILINEAR)
    ov = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    s = W / size_m
    for k in range(int(size_m / 2)):   # joints every 2 m
        x = k * 2 * s
        d.line([(x, 0), (x, W)], fill=(60, 58, 56, 200), width=3 * SS)
        d.line([(0, x), (W, x)], fill=(60, 58, 56, 200), width=3 * SS)
    for k in range(9):   # oil stains: soft dark blobs
        cx, cy, rr = r.uniform(0, W), r.uniform(0, W), r.uniform(0.08, 0.3) * s

        def st(dx, dy, cx=cx, cy=cy, rr=rr):
            for q in range(6):
                f = 1 - q / 6
                d.ellipse([cx + dx - rr * f * 1.3, cy + dy - rr * f, cx + dx + rr * f * 1.3, cy + dy + rr * f], fill=(40, 38, 36, 26))
        tiled(st, W, W)
    for k in range(40):  # scuffs
        cx, cy = r.uniform(0, W), r.uniform(0, W)
        ln = r.uniform(0.1, 0.5) * s; ang = r.uniform(0, 6.28)
        d.line([(cx, cy), (cx + ln * math.cos(ang), cy + ln * math.sin(ang))], fill=(55, 52, 50, 70), width=int(r.uniform(2, 6) * SS))
    for k in range(4):   # tyre arcs
        cx, cy, rr = r.uniform(0, W), r.uniform(0, W), r.uniform(1.0, 2.5) * s
        a0 = r.uniform(0, 360)
        for off in (0, 0.22 * s):
            d.arc([cx - rr - off, cy - rr - off, cx + rr + off, cy + rr + off], a0, a0 + 50, fill=(45, 43, 42, 60), width=int(0.07 * s))
    for k in range(6):   # hairline cracks
        x, y = r.uniform(0, W), r.uniform(0, W)
        pts = [(x, y)]
        ang = r.uniform(0, 6.28)
        for q in range(14):
            ang += r.uniform(-0.6, 0.6); x += math.cos(ang) * 0.05 * s; y += math.sin(ang) * 0.05 * s
            pts.append((x, y))
        d.line(pts, fill=(50, 48, 46, 150), width=SS)
    big = Image.alpha_composite(big.convert("RGBA"), ov).convert("RGB")
    save(down(big, (px, px)), name)


def plaster(name, px=1024, seed=31):
    """paint/plaster multiplier around 1: soft roller mottle + fine stipple (grey)"""
    r = rng(seed)
    m = wrap_noise((px, px), 30, seed) * 0.5 + wrap_noise((px, px), 4, seed + 1) * 0.3 + r.random((px, px)) * 0.2
    a = (200 + 40 * (m - 0.5)).clip(0, 255).astype(np.uint8)
    save(Image.fromarray(a).convert("RGB"), name)


def siding(name, px=1024, board_m=0.18, size_m=1.8, seed=37):
    """exterior clapboard multiplier: horizontal boards with a shadow line under each lap"""
    W = px
    a = np.full((W, W), 225, np.float32)
    n = int(round(size_m / board_m))
    bh = W / n
    y = np.arange(W)[:, None] % bh / bh
    a = a * (0.90 + 0.12 * y) - 70 * (y < 0.06)
    a *= 0.97 + 0.06 * wrap_noise((W, W), 20, seed)
    save(Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGB"), name)


def shingles(name, px=1024, seed=41):
    """roof shingles multiplier: staggered tabs with dark gaps"""
    r = rng(seed)
    W = px * SS
    im = Image.new("L", (W, W), 60)
    d = ImageDraw.Draw(im)
    rows, cols = 8, 6
    rh, cw = W / rows, W / cols
    for j in range(rows):
        off = (cw / 2) if j % 2 else 0
        for i in range(-1, cols + 1):
            x0 = i * cw + off
            v = int(r.uniform(170, 230))
            d.rectangle([x0 + SS * 2, j * rh, x0 + cw - SS * 2, j * rh + rh - SS * 3], fill=v)
    save(down(im, (px, px)).convert("RGB"), name)


def pegboard(name, px=1024, size_m=0.6, pitch_m=0.025, seed=71):
    """tempered-hardboard pegboard multiplier: a hole every 2.5 cm (dark dot with a lit lower lip), soft fibre mottle"""
    r = rng(seed)
    W = px * SS
    a = np.full((px, px), 200, np.float32) * (0.93 + 0.1 * wrap_noise((px, px), 14, seed))[..., :]
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((W, W), Image.BILINEAR)
    d = ImageDraw.Draw(im)
    n = int(round(size_m / pitch_m)); st = W / n; rr = st * 0.14
    for j in range(n):
        for i in range(n):
            cx, cy = (i + 0.5) * st, (j + 0.5) * st
            d.ellipse([cx - rr, cy - rr + SS, cx + rr, cy + rr + SS], fill=232)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=40)
    save(down(im, (px, px)).convert("RGB"), name)


def cinderblock(name, px=1024, size_m=1.6, seed=73):
    """painted concrete block wall multiplier: 40 x 20 cm blocks, running bond, recessed mortar, pitted face"""
    r = rng(seed)
    W = px * SS
    base = wrap_noise((px, px), 3, seed) * 0.5 + wrap_noise((px, px), 25, seed + 1) * 0.5
    a = (205 + 40 * (base - 0.5))
    pits = r.random((px, px)) < 0.004
    a[pits] -= 70
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((W, W), Image.BILINEAR)
    d = ImageDraw.Draw(im)
    bw, bh = W / (size_m / 0.4), W / (size_m / 0.2)
    rows = int(round(W / bh))
    for j in range(rows + 1):
        y = j * bh
        d.line([(0, y), (W, y)], fill=120, width=4 * SS)
        d.line([(0, y + 3 * SS), (W, y + 3 * SS)], fill=232, width=SS)
        off = bw / 2 if j % 2 else 0
        x = off
        while x < W + bw:
            d.line([(x, y), (x, y + bh)], fill=120, width=4 * SS)
            x += bw
    save(down(im, (px, px)).convert("RGB"), name)


def canvas(name, col="#8a8a5e", px=1024, size_m=1.2, seed=79):
    """dusty canvas tarp: heavy weave, pale dust settled in big patches and along fold lines, darker grease smudges"""
    r = rng(seed)
    c = np.array(rgb255(col), np.float32)
    yy, xx = np.mgrid[0:px, 0:px]
    th = px / (size_m / 0.004)
    wv = 0.93 + 0.07 * (np.sin(xx / th * math.pi) * np.sin(yy / th * math.pi) > 0)
    dust = np.clip(wrap_noise((px, px), 60, seed) * 1.6 - 0.55, 0, 1) * 0.55
    folds = np.zeros((px, px), np.float32)
    im = Image.new("L", (px, px), 0); d = ImageDraw.Draw(im)
    for k in range(7):
        x0, y0 = r.uniform(0, px), r.uniform(0, px); ang = r.uniform(0, 6.28); ln = r.uniform(0.3, 0.8) * px
        def fl(dx, dy, x0=x0, y0=y0, ang=ang, ln=ln):
            d.line([(x0 + dx, y0 + dy), (x0 + dx + ln * math.cos(ang), y0 + dy + ln * math.sin(ang))], fill=255, width=int(px * 0.02))
        tiled(fl, px, px)
    folds = gaussian_filter(np.asarray(im, np.float32) / 255, 16, mode='wrap') * 0.9
    grime = np.clip(wrap_noise((px, px), 30, seed + 3) * 2.2 - 1.5, 0, 1) * 0.35
    a = c * wv[..., None] * (1 - grime[..., None])
    dust_c = np.array(rgb255("#d8d2c0"), np.float32)
    k = np.clip(dust + folds, 0, 0.8)[..., None]
    a = a * (1 - k) + dust_c * k
    save(Image.fromarray(a.clip(0, 255).astype(np.uint8)), name)


def vinyl(name, px=512, seed=83):
    """diner booth vinyl multiplier: a tufted grid of soft dimples with a faint grain"""
    r = rng(seed)
    yy, xx = np.mgrid[0:px, 0:px] / px
    n = 4
    dx = (xx * n) % 1 - 0.5; dy = (yy * n) % 1 - 0.5
    dimple = np.exp(-(dx ** 2 + dy ** 2) / 0.006)
    puff = 0.5 + 0.5 * np.cos(dx * 2 * math.pi) * np.cos(dy * 2 * math.pi)
    a = 200 + 30 * (puff - 0.5) - 90 * dimple + 10 * (r.random((px, px)) - 0.5)
    save(Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGB"), name)


def brick(name, px=1024, size_m=1.2, seed=89):
    """red-brown brick (the diner's back wall below the menu board, the street facade): running bond, per-brick tone"""
    r = rng(seed)
    W = px * SS
    im = Image.new("RGB", (W, W), rgb255("#cfc6b6"))
    d = ImageDraw.Draw(im)
    nb, rows = int(round(size_m / 0.215)), int(round(size_m / 0.075))
    bw, bh = W / nb, W / rows
    g = 2.2 * SS * px / 1024 * 2
    for j in range(rows):
        off = bw / 2 if j % 2 else 0
        x = off
        while x < W + off - 1:
            col = jitter("#a0583e", r, 0.12, 0.15)
            def bk(dx, dy, x=x, j=j, col=col):
                d.rectangle([x + dx + g, j * bh + dy + g, x + dx + bw - g, j * bh + dy + bh - g], fill=col)
            tiled(bk, W, W)
            x += bw
    im = mul_noise(down(im, (px, px)), 0.08, 6, seed)
    save(im, name)


# ------------------------------------------------------------------ the set
ALL = {
    "floor_hall": lambda: planks("floor_hall", base="#7a4a2e", spread=0.12, seed=1, worn=0.05),
    "floor_living": lambda: planks("floor_living", base="#8f5a36", spread=0.14, seed=2, worn=0.04),
    "floor_rosie": lambda: planks("floor_rosie", base="#b0805a", spread=0.10, seed=4, board=0.12),
    "grain": lambda: grain("grain"),
    "wall_hall": lambda: wallpaper_sprig("wall_hall", bg="#7d8fa8", petal="#a9b6c8", leaf="#5f7390", stem="#5f7390",
                                         centre="#c9b98a", dot="#94a3ba", n=3, fade=0.15, stripe="#7486a0"),
    "wall_living": lambda: wallpaper_sprig("wall_living", bg="#8f9a74", petal="#c79a74", leaf="#6d7a54", stem="#6d7a54",
                                           centre="#e0c48a", dot="#a3ad88", n=3, seed=6, fade=0.12),
    "wall_rosie": lambda: wallpaper_stars("wall_rosie", bg="#f3c7a6", star1="#ffe08a", star2="#ffffff", cloud="#fbe3d0", dot="#f09a9a"),
    "wall_kitchen": lambda: wallpaper_stripe("wall_kitchen", bg="#d8cfa6", s1="#c4b98a", s2="#a8a074"),
    "wall_diner": lambda: wallpaper_stripe("wall_diner", bg="#f2ece0", s1="#e6ddca", s2="#d9cdb4", seed=12),
    "rug_living": lambda: rug_geo("rug_living", 2.6, 1.8, dict(field="#7a3a3a", border="#2e2a44", band="#c8a060",
                                                               motif="#d8b878", accent="#3e6a7a", light="#e8d8b4"), worn=0.25),
    "rug_rosie": lambda: rug_geo("rug_rosie", 1.6, 1.1, dict(field="#7ab0c8", border="#f0a0b0", band="#ffe08a",
                                                             motif="#ffffff", accent="#f08a8a", light="#fff4dc"), seed=14),
    "rug_diner_mat": lambda: runner("rug_diner_mat", 1.6, 0.9, dict(field="#3a4a5a", border="#202830", accent="#c84a3a",
                                                                    motif="#d8c8a0", light="#5a6a7a")),
    "runner_hall": lambda: runner("runner_hall", 3.2, 0.85, dict(field="#5a3a4a", border="#2a2234", accent="#c89060",
                                                                 motif="#b06a5a", light="#e0c8a0")),
    "weave": lambda: weave("weave"),
    "tile_kitchen": lambda: tiles("tile_kitchen", 0.15, 8, ["#e8e4d8", "#e0dccc", "#ece8dc"], "#8a8478", gw=0.07),
    "tile_bath": lambda: tiles("tile_bath", 0.2, 6, ["#9cc8c4", "#a8d0cc", "#90c0bc"], "#e8eee8", gw=0.06),
    "tile_floor_bath": lambda: tiles("tile_floor_bath", 0.3, 4, ["#e8e8e0", "#3a4048"], "#7a7a74", gw=0.04, seed=24, checker=True),
    "tile_kitchen_floor": lambda: tiles("tile_kitchen_floor", 0.3, 6, ["#d8ccb0", "#b8a888"], "#6a6250", gw=0.035, seed=25, checker=True),
    "tile_diner_floor": lambda: tiles("tile_diner_floor", 0.3, 6, ["#f0ece4", "#2c2c34"], "#8a8680", gw=0.03, seed=26, bevel=False, checker=True),
    "concrete": lambda: concrete("concrete"),
    "plaster": lambda: plaster("plaster"),
    "siding": lambda: siding("siding"),
    "shingles": lambda: shingles("shingles"),
}


# ------------------------------------------------------------------ the hole, dust, spackle, art
def cracks(name, size_m=0.9, px=1024, hole_r=0.115, seed=43):
    """hairline cracks radiating from the hole's rim + a faint grey bruise of dust/scuff, RGBA (alpha = ink)"""
    r = rng(seed)
    W = px * SS
    s = W / size_m
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = W / 2
    # soft scuff halo
    for q in range(14):
        rr = (hole_r + 0.02 + q * 0.008) * s
        d.ellipse([c - rr, c - rr * 0.95, c + rr, c + rr * 0.95], fill=(70, 62, 58, 7))
    for k in range(10):
        ang = r.uniform(0, 2 * math.pi)
        x, y = c + math.cos(ang) * hole_r * s * 0.95, c + math.sin(ang) * hole_r * s * 0.95
        ln = r.uniform(0.05, 0.24) * s
        steps = int(ln / (0.012 * s)) + 2
        pts = [(x, y)]
        a = ang
        w = r.uniform(1.6, 2.6) * SS
        for q in range(steps):
            a += r.uniform(-0.45, 0.45)
            x += math.cos(a) * 0.012 * s; y += math.sin(a) * 0.012 * s
            pts.append((x, y))
            if r.random() < 0.12:   # a branch
                bx, by, ba = x, y, a + r.choice([-1, 1]) * r.uniform(0.5, 1.0)
                bp = [(bx, by)]
                for _ in range(int(r.integers(3, 8))):
                    ba += r.uniform(-0.4, 0.4); bx += math.cos(ba) * 0.01 * s; by += math.sin(ba) * 0.01 * s
                    bp.append((bx, by))
                d.line(bp, fill=(52, 42, 44, 200), width=max(SS, int(w * 0.5)))
        for i in range(len(pts) - 1):   # taper toward the tip
            f = 1 - i / len(pts)
            d.line([pts[i], pts[i + 1]], fill=(46, 38, 40, int(150 + 90 * f)), width=max(SS, int(w * (0.35 + 0.65 * f))))
    im = im.resize((px, px), Image.LANCZOS)
    save(im, name)


def dust(name, px=512, seed=47):
    """plaster dust on the floor: a pale powder patch, RGBA"""
    r = rng(seed)
    n = gaussian_filter(r.random((px, px)), 2.0)
    yy, xx = np.mgrid[0:px, 0:px] / px - 0.5
    fall = np.exp(-((xx / 0.32) ** 2 + (yy / 0.22) ** 2))
    a = np.clip((n - 0.47) * 6, 0, 1) * fall * 0.75 + fall * 0.22
    rgba = np.zeros((px, px, 4), np.uint8)
    rgba[..., :3] = (236, 230, 220)
    rgba[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    save(Image.fromarray(rgba, "RGBA"), name)


def feather(name, px=512, seed=53):
    """spackle feathering around the patch: opaque off-white centre fading out irregularly, RGBA; a few sanding swirls"""
    r = rng(seed)
    yy, xx = np.mgrid[0:px, 0:px] / px - 0.5
    rad = np.maximum(np.abs(xx) * 1.0, np.abs(yy) * 1.04) + 0.02 * np.hypot(xx, yy)
    edge = 0.33 + 0.05 * (wrap_noise((px, px), 18, seed) - 0.5)
    a = np.clip((edge - rad) / 0.12, 0, 1) ** 0.8
    shade = 228 + 18 * (wrap_noise((px, px), 6, seed + 2) - 0.5) - 10 * a
    rgba = np.zeros((px, px, 4), np.uint8)
    rgba[..., 0] = np.clip(shade + 6, 0, 255); rgba[..., 1] = np.clip(shade + 2, 0, 255); rgba[..., 2] = np.clip(shade - 6, 0, 255)
    rgba[..., 3] = (a * 255).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    d = ImageDraw.Draw(im)
    for k in range(10):
        cx, cy, rr = r.uniform(0.3, 0.7) * px, r.uniform(0.3, 0.7) * px, r.uniform(0.05, 0.14) * px
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], r.uniform(0, 360), r.uniform(0, 360) + 200, fill=(212, 206, 196, 255), width=2)
    save(im, name)


def spackle_patch(name, size_m=0.56, px=1400, seed=53):
    """a hand-trowelled drywall repair, RGBA: overlapping strokes of joint compound in an uneven outline, each with a
    lit body, a darker ridge on its trailing edge and dry-brushed ends; opaque over the hole (r < ~0.14 m)"""
    r = rng(seed)
    s = px / size_m
    c = px / 2
    yy, xx = np.mgrid[0:px, 0:px].astype(np.float32)
    col = np.zeros((px, px, 3), np.float32); alp = np.zeros((px, px), np.float32)
    grain = wrap_noise((px, px), 90, seed + 1) - 0.5
    fine = gaussian_filter(r.random((px, px)).astype(np.float32), (0.6, 0.6)) - 0.5
    base = np.array([238, 232, 219], np.float32)
    # the filled core (always opaque over the hole), then vertical coverage, then crossing finishing strokes
    core = np.clip((0.142 + 0.006 * grain - np.hypot((xx - c) / s, (yy - c) / s)) * s / 3, 0, 1)
    col[:] = base * 0.97; alp[:] = core
    ST = [(-0.095, 0.005, 88, 0.30, 0.085), (0.0, 0.012, 93, 0.33, 0.095), (0.095, -0.008, 86, 0.29, 0.085)]
    ST += [(-0.01, 0.10, 6, 0.27, 0.075), (0.015, 0.035, -9, 0.33, 0.085), (-0.012, -0.045, 11, 0.32, 0.085),
           (0.01, -0.108, -5, 0.25, 0.07), (0.04, 0.0, 32, 0.30, 0.075)]
    for k, (ox, oy, deg, ln, wd) in enumerate(ST):
        a = math.radians(deg + r.uniform(-3, 3))
        dx, dy = (xx - c) / s - ox, (yy - c) / s + oy
        u = dx * math.cos(a) - dy * math.sin(a); v = dx * math.sin(a) + dy * math.cos(a)      # along / across the stroke
        v = v + 0.10 * u * u / ln * (1 if k % 2 else -1)                                      # a slight wrist arc
        streak = gaussian_filter(r.random(512).astype(np.float32), 2.2); streak = (streak - streak.mean()) / (streak.std() + 1e-6)
        sv = np.interp(np.clip(v / wd + 0.5, 0, 1) * 511, np.arange(512), streak)
        soft = gaussian_filter(streak, 9); soft = soft / (soft.std() + 1e-6)
        se = np.interp(np.clip(v / wd + 0.5, 0, 1) * 511, np.arange(512), soft)
        half = ln / 2 + 0.0065 * se + 0.0014 * sv - 0.10 * v * v / wd                         # uneven, rounded stroke ends
        m = np.clip((half - np.abs(u)) * s / 5.0, 0, 1) * np.clip((wd / 2 + 0.0035 * grain - np.abs(v)) * s / 2.0, 0, 1)
        t = np.clip(v / wd + 0.5, 0, 1)
        lum = 1.0 + 0.035 * (0.5 - t) + 0.014 * sv + 0.03 * fine + r.uniform(-0.025, 0.02)
        ridge = np.exp(-((v - wd / 2 * 0.93) * s / 4.5) ** 2)                                 # the ridge the blade leaves
        light = np.exp(-((v - wd / 2 * 0.80) * s / 6.0) ** 2)
        lum = lum - 0.26 * ridge + 0.045 * light
        c3 = base[None, None] * lum[..., None]
        col = col * (1 - m[..., None]) + c3 * m[..., None]
        alp = alp + (1 - alp) * m
    # a drawn contour that comes and goes, and a thin sanded haze around the compound
    solid = alp > 0.5
    inner = gaussian_filter(solid.astype(np.float32), 2.2)
    line = np.clip(1 - np.abs(inner - 0.5) / 0.34, 0, 1) * np.clip((wrap_noise((px, px), 5, seed + 9) - 0.30) * 5, 0.25, 1)
    haze = np.clip(gaussian_filter(solid.astype(np.float32), 0.014 * s) * 1.3, 0, 1) * (0.20 + 0.45 * grain)
    haze = np.clip(haze, 0, 0.5) * (1 - alp)
    A = alp + haze
    C = (col * alp[..., None] + np.array([226, 219, 206], np.float32) * haze[..., None]) / np.maximum(A, 1e-4)[..., None]
    L_ = (line * 0.8)[..., None]
    C = C * (1 - L_) + np.array([74, 62, 66], np.float32) * L_
    A = np.maximum(A, line * 0.8)
    save(Image.fromarray(np.dstack([np.clip(C, 0, 255), np.clip(A, 0, 1) * 255]).astype(np.uint8), "RGBA"), name)


def art_landscape(name, px=768, seed=59):
    """a framed print: rolling hills, a sun, a lone tree (flat shapes)"""
    W, H = px * SS, int(px * 0.75) * SS
    im = Image.new("RGB", (W, H), rgb255("#f2d8b0"))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, H * 0.55], fill=rgb255("#9ec8d8"))
    d.ellipse([W * 0.68, H * 0.12, W * 0.82, H * 0.31], fill=rgb255("#ffd27a"))
    for k, (col, yb) in enumerate((("#7aa070", 0.52), ("#5f8a5a", 0.62), ("#4a7048", 0.74))):
        pts = [(0, H)] + [(x, H * (yb + 0.06 * math.sin(x / W * 6.28 * (1 + k * 0.4) + k))) for x in np.linspace(0, W, 40)] + [(W, H)]
        d.polygon(pts, fill=rgb255(col))
    d.rectangle([W * 0.27, H * 0.38, W * 0.29, H * 0.6], fill=rgb255("#5a3a2a"))
    d.ellipse([W * 0.21, H * 0.22, W * 0.35, H * 0.44], fill=rgb255("#3f6a44"))
    save(down(im, (W // SS, H // SS)), name)


def art_boat(name, px=600, seed=61):
    W, H = px * SS, int(px * 1.25) * SS
    im = Image.new("RGB", (W, H), rgb255("#e8eef2"))
    d = ImageDraw.Draw(im)
    d.rectangle([0, H * 0.6, W, H], fill=rgb255("#4a78a0"))
    for k in range(6):
        y = H * (0.66 + k * 0.05)
        d.line([(W * 0.1, y), (W * 0.9, y)], fill=rgb255("#6a98c0"), width=3 * SS)
    d.polygon([(W * 0.25, H * 0.6), (W * 0.75, H * 0.6), (W * 0.66, H * 0.68), (W * 0.33, H * 0.68)], fill=rgb255("#a0483a"))
    d.polygon([(W * 0.5, H * 0.18), (W * 0.5, H * 0.58), (W * 0.26, H * 0.58)], fill=rgb255("#fbf6ec"))
    d.polygon([(W * 0.53, H * 0.26), (W * 0.53, H * 0.58), (W * 0.7, H * 0.58)], fill=rgb255("#f2c45a"))
    d.line([(W * 0.515, H * 0.16), (W * 0.515, H * 0.6)], fill=rgb255("#3a2a24"), width=3 * SS)
    save(down(im, (W // SS, H // SS)), name)


def art_family(name, px=600, seed=67):
    """a family snapshot reduced to shapes (three faceless figures in front of a house): no real people"""
    W, H = px * SS, int(px * 0.8) * SS
    im = Image.new("RGB", (W, H), rgb255("#b8d4e8"))
    d = ImageDraw.Draw(im)
    d.rectangle([0, H * 0.7, W, H], fill=rgb255("#7aa86a"))
    d.rectangle([W * 0.55, H * 0.3, W * 0.95, H * 0.72], fill=rgb255("#e8d8c0"))
    d.polygon([(W * 0.5, H * 0.32), (W * 0.75, H * 0.1), (W * 1.0, H * 0.32)], fill=rgb255("#a04a3a"))
    for (x, h, col, skin) in ((0.18, 0.5, "#c86a3a", "#e6b496"), (0.32, 0.45, "#3a8a8a", "#f2c8ac"), (0.25, 0.28, "#f0c040", "#f4ccb0")):
        top = H * (0.95 - h)
        d.ellipse([W * (x - 0.04), top, W * (x + 0.04), top + H * 0.08], fill=rgb255(skin))
        d.rectangle([W * (x - 0.05), top + H * 0.085, W * (x + 0.05), H * 0.95], fill=rgb255(col))
    im = down(im, (W // SS, H // SS))
    a = np.asarray(im).astype(np.float32) * 0.92 + np.array([18, 10, 0])  # faded print
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), name)


ALL.update({
    "cracks": lambda: cracks("cracks"),
    "dust": lambda: dust("dust"),
    "feather": lambda: feather("feather"),
    "spackle_patch": lambda: spackle_patch("spackle_patch"),
    "art_landscape": lambda: art_landscape("art_landscape"),
    "art_boat": lambda: art_boat("art_boat"),
    "art_family": lambda: art_family("art_family"),
    "pegboard": lambda: pegboard("pegboard"),
    "cinderblock": lambda: cinderblock("cinderblock"),
    "tarp": lambda: canvas("tarp", "#7d8458"),
    "vinyl": lambda: vinyl("vinyl"),
    "brick": lambda: brick("brick"),
})


def main(names):
    for n in names or ALL:
        ALL[n]()


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    main(sys.argv[1:])
