"""Architecture of a set from plan.py: floors, ceilings, wall slabs with their openings, door leaves (dyn_<name>,
pivot at the hinge), windows (frame, muntins, sills, glass), cased openings, skirting, cornices, wainscot, the
roll-up door. Every object attached to a wall carries ob["wall"] = "<room>.wall_<side>", so a job's walls_hidden
makes the slab AND its trim invisible to the camera (they still cast light and shadow).
"""
import math

import bpy

from . import geo, ink, mats
from .common import b as tob
from . import plan as P

# per-room surfaces. zones split a room's floor and e/w walls along z: [(z_from, z_to, style), ...]
STYLE = {
    "hallway": dict(floor=("floor_hall", 2.4), wall=("wall_hall", 0.53), wains=dict(h=0.92, col="#5f6f86"),
                    trim="#e6e0d2", ceil="#d8d2c6", skirt="#e6e0d2"),
    "kitchen": dict(zones=[(-5.55, 0.2, "living"), (-11.2, -5.55, "kitchen")], trim="#ece6d6", ceil="#ddd6c8"),
    "living": dict(floor=("floor_living", 2.4), wall=("wall_living", 0.53), skirt="#ece6d6"),
    "kitchen_z": dict(floor=("tile_kitchen_floor", 1.8), wall=("wall_kitchen", 0.6), skirt="#ece6d6"),
    "rosie_room": dict(floor=("floor_rosie", 2.4), wall=("wall_rosie", 0.6), trim="#fff6ea", ceil="#fbefe2",
                       skirt="#fff6ea", wains=dict(h=0.75, col="#f6dcc6")),
    "bathroom": dict(floor=("tile_floor_bath", 1.2), wall=("paint", "#cfe2dc"), tiles=dict(h=1.25, tex="tile_bath", tile=1.2),
                     trim="#f2f2ec", ceil="#eef0ea", skirt=None),
    "garage": dict(floor=("concrete", 4.0), wall=("paint", "#a8a49a"), trim="#8a857a", ceil="#7a756c", skirt=None,
                   block=True),
    "diner": dict(floor=("tile_diner_floor", 1.8), wall=("wall_diner", 0.6), wains=dict(h=1.05, col="#9ccabc"),
                  trim="#f4eee2", ceil="#f6f2ea", skirt="#4a5a5a"),
}
EXT_SIDING = "#9fb2c6"     # the house: dusty blue clapboard
EXT_TRIM = "#f0ebe0"


def _wall_mat(style_key):
    s = STYLE[style_key]["wall"]
    if s[0] == "paint":
        if STYLE[style_key].get("block"):
            return mats.textured("garage_block", "cinderblock", tile=(1.6, 1.6), tint="#c4bfb2", mottle=0.1, rough=0.95, spec=0.05, bump=0.03)
        return mats.paint("paint_" + style_key, s[1])
    return mats.textured(s[0], s[0], tile=(s[1], s[1]), mottle=0.06, rough=0.85, bump=0.02)


def _floor_mat(style_key):
    f = STYLE[style_key]["floor"]
    if f[0].startswith("floor_"):
        return mats.textured(f[0], f[0], tile=(f[1], f[1]), mottle=0.05, rough=0.55, spec=0.35, bump=0.015, coat=0.1)
    if f[0] == "concrete":
        return mats.textured("concrete", "concrete", tile=(4.0, 4.0), mottle=0.06, rough=0.8, spec=0.15, bump=0.01)
    return mats.textured(f[0], f[0], tile=(f[1], f[1]), mottle=0.04, rough=0.35, spec=0.45, bump=0.01, coat=0.2)


def _zones(room):
    st = STYLE[room]
    return st.get("zones") or [(-1e9, 1e9, room)]


def _zone_style(room, z):
    for (za, zb, k) in _zones(room):
        if za <= z <= zb:
            return k if k in STYLE and k != room else (("kitchen_z" if k == "kitchen" else k) if room == "kitchen" else room)
    return room


