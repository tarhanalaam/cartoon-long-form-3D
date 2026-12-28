"""Frame compositor of the shot renderer (plain Python: numpy, Pillow, scipy; render_jobs.py calls it).

A frame = the unit plate(s) (Cycles, denoised, linear) + contact shadows + the character cards + Blender's bloom of
the plate, then the post (grade + saturation LUT measured from Blender, vignette, exposure + Khronos PBR Neutral
view transform LUT measured from Blender, sRGB) -> 8-bit PNG.

Cards (contracts §2/§7): RGBA images in a 600x1000 design space, soles at (300, 975), the figure 950 units tall;
metres per unit = heightM / 950. An upright card is a vertical plane through its soles turned to face the camera; a
lie card lies on the floor along its head direction, tilted 25 deg up toward the camera (cards.place, the same
maths). Each card is sampled through the camera at 3x3 subpixels and depth-tested against the plate's own depth
pass (same camera, 3x resolution), so furniture in front hides it exactly, with anti-aliased edges; glass never
hides a card (a card behind a window shows through it); "in_mirror" cards (the lead's mirrored card placed behind
a mirror or a dark window) show only inside mirror/glass pixels. No ink is ever drawn around a card.
Tint: the rig's base light + nearby practicals that are on (inverse square, capped; cards.tint_for), x "light";
"tint" overrides it. DOF: a card is blurred by its circle of confusion (thin-lens, the plate camera's lens/f-stop).
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from common import ASSETS, ROOT, b as tob
import jobs as J

POST = ASSETS / "post"
UNIT = 1.0 / 950.0
LIE_TILT = 25.0
SS = 3                       # supersampling per axis (= the data pass scale)
BASE = {"night": (0.50, 0.44, 0.66), "morning": (0.92, 0.82, 0.74), "day": (0.95, 0.92, 0.88),
        "sunset": (0.82, 0.62, 0.62), "diner": (1.0, 0.98, 0.95)}
# how figures sit in each rig after the grade: (brightness, share of the rig/lamp tint). The scene grade (exposure,
# look_sat, lifted purple blacks) washed the flat card colours out (rust-orange -> salmon), so a figure is laid over the
# graded set in its designed colours x this mild tint, mixed with GRADED of the fully graded look to keep it in the scene
FIGURE = {"night": (0.80, 0.55), "morning": (0.96, 0.6), "day": (0.96, 0.6), "sunset": (0.88, 0.6), "diner": (1.0, 0.6)}
GRADED = 0.2
VIGNETTE = 0.28              # rigs.compositor's vignette (its Blender branch does nothing in 5.3; applied here)
GLASS_T = 0.92               # a card seen through window glass
MIRROR_R = 0.85              # mirror reflectance for in_mirror cards
IDX_GLASS, IDX_MIRROR = 6, 7


# ------------------------------------------------------------------ colour
def srgb_to_lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def figure_ratio(rig, tint, own):
    """per channel: designed-colour light / graded-path tint. own = the job set the tint itself (used in full)"""
    k, sh = FIGURE.get(rig, (1.0, 0.6))
    if own:
        want = tint * k
    else:
        near = min(1.15, tint.max() / max(BASE.get(rig, (1, 1, 1))))         # a lamp close by lifts the figure a little
        want = (1 + sh * (tint / tint.max() - 1)) * k * near
    return (want / np.maximum(tint, 1e-6)).astype(np.float32)


class Post:
    _c = {}

    def __init__(self, rig, w, h):
        g = json.loads((POST / "grid.json").read_text())
        self.N, self.V, self.K = g["N"], g["vmax"], g["k"]
        self.l1 = np.load(str(POST / f"lut1_{rig}.npy")).astype(np.float32)
        self.l2 = np.load(str(POST / f"lut2_{rig}.npy")).astype(np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx + 0.5 - w / 2) / (0.65 * w)) ** 2 + ((yy + 0.5 - h / 2) / (0.575 * h)) ** 2
        t = np.clip((r2 - 0.55) / (1.45 - 0.55), 0, 1)
        self.vig = (1.0 - VIGNETTE * t * t * (3 - 2 * t)).astype(np.float32)
        rng = np.random.default_rng(1234)                      # a fixed dither (same every frame: no flicker)
        self.dither = ((rng.random((h, w, 1), dtype=np.float32) + rng.random((h, w, 1), dtype=np.float32)) - 1.0) * 0.5

    @classmethod
    def get(cls, rig, w, h):
        k = (rig, w, h)
        if k not in cls._c:
            cls._c[k] = cls(rig, w, h)
        return cls._c[k]

    def lut(self, L, x):
        """trilinear lookup; x (..., 3) linear -> (..., 3)"""
        N = self.N
        sh = x.shape
        x = x.reshape(-1, 3).astype(np.float32)
        u = np.log2(1.0 + np.clip(x, 0, self.V) * np.float32(self.K)) * np.float32((N - 1) / math.log2(1.0 + self.V * self.K))
        np.clip(u, 0, N - 1 - 1e-4, out=u)
        i = u.astype(np.int32); f = u - i
        flat = L.reshape(-1, 3)
        base = (i[:, 0] * N + i[:, 1]) * N + i[:, 2]
        fr, fg, fb = f[:, 0:1], f[:, 1:2], f[:, 2:3]
        out = np.zeros_like(x)
        for dr in (0, 1):
            wr = fr if dr else 1 - fr
            for dg in (0, 1):
                wrg = wr * (fg if dg else 1 - fg)
                for db in (0, 1):
                    w = wrg * (fb if db else 1 - fb)
                    out += np.take(flat, base + (dr * N + dg) * N + db, axis=0) * w
        return out.reshape(sh)

    def apply(self, lin, y0=0, x0=0):
        """linear RGB (h, w, 3) at offset (y0, x0) of the frame -> uint8"""
        h, w = lin.shape[:2]
        a = self.lut(self.l1, lin)
        a = np.maximum(a * self.vig[y0:y0 + h, x0:x0 + w, None], 0)
        d = self.lut(self.l2, a)
        return np.clip(d * 255.0 + 0.5 + self.dither[y0:y0 + h, x0:x0 + w], 0, 255).astype(np.uint8)

    def apply_px(self, lin, ys, xs):
        """linear RGB (n, 3) of the frame pixels (ys, xs) -> uint8 (n, 3)"""
        return self.quant(self.grade_px(lin, ys, xs), ys, xs)

    def grade_px(self, lin, ys, xs):
        """-> display values 0..1 (float)"""
        a = self.lut(self.l1, lin)
        a = np.maximum(a * self.vig[ys, xs][:, None], 0)
        return self.lut(self.l2, a)

    def quant(self, d, ys, xs):
        return np.clip(d * 255.0 + 0.5 + self.dither[ys, xs], 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ units
class Unit:
    _c = {}

    def __init__(self, udir):
        self.dir = Path(udir)
        self.meta = json.loads((self.dir / "meta.json").read_text())
        self.w, self.h = self.meta["w"], self.meta["h"]
        self._plate = self._bloom = self._z = self._idx = None
        c = self.meta["cam"]
        self.C = np.array(c["loc"], np.float64)
        self.R = np.array(c["right"], np.float64); self.U = np.array(c["up"], np.float64)
        self.F = -np.array(c["back"], np.float64)
        self.tanv = (c["sensor_h"] / 2.0) / c["lens"]
        self.aspect = self.w / self.h
        self.lens, self.sensor_h = c["lens"], c["sensor_h"]

    @classmethod
    def get(cls, udir):
        k = str(udir)
        if k not in cls._c:
            if len(cls._c) > 6:
                cls._c.pop(next(iter(cls._c)))
            cls._c[k] = cls(udir)
        return cls._c[k]

    @property
    def plate(self):
        if self._plate is None:
            self._plate = np.load(str(self.dir / "plate.npy")).astype(np.float32)
        return self._plate

    @property
    def bloom(self):
        if self._bloom is None:
            p = self.dir / "bloom.npy"
            self._bloom = np.load(str(p)).astype(np.float32) if p.exists() else np.zeros_like(self.plate)
        return self._bloom

    def data(self):
        if self._z is None:
            d = np.load(str(self.dir / "data.npz"))
            self._z = d["z"].astype(np.float32); self._idx = d["idx"]
        return self._z, self._idx

    def data_region(self, y0, y1, x0, x1):
        """3x depth / index of the frame pixels [y0:y1, x0:x1]"""
        z3, i3 = self.data()
        return z3[y0 * SS:y1 * SS, x0 * SS:x1 * SS], i3[y0 * SS:y1 * SS, x0 * SS:x1 * SS]

    def ray_dirs(self, px, py):
        """view-depth rays (dot(dir, F) = 1) through pixel coords px, py (any shape, float)"""
        sx = (px / self.w * 2 - 1) * np.float32(self.tanv * self.aspect)
        sy = (1 - py / self.h * 2) * np.float32(self.tanv)
        return [np.float32(self.F[i]) + sx * np.float32(self.R[i]) + sy * np.float32(self.U[i]) for i in range(3)]

    def project_xyz(self, X, Y, Z):
        """world points as three arrays -> (px, py, view depth), float32"""
        vx, vy, vz = X - np.float32(self.C[0]), Y - np.float32(self.C[1]), Z - np.float32(self.C[2])
        z = vx * np.float32(self.F[0]) + vy * np.float32(self.F[1]) + vz * np.float32(self.F[2])
        zs = np.where(np.abs(z) < 1e-6, np.float32(1e-6), z)
        sx = (vx * np.float32(self.R[0]) + vy * np.float32(self.R[1]) + vz * np.float32(self.R[2])) / zs / np.float32(self.tanv * self.aspect)
        sy = (vx * np.float32(self.U[0]) + vy * np.float32(self.U[1]) + vz * np.float32(self.U[2])) / zs / np.float32(self.tanv)
        return (sx + 1) / 2 * self.w, (1 - sy) / 2 * self.h, z

    # camera maths (Blender coordinates); rays have dot(dir, F) = 1 so the ray parameter is the view depth
    def rays(self, px, py):
        sx = (px / self.w * 2 - 1) * self.tanv * self.aspect
        sy = (1 - py / self.h * 2) * self.tanv
        return self.F[None, :] + sx[:, None] * self.R[None, :] + sy[:, None] * self.U[None, :]

    def screen(self, x0, x1, y0, y1, ss):
        """screen-plane offsets of subpixel centres: sx (1, w*ss), sy (h*ss, 1), float32"""
        px = (np.arange(x0 * ss, x1 * ss, dtype=np.float32) + 0.5) / ss
        py = (np.arange(y0 * ss, y1 * ss, dtype=np.float32) + 0.5) / ss
        sx = (px / self.w * 2 - 1) * np.float32(self.tanv * self.aspect)
        sy = (1 - py / self.h * 2) * np.float32(self.tanv)
        return sx[None, :], sy[:, None]

    def project(self, P):
        v = np.asarray(P, np.float64) - self.C
        z = v @ self.F
        zs = np.where(np.abs(z) < 1e-6, 1e-6, z)
        sx = (v @ self.R) / zs / (self.tanv * self.aspect)
        sy = (v @ self.U) / zs / self.tanv
        return (sx + 1) / 2 * self.w, (1 - sy) / 2 * self.h, z


def _nearest(img, x, y):
    h, w = img.shape[:2]
    xi = np.clip(x, 0, w - 1).astype(np.int32); yi = np.clip(y, 0, h - 1).astype(np.int32)
    if img.flags["C_CONTIGUOUS"]:
        return np.take(img.reshape(-1), yi * w + xi)
    return img[yi, xi]


def _bilin(img, x, y):
    """img (h, w, c) float32 sampled at pixel coords (pixel centres at +0.5), clamped -> (..., c)"""
    h, w, c = img.shape
    x = np.clip(x - 0.5, 0, w - 1.001); y = np.clip(y - 0.5, 0, h - 1.001)
    x0 = x.astype(np.int32); y0 = y.astype(np.int32)
    fx = (x - x0).ravel()[:, None]; fy = (y - y0).ravel()[:, None]
    flat = img.reshape(-1, c)
    i = (y0 * w + x0).ravel()
    top = np.take(flat, i, axis=0); top *= 1 - fx; top += np.take(flat, i + 1, axis=0) * fx
    bot = np.take(flat, i + w, axis=0); bot *= 1 - fx; bot += np.take(flat, i + w + 1, axis=0) * fx
    top *= 1 - fy; top += bot * fy
    return top.reshape(x.shape + (c,))


class WarpUnit(Unit):
    """a frame of a slow camera move between two rendered keys: the keys' plates are reprojected through their
    depth into this frame's camera (fixed-point backward warp, 4 iterations), each sample kept where the key sees
    the same surface (depth agrees within 3 %), blended by time. Same interface as Unit (plate, bloom, data_region)."""

    def __init__(self, ua, ub, t, cam):
        self.a, self.b, self.t = ua, ub, float(t)
        self.meta = dict(ua.meta)
        self.w, self.h = ua.w, ua.h
        C, Rv, U, F, tv = J.cam_basis(cam)
        self.C = np.array(C, np.float64); self.R = np.array(Rv, np.float64); self.U = np.array(U, np.float64)
        self.F = np.array(F, np.float64)
        self.tanv = tv; self.aspect = self.w / self.h
        self.sensor_h = ua.sensor_h; self.lens = self.sensor_h / 2.0 / tv
        self.meta["cam"] = dict(ua.meta["cam"], loc=C, right=Rv, up=U, back=[-x for x in F], lens=self.lens)
        self._full = None

    def _warp(self, px, py, ss):
        """target pixel coords -> (rgb, bloom, z, idx) blended from both keys; ss = depth sampling factor of keys"""
        out = []
        for K in (self.a, self.b):
            z3, i3 = K.data()
            zk1 = z3[1::SS, 1::SS]
            dx, dy, dz = self.ray_dirs(px, py)
            z = _nearest(zk1, px, py).astype(np.float32)
            for _ in range(4):
                xk, yk, _zk = K.project_xyz(np.float32(self.C[0]) + dx * z, np.float32(self.C[1]) + dy * z, np.float32(self.C[2]) + dz * z)
                zs = _nearest(z3, xk * SS, yk * SS)
                kx, ky, kz = K.ray_dirs(xk, yk)
                qx = np.float32(K.C[0]) + kx * zs - np.float32(self.C[0])
                qy = np.float32(K.C[1]) + ky * zs - np.float32(self.C[1])
                qz = np.float32(K.C[2]) + kz * zs - np.float32(self.C[2])
                z = qx * np.float32(self.F[0]) + qy * np.float32(self.F[1]) + qz * np.float32(self.F[2])
            xk, yk, zk = K.project_xyz(np.float32(self.C[0]) + dx * z, np.float32(self.C[1]) + dy * z, np.float32(self.C[2]) + dz * z)
            zs = _nearest(z3, xk * SS, yk * SS)
            err = np.abs(zk - zs) / np.maximum(zs, 0.05)
            inside = (xk >= 0) & (xk < K.w) & (yk >= 0) & (yk < K.h)
            out.append((xk, yk, z, err, inside, _nearest(i3, xk * SS, yk * SS)))
        (xa, ya, za, ea, ia, ida), (xb, yb, zb, eb, ib, idb) = out
        va = (ea < 0.03) & ia; vb = (eb < 0.03) & ib
        wa = (1 - self.t) * va; wb = self.t * vb
        none = (wa + wb) <= 0
        pick_a = ia & (~ib | (ea <= eb))
        wa = np.where(none, pick_a * 1.0, wa).astype(np.float32); wb = np.where(none, (~pick_a) * 1.0, wb).astype(np.float32)
        sw = wa + wb
        wa /= sw; wb /= sw
        z = np.where(wa >= wb, za, zb)
        idx = np.where(wa >= wb, ida, idb)
        return (xa, ya, xb, yb, wa, wb), z, idx

    def _full_frame(self):
        if self._full is None:
            yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
            (xa, ya, xb, yb, wa, wb), z, idx = self._warp(xx + 0.5, yy + 0.5, 1)
            plate = _bilin(self.a.plate, xa, ya) * wa[..., None] + _bilin(self.b.plate, xb, yb) * wb[..., None]
            bloom = _bilin(self.a.bloom, xa, ya) * wa[..., None] + _bilin(self.b.bloom, xb, yb) * wb[..., None]
            self._full = (plate.astype(np.float32), bloom.astype(np.float32))
        return self._full

    @property
    def plate(self):
        return self._full_frame()[0]

    @property
    def bloom(self):
        return self._full_frame()[1]

    def data(self):
        raise RuntimeError("WarpUnit: use data_region")

    def data_region(self, y0, y1, x0, x1):
        py = (np.arange(y0 * SS, y1 * SS, dtype=np.float32) + 0.5) / SS
        px = (np.arange(x0 * SS, x1 * SS, dtype=np.float32) + 0.5) / SS
        X, Y = np.meshgrid(px, py)
        _, z, idx = self._warp(X, Y, SS)
        return z.astype(np.float32), idx

# ------------------------------------------------------------------ card geometry (cards.place in Blender coords)
def card_frame(card, C):
    k = card["heightM"]; s = k * UNIT
    P = np.array(tob(card["p"]), np.float64)
    to_cam = C - P
    h = np.array([to_cam[0], to_cam[1], 0.0])
    h = h / np.linalg.norm(h) if np.linalg.norm(h) > 1e-6 else np.array([0.0, -1.0, 0.0])
    lie = card.get("lie")
    lift = float(card.get("lift", 0.0))
    if not lie:
        yaw = math.atan2(-h[0], h[1]) + math.pi
        X = np.array([math.cos(yaw), math.sin(yaw), 0.0]); Z = np.array([0.0, 0.0, 1.0])
        return P + np.array([0, 0, lift]), X, Z, s, None
    opts = lie if isinstance(lie, dict) else {}
    tilt = math.radians(opts.get("tilt", LIE_TILT))
    right = np.array([-h[1], h[0], 0.0])
    if "yaw" in opts:
        a = math.radians(opts["yaw"])
        d = np.array(tob((math.sin(a), 0.0, math.cos(a))))
    else:
        d = right if opts.get("head", "right") == "right" else -right
    d = np.array([d[0], d[1], 0.0]); d /= np.linalg.norm(d)
    side = np.cross([0.0, 0.0, 1.0], d); side /= np.linalg.norm(side)
    if side @ h < 0:
        side = -side
    n = np.array([0.0, 0.0, 1.0]) * math.cos(tilt) + side * math.sin(tilt); n /= np.linalg.norm(n)
    Zw = d; Yw = -n
    Xw = np.cross(Yw, Zw); Xw /= np.linalg.norm(Xw)
    rise = abs(Xw[2]) * 150 * UNIT * k + 0.012
    return P + np.array([0, 0, rise + lift]), Xw, Zw, s, d


def card_corners(O, X, Z, s):
    return np.array([O + X * (u - 300) * s + Z * (975 - v) * s for u in (0, 600) for v in (0, 1000)])


# ------------------------------------------------------------------ images
_img = {}


def card_image(path, target_h):
    """premultiplied linear RGBA float32, prefiltered (Lanczos) to about the on-screen subpixel height"""
    path = str(path)
    if path not in _img:
        if len(_img) > 64:
            _img.pop(next(iter(_img)))
        im = Image.open(path).convert("RGBA")
        _img[path] = {"src": im, "lv": {}}
    e = _img[path]
    src = e["src"]
    H0 = src.height
    th = int(min(H0, max(16, 2 ** math.ceil(math.log2(max(16, target_h * 1.15))))))
    if th not in e["lv"]:
        a0 = np.asarray(src, np.float32) / 255.0
        pm = np.concatenate([srgb_to_lin(a0[..., :3]) * a0[..., 3:4], a0[..., 3:4]], 2)    # premultiplied linear
        if th < H0:   # Lanczos on premultiplied channels (no dark fringes)
            tw = max(1, round(src.width * th / H0))
            chans = [np.asarray(Image.fromarray(pm[..., c]).resize((tw, th), Image.LANCZOS), np.float32) for c in range(4)]
            arr = np.clip(np.stack(chans, 2), 0, None); arr[..., 3] = np.clip(arr[..., 3], 0, 1)
        else:
            arr = pm
        e["lv"][th] = padded(arr.astype(np.float32))
    return e["lv"][th]


def padded(img):
    """img with a 1-texel zero border, flattened (cached by card_image)"""
    h, w, c = img.shape
    pad = np.zeros((h + 2, w + 2, c), np.float32); pad[1:-1, 1:-1] = img
    return pad.reshape(-1, c), h, w


def bilinear(tex, x, y):
    """tex = padded(img); x, y pixel coords (centres at +0.5), float32 1-D; outside -> 0. Alpha first, colour only
    where the figure is (most of a card's box is empty)"""
    flat, h, w = tex
    x = np.clip(x + 0.5, 0, w + 0.999); y = np.clip(y + 0.5, 0, h + 0.999)     # +1 border -0.5 centre
    x0 = x.astype(np.int32); y0 = y.astype(np.int32)
    fx = x - x0; fy = y - y0
    i = y0 * (w + 2) + x0
    W2 = w + 2
    wa, wb, wc, wd = (1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy
    al = flat[:, 3]
    a = np.take(al, i) * wa + np.take(al, i + 1) * wb + np.take(al, i + W2) * wc + np.take(al, i + W2 + 1) * wd
    out = np.zeros((len(x), 4), np.float32)
    out[:, 3] = a
    m = a > 1e-5
    if m.any():
        im = i[m]
        out[m, :3] = (np.take(flat, im, axis=0)[:, :3] * wa[m, None] + np.take(flat, im + 1, axis=0)[:, :3] * wb[m, None]
                      + np.take(flat, im + W2, axis=0)[:, :3] * wc[m, None] + np.take(flat, im + W2 + 1, axis=0)[:, :3] * wd[m, None])
    return out


# ------------------------------------------------------------------ lighting
def tint_for(rig, P_bl, lights, levels):
    c = np.array(BASE.get(rig, (1, 1, 1)), np.float64)
    Q = P_bl + np.array([0, 0, 1.2])
    for L in lights:
        lv = float(levels.get(L["name"], L["rest"]))
        e = L["power"] * lv
        if e <= 0:
            continue
        dist = float(np.linalg.norm(np.array(L["pos"]) - Q))
        k = min(0.45, e / (4 * math.pi * max(dist, 0.6) ** 2) * 0.12)
        c = c + np.array(L["color"]) * k
    m = c.max()
    if m > 1.05:
        c *= 1.05 / m
    return c


def coc_px(u, z, dof):
    if not dof:
        return 0.0
    f = u.lens / 1000.0; S = dof["focus"]; A = f / dof["fstop"]
    c = A * abs(z - S) / max(z, 1e-3) * f / max(S - f, 1e-4)          # metres on the sensor
    return c / (u.sensor_h / 1000.0) * u.h / 2.0                      # radius in px


# ------------------------------------------------------------------ one frame
def card_layer(u, card, img_path, rig, lights, levels, qa):
    """-> (y0, x0, rgba premult (h, w, 4) linear, depth) or None"""
    O, X, Z, s, d = card_frame(card, u.C)
    cor = card_corners(O, X, Z, s)
    px, py, pz = u.project(cor)
    W, H = u.w, u.h
    if (pz <= 0.05).all():
        return None
    if (pz <= 0.05).any():
        x0, y0, x1, y1 = 0, 0, W, H
    else:
        x0, x1 = int(max(0, math.floor(px.min()) - 2)), int(min(W, math.ceil(px.max()) + 2))
        y0, y1 = int(max(0, math.floor(py.min()) - 2)), int(min(H, math.ceil(py.max()) + 2))
    zc = float((O + Z * 475 * s - u.C) @ u.F)
    rad = coc_px(u, zc, card.get("_dof"))
    pad = int(math.ceil(rad * 2.2)) if rad > 0.5 else 0
    x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    if x1 <= x0 or y1 <= y0:
        return None
    hgt = max(8.0, float(np.hypot(px[0] - px[1], py[0] - py[1]))) * SS
    tex = card_image(img_path, hgt)
    th = tex[1]
    ht = th / 1000.0                                   # texels per design unit
    # subpixel grid
    sx, sy = u.screen(x0, x1, y0, y1, SS)              # (1, w) and (h, 1) screen-plane offsets
    n = np.cross(X, Z)

    def comp_(v):                                       # dot(dir, v) over the grid = F.v + sx R.v + sy U.v
        return np.float32(u.F @ v) + sx * np.float32(u.R @ v) + sy * np.float32(u.U @ v)
    den = comp_(n)
    den = np.where(np.abs(den) < 1e-9, np.float32(1e-9), den)
    t = (np.float32((O - u.C) @ n) / den).ravel()
    cu = (300.0 + (np.float32((u.C - O) @ X) + t.reshape(den.shape) * comp_(X)) / np.float32(s)).ravel()
    cv = (975.0 - (np.float32((u.C - O) @ Z) + t.reshape(den.shape) * comp_(Z)) / np.float32(s)).ravel()
    ok = (t > 0.05) & (cu >= 0) & (cu < 600) & (cv >= 0) & (cv < 1000)
    samp = np.zeros((len(t), 4), np.float32)
    if ok.any():
        samp[ok] = bilinear(tex, cu[ok] * np.float32(ht), cv[ok] * np.float32(ht))
    zr, ir = u.data_region(y0, y1, x0, x1)
    zp = zr.ravel()
    ip = ir.ravel()
    eps = 0.02 + 0.004 * t
    if card.get("in_mirror"):
        vis = ((ip == IDX_MIRROR) | (ip == IDX_GLASS)) & (t > zp - eps)
        gain = np.where(ip == IDX_MIRROR, MIRROR_R, 1.0)
    else:
        front = t <= zp + eps
        if card.get("over"):                            # a seat: whatever stands inside this box never cuts the figure
            b = np.array(card["over"], np.float64); lo, hi = np.minimum(b[:3], b[3:]), np.maximum(b[:3], b[3:])
            inside = np.ones(len(zp), bool)
            for k, ax in enumerate(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))):    # x, y up, z of the set
                ax = np.array(tob(ax), np.float64)
                w = np.float32(u.C @ ax) + zp * np.broadcast_to(comp_(ax), den.shape).ravel()
                inside &= (w >= lo[k]) & (w <= hi[k])
            front |= inside
        through = (ip == IDX_GLASS) & (t > zp)
        vis = front | through
        gain = np.where(through & ~front, GLASS_T, 1.0)
    visf = (vis * gain).astype(np.float32)
    # QA: opaque card samples hidden by something within 0.3 m in front (a card through a wall or furniture)
    op = samp[:, 3] > 0.5
    if op.sum() > 50 and not card.get("in_mirror"):
        close = op & ~vis & (zp > t - 0.3)
        frac = float(close.sum()) / float(op.sum())
        if frac > 0.12:
            qa.append(f"{card.get('who')}: {frac * 100:.0f}% of the figure is cut by geometry within 0.3 m in front of it (intersecting a wall/prop?)")
    hh, ww = y1 - y0, x1 - x0

    def down(a):
        return a.reshape(hh, SS, ww, SS, -1).mean(axis=(1, 3))
    tint = np.array(card["tint"], np.float64) if card.get("tint") else tint_for(rig, np.array(tob(card["p"])), lights, levels)
    ratio = figure_ratio(rig, tint, bool(card.get("tint")))
    tint = tint * float(card.get("light", 1.0))
    if rad > 0.5:
        from scipy.ndimage import gaussian_filter
        sig = rad / 1.6
        full = down(samp)
        vis1 = down(visf[:, None])
        if zc >= card["_dof"]["focus"]:                 # behind the focus plane: blur the figure, sharp occluders
            bl = np.stack([gaussian_filter(full[..., c], sig) for c in range(4)], 2)
            rgba = bl * vis1
        else:                                           # in front: the figure's blur spills over what's behind
            occ = down(samp * visf[:, None])
            rgba = np.stack([gaussian_filter(occ[..., c], sig) for c in range(4)], 2)
    else:
        rgba = down(samp * visf[:, None])
    rgba[..., :3] *= tint[None, None, :].astype(np.float32)
    rgba *= float(card.get("alpha", 1.0))
    return y0, x0, rgba.astype(np.float32), zc, (O, X, Z, s, d), ratio


