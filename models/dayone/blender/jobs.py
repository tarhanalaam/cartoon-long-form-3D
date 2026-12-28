"""Shot jobs: parse a job JSON, evaluate its state per frame, plan the Cycles units (plain Python, no bpy).

A unit is one distinct look of the set (camera, walls, props, lights, samples). Cycles renders each unit once as a
denoised plate (+ a depth/index data pass); every frame of the shot is a plate (or a blend of two plates during a
light fade) with the cards composited on top by comp.py. Units are shared by every frame and every job that needs
the same state, so a locked-off shot costs one plate.

Job format (the lead writes one per shot in video_1/tmp/jobs/<id>.json; three.js coordinates, metres, degrees):
{
  "id": "1_1", "set": "home", "rig": "night", "frames": [0, 145],          # inclusive; output numbers = f
  "out": "video_1/tmp/frames/1_1/%05d.png",                                # optional (this is the default)
  "walls_hidden": "auto" | ["hallway.wall_s", ...],  "walls_shown": [...],  # default "auto"
  "camera": { "keys": [ {"f": 0, "p": [x,y,z], "look": [x,y,z], "fov": 38, "roll": 0}, ... ],
              "ease": "inout" | "linear" | "in" | "out",                     # default "inout"; a key may carry its own
              "dof": {"focus": "ben" | 2.4 | [x,y,z], "fstop": 4},           # optional
              "motion_blur": true },                                         # moving frames only (default true)
  "lights": { "hall_bulb": [ {"f": 0, "on": true}, {"f": 90, "on": false, "fade": 12} ] },   # on: bool or 0..1
  "props":  { "front_door": [ {"f": 60, "rot": 0}, {"f": 80, "rot": 70} ],  # rot = opening degrees (dyn open_sign)
              "hole_patch": [ {"f": 0, "hidden": false} ],
              "garage_door": [ {"f": 0, "lift": 0}, {"f": 40, "lift": 1.9} ],  # roll-up: metres up
              "toy_wheel": [ {"f": 0, "p": [x,y,z]} ],                     # a moved/carried prop: pivot position
              "keys": [ {"f": 0, "p": [x,y,z], "yaw": 30} ] },               # p = pivot position, yaw degrees
  "calendar_day": 1,                                                         # 0..3 (rest = 1)
  "sign_glow": false,                                                        # or keys like a light
  "cards": [ { "who": "ben", "seq": "video_1/tmp/cards/1_1/ben/%05d.png",
               "keys": [ {"f": 0, "p": [x,y,z], "heightM": 1.85, "lie": {"head": "left", "tilt": 25}, "alpha": 1} ],
               "shadow": 0.42, "tint": null, "light": 1.0, "in_mirror": false } ],
  "quality": { "samples": 128, "moving_samples": 64 }                         # optional: the defaults; key_samples = samples
}
A moving camera is rendered per frame (with motion blur) while it moves fast; a slow move (< SLOW_PX per frame,
props still: a creep or a slow push) is rendered as real key frames (key_samples, default = samples) at most
KEY_MOTION_PX of motion / MAX_KEY_GAP frames apart, and the frames between are depth-reprojected from the two keys around them (comp.py
WarpUnit): true 3D parallax at full key quality, no per-frame denoise shimmer.
"""
import hashlib
import json
import math
import os
from pathlib import Path

from common import BLEND, EP, HERE, ROOT
from rigdefs import rig_stamp

PIECE_SPP = int(os.environ.get("SHOT_PIECE_SPP", "8"))   # samples per GPU render call (env SHOT_PIECE_SPP)
DEF_SAMPLES = 128       # measured (ab_samples.py, 6 shots): 128 vs 256 spp after denoise = 0.06-0.18/255 mean, p99 <= 0.9: not visible
DEF_MOVING = 64         # one frame on screen each: 64 vs 256 = 0.10-0.43/255 mean, p99 <= 2.5
SLOW_PX = 5.0            # per-frame motion below this (blur streak = motion x 0.2 shutter < 1 px) -> warped between keys
KEY_MOTION_PX = 64.0     # max screen motion between two warp keys (px at 1920x1080, probed at NEAR_M); measured:
                         # a 24-frame / 96 px gap warps as well as 6 frames (mean 1.1/255 vs 1.0); 64 leaves room for
                         # view-dependent light (mirrors, gloss) that a warp cannot move
