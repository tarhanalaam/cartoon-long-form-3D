"""Reusable furniture and props (low-poly, bevelled, inked, our own materials). Three.js coordinates.

Every builder makes a group empty at `loc` turned by `yaw` (degrees about +y; 0 = the front faces +z) and parents
its parts to it in local coordinates, so a whole piece moves as one. A group named dyn_<name> is a moving prop the
story addresses (contracts §4); its origin is its base (or hinge).
"""
import math

import bpy
import numpy as np

from . import geo, ink, mats
from .common import b as tob, hexcol

RNG = np.random.default_rng(7)


def grp(name, loc=(0, 0, 0), yaw=0.0, dyn=None, c=None):
    """a group empty; dyn = the contract name (the empty is then called dyn_<dyn>)"""
    nm = ("dyn_" + dyn) if dyn else name
    e = bpy.data.objects.new(nm, None)
    (c or geo._CTX["coll"] or bpy.context.scene.collection).objects.link(e)
    e.location = tob(loc)
    e.rotation_euler[2] = math.radians(yaw)
    e.empty_display_size = 0.15
    if geo._CTX["room"]:
        e["room"] = geo._CTX["room"]
    if dyn:
        e["kind"] = "dyn"; e["dyn"] = dyn
    return e


def put(g, ob, inked=True, angle=35, hull=None):
    """parent ob to group g, keeping ob's coordinates as local ones; add ink"""
    ob.parent = g
    ob.matrix_parent_inverse.identity()
    if hull:
        ink.hull(ob, hull)
    elif inked:
        ink.edges(ob, angle=angle)
    return ob


def B(g, name, bb, mat, bevel=0.006, inked=True, angle=35):
    return put(g, geo.box(name, bb, mat, bevel=bevel), inked, angle)


def CY(g, name, c, r, h, mat, n=20, r2=None, hull=0.004, smooth=True):
    ob = geo.cyl(name, c, r, h, mat, n=n, r2=r2, smooth=smooth)
    return put(g, ob, inked=hull is not None and hull > 0, hull=hull if hull else None)


def LA(g, name, prof, c, mat, n=24, hull=0.004, cap=True):
    ob = geo.lathe(name, prof, c, mat, n=n, cap=cap)
    if "glow_k" in mat and ".bulb" in name:
        ob.visible_shadow = False      # a light sits inside its bulb: the bulb must not block it
    return put(g, ob, inked=bool(hull), hull=hull if hull else None)


def rounded_box(name, bb, mat, r=0.04, seg=3):
    ob = geo.box(name, bb, mat)
    bv = ob.modifiers.new("round", 'BEVEL'); bv.width = r; bv.segments = seg; bv.limit_method = 'NONE'
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


def cushion(g, name, bb, mat, r=0.045):
    ob = rounded_box(name, bb, mat, r, 3)
    ob.modifiers.new("smooth", 'SUBSURF').levels = 1
    return put(g, ob, inked=False, hull=0.006)


# ---------------------------------------------------------------- seating and tables
def couch(name, loc, yaw, w=2.2, d=0.92, col="#5a6a8a", pillow=("#c89a5a", "#a05a4a"), worn=True):
    g = grp(name, loc, yaw)
    f = mats.fabric("fab_" + col.strip("#"), col, tile=0.05)
    fd = mats.fabric("fab_" + col.strip("#") + "_dk", _shade(col, 0.82), tile=0.05)
    leg = mats.wood("wood_leg", "#4a3424", tile=0.4)
    hw = w / 2
    B(g, name + ".base", [-hw, 0.1, -d / 2, hw, 0.42, d / 2], fd, bevel=0.02)
    for sgn in (-1, 1):
        cushion(g, name + ".arm", [sgn * hw - 0.16 if sgn > 0 else -hw, 0.1, -d / 2, sgn * hw if sgn > 0 else -hw + 0.16, 0.64, d / 2], f, 0.06)
    cushion(g, name + ".back", [-hw + 0.12, 0.38, -d / 2, hw - 0.12, 0.86, -d / 2 + 0.2], f, 0.07)
    n = 3 if w > 1.8 else 2
    cw = (w - 0.32) / n
    for k in range(n):
        x0 = -hw + 0.16 + k * cw
        sag = 0.02 if (worn and k == n - 1) else 0.0   # Frank's end sags
        cushion(g, name + f".seat{k}", [x0 + 0.01, 0.42, -d / 2 + 0.2, x0 + cw - 0.01, 0.55 - sag, d / 2 - 0.01], f, 0.05)
        cushion(g, name + f".bk{k}", [x0 + 0.02, 0.55, -d / 2 + 0.17, x0 + cw - 0.02, 0.88, -d / 2 + 0.37], f, 0.06)
    for sx in (-hw + 0.06, hw - 0.06):
        for sz in (-d / 2 + 0.06, d / 2 - 0.06):
            CY(g, name + ".leg", (sx, 0, sz), 0.025, 0.1, leg, n=10, r2=0.018, hull=0.0)
    if pillow:
        for i, pc in enumerate(pillow):
            pm = mats.fabric("fab_" + pc.strip("#"), pc, tile=0.04)
            x = -hw + 0.32 if i == 0 else hw - 0.34
            pil = cushion(g, name + f".pillow{i}", [x - 0.2, 0.52, -d / 2 + 0.3, x + 0.2, 0.9, -d / 2 + 0.42], pm, 0.07)
            pil.rotation_euler = (math.radians(-12), math.radians(8 * (1 if i else -1)), 0)
    return g