def _split_z(bx, room):
    """split a wall box at the room's zone boundaries (only e/w walls run along z)"""
    out = []
    zs = sorted({za for za, zb, k in _zones(room)} | {zb for za, zb, k in _zones(room)})
    cuts = [z for z in zs if bx[2] < z < bx[5]]
    edges = [bx[2]] + cuts + [bx[5]]
    for a, b_ in zip(edges[:-1], edges[1:]):
        out.append([bx[0], bx[1], a, bx[3], bx[4], b_])
    return out


def ext_mat():
    return mats.textured("ext_siding", "siding", tile=(1.8, 1.8), tint=EXT_SIDING, mottle=0.06, rough=0.8)


def plaster_mat():
    return mats.paint("plaster_edge", "#e2dccf")


def trim_mat(col):
    return mats.wood("trim_" + col.strip("#"), col, tile=1.2, rough=0.45, spec=0.35, mottle=0.03)


def walls(set_, room, c):
    """the four slabs of a room (one object per side), interior face = the room's wall finish, outer face = siding"""
    out = {}
    for side in "nsew":
        boxes, info = P.wall_segments(set_, room, side)
        parts = []
        for bx in boxes:
            for sb in (_split_z(bx, room) if side in "ew" else [bx]):
                zmid = (sb[2] + sb[5]) / 2
                key = _zone_style(room, zmid if side in "ew" else (P.ROOMS[set_][room][1] if side == "n" else P.ROOMS[set_][room][3]))
                inner = _wall_mat(key)
                thick = (sb[5] - sb[2]) if side in "ns" else (sb[3] - sb[0])
                outer = ext_mat() if thick >= P.T_OUT - 1e-6 else plaster_mat()
                pl = plaster_mat()
                # faces: -z, +z, -x, +x, +y, -y ; the interior face points into the room
                fm = {"n": [outer, inner, pl, pl, pl, pl], "s": [inner, outer, pl, pl, pl, pl],
                      "w": [pl, pl, outer, inner, pl, pl], "e": [pl, pl, inner, outer, pl, pl]}[side]
                parts.append(geo.box(f"{room}.wall_{side}.p", sb, None, coll=c, fmats=fm))
        if not parts:
            continue
        ob = geo.join(f"{room}.wall_{side}", parts)
        ob["kind"] = "wall"; ob["wall"] = ob.name; ob["room"] = room
        out[side] = ob
    return out


def floor_ceiling(set_, room, c):
    x0, z0, x1, z1 = P.ROOMS[set_][room]
    h = P.CEIL.get(room, P.H)
    obs = []
    for (za, zb, k) in _zones(room):
        a, b_ = max(z0 - 0.07, za), min(z1 + 0.07, zb)
        if a >= b_:
            continue
        key = _zone_style(room, (a + b_) / 2)
        f = geo.box(f"{room}.floor" + ("" if len(_zones(room)) == 1 else "_" + k), [x0 - 0.07, -0.12, a, x1 + 0.07, 0.0, b_],
                    _floor_mat(key), coll=c)
        f["kind"] = "floor"; f["walkable"] = True
        obs.append(f)
    cm = mats.paint("ceil_" + room, STYLE[room].get("ceil", "#d8d2c6"), plaster=0.25, bump=0.03)
    ce = geo.box(f"{room}.ceiling", [x0 - 0.2, h, z0 - 0.2, x1 + 0.2, h + 0.12, z1 + 0.2], cm, coll=c)
    ce["kind"] = "ceiling"; ce["wall"] = f"{room}.ceiling"
    obs.append(ce)
    return obs


def _wall_frame(room, side):
    """helpers to place things on the interior face of (room, side): returns fn(u, y, depth) -> three.js point and the
    inward normal (three.js), u = along-wall coordinate (x for n/s, z for e/w)"""
    x0, z0, x1, z1 = P.ROOMS[P.set_of(room)][room]
    if side == "n":
        return (lambda u, y, d=0.0: (u, y, z0 + d)), (0, 0, 1)
    if side == "s":
        return (lambda u, y, d=0.0: (u, y, z1 - d)), (0, 0, -1)
    if side == "w":
        return (lambda u, y, d=0.0: (x0 + d, y, u)), (1, 0, 0)
    return (lambda u, y, d=0.0: (x1 - d, y, u)), (-1, 0, 0)