def shadow_mult(u, card, geom, lin, y0, x0):
    """multiply the soft contact shadow into lin (a region of the frame at y0, x0) in place"""
    strength = card.get("shadow")
    if strength is False or strength == 0:
        return
    O, X, Z, s, d = geom
    k = card["heightM"]
    P = np.array(tob(card["p"]), np.float64)
    gz = P[2]
    if card.get("lie"):
        strength = 0.35 if strength is None else float(strength)
        a1 = np.array([d[0], d[1], 0.0]); a1 /= np.linalg.norm(a1)
        c = P + a1 * k * 0.48
        r1, r2 = k * 1.15 / 2, (0.55 * k * 0.45 + 0.15) / 2
    else:
        strength = 0.42 if strength is None else float(strength)
        a1 = np.array([X[0], X[1], 0.0]); a1 /= max(1e-9, np.linalg.norm(a1))
        c = P.copy()
        w = 0.36 * k + 0.12
        r1, r2 = w / 2, 0.62 * w / 2
    a2 = np.cross([0.0, 0.0, 1.0], a1)
    c[2] = gz
    cor = np.array([c + a1 * r1 * i + a2 * r2 * j for i in (-1, 1) for j in (-1, 1)])
    px, py, pz = u.project(cor)
    if (pz <= 0.05).any():
        return
    hh, ww = lin.shape[:2]
    bx0, bx1 = int(max(x0, math.floor(px.min()) - 1)), int(min(x0 + ww, math.ceil(px.max()) + 1))
    by0, by1 = int(max(y0, math.floor(py.min()) - 1)), int(min(y0 + hh, math.ceil(py.max()) + 1))
    if bx1 <= bx0 or by1 <= by0:
        return
    zr, _ = u.data_region(by0, by1, bx0, bx1)
    zz = zr[1::SS, 1::SS]
    sx, sy = u.screen(bx0, bx1, by0, by1, 1)

    def comp_(v):
        return np.float32(u.F @ v) + sx * np.float32(u.R @ v) + sy * np.float32(u.U @ v)
    e3 = np.array([0.0, 0.0, 1.0])
    q1 = (np.float32((u.C - c) @ a1) + zz * comp_(a1)) / np.float32(r1)
    q2 = (np.float32((u.C - c) @ a2) + zz * comp_(a2)) / np.float32(r2)
    pz_ = np.float32(u.C[2]) + zz * comp_(e3)
    r = np.sqrt(q1 * q1 + q2 * q2)
    fac = np.clip(1 - r, 0, 1) ** 1.6
    gw = np.clip(1 - np.abs(pz_ - np.float32(gz)) / 0.06, 0, 1)
    shade = (1 - strength * fac * gw).astype(np.float32)
    lin[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0] *= shade[..., None]