MAX_KEY_GAP = 16         # frames
NEAR_M = 2.0             # probe depth for the motion estimate (rooms are deep; close inserts are locked off)
FRAME_W, FRAME_H = 1920, 1080
LAYOUT = HERE / "layout.json"
MARKS = HERE / "marks.json"
_cache = {}
WORLD_STAMP = int(BLEND.stat().st_mtime) if BLEND.exists() else 0     # a rebuilt world invalidates every plate


def _load(p):
    if p not in _cache:
        _cache[p] = json.loads(Path(p).read_text())
    return _cache[p]


# ------------------------------------------------------------------ interpolation
def ease(t, kind):
    t = min(1.0, max(0.0, t))
    if kind == "linear":
        return t
    if kind == "in":
        return t * t
    if kind == "out":
        return 1 - (1 - t) ** 2
    if kind == "hold":
        return 0.0
    return t * t * (3 - 2 * t)          # inout


def lerp(a, b, t):
    if isinstance(a, (list, tuple)):
        return [x + (y - x) * t for x, y in zip(a, b)]
    return a + (b - a) * t


def seg(keys, f):
    """keys sorted by f -> (k0, k1, t) with t in 0..1 (k1 is None past the end)"""
    if f <= keys[0]["f"]:
        return keys[0], None, 0.0
    for k0, k1 in zip(keys, keys[1:]):
        if k0["f"] <= f < k1["f"]:
            return k0, k1, (f - k0["f"]) / max(1e-9, k1["f"] - k0["f"])
    return keys[-1], None, 0.0


def value(keys, f, field, default=None, ease_kind="linear", step=False):
    ks = [k for k in keys if field in k]
    if not ks:
        return default
    k0, k1, t = seg(ks, f)
    if k1 is None or step:
        return k0[field]
    return lerp(k0[field], k1[field], ease(t, k1.get("ease", ease_kind)))


# ------------------------------------------------------------------ vectors (three.js)
def sub(a, b): return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return [a[0] / n, a[1] / n, a[2] / n]


def R(v, n=4):
    if isinstance(v, (list, tuple)):
        return [R(x, n) for x in v]
    if isinstance(v, float):
        return round(v, n)
    return v


# ------------------------------------------------------------------ job
def load_job(path):
    j = json.loads(Path(path).read_text())
    j.setdefault("walls_hidden", "auto")
    j.setdefault("lights", {}); j.setdefault("props", {}); j.setdefault("cards", [])
    j.setdefault("quality", {})
    j["quality"].setdefault("samples", DEF_SAMPLES); j["quality"].setdefault("moving_samples", DEF_MOVING)
    j["quality"].setdefault("key_samples", j["quality"]["samples"])
    j.setdefault("out", f"video_1/tmp/frames/{j['id']}/%05d.png")
    j["camera"].setdefault("ease", "inout")
    for k in ("keys",):
        j["camera"][k] = sorted(j["camera"][k], key=lambda x: x["f"])
    for nm in j["lights"]:
        j["lights"][nm] = sorted(j["lights"][nm], key=lambda x: x["f"])
    if "sign_glow" in j and "sign_glow" not in j["lights"]:
        sg = j["sign_glow"]
        j["lights"]["sign_glow"] = sg if isinstance(sg, list) else [{"f": j["frames"][0], "on": bool(sg)}]
    for nm in j["props"]:
        j["props"][nm] = sorted(j["props"][nm], key=lambda x: x["f"])
    if "calendar_day" in j:
        d = int(j["calendar_day"])
        for k in (1, 2, 3):
            j["props"].setdefault(f"calendar_day{k}", [{"f": j["frames"][0], "hidden": k != d}])
    for c in j["cards"]:
        c["keys"] = sorted(c["keys"], key=lambda x: x["f"])
    j["_path"] = str(path)
    return j