def wall_box(room, side, u0, u1, y0, y1, d0, d1):
    """a box against the interior face of (room, side): along-wall u0..u1, height y0..y1, depth d0..d1 off the wall"""
    f, n = _wall_frame(room, side)
    p0 = f(u0, y0, d0); p1 = f(u1, y1, d1)
    return [min(p0[0], p1[0]), y0, min(p0[2], p1[2]), max(p0[0], p1[0]), y1, max(p0[2], p1[2])]


def skirting(set_, room, c, col, h=0.12, d=0.018):
    obs = []
    m = trim_mat(col)
    x0, z0, x1, z1 = P.ROOMS[set_][room]
    for side in "nsew":
        lo, hi = (x0, x1) if side in "ns" else (z0, z1)
        gaps = sorted((o["a"], o["b"]) for o in P.openings_for(room, side) if o["y0"] <= 0.01)
        cur = lo
        segs = []
        for a, b_ in gaps:
            if a > cur:
                segs.append((cur, a))
            cur = max(cur, b_)
        if cur < hi:
            segs.append((cur, hi))
        for (a, b_) in segs:
            if b_ - a < 0.02:
                continue
            o = geo.box(f"{room}.skirt_{side}", wall_box(room, side, a, b_, 0.0, h, 0.0, d), m, coll=c)
            o["wall"] = f"{room}.wall_{side}"
            ink.edges(o, angle=40)
            obs.append(o)
    return obs


def cornice(set_, room, c, col, h=0.07, d=0.05):
    m = trim_mat(col)
    x0, z0, x1, z1 = P.ROOMS[set_][room]
    hh = P.CEIL.get(room, P.H)
    for side in "nsew":
        lo, hi = (x0, x1) if side in "ns" else (z0, z1)
        o = geo.box(f"{room}.cornice_{side}", wall_box(room, side, lo, hi, hh - h, hh, 0.0, d), m, coll=c)
        o["wall"] = f"{room}.wall_{side}"
        ink.edges(o, angle=40)


def wainscot(set_, room, c, h, col, rail="#e6e0d2"):
    """painted board panelling below a chair rail: a flat back board, stiles every ~0.6 m, a rail cap"""
    m = mats.paint("wains_" + room, col, plaster=0.15, bump=0.02)
    mr = trim_mat(rail)
    ms = mats.paint("wains_stile_" + room, col, plaster=0.1, bump=0.0, mottle=0.03)
    x0, z0, x1, z1 = P.ROOMS[set_][room]
    for side in "nsew":
        lo, hi = (x0, x1) if side in "ns" else (z0, z1)
        gaps = sorted((o["a"], o["b"]) for o in P.openings_for(room, side) if o["y0"] < h)
        cur = lo
        segs = []
        for a, b_ in gaps:
            if a > cur:
                segs.append((cur, a))
            cur = max(cur, b_)
        if cur < hi:
            segs.append((cur, hi))
        for (a, b_) in segs:
            if b_ - a < 0.05:
                continue
            wl = f"{room}.wall_{side}"
            bd = geo.box(f"{room}.wains_{side}", wall_box(room, side, a, b_, 0.0, h, 0.0, 0.012), m, coll=c); bd["wall"] = wl
            n = max(1, int(round((b_ - a) / 0.95)))
            for k in range(n + 1):
                u = a + (b_ - a) * k / n
                st = geo.box(f"{room}.stile_{side}", wall_box(room, side, max(a, u - 0.035), min(b_, u + 0.035), 0.12, h - 0.05, 0.012, 0.022), ms, coll=c)
                st["wall"] = wl; ink.edges(st, angle=40)
            mid = geo.box(f"{room}.wrail_{side}", wall_box(room, side, a, b_, 0.12, 0.17, 0.012, 0.022), ms, coll=c)
            mid["wall"] = wl; ink.edges(mid, angle=40)
            cap = geo.box(f"{room}.wcap_{side}", wall_box(room, side, a, b_, h - 0.05, h, 0.0, 0.035), mr, coll=c)
            cap["wall"] = wl; ink.edges(cap, angle=40)


