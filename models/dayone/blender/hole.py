"""The fist-sized hole in the hall's west wall (plan.THE_HOLE), and its repair.

- a ragged, irregular outline ~23 x 21 cm cut through the drywall (wallpaper face continuous with the wall),
- the torn edge showing the white gypsum core, a few torn wallpaper flaps bent into the hole,
- a dark cavity behind with the edge of a pine stud and the brown sheathing at the back, a broken chunk inside,
- hairline cracks radiating out + a scuff halo (decal), plaster crumbs and dust on the floor and the rail cap
  (dyn_hole_debris, so the story can clean it up after the repair),
- dyn_hole_patch: hand-trowelled joint compound over the hole (texture spackle_patch; hidden at rest).
The wall slab has a 0.5 x 0.5 m cut (plan.OPENINGS "hole") that this panel fills exactly.
"""
import math

import bpy
import numpy as np

from . import geo, ink, mats, props
from .plan import OPENINGS, THE_HOLE

R = np.random.default_rng(1971)


def outline(n=72):
    """the ragged hole outline: radius per ray, with low-frequency lobes and sharp jagged teeth"""
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rx, ry = THE_HOLE["w"] / 2, THE_HOLE["h"] / 2
    lobes = 1 + 0.16 * np.sin(3 * th + 0.7) + 0.09 * np.sin(5 * th + 2.1) + 0.05 * np.sin(9 * th + 0.3)
    teeth = np.where(np.arange(n) % 3 == 0, R.uniform(-0.16, 0.10, n), R.uniform(-0.05, 0.05, n))
    k = lobes + teeth
    return th, rx * k, ry * k