def validate(j):
    """-> list of problems (empty = fine)"""
    errs = []
    M = _load(MARKS)
    if j.get("set") not in M:
        return [f"unknown set {j.get('set')!r}"]
    if j.get("rig") not in ("night", "morning", "day", "sunset", "diner"):
        errs.append(f"unknown rig {j.get('rig')!r}")
    f0, f1 = j["frames"]
    if f1 < f0:
        errs.append("frames: end before start")
    dyns = M[j["set"]]["dyns"]
    for nm, keys in j["props"].items():
        if nm not in dyns:
            errs.append(f"props: no dyn named {nm!r} in set {j['set']}")
        for k in keys:
            if "rot" in k and "open_max" in dyns.get(nm, {}) and abs(k["rot"]) > dyns[nm]["open_max"] + 1e-6:
                errs.append(f"props.{nm}: rot {k['rot']} beyond open_max {dyns[nm]['open_max']}")
    lights = M[j["set"]].get("lights")
    if lights is not None:
        for nm in j["lights"]:
            if nm not in lights:
                errs.append(f"lights: no light named {nm!r} in set {j['set']}")
    if not j["camera"]["keys"]:
        errs.append("camera: no keys")
    for i, c in enumerate(j["cards"]):
        if not c.get("keys"):
            errs.append(f"cards[{i}]: no keys")
        if "seq" not in c and "img" not in c:
            errs.append(f"cards[{i}]: needs seq (per-frame pattern) or img (one image)")
    return errs


# ------------------------------------------------------------------ per-frame state
def camera_at(j, f):
    ks = j["camera"]["keys"]; e = j["camera"]["ease"]
    return {"p": R(value(ks, f, "p", ease_kind=e)), "look": R(value(ks, f, "look", ease_kind=e)),
            "fov": R(float(value(ks, f, "fov", 40.0, ease_kind=e))), "roll": R(float(value(ks, f, "roll", 0.0, ease_kind=e)))}


def camera_static(j):
    ks = j["camera"]["keys"]
    a = ks[0]
    return all(k.get("p") == a.get("p") and k.get("look") == a.get("look") and k.get("fov", 40) == a.get("fov", 40)
               and k.get("roll", 0) == a.get("roll", 0) for k in ks)


def card_at(c, f):
    ks = c["keys"]
    k0, k1, t = seg(ks, f)
    out = {"who": c.get("who", "card"), "p": value(ks, f, "p"), "heightM": float(value(ks, f, "heightM", 1.7)),
           "alpha": float(value(ks, f, "alpha", 1.0)), "lie": value(ks, f, "lie", None, step=True),
           "lift": float(value(ks, f, "lift", 0.0)),
           "shadow": c.get("shadow", None), "tint": c.get("tint"), "light": float(c.get("light", 1.0)),
           "in_mirror": c.get("in_mirror", False), "over": c.get("over")}
    if "seq" in c:
        out["img"] = c["seq"] % f if "%" in c["seq"] else c["seq"]
    else:
        out["img"] = c["img"]
    return out


def light_levels(j, f):
    """-> {name: (level, fade)} where fade = (a, b, t) while a fade runs, else None"""
    out = {}
    for nm, keys in j["lights"].items():
        k0, k1, _ = seg(keys, f)
        lv0 = float(k0.get("on", 1.0))
        out[nm] = (lv0, None)
        if f < keys[0]["f"]:
            continue
        # a fade toward the next key starts `fade` frames before it
        nxt = next((k for k in keys if k["f"] > f), None)
        if nxt is not None and nxt.get("fade"):
            fs = nxt["f"] - nxt["fade"]
            if f >= fs:
                a, b = lv0, float(nxt.get("on", 1.0))
                t = (f - fs) / nxt["fade"]
                out[nm] = (a + (b - a) * t, (a, b, t) if a != b and 0 < t < 1 else None)
    return out