def bath_tiles(room, c, h, tex, tile):
    m = mats.textured("tiles_" + room, tex, tile=(tile, tile), mottle=0.03, rough=0.25, spec=0.5, coat=0.3)
    x0, z0, x1, z1 = P.ROOMS[P.set_of(room)][room]
    for side in "nsew":
        lo, hi = (x0, x1) if side in "ns" else (z0, z1)
        gaps = sorted((o["a"], o["b"]) for o in P.openings_for(room, side) if o["y0"] < h)
        cur = lo; segs = []
        for a, b_ in gaps:
            if a > cur:
                segs.append((cur, a))
            cur = max(cur, b_)
        if cur < hi:
            segs.append((cur, hi))
        for a, b_ in segs:
            o = geo.box(f"{room}.tiles_{side}", wall_box(room, side, a, b_, 0.0, h, 0.0, 0.01), m, coll=c)
            o["wall"] = f"{room}.wall_{side}"
            cap = geo.box(f"{room}.tilecap_{side}", wall_box(room, side, a, b_, h, h + 0.03, 0.0, 0.02), trim_mat("#f2f2ec"), coll=c)
            cap["wall"] = o["wall"]; ink.edges(cap, angle=40)


# ---------------------------------------------------------------- openings
def _opening_geom(o, room):
    """(three.js) interior-face frame for an opening in (room, side)"""
    side = o["cut"][room]
    f, n = _wall_frame(room, side)
    t = P.wall_thickness(P.set_of(room), room, side)
    return side, f, n, t


def casing(o, room, c, col, w=0.075, d=0.02, head=True, jamb=True):
    """trim around an opening on the interior face of `room`, plus the jamb lining inside the slab"""
    side, f, n, t = _opening_geom(o, room)
    m = trim_mat(col)
    wl = f"{room}.wall_{side}"
    a, b_, y0, y1 = o["a"], o["b"], o["y0"], o["y1"]
    parts = []
    if y0 <= 0.01:
        parts.append(wall_box(room, side, a - w, a, 0.0, y1 + w, 0.0, d))
        parts.append(wall_box(room, side, b_, b_ + w, 0.0, y1 + w, 0.0, d))
    else:
        parts.append(wall_box(room, side, a - w, a, y0 - 0.02, y1 + w, 0.0, d))
        parts.append(wall_box(room, side, b_, b_ + w, y0 - 0.02, y1 + w, 0.0, d))
    if head:
        parts.append(wall_box(room, side, a - w - 0.01, b_ + w + 0.01, y1, y1 + w + 0.015, 0.0, d + 0.006))
    for i, bx in enumerate(parts):
        ob = geo.box(f"{o['name']}.casing_{room}", bx, m, coll=c, bevel=0.003)
        ob["wall"] = wl; ink.edges(ob, angle=40)
    if jamb:   # lining of the reveal (covers the slab's raw ends), only once (from the first room)
        if list(o["cut"])[0] != room:
            return
        jt = sum(P.wall_thickness(P.set_of(r), r, s) for r, s in o["cut"].items()) + \
            (0.0 if len(o["cut"]) > 1 else 0.0)
        js = [wall_box(room, side, a, a + 0.02, y0, y1, -jt, 0.0), wall_box(room, side, b_ - 0.02, b_, y0, y1, -jt, 0.0),
              wall_box(room, side, a, b_, y1 - 0.02, y1, -jt, 0.0)]
        if y0 > 0.01:
            js.append(wall_box(room, side, a, b_, y0, y0 + 0.02, -jt, 0.0))
        for bx in js:
            ob = geo.box(f"{o['name']}.jamb", bx, m, coll=c)
            ob["wall"] = wl