def armchair(name, loc, yaw, col="#7a5a3a"):
    g = grp(name, loc, yaw)
    f = mats.fabric("fab_" + col.strip("#"), col, tile=0.045)
    fd = mats.fabric("fab_" + col.strip("#") + "_dk", _shade(col, 0.8), tile=0.045)
    leg = mats.wood("wood_leg", "#4a3424", tile=0.4)
    B(g, name + ".base", [-0.45, 0.1, -0.45, 0.45, 0.42, 0.45], fd, bevel=0.02)
    for sgn in (-1, 1):
        cushion(g, name + ".arm", [0.29 if sgn > 0 else -0.45, 0.1, -0.45, 0.45 if sgn > 0 else -0.29, 0.66, 0.45], f, 0.06)
    cushion(g, name + ".back", [-0.36, 0.38, -0.45, 0.36, 1.02, -0.22], f, 0.08)
    cushion(g, name + ".seat", [-0.3, 0.42, -0.24, 0.3, 0.58, 0.44], f, 0.06)
    for sx in (-0.39, 0.39):
        for sz in (-0.39, 0.39):
            CY(g, name + ".leg", (sx, 0, sz), 0.025, 0.1, leg, n=10, hull=0.0)
    return g


def table_rect(name, loc, yaw, w, d, h, top="#8a5a3a", legs=None, r=0.03, apron=True):
    g = grp(name, loc, yaw)
    mt = mats.wood("wood_" + top.strip("#"), top, tile=0.8, rough=0.45, spec=0.35, coat=0.15)
    ml = mats.wood("wood_" + (legs or top).strip("#") + "_l", legs or _shade(top, 0.85), tile=0.5)
    B(g, name + ".top", [-w / 2, h - 0.035, -d / 2, w / 2, h, d / 2], mt, bevel=0.008)
    if apron:
        B(g, name + ".apron", [-w / 2 + 0.06, h - 0.11, -d / 2 + 0.06, w / 2 - 0.06, h - 0.035, d / 2 - 0.06], ml, bevel=0.004)
    for sx in (-w / 2 + 0.05, w / 2 - 0.05):
        for sz in (-d / 2 + 0.05, d / 2 - 0.05):
            B(g, name + ".leg", [sx - r, 0, sz - r, sx + r, h - 0.035, sz + r], ml, bevel=0.004)
    return g


def coffee_table(name, loc, yaw, w=1.1, d=0.6):
    g = table_rect(name, loc, yaw, w, d, 0.42, top="#7a4e32", apron=True)
    ms = mats.wood("wood_7a4e32_l", "#684128", tile=0.5)
    B(g, name + ".shelf", [-w / 2 + 0.06, 0.1, -d / 2 + 0.06, w / 2 - 0.06, 0.125, d / 2 - 0.06], ms, bevel=0.003)
    return g


def chair(name, loc, yaw, col="#8a6a4a", seat=None):
    g = grp(name, loc, yaw)
    m = mats.wood("wood_" + col.strip("#"), col, tile=0.5)
    ms = mats.fabric("fab_" + seat.strip("#"), seat, tile=0.04) if seat else m
    B(g, name + ".seat", [-0.22, 0.43, -0.21, 0.22, 0.47, 0.21], ms, bevel=0.008)
    for sx in (-0.19, 0.19):
        for sz in (-0.18, 0.18):
            B(g, name + ".leg", [sx - 0.018, 0, sz - 0.018, sx + 0.018, 0.43, sz + 0.018], m, bevel=0.003)
        B(g, name + ".post", [sx - 0.02, 0.47, -0.21, sx + 0.02, 0.98, -0.17], m, bevel=0.003)
    for y in (0.62, 0.78, 0.93):
        B(g, name + ".slat", [-0.19, y, -0.205, 0.19, y + 0.05, -0.18], m, bevel=0.003)
    return g


