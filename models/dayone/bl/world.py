"""Day One sets in Blender, built from bl/layout.py (the floor plan three.js shares) + bl/dress.py (detail).

build() runs once in build_world.py:
  - every layout piece becomes a toon-painted object under set_<set>; walls are split down the middle so each side
    takes the paint of the room it faces (or the outside);
  - floors, walls and big surfaces get painted patterns from metre UVs (tiles, planks, wallpaper stripes);
  - furniture, trims, props and signs get ink (tubes on boxes, inverted hulls on cylinders); walls/floors none;
  - dyn_<name>: an EMPTY at the hinge/base (rest = closed) holding its parts, so the export moves it whole;
  - L_<name>: point lights with ["power"] W and ["on_<rig>"] (look.practicals sets them per rig);
  - glows (lamp shades, bulbs, panels) are emissive and dim with their light (["glow_of"]);
  - glass: dark and see-through (no reflection: the story stands a mirrored card behind it for the reflection ECU).
Author in three.js coordinates under geometry.root().
"""
import math

import bpy
import numpy as np

from . import frame_state, layout as LY, materials as MT, toon
from .geometry import coll, hexcol, mesh_obj, root, set_coll

INK_R = 0.0042        # ink tube half-width (m): ~3.5 px at ~2.5 m, ~2 px at ~5 m in a 50 deg 1080p frame
HULL_T = 0.006        # inverted-hull thickness on cylinders

# paint per room side: (colour, painted lines [(uv axis, spacing m, width m, darkness)]). Day One: a worn, dim house
# (dusty blue hallway, tired sage kitchen), one warm cared-for room (Rosie's peach), a grey block garage.
WALLS = {
    "kitchen": ("#9aa884", [(1, 0.9, 0.025, 0.86)]),           # tired sage, a chair rail line
    "hallway": ("#7d8ca6", [(0, 0.22, 0.05, 0.9)]),             # dusty blue stripe wallpaper
    "bathroom": ("#8cc2bf", [(0, 0.15, 0.008, 0.82), (1, 0.15, 0.008, 0.82)]),   # aqua tile
    "rosie_room": ("#f2c2a0", [(0, 0.3, 0.12, 0.94)]),         # warm peach, soft wide stripes
    "garage": ("#a3a19b", [(1, 0.2, 0.01, 0.8), (0, 0.4, 0.01, 0.84)]),          # painted block
    "diner": ("#f2e8d4", [(1, 1.1, 0.06, 0.8)]),                # cream with a dado line
    "driveway": ("#b8a88a", [(1, 0.22, 0.012, 0.8)]),           # siding outside (front)
    "out": ("#a89a82", [(1, 0.22, 0.012, 0.8)]),                # siding outside
}
FLOORS = {
    "floor_lino": [(0, 0.3, 0.3, 0.86), (1, 0.3, 0.3, 0.86)],   # (lines as wide as the spacing = a checker feel)
    "floor_wood": [(1, 0.16, 0.008, 0.72), (0, 1.2, 0.008, 0.8)],
    "floor_carpet": [],
    "floor_tile_bath": [(0, 0.2, 0.01, 0.75), (1, 0.2, 0.01, 0.75)],
    "floor_concrete": [(0, 1.5, 0.012, 0.8), (1, 1.5, 0.012, 0.8)],
    "floor_diner": [(0, 0.35, 0.175, 0.62), (1, 0.35, 0.175, 0.62)],
    "concrete": [(0, 1.5, 0.015, 0.78), (1, 1.5, 0.015, 0.78)],
    "curb": [(0, 1.2, 0.015, 0.8)],
    "street": [],
}
GLOW_OF = {"pendant_d": "diner_panels", "panel": "diner_panels", "pendant": "kitchen_pendant", "lamp_shade": "living_lamp",
           "hall_bulb": "hall_bulb", "nightlight": "rosie_nightlight", "mirror_bulb": "bath_mirror", "work_lamp": "garage_lamp",
           "street_lamp_head": "street_lamp", "porch_lamp": "porch_light"}

_mats = {}


def mat(key, make):
    m = _mats.get(key)
    if m is None:
        m = _mats[key] = make()
    return m


def paint(col, lines=None, rough=0.9):
    key = ("paint", col, tuple(map(tuple, lines or [])), rough)
    return mat(key, lambda: toon.toon_mat("p_" + col.lstrip("#"), col, lines=lines or None, rough=rough))