def door_leaf(o, room, c, col="#7a5a44", knob="#c8a860"):
    """a panel door as dyn_<name>, pivot at the hinge edge at floor level, closed at rest.
    The leaf sits in the middle of the reveal. Returns the dyn empty (geometry parented to it)."""
    side, f, n, t = _opening_geom(o, room)
    a, b_, y1 = o["a"] + 0.01, o["b"] - 0.01, o["y1"] - 0.01
    wdt = b_ - a
    hinge_u = a if o.get("hinge", "a") == "a" else b_
    # the leaf plane: centre of this room's slab (for an outside door) or of the shared wall
    tt = sum(P.wall_thickness(P.set_of(r), r, s) for r, s in o["cut"].items())
    dmid = -tt / 2 if len(o["cut"]) > 1 else -t / 2
    piv = f(hinge_u, 0.0, dmid)
    e = bpy.data.objects.new("dyn_" + o["name"], None)
    c.objects.link(e)
    e.location = tob(piv)
    e["room"] = room; e["kind"] = "dyn"; e["dyn"] = o["name"]
    e.empty_display_size = 0.2
    m = mats.wood("door_" + col.strip("#"), col, tile=0.9, rough=0.5, spec=0.3, rot=1.5708)
    mk = mats.metal("brass", knob, rough=0.3, worn=0.2, scratch=False)
    th = 0.042
    sgn = 1 if hinge_u == a else -1
    # local frame: u from the hinge toward the latch (sgn), depth along the wall normal
    def lb(u0, u1, y0, y1_, d0, d1):
        p0 = f(hinge_u + sgn * u0, y0, dmid + d0); p1 = f(hinge_u + sgn * u1, y1_, dmid + d1)
        return [min(p0[0], p1[0]) - piv[0], y0, min(p0[2], p1[2]) - piv[2], max(p0[0], p1[0]) - piv[0], y1_, max(p0[2], p1[2]) - piv[2]]
    obs = []
    leaf = geo.box(o["name"] + ".leaf", lb(0, wdt, 0.008, y1, -th / 2, th / 2), m, coll=c, loc=piv, bevel=0.004)
    obs.append(leaf)
    if o.get("glazed"):
        gl = geo.box(o["name"] + ".pane", lb(wdt * 0.2, wdt * 0.8, y1 * 0.55, y1 * 0.9, -0.005, 0.005), mats.glass("glass_door"), coll=c, loc=piv)
        gl["kind"] = "glass"
        obs.append(gl)
    # raised panels on both faces (2 tall + 2 short, a classic 4-panel door)
    for side_d in (-1, 1):
        dd = side_d * th / 2
        rows = [(0.12, 0.52), (0.6, 0.95)] if not o.get("glazed") else [(0.12, 0.48)]
        for (ya, yb) in rows:
            for (ua, ub) in ((0.12, 0.47), (0.53, 0.88)):
                pb = lb(wdt * ua, wdt * ub, y1 * ya, y1 * yb, min(dd, dd + side_d * 0.008), max(dd, dd + side_d * 0.008))
                pn = geo.box(o["name"] + ".panel", pb, m, coll=c, loc=piv, bevel=0.003)
                obs.append(pn)
        kn = geo.lathe(o["name"] + ".knob", [(0.0, 0), (0.012, 0.0), (0.012, 0.03), (0.028, 0.045), (0.03, 0.06), (0.0, 0.07)],
                       (0, 0, 0), mk, n=16, coll=c)
        # orient the knob along the wall normal on this face
        kp = f(hinge_u + sgn * (wdt - 0.07), 0.98, dmid + side_d * th / 2)
        kn.location = tob(kp)
        nb = tob((n[0] * side_d, n[1] * side_d, n[2] * side_d))
        import mathutils
        kn.rotation_mode = 'QUATERNION'
        kn.rotation_quaternion = mathutils.Vector((0, 0, 1)).rotation_difference(mathutils.Vector(nb))
        geo.parent_keep(kn, e)
        ink.hull(kn, 0.003)
    for ob in obs:
        ink.edges(ob, angle=35)
        geo.parent_keep(ob, e)
    # which way it opens: +1 = the rotation that swings the latch edge into the swing room
    sw = o.get("swing", "in")
    into = room if sw == "in" else sw
    nn = n if into == room else (-n[0], -n[1], -n[2])
    # latch direction (three.js) from the hinge, and the swing normal; rotation about +y by +a moves the latch
    # edge toward (latch x swing-up...) -> pick the sign that turns latch dir toward nn
    lu = f(hinge_u + sgn * 1.0, 0, dmid); lu = (lu[0] - piv[0], 0, lu[2] - piv[2])
    # rotating vector v about +y by +90deg (three.js, right-handed): (x, z) -> (z, -x)
    rot = (lu[2], 0, -lu[0])
    e["open_sign"] = 1.0 if (rot[0] * nn[0] + rot[2] * nn[2]) > 0 else -1.0
    e["open_max"] = 95.0
    return e