def props_at(j, f):
    out = {}
    for nm, keys in j["props"].items():
        s = {}
        v = value(keys, f, "rot", ease_kind="inout")
        if v is not None:
            s["rot"] = R(float(v), 2)
        v = value(keys, f, "lift", ease_kind="inout")      # roll-up garage door: metres up
        if v is not None:
            s["lift"] = R(float(v), 4)
        v = value(keys, f, "hidden", step=True)
        if v is not None:
            s["hidden"] = bool(v)
        v = value(keys, f, "p", ease_kind="inout")
        if v is not None:
            s["p"] = R(v)
        v = value(keys, f, "yaw", ease_kind="inout")
        if v is not None:
            s["yaw"] = R(float(v), 2)
        out[nm] = s
    return out


def focus_at(j, f, cam):
    d = j["camera"].get("dof")
    if not d or not d.get("fstop"):
        return None
    tgt = d.get("focus")
    fwd = norm(sub(cam["look"], cam["p"]))
    if isinstance(tgt, (int, float)):
        dist = float(tgt)
    else:
        if isinstance(tgt, str):
            c = next((c for c in j["cards"] if c.get("who") == tgt), None)
            if c is None:
                return None
            cs = card_at(c, f)
            tgt = list(cs["p"])
            if not cs["lie"]:
                tgt[1] += 0.8 * cs["heightM"]
        dist = dot(sub(tgt, cam["p"]), fwd)
    return {"focus": R(max(0.1, dist), 3), "fstop": float(d["fstop"])}


# ------------------------------------------------------------------ walls
def auto_walls(j, cam):
    """walls between the camera and the room it looks into: the camera is behind (or within 0.15 m of) the wall's
    inner face and looks into its room"""
    L = _load(LAYOUT)
    rooms = L["rooms"][j["set"]]
    C = cam["p"]; fwd = norm(sub(cam["look"], C))
    hid = []
    for w in L["walls"]:
        room = w["room"]
        if room not in rooms:
            continue
        side = w["name"].rsplit("_", 1)[-1]
        x0, z0, x1, z1 = rooms[room]
        if side == "n":
            d, inward, lat, lo, hi = C[2] - z0, fwd[2], C[0], x0, x1
        elif side == "s":
            d, inward, lat, lo, hi = z1 - C[2], -fwd[2], C[0], x0, x1
        elif side == "w":
            d, inward, lat, lo, hi = C[0] - x0, fwd[0], C[2], z0, z1
        elif side == "e":
            d, inward, lat, lo, hi = x1 - C[0], -fwd[0], C[2], z0, z1
        else:
            continue
        if d < 0.15 and d > -6.0 and inward > 0.1 and lo - 1.5 < lat < hi + 1.5:
            hid.append(w["name"])
    shown = set(j.get("walls_shown", []))
    return sorted(n for n in hid if n not in shown)


def walls_at(j, cam):
    w = j.get("walls_hidden", "auto")
    if w == "auto":
        return auto_walls(j, cam)
    return sorted(w)


