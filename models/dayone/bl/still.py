"""Render look stills of a set from its cam marks (marks.json), with no story export: set / rig / look checks.

usage: blender -b --gpu-backend opengl <world.blend> -P models/dayone/bl/still.py --
           <set> <rig> <cam,cam,...|all> <out_prefix> [scale=0.5] [samples=16] [cInf=0]
  writes <out_prefix><cam>.png (e.g. video_1/tmp/world/k_night_kitchen.cam.png) and prints "STILL <cam> <seconds>".
  Hides every other set (like render_shot.py) and applies the rig's sun, sky, haze, ambient and practicals.
"""
import importlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bpy
from mathutils import Matrix, Vector

bl = importlib.import_module(os.path.basename(HERE))
look = importlib.import_module(bl.__name__ + ".look")
geometry = importlib.import_module(bl.__name__ + ".geometry")

argv = sys.argv[sys.argv.index('--') + 1:]
set_, rig, cams, prefix = argv[0], argv[1], argv[2], os.path.abspath(argv[3])
scale = float(argv[4]) if len(argv) > 4 else 0.5
samples = int(argv[5]) if len(argv) > 5 else 16
cinf = float(argv[6]) if len(argv) > 6 else 0.0

marks = json.load(open(os.path.join(os.path.dirname(HERE), "marks.json")))[set_]["marks"]
names = [k for k, m in marks.items() if m["kind"] == "cam"] if cams == "all" else cams.split(",")

look.setup(scale, samples)
look.apply_rig(rig)
for c in bpy.data.collections["sets"].children:
    c.hide_render = c.name != "set_" + set_
os.makedirs(os.path.dirname(prefix), exist_ok=True)


def three_cam(p, t):
    """three.js camera matrix (looks down -z, y up) at p looking at t"""
    p, t = Vector(p), Vector(t)
    f = (t - p).normalized()
    r = f.cross(Vector((0, 1, 0))).normalized()
    u = r.cross(f)
    M = Matrix(((r.x, u.x, -f.x, p.x), (r.y, u.y, -f.y, p.y), (r.z, u.z, -f.z, p.z), (0, 0, 0, 1)))
    return M


for n in names:
    m = marks[n]
    M = three_cam(m["p"], m["look"])
    focus = (Vector(m["look"]) - Vector(m["p"])).length
    look.set_camera(geometry.C @ M, m.get("fov", 50), focus, cinf)
    bpy.context.scene.render.filepath = prefix + n + ".png"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("STILL", n, round(time.time() - t, 2), flush=True)