# ---------------------------------------------------------------- storage
def cabinet(name, loc, yaw, w, h, d, col="#6a7a6a", top=None, doors=2, drawers=0, legs=0.0, knob="#c8b080"):
    """a cabinet / sideboard: carcass, door or drawer fronts with gaps, knobs, optional top board"""
    g = grp(name, loc, yaw)
    m = mats.wood("paintwood_" + col.strip("#"), col, tile=0.8, rough=0.55, spec=0.3)
    mk = mats.metal("knob_" + knob.strip("#"), knob, rough=0.3, worn=0.15, scratch=False)
    y0 = legs
    B(g, name + ".body", [-w / 2, y0, -d / 2, w / 2, h, d / 2 - 0.02], m, bevel=0.004)
    if top:
        mt = mats.wood("wood_" + top.strip("#"), top, tile=0.8, coat=0.1)
        B(g, name + ".top", [-w / 2 - 0.015, h, -d / 2, w / 2 + 0.015, h + 0.03, d / 2 + 0.01], mt, bevel=0.004)
    fz = d / 2 - 0.02
    rows = []
    if drawers:
        dh = (h - y0) * 0.22
        for k in range(drawers):
            rows.append(("drawer", h - (k + 1) * dh, h - k * dh))
        rest_top = h - drawers * dh
    else:
        rest_top = h
    if doors:
        rows.append(("door", y0, rest_top))
    for kind, ya, yb in rows:
        n = doors if kind == "door" else 1
        for i in range(n):
            xa = -w / 2 + w * i / n; xb = -w / 2 + w * (i + 1) / n
            B(g, name + "." + kind, [xa + 0.006, ya + 0.006, fz, xb - 0.006, yb - 0.006, fz + 0.018], m, bevel=0.004)
            kx = (xb - 0.05) if (kind == "door" and i == 0 and n == 2) else ((xa + 0.05) if (kind == "door" and n == 2) else (xa + xb) / 2)
            ky = (yb - 0.08) if kind == "door" else (ya + yb) / 2
            CY(g, name + ".knob", (kx, ky - 0.012, fz + 0.03), 0.012, 0.024, mk, n=10, hull=0.0)
    if legs:
        for sx in (-w / 2 + 0.04, w / 2 - 0.04):
            for sz in (-d / 2 + 0.04, d / 2 - 0.06):
                CY(g, name + ".leg", (sx, 0, sz), 0.018, legs, mk, n=8, hull=0.0)
    return g


def bookshelf(name, loc, yaw, w=0.9, h=1.9, d=0.32, col="#6a4a34", fill=0.8, seed=1):
    g = grp(name, loc, yaw)
    m = mats.wood("wood_" + col.strip("#"), col, tile=0.8)
    t = 0.022
    B(g, name + ".back", [-w / 2, 0, -d / 2, w / 2, h, -d / 2 + 0.012], m, bevel=0.0, inked=False)
    for sx in (-w / 2, w / 2 - t):
        B(g, name + ".side", [sx, 0, -d / 2, sx + t, h, d / 2], m, bevel=0.003)
    nsh = max(3, int(h / 0.36))
    for k in range(nsh + 1):
        y = k * (h - t) / nsh
        B(g, name + ".shelf", [-w / 2 + t, y, -d / 2, w / 2 - t, y + t, d / 2], m, bevel=0.003)
        if k < nsh:
            books(g, name, -w / 2 + t + 0.01, w / 2 - t - 0.01, y + t, -d / 2 + 0.03, (h - t) / nsh - t - 0.03, fill, seed + k)
    return g


BOOK_COLS = ["#8a3a3a", "#3a5a8a", "#c8a04a", "#4a7a5a", "#e0d8c0", "#6a4a7a", "#2a2a3a", "#c86a4a", "#7a8a9a"]


def books(g, name, x0, x1, y, z0, hmax, fill, seed):
    r = np.random.default_rng(seed)
    x = x0
    while x < x1 - 0.03:
        if r.random() > fill:
            x += r.uniform(0.05, 0.15)
            continue
        bw = r.uniform(0.02, 0.045); bh = min(hmax, r.uniform(0.17, 0.27)); bd = r.uniform(0.15, 0.22)
        col = BOOK_COLS[int(r.integers(len(BOOK_COLS)))]
        m = mats.flat("book_" + col.strip("#"), col, 0.6, 0.25)
        lean = 0.0
        ob = B(g, name + ".book", [x, y, z0, x + bw, y + bh, z0 + bd], m, bevel=0.002, angle=40)
        if r.random() < 0.08 and x + 0.1 < x1:
            ob.rotation_euler[1] = math.radians(r.uniform(8, 18))
        x += bw + 0.002