# ------------------------------------------------------------------ planning
def cam_basis(cam):
    """three-coords camera -> Blender-coords (C, R, U, F, tanv) exactly as rigs.look_at aims CAM"""
    C = list(_b(cam["p"])); T = list(_b(cam["look"]))
    F = norm(sub(T, C))
    up = [0.0, 0.0, 1.0]
    Rv = [F[1] * up[2] - F[2] * up[1], F[2] * up[0] - F[0] * up[2], F[0] * up[1] - F[1] * up[0]]
    if math.sqrt(dot(Rv, Rv)) < 1e-9:
        Rv = [1.0, 0.0, 0.0]
    Rv = norm(Rv)
    U = [Rv[1] * F[2] - Rv[2] * F[1], Rv[2] * F[0] - Rv[0] * F[2], Rv[0] * F[1] - Rv[1] * F[0]]
    a = math.radians(cam.get("roll", 0.0) or 0.0)
    if a:
        ca, sa = math.cos(a), math.sin(a)
        Rv, U = [Rv[i] * ca + U[i] * sa for i in range(3)], [-Rv[i] * sa + U[i] * ca for i in range(3)]
    return C, Rv, U, F, math.tan(math.radians(cam["fov"]) / 2)


def _b(p):
    return (p[0], -p[2], p[1])


def _proj(cb, P):
    C, Rv, U, F, tv = cb
    v = sub(P, C); z = dot(v, F)
    if z < 1e-6:
        return None
    asp = FRAME_W / FRAME_H
    return ((dot(v, Rv) / z / (tv * asp) + 1) / 2 * FRAME_W, (1 - dot(v, U) / z / tv) / 2 * FRAME_H)


def cam_motion(ca, cb, near=NEAR_M):
    """(max screen motion, max near/far parallax) in px between cameras ca -> cb, probing a 5x3 grid of rays at
    depths near, 3 m and 30 m"""
    A, B = cam_basis(ca), cam_basis(cb)
    C, Rv, U, F, tv = A
    asp = FRAME_W / FRAME_H
    mot = par = 0.0
    for sx in (-0.95, -0.5, 0.0, 0.5, 0.95):
        for sy in (-0.9, 0.0, 0.9):
            d = [F[i] + sx * tv * asp * Rv[i] + sy * tv * U[i] for i in range(3)]
            x0 = ((sx + 1) / 2 * FRAME_W, (1 - sy) / 2 * FRAME_H)
            ds = []
            for z in (near, 3.0, 30.0):
                q = _proj(B, [C[i] + d[i] * z for i in range(3)])
                if q is None:
                    return 1e9, 1e9
                ds.append((q[0] - x0[0], q[1] - x0[1]))
                mot = max(mot, math.hypot(*ds[-1]))
            for i in range(len(ds)):
                for k in range(i + 1, len(ds)):
                    par = max(par, math.hypot(ds[i][0] - ds[k][0], ds[i][1] - ds[k][1]))
    return mot, par


def warp_keys(j, frames_moving):
    """frames of a moving camera -> {f: ("key",) | ("warp", fa, fb, t) | ("real",)}"""
    out = {}
    fl = sorted(frames_moving)
    slow = {}
    for f in fl:
        pr = props_at(j, f)
        still = pr == props_at(j, f - 1) and pr == props_at(j, f + 1)
        m = max(cam_motion(camera_at(j, f), camera_at(j, f + 1))[0], cam_motion(camera_at(j, f - 1), camera_at(j, f))[0])
        slow[f] = still and m < SLOW_PX
    i = 0
    while i < len(fl):
        if not slow[fl[i]]:
            out[fl[i]] = ("real",); i += 1; continue
        k = i
        while k + 1 < len(fl) and slow[fl[k + 1]] and fl[k + 1] == fl[k] + 1:
            k += 1
        seg_f = fl[i:k + 1]
        a = 0
        out[seg_f[0]] = ("key",)
        while a < len(seg_f) - 1:
            b = a + 1
            while (b + 1 < len(seg_f) and b + 1 - a <= MAX_KEY_GAP
                   and cam_motion(camera_at(j, seg_f[a]), camera_at(j, seg_f[b + 1]))[0] <= KEY_MOTION_PX):
                b += 1
            out[seg_f[b]] = ("key",)
            for m in range(a + 1, b):
                out[seg_f[m]] = ("warp", seg_f[a], seg_f[b], (seg_f[m] - seg_f[a]) / (seg_f[b] - seg_f[a]))
            a = b
        i = k + 1
    return out