def glow_mat(light, col="#ffdca8", k=6.0, base="#f2e6c8"):
    """lit shade / bulb: toon surface + an emission (glowEm) that follows the light's on value per rig"""
    def make():
        m, nt = MT.new("glow_" + light)
        N, L = nt.nodes, nt.links
        t = N.new('ShaderNodeGroup'); t.node_tree = toon.toon_group(); t.inputs['Color'].default_value = hexcol(base)
        t.inputs['Rough'].default_value = 0.9
        e = N.new('ShaderNodeEmission'); e.name = "glowEm"; e.inputs['Color'].default_value = hexcol(col)
        e.inputs['Strength'].default_value = k
        a = N.new('ShaderNodeAddShader'); L.new(t.outputs[0], a.inputs[0]); L.new(e.outputs[0], a.inputs[1])
        m["glow_of"] = light; m["glow_k"] = k
        return MT.finish(m, a.outputs[0], haze=False)
    return mat(("glow", light), make)


def glass_mat():
    def make():
        m, nt = MT.new("glass_dark")
        N, L = nt.nodes, nt.links
        tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = hexcol("#c8d0f0")
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexcol("#202848"); em.inputs['Strength'].default_value = 0.6
        mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.22
        L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        m.surface_render_method = 'BLENDED'
        return MT.finish(m, mx.outputs[0], haze=False)
    return mat("glass", make)


def image_toon(name, path):
    """our own painted page (bl/signs.py PNG) through the TOON group, so it takes the room light like paint"""
    def make():
        m, nt = MT.new("sign_" + name)
        N, L = nt.nodes, nt.links
        tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path, check_existing=True); tx.interpolation = 'Cubic'
        t = N.new('ShaderNodeGroup'); t.node_tree = toon.toon_group(); t.inputs['Rough'].default_value = 0.9
        L.new(tx.outputs['Color'], t.inputs['Color'])
        return MT.finish(m, t.outputs[0])
    return mat(("sign", name), make)


# ---------------------------------------------------------------- geometry
def box_mesh(name, b, mt, col, origin=(0, 0, 0), parent=None):
    """axis-aligned box (three.js coords) with metre UVs (sides: u = x+z, v = y; tops: x, z), verts relative to origin"""
    x0, y0, z0, x1, y1, z1 = b
    ox, oy, oz = origin
    P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    Fs = [(4, 5, 6, 7), (1, 0, 3, 2), (0, 4, 7, 3), (5, 1, 2, 6), (7, 6, 2, 3), (0, 1, 5, 4)]
    V, F, U = [], [], []
    for i, f in enumerate(Fs):
        for k in f:
            p = P[k]; V.append((p[0] - ox, p[1] - oy, p[2] - oz))
            U.append((p[0] + p[2], p[1]) if i < 4 else (p[0], p[2]))
        F.append([4 * i + j for j in range(4)])
    return mesh_obj(name, V, F, [mt], U, smooth=False, collection=col, parent=parent)


def cyl_mesh(name, b, mt, col, origin=(0, 0, 0), parent=None, n=28):
    """upright cylinder filling the box's x/z footprint (ellipse), y0..y1"""
    x0, y0, z0, x1, y1, z1 = b
    cx, cz, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    ox, oy, oz = origin
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    X = cx + rx * np.cos(a) - ox; Z = cz + rz * np.sin(a) - oz
    V = [(X[i], y0 - oy, Z[i]) for i in range(n)] + [(X[i], y1 - oy, Z[i]) for i in range(n)]
    F = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    F = [f[::-1] for f in F]
    F.append(list(range(n))); F.append(list(range(2 * n - 1, n - 1, -1)))
    U = []
    for f in F:
        for k in f:
            v = V[k]; U.append((v[0] + v[2], v[1]) if len(f) == 4 else (v[0], v[2]))
    ob = mesh_obj(name, V, F, [mt], U, smooth=False, collection=col, parent=parent)
    for p in ob.data.polygons:   # smooth sides, flat caps
        p.use_smooth = p.loop_total == 4
    return ob