# ---------------------------------------------------------------- lights and lamps
def light(name, loc, power, col="#ffd9a8", radius=0.06, kind='POINT', on=None, spot=None, size=None, rot=None):
    """an L_<name> light; on = {rig: 0..1}; power in W at full"""
    ld = bpy.data.lights.new("L_" + name, kind)
    ld.energy = power
    ld.color = hexcol(col)[:3]
    if kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = radius
    if kind == 'AREA':
        ld.shape = 'RECTANGLE'; ld.size = size[0] if size else 0.5; ld.size_y = size[1] if size else 0.5
    if kind == 'SPOT' and spot:
        ld.spot_size = math.radians(spot[0]); ld.spot_blend = spot[1]
    o = bpy.data.objects.new("L_" + name, ld)
    (geo._CTX["coll"] or bpy.context.scene.collection).objects.link(o)
    o.location = tob(loc)
    if rot is not None:
        o.rotation_euler = rot
    o["power"] = power
    o["kind"] = "light"
    o["light"] = name
    for k, v in (on or {}).items():
        o["on_" + k] = v
    if geo._CTX["room"]:
        o["room"] = geo._CTX["room"]
    return o


def floor_lamp(name, loc, yaw, light_name, shade="#f2e2b8", power=120, on=None):
    g = grp(name, loc, yaw)
    mb = mats.metal("lamp_metal", "#3a3430", rough=0.35, worn=0.2)
    sh = mats.glow("shade_" + light_name, "#ffcf8a", 2.2, light=light_name, base=shade, off=0.0)
    LA(g, name + ".base", [(0.0, 0), (0.16, 0), (0.17, 0.02), (0.14, 0.04), (0.02, 0.05), (0.0, 0.05)], (0, 0, 0), mb, n=24, hull=0.004)
    CY(g, name + ".pole", (0, 0.04, 0), 0.012, 1.42, mb, n=10, hull=0.003)
    LA(g, name + ".shade", [(0.23, 1.38), (0.235, 1.385), (0.15, 1.66), (0.145, 1.665)], (0, 0, 0), sh, n=32, hull=0.005,
       cap=False)                                                # open top and bottom: the bulb's light gets out
    bulb = mats.glow("bulb_" + light_name, "#fff0d0", 25.0, light=light_name)
    LA(g, name + ".bulb", [(0.0, 1.44), (0.03, 1.47), (0.035, 1.51), (0.02, 1.55), (0.0, 1.56)], (0, 0, 0), bulb, n=12, hull=0
       ).visible_shadow = False                                  # the light sits inside the bulb: never block it
    L = light(light_name, (0, 1.5, 0), power, "#ffc98a", 0.08, on=on)
    L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((0, 1.5, 0))
    return g


def bare_bulb(name, loc, light_name, power=60, on=None, drop=0.35):
    """a bare ceiling bulb on a cord (loc = ceiling point)"""
    g = grp(name, loc, 0)
    mc = mats.flat("cord", "#2a2228", 0.6)
    CY(g, name + ".rose", (0, -0.03, 0), 0.05, 0.03, mats.flat("rose", "#e8e2d4"), n=16, hull=0.003)
    CY(g, name + ".cord", (0, -drop, 0), 0.004, drop, mc, n=6, hull=0.0)
    CY(g, name + ".socket", (0, -drop - 0.05, 0), 0.018, 0.06, mats.flat("socket", "#3a3034", 0.5), n=12, hull=0.003)
    bulb = mats.glow("bulb_" + light_name, "#fff2d8", 40.0, light=light_name)
    LA(g, name + ".bulb", [(0.0, -drop - 0.15), (0.03, -drop - 0.135), (0.035, -drop - 0.1), (0.017, -drop - 0.06), (0.016, -drop - 0.05)],
       (0, 0, 0), bulb, n=14, hull=0.0).visible_shadow = False   # the light sits inside the bulb: never block it
    L = light(light_name, (0, -drop - 0.1, 0), power, "#ffd9a8", 0.03, on=on)
    L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((0, -drop - 0.1, 0))
    return g


def ceiling_bowl(name, loc, light_name, power=60, on=None, col="#f2ead8"):
    g = grp(name, loc, 0)
    m = mats.glow("bowl_" + light_name, "#fff2d8", 4.0, light=light_name, base=col)
    LA(g, name + ".bowl", [(0.0, -0.12), (0.12, -0.11), (0.18, -0.06), (0.2, -0.01), (0.0, -0.01)], (0, 0, 0), m, n=28, hull=0.004)
    L = light(light_name, (0, -0.2, 0), power, "#ffe0b8", 0.12, on=on)
    L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((0, -0.2, 0))
    return g


