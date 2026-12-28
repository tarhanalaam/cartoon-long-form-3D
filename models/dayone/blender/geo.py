"""Mesh builders for the Day One Blender world. Every input is in three.js coordinates (y up, see common.py); the
conversion to Blender happens here, on the vertices, so there is no rotated root and an object's location IS its
world position.

  mesh(name, V, F, mats, uv=None, fmat=None, coll=None, smooth=False, loc=(0,0,0))   numpy arrays -> object
  box(name, b, mat, ...)      b = [x0, y0, z0, x1, y1, z1]; metre box-UVs; bevel (m) adds a Bevel modifier
  cyl(name, c, r, h, mat)     upright cylinder, base centre c
  lathe(name, prof, c, mat)   profile [(r, y), ...] spun about +y at c
  prism(name, poly, y0, y1)   a polygon in the xz plane extruded along y
  quad(name, corners, mat)    one quad (4 three.js points), UV 0..1
  place(ob, loc, yaw)         move an object (three.js position, yaw degrees about +y)
Objects carry ob["room"] when made inside room(...), and ob["kind"] for the renderer (wall, glass, card, ...).
"""
import math

import bpy
import numpy as np

from .common import b as tob

_CTX = {"room": None, "coll": None}


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


class room:
    """with room("hallway", collection): objects made inside are tagged with the room and linked to the collection"""
    def __init__(self, name, c):
        self.name, self.c = name, c

    def __enter__(self):
        self.prev = dict(_CTX)
        _CTX["room"], _CTX["coll"] = self.name, self.c
        return self

    def __exit__(self, *a):
        _CTX.update(self.prev)


def _conv(V):
    V = np.asarray(V, np.float64).reshape(-1, 3)
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)


def mesh(name, V, F, mats, uv=None, fmat=None, coll=None, smooth=False, loc=(0, 0, 0), shadow=True):
    """V in three.js coords, relative to loc (also three.js); F = list of index lists; uv = per-loop (m, 2)."""
    V = _conv(V)
    F = [list(map(int, f)) for f in F]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        lay.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    if fmat is not None:
        me.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(F), bool(smooth)))
    me.validate(clean_customdata=False)
    me.update()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (coll or _CTX["coll"] or bpy.context.scene.collection).objects.link(ob)
    ob.location = tob(loc)
    ob.visible_shadow = shadow
    if _CTX["room"]:
        ob["room"] = _CTX["room"]
    return ob


def box_data(b, uvscale=1.0):
    xa, xb = sorted((b[0], b[3])); ya, yb = sorted((b[1], b[4])); za, zb = sorted((b[2], b[5]))
    P = [(xa, ya, za), (xb, ya, za), (xb, yb, za), (xa, yb, za), (xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb)]
    # faces (three.js): -z, +z, -x, +x, +y, -y ; outward winding in Blender after the handedness-preserving map
    Fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2), (0, 1, 5, 4)]
    V, F, U = [], [], []
    for i, f in enumerate(Fs):
        for k in f:
            p = P[k]; V.append(p)
            if i < 2:
                U.append((p[0] * uvscale, p[1] * uvscale))
            elif i < 4:
                U.append((p[2] * uvscale, p[1] * uvscale))
            else:
                U.append((p[0] * uvscale, p[2] * uvscale))
        F.append([4 * i + j for j in range(4)])
    return V, F, U


def box(name, bb, mat, coll=None, bevel=0.0, loc=(0, 0, 0), shadow=True, fmats=None):
    """axis-aligned box (three.js extents, relative to loc); fmats = 6 materials for -z,+z,-x,+x,+y,-y"""
    V, F, U = box_data(bb)
    mats = fmats if fmats else [mat]
    ob = mesh(name, V, F, list(dict.fromkeys(mats)), U, coll=coll, loc=loc, shadow=shadow,
              fmat=[list(dict.fromkeys(mats)).index(m) for m in mats] if fmats else None)
    if bevel:
        bv = ob.modifiers.new("bevel", 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
        bv.harden_normals = False
    return ob


def cyl(name, c, r, h, mat, n=24, coll=None, smooth=True, caps=True, r2=None, loc=(0, 0, 0)):
    """upright (tapered if r2) cylinder, base centre c (relative to loc)"""
    r2 = r if r2 is None else r2
    V, F, U = [], [], []
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for y, rr in ((0, r), (h, r2)):
        for t in a:
            V.append((c[0] + rr * math.cos(t), c[1] + y, c[2] + rr * math.sin(t)))
    for i in range(n):
        j = (i + 1) % n
        F.append([i, n + i, n + j, j])
    if caps:
        F.append(list(range(n))); F.append(list(range(2 * n - 1, n - 1, -1)))
    uv = []
    circ = 2 * math.pi * max(r, r2)
    for f in F:
        for k in f:
            p = V[k]
            if len(f) == 4:
                uv.append(((k % n) / n * circ, p[1] - c[1]))
            else:
                uv.append((p[0], p[2]))
    ob = mesh(name, V, F, [mat], uv, coll=coll, smooth=smooth, loc=loc)
    return ob


def lathe(name, prof, c, mat, n=28, coll=None, smooth=True, loc=(0, 0, 0), cap=True):
    """profile [(radius, y), ...] bottom to top, spun about +y at c; cap=False leaves both ends open (lamp shades)"""
    V, F, U = [], [], []
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    m = len(prof)
    for (rr, y) in prof:
        for t in a:
            V.append((c[0] + rr * math.cos(t), c[1] + y, c[2] + rr * math.sin(t)))
    for j in range(m - 1):
        for i in range(n):
            i2 = (i + 1) % n
            F.append([j * n + i, (j + 1) * n + i, (j + 1) * n + i2, j * n + i2])
    if cap and prof[0][0] > 1e-4:
        F.append(list(range(n)))
    if cap and prof[-1][0] > 1e-4:
        F.append(list(range(m * n - 1, (m - 1) * n - 1, -1)))
    uv = []
    for f in F:
        for k in f:
            uv.append(((k % n) / n, V[k][1] - c[1]))
    return mesh(name, V, F, [mat], uv, coll=coll, smooth=smooth, loc=loc)


def prism(name, poly, y0, y1, mat, coll=None, loc=(0, 0, 0), smooth=False):
    """polygon [(x, z), ...] (counter-clockwise seen from +y) extruded from y0 to y1"""
    n = len(poly)
    V = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
    F = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i])
    uv = []
    for f in F:
        for k in f:
            p = V[k]
            uv.append((p[0] + p[2], p[1]) if len(f) == 4 else (p[0], p[2]))
    return mesh(name, V, F, [mat], uv, coll=coll, loc=loc, smooth=smooth)