def ukey(state):
    s = json.dumps(state, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(s.encode()).hexdigest()[:16]


def plan(j):
    """-> (frames, units): frames = {f: {"units": [(key, weight)], "cam": cam, "lights": {name: level},
    "cards": [...], "dof": ...}}, units = {key: state}"""
    f0, f1 = j["frames"]
    static = camera_static(j)
    units, frames = {}, {}
    dof0 = focus_at(j, f0, camera_at(j, f0)) if static else None
    wk = {} if static else warp_keys(j, range(f0, f1 + 1))
    keyunit = {}
    for f in range(f0, f1 + 1):
        cam = camera_at(j, f)
        lv = light_levels(j, f)
        dof = dof0 if static else focus_at(j, f, cam)
        pr = props_at(j, f)
        moving_prop = pr != props_at(j, f - 1) or pr != props_at(j, f + 1)
        base = {"world": WORLD_STAMP, "set": j["set"], "rig": j["rig"], "rigv": rig_stamp(j["rig"]), "cam": cam, "dof": dof, "walls": walls_at(j, cam),
                "props": pr}
        if PIECE_SPP != 8:                  # another piece size = another unit (pieces never mix)
            base["pspp"] = PIECE_SPP
        if static and moving_prop:          # a door/prop mid-motion: one frame on screen, like a moving camera
            base["spp"] = int(j["quality"]["moving_samples"])
        elif static:
            base["spp"] = int(j["quality"]["samples"])
        elif wk.get(f, ("real",))[0] != "real":     # a slow move: real keys, warped frames between
            base["spp"] = int(j["quality"]["key_samples"])
        else:
            base["spp"] = int(j["quality"]["moving_samples"])
            if j["camera"].get("motion_blur", True):
                base["mb"] = [camera_at(j, f - 1), camera_at(j, f + 1)]
        fading = [nm for nm, (_, fd) in lv.items() if fd is not None] if static else []
        combos = [({}, 1.0)]
        for nm in fading:                      # light fades on a still camera = blends of the end plates (light is linear)
            a, b, t = lv[nm][1]
            combos = [(dict(c, **{nm: a}), w * (1 - t)) for c, w in combos] + [(dict(c, **{nm: b}), w * t) for c, w in combos]
        ulist = []
        for over, w in combos:
            if w <= 1e-6:
                continue
            st = dict(base)
            st["lights"] = {nm: R(over.get(nm, lvl), 4) for nm, (lvl, _) in lv.items()}
            k = ukey(st)
            units.setdefault(k, st)
            ulist.append((k, w))
        frames[f] = {"units": ulist, "cam": cam, "lights": {nm: lvl for nm, (lvl, _) in lv.items()},
                     "cards": [card_at(c, f) for c in j["cards"]], "dof": dof}
        w = wk.get(f, ("real",))
        if w[0] == "key":
            keyunit[f] = ulist[0][0]
    keep = set(keyunit.values())
    for f, w in wk.items():                     # warped frames read the two keys around them, not a unit of their own
        if w[0] != "warp":
            continue
        _, fa, fb, t = w
        for k, _ in frames[f]["units"]:
            if k not in keep:                # a camera that holds still: the key itself has the same unit
                units.pop(k, None)
        frames[f]["units"] = [(keyunit[fa], 1.0 - t), (keyunit[fb], t)]
        frames[f]["warp"] = {"a": keyunit[fa], "b": keyunit[fb], "t": round(t, 5)}
    return frames, units


def out_path(j, f):
    o = j["out"]
    return ROOT / (o % f if "%" in o else o.replace("#####", f"{f:05d}"))


def units_root():
    return EP / "tmp" / "frames" / "_units"


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        j = load_job(p)
        print(p, validate(j) or "ok")
        fr, un = plan(j)
        print(f"  {len(fr)} frames, {len(un)} units, static={camera_static(j)}")