# ---------------------------------------------------------------- textiles
def curtain(name, loc, yaw, w, h, col, folds=7, open_k=1.0, sway=0.0):
    """a gathered curtain panel: a sine-folded sheet hanging from loc (top centre), w wide, h tall"""
    g = grp(name, loc, yaw)
    m = mats.fabric("fab_" + col.strip("#"), col, tile=0.07, sheen=0.5)
    nu, nv = 48, 12
    V, F, U = [], [], []
    for j in range(nv + 1):
        v = j / nv
        for i in range(nu + 1):
            u = i / nu
            x = (u - 0.5) * w
            depth = 0.045 * math.sin(u * folds * 2 * math.pi) * (0.7 + 0.3 * v)
            V.append((x + sway * v * v, -h * v, depth))
            U.append((x, -h * v))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            F.append([a, a + nu + 1, a + nu + 2, a + 1])
    uv = [U[k] for f in F for k in f]
    ob = geo.mesh(name + ".sheet", V, F, [m], uv, smooth=True)
    sl = ob.modifiers.new("thick", 'SOLIDIFY'); sl.thickness = 0.008
    put(g, ob, inked=False, hull=0.004)
    return g


def rug(name, loc, yaw, w, d, tex, fringe="#e8dcc0", h=0.012):
    g = grp(name, loc, yaw)
    m = mats.decal("rug_" + tex, tex, rough=0.95, spec=0.05, sheen=0.5, bump=0.04)
    edge = mats.fabric("fab_rugedge_" + tex, "#3a2e3a", tile=0.03)
    ob = geo.box(name + ".pile", [-w / 2, 0.0, -d / 2, w / 2, h, d / 2], edge, fmats=[edge, edge, edge, edge, m, edge])
    # top face UVs 0..1 (box_data puts metres): remap
    me = ob.data
    uv = me.uv_layers[0].data
    for poly in me.polygons:
        if poly.material_index == 1:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co   # Blender coords: x, -z
                uv[li].uv = ((co.x + w / 2) / w, ((-co.y) + d / 2) / d)
    put(g, ob, inked=True, angle=40)
    if fringe:
        fm = mats.flat("fringe", fringe, 0.95, 0.05)
        for sx in (-1, 1):
            n = int(d / 0.025)
            for k in range(n):
                z = -d / 2 + (k + 0.5) * d / n
                fr = geo.box(name + ".fr", [sx * w / 2, 0.0, z - 0.006, sx * (w / 2 + 0.05), 0.004, z + 0.006], fm)
                put(g, fr, inked=False)
    return g


# ---------------------------------------------------------------- small props
def _shade(h, k):
    c = h.lstrip('#')
    r, gg, b_ = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * k), int(gg * k), int(b_ * k))


def glass_mat(name, col, rough=0.08):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, nt = mats._new(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = hexcol(col); p.inputs['Transmission Weight'].default_value = 1.0
    p.inputs['Roughness'].default_value = rough; p.inputs['IOR'].default_value = 1.45
    # a toon floor so dark bottles never go black
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = hexcol(col); e.inputs['Strength'].default_value = 0.08
    a = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(p.outputs[0], a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1])
    mats._out(nt, a.outputs[0])
    return m


def bottle(name, loc, yaw=0.0, col="#3f7a3a", h=0.29, r=0.036, label="#e8d8a8", dyn=None, lying=False, liquid=0.0):
    """a beer/liquor bottle (lathe), optional label band; lying = on its side (rolled), dyn = contract name"""
    g = grp(name, loc, yaw, dyn=dyn)
    gm = glass_mat("glass_" + col.strip("#"), col)
    prof = [(0.0, 0.0), (r * 0.92, 0.0), (r, 0.01), (r, h * 0.62), (r * 0.9, h * 0.7), (r * 0.36, h * 0.82),
            (r * 0.32, h * 0.97), (r * 0.36, h * 0.985), (r * 0.36, h), (0.0, h)]
    if lying:
        inner = grp(name + ".rot", (0, r, 0), 0)
        inner.parent = g; inner.matrix_parent_inverse.identity(); inner.location = tob((0, r, 0))
        inner.rotation_euler[0] = math.radians(90)
        host = inner
        prof = [(a, y - 0.0) for a, y in prof]
    else:
        host = g
    LA(host, name + ".glass", prof, (0, 0, 0), gm, n=20, hull=0.0035)
    if label:
        lm = mats.flat("label_" + label.strip("#"), label, 0.7, 0.2)
        LA(host, name + ".label", [(r * 1.004, h * 0.25), (r * 1.004, h * 0.52)], (0, 0, 0), lm, n=20, hull=0)
    cap = mats.metal("cap", "#c8b070", rough=0.3, worn=0.1, scratch=False)
    LA(host, name + ".cap", [(r * 0.38, h * 0.985), (r * 0.38, h + 0.008), (0.0, h + 0.008)], (0, 0, 0), cap, n=12, hull=0)
    return g