def quad(name, P, mat, coll=None, loc=(0, 0, 0), uv=((0, 0), (1, 0), (1, 1), (0, 1)), shadow=True):
    """one quad from 4 three.js points (counter-clockwise seen from the front)"""
    return mesh(name, P, [[0, 1, 2, 3]], [mat], list(uv), coll=coll, loc=loc, shadow=shadow)


def place(ob, loc=None, yaw=None, tilt=None):
    """set position (three.js) and yaw (deg about +y = Blender z); tilt = (axis 'x'|'z' three.js, deg)"""
    if loc is not None:
        ob.location = tob(loc)
    if yaw is not None:
        ob.rotation_mode = 'XYZ'
        ob.rotation_euler[2] = math.radians(yaw)
    return ob


def join(name, obs):
    """join objects into the first (keeps modifiers of the first only: call before adding modifiers)"""
    obs = [o for o in obs if o is not None]
    if len(obs) == 1:
        obs[0].name = name
        return obs[0]
    ctx = {"active_object": obs[0], "selected_editable_objects": obs, "object": obs[0]}
    with bpy.context.temp_override(**ctx):
        bpy.ops.object.join()
    obs[0].name = name
    return obs[0]


def world_matrix(o):
    """o's world matrix from its basis chain (valid even before a depsgraph update, unlike matrix_world)"""
    m = o.matrix_basis.copy()
    while o.parent is not None:
        m = o.parent.matrix_basis @ o.matrix_parent_inverse @ m if o.parent.parent is None else \
            world_matrix(o.parent) @ o.matrix_parent_inverse @ m
        break
    return m


def parent_keep(child, parent):
    """parent without moving: child keeps its world transform"""
    mw = world_matrix(child)
    child.parent = parent
    child.matrix_parent_inverse = world_matrix(parent).inverted()
    child.matrix_basis = mw
    return child


def outward(ob):
    """make every face of a closed mesh point outward (bmesh recalc)"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


def loft_x(name, prof, x0, x1, mats, side_mat=None, cap_mat=0, taper=None, smooth=False, loc=(0, 0, 0)):
    """a side profile [(z, y), ...] (a closed polygon in the zy plane) extruded across x from x0 to x1.
    taper = (y_lo, y_hi, k): above y_lo the width shrinks about its centre, to k x at y_hi (a car's tumblehome).
    side_mat = per-segment material index (segment i runs prof[i] -> prof[i+1]); cap_mat = the two end caps.
    Normals are made to point outward."""
    n = len(prof)
    cx, hw = (x0 + x1) / 2, (x1 - x0) / 2

    def xs(y):
        k = 1.0
        if taper:
            ylo, yhi, kk = taper
            t = min(1.0, max(0.0, (y - ylo) / (yhi - ylo)))
            k = 1 + (kk - 1) * t
        return cx - hw * k, cx + hw * k
    V = [(xs(y)[0], y, z) for z, y in prof] + [(xs(y)[1], y, z) for z, y in prof]
    F = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    fm = [cap_mat, cap_mat]
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i])
        fm.append(side_mat[i] if side_mat else 0)
    uv, per = [], [0.0]
    for i in range(n):
        a, b_ = prof[i], prof[(i + 1) % n]
        per.append(per[-1] + math.hypot(b_[0] - a[0], b_[1] - a[1]))
    for fi, f in enumerate(F):
        for k in f:
            p = V[k]
            if fi < 2:
                uv.append((p[2], p[1]))
            else:
                i = fi - 2
                uv.append((per[i] if (k % n) == i else per[i + 1], p[0]))
    ob = mesh(name, V, F, mats, uv, fmat=fm, smooth=smooth, loc=loc)
    return outward(ob)


def round_edges(ob, width=0.03, segments=3, angle=30.0, sharp=50.0):
    """bevel every edge sharper than `angle` (bmesh, applied), then smooth shading with edges sharper than `sharp`
    kept crisp (sharp_edge), so a hull ink and the toon shader see a clean rounded form"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lim = math.radians(angle)
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim]
    if es and width > 0:
        bmesh.ops.bevel(bm, geom=es, offset=width, offset_type='OFFSET', segments=segments, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    for f in bm.faces:
        f.smooth = True
    ls = math.radians(sharp)
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(0.0) > ls)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


def inset_poly(pts, d):
    """offset a convex polygon [(u, v), ...] inward by d (either winding)"""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2
    s = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) + 1e-12
        nx, ny = -dy / L * s, dx / L * s          # inward normal
        lines.append(((ax + nx * d, ay + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-12:
            out.append(p2)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out