def window(o, room, c, frame_col="#f0ebe0", muntin=True):
    """frame ring + muntins + interior stool + exterior sill + glass. The glass is one quad in the slab middle."""
    side, f, n, t = _opening_geom(o, room)
    a, b_, y0, y1 = o["a"], o["b"], o["y0"], o["y1"]
    m = trim_mat(frame_col)
    wl = f"{room}.wall_{side}"
    fw = 0.05
    dmid = -t / 2
    parts = [wall_box(room, side, a, a + fw, y0, y1, dmid - 0.04, dmid + 0.04), wall_box(room, side, b_ - fw, b_, y0, y1, dmid - 0.04, dmid + 0.04),
             wall_box(room, side, a, b_, y0, y0 + fw, dmid - 0.04, dmid + 0.04), wall_box(room, side, a, b_, y1 - fw, y1, dmid - 0.04, dmid + 0.04)]
    nx, ny = o.get("panes", (2, 2))
    if muntin:
        for k in range(1, nx):
            u = a + (b_ - a) * k / nx
            parts.append(wall_box(room, side, u - 0.018, u + 0.018, y0, y1, dmid - 0.03, dmid + 0.03))
        for k in range(1, ny):
            y = y0 + (y1 - y0) * k / ny
            parts.append(wall_box(room, side, a, b_, y - 0.018, y + 0.018, dmid - 0.03, dmid + 0.03))
    for bx in parts:
        ob = geo.box(o["name"] + ".frame", bx, m, coll=c, bevel=0.003); ob["wall"] = wl
        ink.edges(ob, angle=40)
    stool = geo.box(o["name"] + ".stool", wall_box(room, side, a - 0.08, b_ + 0.08, y0 - 0.035, y0, -0.02, 0.07), m, coll=c, bevel=0.004)
    stool["wall"] = wl; ink.edges(stool, angle=40)
    apron = geo.box(o["name"] + ".apron", wall_box(room, side, a - 0.05, b_ + 0.05, y0 - 0.13, y0 - 0.035, 0.0, 0.02), m, coll=c)
    apron["wall"] = wl; ink.edges(apron, angle=40)
    sill = geo.box(o["name"] + ".sill_out", wall_box(room, side, a - 0.06, b_ + 0.06, y0 - 0.05, y0, -t - 0.06, -t + 0.01), m, coll=c)
    sill["wall"] = wl
    # glass
    p = [f(a, y0, dmid), f(b_, y0, dmid), f(b_, y1, dmid), f(a, y1, dmid)]
    gl = geo.quad(o["name"] + ".glass", p, mats.glass("glass_window"), coll=c, shadow=True)
    gl["kind"] = "glass"; gl["wall"] = wl
    gl.data.polygons.foreach_set("use_smooth", [False])
    return gl