def can(name, loc, yaw=0.0, col="#c8c8d0", band="#3a6aa8", crushed=False, lying=False, dyn=None):
    g = grp(name, loc, yaw, dyn=dyn)
    m = mats.metal("can_" + band.strip("#"), band, rough=0.3, worn=0.1, scratch=False)
    ms = mats.metal("can_alu", col, rough=0.25, worn=0.05, scratch=False)
    h = 0.122 if not crushed else 0.07
    host = g
    if lying:
        inner = grp(name + ".rot", (0, 0.033, 0), 0); inner.parent = g; inner.matrix_parent_inverse.identity()
        inner.location = tob((0, 0.033, 0)); inner.rotation_euler[0] = math.radians(90); host = inner
    LA(host, name + ".body", [(0.0, 0.0), (0.028, 0.0), (0.033, 0.01), (0.033, h - 0.012), (0.027, h), (0.0, h)], (0, 0, 0), m, n=18, hull=0.003)
    LA(host, name + ".top", [(0.027, h - 0.0005), (0.027, h + 0.002), (0.0, h + 0.002)], (0, 0, 0), ms, n=18, hull=0)
    if crushed:
        g.rotation_euler[0] = math.radians(8)
    return g


def mug(name, loc, yaw=0.0, col="#e8e0d0", dyn=None):
    g = grp(name, loc, yaw, dyn=dyn)
    m = mats.plastic("mug_" + col.strip("#"), col, 0.25, 0.4)
    LA(g, name + ".cup", [(0.0, 0.0), (0.038, 0.0), (0.042, 0.01), (0.044, 0.095), (0.04, 0.095), (0.038, 0.012), (0.0, 0.012)], (0, 0, 0), m, n=20, hull=0.003)
    hd = geo.box(name + ".handle", [0.04, 0.025, -0.006, 0.07, 0.08, 0.006], m)
    bv = hd.modifiers.new("r", 'BEVEL'); bv.width = 0.012; bv.segments = 3
    put(g, hd, inked=False, hull=0.003)
    return g


def plate(name, loc, col="#f2eee6", r=0.13, dirty=False, dyn=None):
    g = grp(name, loc, 0, dyn=dyn)
    m = mats.plastic("plate_" + col.strip("#"), col, 0.2, 0.45)
    LA(g, name + ".plate", [(0.0, 0.0), (r * 0.55, 0.0), (r * 0.62, 0.01), (r, 0.022), (r * 0.98, 0.026), (r * 0.6, 0.015), (0.0, 0.012)],
       (0, 0, 0), m, n=28, hull=0.003)
    if dirty:
        cm = mats.flat("crumbs_brown", "#9a6a3a", 0.9)
        for k in range(5):
            a = RNG.uniform(0, 6.28); rr = RNG.uniform(0, r * 0.5)
            c = geo.box(name + ".crumb", [-0.008, 0.013, -0.006, 0.008, 0.02, 0.006], cm, loc=(rr * math.cos(a), 0, rr * math.sin(a)))
            put(g, c, inked=False)
    return g


def picture(name, loc, yaw, w, h, tex, frame="#3a2a22", depth=0.03, tilt=0.0, mat_border=0.04):
    """a framed picture hung on a wall: loc = centre of its back face, yaw so the front faces into the room"""
    g = grp(name, loc, yaw)
    g.rotation_euler[1] = math.radians(tilt)   # crooked: roll about the wall normal (Blender y = three -z)
    fm = mats.wood("frame_" + frame.strip("#"), frame, tile=0.3, rough=0.4)
    fw = 0.035
    for bb in ([-w / 2, -h / 2, 0, -w / 2 + fw, h / 2, depth], [w / 2 - fw, -h / 2, 0, w / 2, h / 2, depth],
               [-w / 2, -h / 2, 0, w / 2, -h / 2 + fw, depth], [-w / 2, h / 2 - fw, 0, w / 2, h / 2, depth]):
        B(g, name + ".frame", bb, fm, bevel=0.004, angle=40)
    mm = mats.flat("passe", "#f4efe4", 0.9)
    B(g, name + ".mat", [-w / 2 + fw, -h / 2 + fw, 0.004, w / 2 - fw, h / 2 - fw, depth * 0.45], mm, bevel=0, inked=False)
    im = mats.decal("art_" + tex, tex, rough=0.5, spec=0.3)
    iw, ih = w / 2 - fw - mat_border, h / 2 - fw - mat_border
    q = geo.quad(name + ".art", [(-iw, -ih, depth * 0.46), (iw, -ih, depth * 0.46), (iw, ih, depth * 0.46), (-iw, ih, depth * 0.46)], im)
    put(g, q, inked=False)
    return g


