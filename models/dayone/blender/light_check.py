"""Check that no practical light is boxed in by its own fixture (CPU, no render).

usage: blender -b models/assets/dayone/blender/world.blend --factory-startup -P models/dayone/blender/light_check.py
For every L_* light, casts 64 rays from its centre and reports the share that hit a shadow-casting surface within
0.35 m (a lamp shade with a closed cap, a bulb that casts shadows...). Spots count only rays inside their cone;
area lights cast from 5 points along their length. An open shade blocks ~60 % (sideways); a closed one ~100 %.
Prints LIGHT_OK / LIGHT_BLOCKED lines; exit code 1 if any light is blocked more than 80 %.
Also checks that every image texture the saved file references exists (IMAGES_CHECK; a missing one renders magenta).
"""
import math
import sys

import bpy
from mathutils import Vector

dg = bpy.context.evaluated_depsgraph_get()
sc = bpy.context.scene


def dirs(n=64):
    g = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - y * y)
        yield Vector((math.cos(g * i) * r, math.sin(g * i) * r, y))


def first_shadow_hit(P, D, dmax):
    o = P + D * 0.002
    for _ in range(12):
        ok, loc, nrm, idx, ob, mat = sc.ray_cast(dg, o, D, distance=dmax)
        if not ok:
            return None
        if ob.visible_shadow and not ob.hide_render:
            return ob
        o = loc + D * 0.001
        dmax -= (loc - o).length
    return None


bad = 0
for L in sorted((o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith("L_")), key=lambda o: o.name):
    if L.data.type in ('SUN',):
        continue
    P0 = L.matrix_world.translation.copy()
    ax = (L.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    half = (L.data.size / 2 * 0.9) if L.data.type == 'AREA' else 0.0
    pts = [P0 + ax * half * t for t in ((-1, -0.5, 0, 0.5, 1) if half else (0,))]
    fwd = (L.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    cone = L.data.spot_size / 2 if L.data.type == 'SPOT' else math.pi
    hits = {}; n = 0
    for P, D in ((P, D) for P in pts for D in dirs()):
        if L.data.type in ('SPOT', 'AREA') and D.angle(fwd) > (cone if L.data.type == 'SPOT' else math.pi / 2 - 0.05):
            continue
        n += 1
        ob = first_shadow_hit(P, D, 0.35)
        if ob is not None:
            hits[ob.name] = hits.get(ob.name, 0) + 1
    share = sum(hits.values()) / max(1, n)
    tag = "LIGHT_BLOCKED" if share > 0.8 else "LIGHT_OK"
    bad += share > 0.8
    top = sorted(hits.items(), key=lambda x: -x[1])[:3]
    print(f"{tag} {L.name:28s} {share:4.0%} of {n} rays  {top}")
print(f"LIGHT_CHECK {bad} blocked")
import os
missing = [im.name for im in bpy.data.images
           if im.source == 'FILE' and im.packed_file is None and not os.path.exists(bpy.path.abspath(im.filepath))]
print(f"IMAGES_CHECK {len(bpy.data.images)} images, {len(missing)} missing {missing[:8]}")
bad += len(missing)
sys.stdout.flush()
import os
os._exit(1 if bad else 0)