def sign_quad(name, b, face, mt, col, origin=(0, 0, 0), parent=None):
    """a 0..1 UV quad 1 mm proud of the box face `face`, oriented so the image reads upright from outside
    ("+y" = lying face up, its top edge toward -z)"""
    x0, y0, z0, x1, y1, z1 = b
    e = 0.0012
    if face == "+y":
        y = y1 + e; V = [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]
    elif face == "-x":
        x = x0 - e; V = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)]
    elif face == "+x":
        x = x1 + e; V = [(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)]
    elif face == "+z":
        z = z1 + e; V = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    else:  # -z
        z = z0 - e; V = [(x1, y0, z), (x0, y0, z), (x0, y1, z), (x1, y1, z)]
    V = [(v[0] - origin[0], v[1] - origin[1], v[2] - origin[2]) for v in V]
    return mesh_obj(name, V, [[0, 1, 2, 3]], [mt], [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False, collection=col, parent=parent)


def room_at(set_, x, z):
    for r, (a, b, c, d) in LY.ROOMS[set_].items():
        if a <= x <= c and b <= z <= d:
            return r
    return "out"


def build_wall(p, col):
    """split a wall box down its thin axis; each half takes the paint of the room on its side"""
    x0, y0, z0, x1, y1, z1 = p["box"]
    if (x1 - x0) < (z1 - z0):       # thin in x
        m = (x0 + x1) / 2; cz = (z0 + z1) / 2
        halves = [([x0, y0, z0, m, y1, z1], room_at(p["set"], x0 - 0.05, cz)), ([m, y0, z0, x1, y1, z1], room_at(p["set"], x1 + 0.05, cz))]
    else:
        m = (z0 + z1) / 2; cx = (x0 + x1) / 2
        halves = [([x0, y0, z0, x1, y1, m], room_at(p["set"], cx, z0 - 0.05)), ([x0, y0, m, x1, y1, z1], room_at(p["set"], cx, z1 + 0.05))]
    for i, (b, r) in enumerate(halves):
        c, lines = WALLS.get(r, WALLS["out"])
        if p["set"] == "diner" and r != "diner":
            c, lines = WALLS["out"]
        o = box_mesh(f'{p["name"]}_{"ab"[i]}', b, paint(c, lines), col)
        o["room"] = r if r != "out" else p["room"]; o["kind"] = "wall"


def glow_for(name):
    for k, v in GLOW_OF.items():
        if name.startswith(k):
            return v
    return None


# ---------------------------------------------------------------- build
def build_piece(p, col, dyn_parent=None):
    kind, name, b = p["kind"], p["name"], p["box"]
    origin = p["pivot"] if dyn_parent is not None else (0, 0, 0)
    if kind == "wall":
        return build_wall(p, col)
    if kind == "glass":
        ob = box_mesh(name, b, glass_mat(), col, origin=origin, parent=dyn_parent); ob.visible_shadow = False
        ob["room"] = p["room"]; ob["kind"] = kind
        return ob
    if kind == "glow":
        lt = glow_for(name)
        mt = glow_mat(lt, k=4.0 if lt in ("kitchen_pendant", "diner_panels") else 6.0) if lt else paint(p["col"])
    elif kind == "floor":
        mt = paint(p["col"], FLOORS.get(next((k for k, v in LY.PAL.items() if v == p["col"]), ""), []))
    else:
        mt = paint(p["col"], rough=0.5 if p["col"] in (LY.PAL["steel"],) else 0.9)
    mk = cyl_mesh if p["shape"] == "cyl" else box_mesh
    ob = mk(name, b, mt, col, origin=origin, parent=dyn_parent)
    ob["room"] = p["room"]; ob["kind"] = kind
    if kind == "glow":
        ob.visible_shadow = False
    if p.get("walkable"):
        ob["walkable"] = True
    if p.get("tex"):
        q = sign_quad(name + "_page", b, p.get("face", "+z"), image_toon(p["tex"], LY.sign_path(p["tex"])), col,
                      origin=origin, parent=dyn_parent)
        q.visible_shadow = False
        q["room"] = p["room"]; q["kind"] = "sign"; q["tex"] = p["tex"]
    if p.get("ink") and kind in ("furn", "trim", "dyn", "dynpart", "sign", "outside", "glow"):
        if p["shape"] == "cyl":
            toon.ink_hull(ob, HULL_T)
        else:
            toon.ink_edges(ob, INK_R, attach=True)
    return ob


def build():
    """Every set from the layout, then the detail dressing (dress.py)."""
    root()
    LY.build()
    sets = {s: set_coll(s) for s in LY.ROOMS}
    dyn = {}
    for p in LY.PIECES:
        col = sets[p["set"]]
        if p["dyn"]:
            e = dyn.get(p["dyn"])
            if e is None:
                e = bpy.data.objects.new("dyn_" + p["dyn"], None)
                col.objects.link(e); e.parent = root(); e.location = p["pivot"]
                e.empty_display_size = 0.1
                dyn[p["dyn"]] = e
            q = dict(p); q["name"] = p["name"] + "_mesh" if p["name"] == "dyn_" + p["dyn"] else p["name"]
            build_piece(q, col, dyn_parent=e)
        else:
            build_piece(p, col)
    for name, L in LY.LIGHTS.items():
        ld = bpy.data.lights.new("L_" + name, 'POINT')
        ld.color = hexcol(L["col"])[:3]; ld.shadow_soft_size = L["radius"]; ld.energy = L["power"]
        try:
            ld.use_custom_distance = True; ld.cutoff_distance = 12.0
        except Exception:
            pass
        o = bpy.data.objects.new("L_" + name, ld); sets[L["set"]].objects.link(o)
        o.parent = root(); o.location = L["p"]
        o["power"] = L["power"]
        for rig, k in L["on"].items():
            o["on_" + rig] = k
        for rig in LY.RIG_NAMES:
            if ("on_" + rig) not in o:
                o["on_" + rig] = 0.0
    try:
        from . import dress
        dress.build(sets)
    except ImportError:
        pass


def register_hooks():
    """World-specific per-frame updates that read fr["extra"] (none yet)."""
    def hook(fr):
        pass
    frame_state.EXTRA.append(hook)