def plant(name, loc, yaw=0.0, pot="#b0603a", leaf="#5a8a4a", wilted=0.0, h=0.9, seed=3):
    g = grp(name, loc, yaw)
    pm = mats.flat("pot_" + pot.strip("#"), pot, 0.7)
    lm = mats.flat("leaf_" + leaf.strip("#"), leaf, 0.6, 0.25)
    dm = mats.flat("leaf_dead", "#9a8a4a", 0.7)
    soil = mats.flat("soil", "#3a2a22", 0.95)
    LA(g, name + ".pot", [(0.0, 0.0), (0.12, 0.0), (0.16, 0.28), (0.17, 0.3), (0.0, 0.3)], (0, 0, 0), pm, n=20, hull=0.004)
    CY(g, name + ".soil", (0, 0.27, 0), 0.155, 0.015, soil, n=20, hull=0)
    r = np.random.default_rng(seed)
    for k in range(9):
        a = k * 2.399 + r.uniform(-0.2, 0.2)
        ln = h * r.uniform(0.6, 1.0)
        droop = wilted * r.uniform(0.6, 1.0)
        dead = r.random() < wilted * 0.6
        stem = [(0, 0.28, 0)]
        for q in range(1, 5):
            t_ = q / 4
            stem.append((math.cos(a) * 0.18 * t_ * ln, 0.28 + ln * t_ * (1 - droop * t_ * 0.9), math.sin(a) * 0.18 * t_ * ln))
        tip = stem[-1]
        # leaf: a flat diamond at the tip, oriented outward and drooping
        lw = 0.09
        P0 = tip
        d = (math.cos(a), -droop * 0.8, math.sin(a))
        side = (-math.sin(a) * lw, 0, math.cos(a) * lw)
        L1 = (tip[0] + d[0] * 0.22, tip[1] + d[1] * 0.22 - 0.04, tip[2] + d[2] * 0.22)
        mid = ((P0[0] + L1[0]) / 2, (P0[1] + L1[1]) / 2, (P0[2] + L1[2]) / 2)
        V = [P0, (mid[0] + side[0], mid[1], mid[2] + side[2]), L1, (mid[0] - side[0], mid[1], mid[2] - side[2])]
        lf = geo.mesh(name + ".leaf", V, [[0, 1, 2, 3]], [dm if dead else lm], [(0, 0), (1, 0), (1, 1), (0, 1)])
        lf.modifiers.new("t", 'SOLIDIFY').thickness = 0.004
        put(g, lf, inked=True, angle=20)
        for q in range(len(stem) - 1):
            pass
        sm = geo.mesh(name + ".stem", [(s[0] - 0.004, s[1], s[2]) for s in stem] + [(s[0] + 0.004, s[1], s[2]) for s in stem],
                      [[q, q + 1, q + 6, q + 5] for q in range(4)], [mats.flat("stem", "#4a6a3a", 0.8)])
        put(g, sm, inked=False)
    return g


def papers(name, loc, yaw=0.0, n=5, col="#f2eee4", spread=0.25, seed=5, size=(0.22, 0.11), colors=None):
    """a scatter of envelopes/papers on a surface"""
    g = grp(name, loc, yaw)
    r = np.random.default_rng(seed)
    for k in range(n):
        c = (colors[k % len(colors)] if colors else col)
        m = mats.flat("paper_" + c.strip("#"), c, 0.9, 0.05)
        w, d = size[0] * r.uniform(0.85, 1.1), size[1] * r.uniform(0.85, 1.15)
        ob = geo.box(name + ".p", [-w / 2, 0.001 + k * 0.0012, -d / 2, w / 2, 0.0022 + k * 0.0012, d / 2], m,
                     loc=(r.uniform(-spread, spread), 0, r.uniform(-spread, spread) * 0.6))
        ob.rotation_euler[2] = r.uniform(-1.2, 1.2)
        put(g, ob, inked=True, angle=40)
    return g