class FrameMaker:
    """per job: caches the post and the card-free base frame of each plate (combination)"""

    def __init__(self, job, units_root):
        self.job = job
        self.root = Path(units_root)
        self.base = {}

    def frame(self, fr):
        j = self.job
        ulist = fr["units"]
        us = [Unit.get(self.root / k) for k, _ in ulist]
        u0 = us[0]
        post = Post.get(j["rig"], u0.w, u0.h)
        bkey = tuple((k, round(w, 4)) for k, w in ulist)
        if fr.get("warp"):                   # a slow camera move: this frame is reprojected from its two keys
            wp = fr["warp"]
            u0 = WarpUnit(Unit.get(self.root / wp["a"]), Unit.get(self.root / wp["b"]), wp["t"], fr["cam"])
            lin = u0.plate; blm = u0.bloom
            bkey = ("warp", wp["a"], wp["b"], wp["t"])
        elif len(ulist) == 1:
            lin = u0.plate; blm = u0.bloom
        else:
            lin = sum(u.plate * w for u, (_, w) in zip(us, ulist)); blm = sum(u.bloom * w for u, (_, w) in zip(us, ulist))
        if bkey not in self.base:
            if len(self.base) > 4:
                self.base.pop(next(iter(self.base)))
            self.base[bkey] = post.apply(lin + blm)
        base = self.base[bkey]
        qa = []
        layers = []
        lights = u0.meta["lights"]
        for c in fr["cards"]:
            if c.get("p") is None or c.get("alpha", 1.0) <= 0:
                continue
            path = ROOT / c["img"]
            if not path.exists():
                qa.append(f"{c.get('who')}: missing card image {c['img']}")
                continue
            c = dict(c); c["_dof"] = fr.get("dof")
            L = card_layer(u0, c, path, j["rig"], lights, fr["lights"], qa)
            if L is not None:
                layers.append((c, L))
        if not layers:
            return base, qa
        # region = union of card boxes + their shadows (shadows sit around the feet inside a padded box)
        Y0 = min(L[0] for _, L in layers); X0 = min(L[1] for _, L in layers)
        Y1 = max(L[0] + L[2].shape[0] for _, L in layers); X1 = max(L[1] + L[2].shape[1] for _, L in layers)
        pad = 60
        Y0, X0 = max(0, Y0 - pad), max(0, X0 - pad)
        Y1, X1 = min(u0.h, Y1 + pad), min(u0.w, X1 + pad)
        reg = lin[Y0:Y1, X0:X1].copy()
        for c, L in layers:
            if not c.get("in_mirror"):
                shadow_mult(u0, c, L[4], reg, Y0, X0)
        back = reg.copy()                                          # the set with the contact shadows, no figures
        fig = np.zeros(reg.shape[:2] + (4,), np.float32)           # the figures in their designed colours (premultiplied)
        for c, L in sorted(layers, key=lambda cl: -cl[1][3]):      # far to near
            y0, x0, rgba = L[0], L[1], L[2]
            h, w = rgba.shape[:2]
            sub = reg[y0 - Y0:y0 - Y0 + h, x0 - X0:x0 - X0 + w]
            sub *= (1 - rgba[..., 3:4])
            sub += rgba[..., :3]
            fs = fig[y0 - Y0:y0 - Y0 + h, x0 - X0:x0 - X0 + w]
            fs *= (1 - rgba[..., 3:4])
            fs[..., :3] += rgba[..., :3] * L[5]; fs[..., 3] += rgba[..., 3]
        out = base.copy()
        touched = np.any(reg != lin[Y0:Y1, X0:X1], axis=2)
        yy, xx = np.nonzero(touched)
        if len(yy):
            b = blm[Y0:Y1, X0:X1][yy, xx]
            ys, xs = yy + Y0, xx + X0
            A = fig[yy, xx, 3:4]
            b = b * (1 - 0.98 * np.minimum(A, 1.0))            # the set's glare stays behind the figures
            d = post.grade_px(reg[yy, xx] + b, ys, xs)
            m = A[:, 0] > 1e-4
            if m.any():
                Am = np.minimum(A[m], 1.0)
                col = fig[yy[m], xx[m], :3] / np.maximum(A[m], 1e-4) * post.vig[ys[m], xs[m]][:, None] + np.maximum(b[m], 0)
                laid = post.grade_px(back[yy[m], xx[m]] + b[m], ys[m], xs[m]) * (1 - Am) + lin_to_srgb(col) * Am
                d[m] = GRADED * d[m] + (1 - GRADED) * laid
            out[ys, xs] = post.quant(d, ys, xs)
        return out, qa


def save_png(arr, path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".part.png")
    Image.fromarray(arr).save(str(tmp), compress_level=3)
    tmp.replace(path)