def open_casing(o, c, col):
    for r in o["cut"]:
        casing(o, r, c, col, head=True, jamb=True)


def rollup(o, room, c, col="#d8d4ca"):
    """garage roll-up door: horizontal ribbed sections as dyn_garage_door (slides +y to open)"""
    side, f, n, t = _opening_geom(o, room)
    a, b_, y1 = o["a"], o["b"], o["y1"]
    piv = f((a + b_) / 2, 0.0, -t / 2)
    e = bpy.data.objects.new("dyn_" + o["name"], None); c.objects.link(e)
    e.location = tob(piv); e["room"] = room; e["kind"] = "dyn"; e["dyn"] = o["name"]
    e["open_max"] = y1 - 0.15   # metres up
    m = mats.metal("rollup", col, rough=0.5, worn=0.25, metal_k=0.3)
    nsec = 5
    for k in range(nsec):
        ya, yb = y1 * k / nsec + 0.004, y1 * (k + 1) / nsec - 0.004
        bx = wall_box(room, side, a + 0.02, b_ - 0.02, ya, yb, -t / 2 - 0.025, -t / 2 + 0.025)
        bx = [bx[0] - piv[0], bx[1], bx[2] - piv[2], bx[3] - piv[0], bx[4], bx[5] - piv[2]]
        s = geo.box(f"{o['name']}.sec{k}", bx, m, coll=c, loc=piv, bevel=0.006)
        ink.edges(s, angle=35)
        geo.parent_keep(s, e)
        for r in range(1, 4):   # ribs
            yr = ya + (yb - ya) * r / 4
            bx2 = wall_box(room, side, a + 0.06, b_ - 0.06, yr - 0.006, yr + 0.006, -t / 2 + 0.024, -t / 2 + 0.034)
            bx2 = [bx2[0] - piv[0], bx2[1], bx2[2] - piv[2], bx2[3] - piv[0], bx2[4], bx2[5] - piv[2]]
            rb = geo.box(f"{o['name']}.rib", bx2, m, coll=c, loc=piv)
            geo.parent_keep(rb, e)
    return e


def build_rooms(set_, c_arch):
    """every room of the set: walls, floor, ceiling, trim and openings"""
    built = {}
    for room in P.ROOMS[set_]:
        rc = geo.coll(f"{set_}.{room}", c_arch)
        with geo.room(room, rc):
            built[room] = walls(set_, room, rc)
            floor_ceiling(set_, room, rc)
            st = STYLE.get(room, {})
            trim = st.get("trim", "#e6e0d2")
            skirt = st.get("skirt", trim) if room != "kitchen" else "#ece6d6"
            if skirt:
                skirting(set_, room, rc, skirt)
            if room != "garage":
                cornice(set_, room, rc, trim)
            if st.get("wains"):
                wainscot(set_, room, rc, st["wains"]["h"], st["wains"]["col"], trim)
            if st.get("tiles"):
                bath_tiles(room, rc, st["tiles"]["h"], st["tiles"]["tex"], st["tiles"]["tile"])
    for o in P.OPENINGS:
        rooms = [r for r in o["cut"] if r in P.ROOMS[set_]]
        if not rooms:
            continue
        r0 = rooms[0]
        rc = bpy.data.collections[f"{set_}.{r0}"]
        with geo.room(r0, rc):
            col = STYLE.get(r0, {}).get("trim", "#e6e0d2")
            if o["kind"] == "door":
                for r in rooms:
                    casing(o, r, bpy.data.collections[f"{set_}.{r}"], STYLE.get(r, {}).get("trim", col), jamb=(r == r0))
                door_leaf(o, r0, rc, col="#6e4a36" if o["name"] in ("front_door", "back_door") else "#d8cdb8")
            elif o["kind"] == "window":
                window(o, r0, rc)
                casing(o, r0, rc, col, jamb=False, head=True)
            elif o["kind"] == "open":
                open_casing(o, rc, col)
            elif o["kind"] == "rollup":
                rollup(o, r0, rc)
    return built