def radiator(name, loc, yaw, w=0.8, h=0.6, col="#e4e0d6"):
    g = grp(name, loc, yaw)
    m = mats.metal("radiator", col, rough=0.5, worn=0.2, metal_k=0.2)
    n = int(w / 0.06)
    for k in range(n):
        x = -w / 2 + (k + 0.5) * w / n
        ob = geo.box(name + ".fin", [x - 0.022, 0.1, -0.05, x + 0.022, 0.1 + h, 0.05], m)
        bv = ob.modifiers.new("r", 'BEVEL'); bv.width = 0.018; bv.segments = 3
        put(g, ob, inked=False, hull=0.003)
    B(g, name + ".pipe", [-w / 2, 0.12, -0.012, w / 2, 0.15, 0.012], m, bevel=0.004)
    B(g, name + ".pipe2", [-w / 2, 0.08 + h, -0.012, w / 2, 0.11 + h, 0.012], m, bevel=0.004)
    return g


def switch_plate(name, loc, yaw, kind="switch"):
    g = grp(name, loc, yaw)
    m = mats.plastic("switchplate", "#f2eee4", 0.35, 0.35)
    B(g, name + ".plate", [-0.04, -0.06, 0, 0.04, 0.06, 0.008], m, bevel=0.003, angle=40)
    if kind == "switch":
        B(g, name + ".tog", [-0.008, -0.015, 0.008, 0.008, 0.015, 0.018], m, bevel=0.002, inked=False)
    else:
        km = mats.flat("outlet_holes", "#3a3436", 0.6)
        for y in (-0.025, 0.025):
            B(g, name + ".h", [-0.012, y - 0.004, 0.008, 0.012, y + 0.004, 0.009], km, bevel=0, inked=False)
    return g


def shoes(name, loc, yaw, col="#3a2a22", boot=False):
    g = grp(name, loc, yaw)
    m = mats.plastic("shoe_" + col.strip("#"), col, 0.55, 0.25)
    sole = mats.flat("sole", "#2a2226", 0.8)
    for sx in (-0.07, 0.07):
        B(g, name + ".sole", [sx - 0.045, 0, -0.14, sx + 0.045, 0.025, 0.14], sole, bevel=0.01)
        ob = rounded_box(name + ".upper", [sx - 0.042, 0.02, -0.13, sx + 0.042, 0.1 if not boot else 0.2, 0.04 if boot else 0.02], m, 0.03)
        put(g, ob, inked=False, hull=0.003)
        if not boot:
            ob2 = rounded_box(name + ".toe", [sx - 0.042, 0.02, 0.0, sx + 0.042, 0.07, 0.135], m, 0.03)
            put(g, ob2, inked=False, hull=0.003)
        else:
            ob2 = rounded_box(name + ".toe", [sx - 0.044, 0.02, 0.02, sx + 0.044, 0.09, 0.14], m, 0.035)
            put(g, ob2, inked=False, hull=0.003)
    return g


def crumbs(name, loc, n=22, spread=(0.22, 0.16), col="#ece6da", seed=11, big=0.025):
    """broken plaster: small irregular chunks"""
    g = grp(name, loc, 0)
    m = mats.flat("gypsum", col, 0.95, 0.05)
    r = np.random.default_rng(seed)
    for k in range(n):
        s = big * r.uniform(0.25, 1.0) * (1.0 if k < 5 else 0.5)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s)
        ob = bpy.context.active_object
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        (geo._CTX["coll"] or bpy.context.scene.collection).objects.link(ob)
        for v in ob.data.vertices:
            v.co.x *= r.uniform(0.6, 1.4); v.co.y *= r.uniform(0.6, 1.4); v.co.z *= r.uniform(0.35, 0.8)
        ob.location = tob((r.normal(0, spread[0] * 0.5), s * 0.3, r.normal(0, spread[1] * 0.5)))
        ob.rotation_euler = (r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6))
        ob.data.materials.append(m)
        ob.name = name + ".chunk"
        if geo._CTX["room"]:
            ob["room"] = geo._CTX["room"]
        put(g, ob, inked=(s > 0.012), angle=30)
    return g


def decal_quad(name, loc, yaw, w, h, tex, up=False, z=0.0015, alpha=True, tilt=None):
    """a flat alpha decal: on a wall (vertical, facing +z after yaw) or on the floor (up=True)"""
    g = grp(name, loc, yaw)
    m = mats.decal("decal_" + tex, tex, alpha=alpha, rough=0.9)
    if up:
        P_ = [(-w / 2, z, h / 2), (w / 2, z, h / 2), (w / 2, z, -h / 2), (-w / 2, z, -h / 2)]
    else:
        P_ = [(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)]
    q = geo.quad(name + ".q", P_, m, shadow=False)
    q.visible_shadow = False
    put(g, q, inked=False)
    return g