def build(c):
    o = [x for x in OPENINGS if x["name"] == "hole"][0]
    za, zb, ya, yb = o["a"], o["b"], o["y0"], o["y1"]
    cz, cy = THE_HOLE["z"], THE_HOLE["y"]
    wallpaper = bpy.data.materials["wall_hall"]
    gyp = mats.paint("gypsum_core", "#f2eee4", plaster=0.8, bump=0.35, mottle=0.1)
    cav = mats.flat("cavity", "#2e2a26", 0.95, 0.05)   # neutral grey-brown: never reads as blood
    stud = mats.wood("stud_pine", "#d8b07a", tile=0.4, rough=0.8, spec=0.1, rot=1.5708)
    sheath = mats.wood("sheathing", "#3e362e", tile=0.3, rough=0.9, spec=0.05)
    th, rz, ry = outline()
    n = len(th)
    # rays to the square boundary of the cut
    sq = []
    for t_ in th:          # the hole centre is not the cut's centre: intersect each ray with the real cut rectangle
        dz, dy = math.cos(t_), math.sin(t_)
        sz = ((zb - cz) if dz > 0 else (za - cz)) / dz if abs(dz) > 1e-9 else 1e9
        sy = ((yb - cy) if dy > 0 else (ya - cy)) / dy if abs(dy) > 1e-9 else 1e9
        s = min(sz, sy)
        sq.append((cz + dz * s, cy + dy * s))
    inner = [(cz + rz[i] * math.cos(th[i]), cy + ry[i] * math.sin(th[i])) for i in range(n)]
    # the back outline is INSET from the paper edge: broken drywall shows a crumbly white gypsum band between the
    # torn wallpaper and the dark cavity, facing the camera (that band is what makes it read as a hole in a wall)
    back = [(cz + max(0.02, rz[i] - R.uniform(0.008, 0.02)) * math.cos(th[i]), cy + max(0.02, ry[i] - R.uniform(0.008, 0.02)) * math.sin(th[i]))
            for i in range(n)]
    # the square corners must be part of the outer ring, or the corners stay open: insert them
    X0 = 0.0
    T = 0.0125
    V, F = [], []
    for i in range(n):
        V.append((X0, sq[i][1], sq[i][0]))
    for i in range(n):
        V.append((X0, inner[i][1], inner[i][0]))
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i])
    # corner fans: each square corner sits between two rays; add a triangle from the corner to the two ray points
    corners = [(za, ya), (zb, ya), (zb, yb), (za, yb)]
    for (qz, qy) in corners:
        ang = math.atan2(qy - cy, qz - cz) % (2 * math.pi)
        i = int(ang / (2 * math.pi) * n) % n
        j = (i + 1) % n
        V.append((X0, qy, qz))
        F.append([i, len(V) - 1, j])
    uv = [(V[k][2], V[k][1]) for f in F for k in f]
    face = geo.mesh("hole.face", V, F, [wallpaper], uv)
    face["wall"] = "hallway.wall_w"; face["kind"] = "wall"
    # torn edge: front outline -> back outline (into the wall)
    V2, F2 = [], []
    for i in range(n):
        V2.append((X0, inner[i][1], inner[i][0]))
    for i in range(n):
        V2.append((X0 - T, back[i][1], back[i][0]))
    for i in range(n):
        j = (i + 1) % n
        F2.append([i, n + i, n + j, j])
    uv2 = [(V2[k][2] * 3, V2[k][1] * 3) for f in F2 for k in f]
    edge = geo.mesh("hole.edge", V2, F2, [gyp], uv2)
    edge["wall"] = "hallway.wall_w"
    # the back face of the drywall sheet around the hole (seen through the hole at an angle)
    V3 = [(X0 - T, sq[i][1], sq[i][0]) for i in range(n)] + [(X0 - T, back[i][1], back[i][0]) for i in range(n)]
    F3 = [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    bk = geo.mesh("hole.backsheet", V3, F3, [mats.flat("drywall_back", "#a89a84", 0.95)])
    bk["wall"] = "hallway.wall_w"
    # cavity: an open box behind the sheet (normals inward), the sheathing at the back
    xb = -0.185
    cvb = geo.box("hole.cavity", [xb, ya + 0.002, za + 0.002, X0 - T - 0.001, yb - 0.002, zb - 0.002], cav)
    cvb["wall"] = "hallway.wall_w"
    sh = geo.box("hole.sheathing", [xb - 0.012, ya, za, xb, yb, zb], sheath)
    sh["wall"] = "hallway.wall_w"
    st = geo.box("hole.stud", [-0.104, ya + 0.003, cz - 0.104, X0 - T - 0.002, yb - 0.003, cz - 0.066], stud)
    st["wall"] = "hallway.wall_w"
    ink.edges(st, angle=40, r=0.0025)
    # a broken drywall chunk resting on the bottom plate inside, and torn wallpaper flaps
    chunk = geo.box("hole.chunk", [-0.09, ya + 0.003, cz + 0.01, -0.03, ya + 0.016, cz + 0.07], gyp)
    chunk.rotation_euler = (0.2, 0.3, 0.6)
    chunk["wall"] = "hallway.wall_w"
    for k, i in enumerate((5, 23, 41, 60)):
        p = inner[i]; q = inner[(i + 3) % n]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        tip = (mid[0] + (cz - mid[0]) * 0.45, mid[1] + (cy - mid[1]) * 0.45)
        depth = -R.uniform(0.02, 0.05)
        Vf = [(X0 - 0.001, p[1], p[0]), (X0 - 0.001, q[1], q[0]), (depth, tip[1], tip[0])]
        fl = geo.mesh(f"hole.flap{k}", Vf, [[0, 1, 2]], [wallpaper], [(p[0], p[1]), (q[0], q[1]), (tip[0], tip[1])])
        fl.modifiers.new("t", 'SOLIDIFY').thickness = 0.0015
        fl["wall"] = "hallway.wall_w"
        ink.edges(fl, r=0.0018, angle=10)
    # an ink line on the hole's front rim (the drawn look)
    Vr = [(X0 + 0.0005, inner[i][1], inner[i][0]) for i in range(n)]
    rim = geo.mesh("hole.rimline", Vr + [(X0 - 0.004, inner[i][1], inner[i][0]) for i in range(n)],
                   [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], [ink.ink_mat()])
    for f_ in (rim,):
        f_.visible_shadow = False; f_.visible_diffuse = False; f_.visible_glossy = False
        f_["wall"] = "hallway.wall_w"; f_["kind"] = "ink"
    rim.data.polygons.foreach_set("use_smooth", [False] * n)
    # thicken the rim line slightly outward so it reads as a drawn edge (~3 mm)
    Vr2 = []
    for i in range(n):
        dz, dy = inner[i][0] - cz, inner[i][1] - cy
        L = math.hypot(dz, dy) + 1e-9
        Vr2.append((X0 + 0.0006, inner[i][1] + dy / L * 0.0035, inner[i][0] + dz / L * 0.0035))
    rim2 = geo.mesh("hole.rimline2", Vr + Vr2, [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)], [ink.ink_mat()])
    rim2.visible_shadow = False; rim2.visible_diffuse = False; rim2.visible_glossy = False
    rim2["wall"] = "hallway.wall_w"; rim2["kind"] = "ink"
    # cracks + scuff halo
    cr = props.decal_quad("hole.cracks", (0.0, cy, cz), 90, 0.9, 0.9, "cracks", z=0.0012)
    cr["wall"] = "hallway.wall_w"
    for ch in cr.children:
        ch["wall"] = "hallway.wall_w"
    # debris on the floor and on the rail cap (a dyn group: the story can clear it); children at world positions (parent_keep)
    deb = props.grp("hole_debris", (0.0, 0.0, cz), 0, dyn="hole_debris")
    cg = props.crumbs("hole.crumbs", (0.16, 0.0, cz), n=24, spread=(0.24, 0.42), seed=12)
    geo.parent_keep(cg, deb)
    cg2 = props.crumbs("hole.crumbs_cap", (0.018, 0.92, cz + 0.02), n=6, spread=(0.02, 0.2), seed=13, big=0.012)
    geo.parent_keep(cg2, deb)
    du = props.decal_quad("hole.dust", (0.24, 0.0, cz), 0, 0.5, 0.75, "dust", up=True, z=0.001)
    geo.parent_keep(du, deb)
    # the patch (hidden at rest)
    pg = props.grp("hole_patch", (0.0, cy, cz), 90, dyn="hole_patch")
    pg["rest_hidden"] = True
    sp = props.decal_quad("hole.patch_spackle", (0, 0, 0), 0, 0.56, 0.56, "spackle_patch", z=0.004)
    sp.parent = pg; sp.matrix_parent_inverse.identity()
    return dict(debris=deb, patch=pg)
