"""Marks, ground and layout for the lead (contracts §3), written from the built world.blend:

    py models/dayone/blender/marks.py            (runs Blender headless on world.blend, CPU only)

Writes, in models/dayone/blender/:
  marks.json   {set: {rooms, marks, spots, dyns}}: every stand / sit / lie mark (dress modules' MARKS), every camera
               (cams.py; target-aimed inserts resolved here) with its geometry check, the rest spot of every dyn
               and its motion (axis, open_sign, open_max, rest_hidden)
  ground.json  {"tiles": [...]}: per walkable object a 0.1 m grid of top heights (row-major nz x nx, null = no hit)
  layout.json  room boxes, wall slabs (names for walls_hidden), doors and openings, occluder boxes per prop group
  cam_check.txt  one line per camera: OK / WARN with the reason
Cameras are checked by ray casts against the dressed geometry: inside a mesh, a near-plane obstruction (anything
closer than 0.3 m over the frame), and a blocked view of the look target. Hidden walls (walls_hidden), glass, ink,
rest-hidden dyns and the cards are see-through to the check, as they are to the renderer.
"""
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

try:
    import bpy  # noqa
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def launcher():
    from blender.common import BLENDER, BLEND, ROOT, TMP
    TMP.mkdir(parents=True, exist_ok=True)
    log = TMP / "marks.log"
    blend = sys.argv[sys.argv.index("--blend") + 1] if "--blend" in sys.argv else str(BLEND)
    cmd = [BLENDER, "-b", blend, "--factory-startup", "--gpu-backend", "opengl", "-P", str(HERE / "marks.py")]
    t0 = time.time()
    with open(log, "w", encoding="utf8") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=str(ROOT))
    txt = log.read_text(encoding="utf8", errors="replace")
    for ln in txt.splitlines():
        if ln.startswith(("MARKS", "WARN", "Traceback", "Error")) or "Error" in ln:
            print(ln)
    print(f"blender exit {r.returncode}, {time.time() - t0:.0f} s, log {log}")


# ------------------------------------------------------------------------------------------------ in Blender
def three(v):
    return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]


def blv(p):
    from mathutils import Vector
    return Vector((p[0], -p[2], p[1]))


def see_through(ob, walls_hidden):
    if ob is None:
        return False
    if ob.hide_render or ob.name.endswith("_ink") or ob.get("kind") in ("ink", "card"):
        return True
    if walls_hidden and ob.get("wall") in walls_hidden:
        return True
    ms = [m for m in getattr(ob.data, "materials", []) if m]
    if ms and all(m.get("kind") == "glass" or m.name.startswith(("glass", "car_glass")) for m in ms):
        return True
    return False


def cast(sc, dg, o, d, walls_hidden, maxd=100.0):
    """first hit along a ray that is not see-through: (dist, object, normal) or (None, None, None)"""
    from mathutils import Vector
    travelled = 0.0
    p = o.copy()
    for _ in range(24):
        hit, loc, nor, _i, ob, _m = sc.ray_cast(dg, p, d, distance=maxd - travelled)
        if not hit:
            return None, None, None
        step = (loc - p).length
        travelled += step
        if see_through(ob, walls_hidden):
            p = loc + d * 1e-3
            travelled += 1e-3
            continue
        return travelled, ob, nor
    return None, None, None


def resolve_cam(name, c):
    """a target-aimed insert -> p / look from the target object's world bounding-box centre"""
    from mathutils import Vector
    if "target" not in c:
        return dict(c)
    ob = bpy.data.objects.get(c["target"])
    if ob is None:
        return None
    pts = []
    for o in [ob] + list(ob.children_recursive):
        if o.type == 'MESH' and not o.name.endswith("_ink"):
            pts += [o.matrix_world @ Vector(cc) for cc in o.bound_box]
    if not pts:
        pts = [ob.matrix_world.translation]
    ctr = sum(pts, Vector()) / len(pts)
    t = three(ctr)
    el, az = math.radians(c["elev"]), math.radians(c["az"])
    d = c["dist"]
    p = [t[0] + d * math.cos(el) * math.sin(az), t[1] + d * math.sin(el), t[2] + d * math.cos(el) * math.cos(az)]
    out = {k: v for k, v in c.items() if k not in ("target", "dist", "elev", "az")}
    out.update(p=[round(x, 4) for x in p], look=t, target=c["target"])
    return out


def check_cam(sc, dg, c):
    from mathutils import Vector
    wh = c.get("walls_hidden", [])
    o = blv(c["p"])
    look = blv(c["look"])
    fwd = (look - o).normalized()
    issues = []
    # inside a mesh: most axis rays hit a back face first
    inside = 0
    for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
        dist, ob, nor = cast(sc, dg, o, d, wh, 50.0)
        if ob is not None and nor.dot(d) > 0 and dist < 3.0:
            inside += 1
    if inside >= 4:
        issues.append("camera inside a mesh")
    # near obstruction over the frame (7 x 5 rays across a 16:9 frustum)
    vf = math.radians(c["fov"])
    hf = 2 * math.atan(math.tan(vf / 2) * 16 / 9)
    up = Vector((0, 0, 1))
    right = fwd.cross(up).normalized()
    upv = right.cross(fwd).normalized()
    near, near_ob = 1e9, None
    blocked = 0
    for j in range(5):
        for i in range(7):
            u = (i / 6 - 0.5) * 2 * math.tan(hf / 2)
            v = (j / 4 - 0.5) * 2 * math.tan(vf / 2)
            d = (fwd + right * u + upv * v).normalized()
            dist, ob, _n = cast(sc, dg, o, d, wh, 50.0)
            if dist is not None and dist < near:
                near, near_ob = dist, ob
            if dist is not None and dist < 0.3:
                blocked += 1
    if blocked:
        issues.append(f"{blocked}/35 frame rays blocked within 0.3 m (nearest {near:.2f} m: {near_ob.name})")
    # the look target itself
    L = (look - o).length
    dist, ob, _n = cast(sc, dg, o, fwd, wh, L + 5)
    if dist is not None and dist < L * 0.8 and dist < L - 0.6:      # an object at the look point is the subject
        issues.append(f"view to the look point blocked at {dist:.2f} of {L:.2f} m by {ob.name}")
    return issues, round(near if near < 1e8 else -1, 3)


def ground_tiles(step=0.1):
    from mathutils import Vector
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    tiles = []
    for ob in [o for o in bpy.data.objects if o.get("walkable") and o.type == 'MESH']:
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
        x0, x1 = min(xs), max(xs); z0, z1 = -max(ys), -min(ys)
        if (x1 - x0) * (z1 - z0) > 1500:            # the far ground planes: clip to 60 x 60 m around the sets
            cx = 200.0 if x0 > 100 else 9.0
            x0, x1 = max(x0, cx - 30), min(x1, cx + 30)
            z0, z1 = max(z0, -30), min(z1, 30)
        nx = int(np.ceil((x1 - x0) / step - 1e-9)) + 1
        nz = int(np.ceil((z1 - z0) / step - 1e-9)) + 1
        e = min(0.001, (x1 - x0) / 4, (z1 - z0) / 4)
        top = max(zs) + 1.0
        h = np.full((nz, nx), np.nan)
        ev = ob.evaluated_get(dg); mw = ob.matrix_world; mi = mw.inverted()
        d = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
        for j in range(nz):
            for i in range(nx):
                x = min(max(x0 + i * step, x0 + e), x1 - e)
                z = min(max(z0 + j * step, z0 + e), z1 - e)
                hit, loc, _n, _i = ev.ray_cast(mi @ Vector((x, -z, top)), d)
                if hit:
                    h[j, i] = (mw @ loc).z
        tiles.append(dict(name=ob.name, x0=round(x0, 4), z0=round(z0, 4), step=step, nx=nx, nz=nz,
                          h=[None if np.isnan(v) else round(float(v), 4) for v in h.ravel()]))
    return tiles


def ground_at(tiles, x, z):
    best = None
    for t in tiles:
        i = int(round((x - t["x0"]) / t["step"])); j = int(round((z - t["z0"]) / t["step"]))
        if 0 <= i < t["nx"] and 0 <= j < t["nz"]:
            v = t["h"][j * t["nx"] + i]
            if v is not None and (best is None or v > best):
                best = v
    return best


def aabb(obs):
    from mathutils import Vector
    pts = []
    for o in obs:
        if o.type == 'MESH' and not o.name.endswith("_ink") and not o.hide_render:
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts:
        return None
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return [round(min(xs), 3), round(min(zs), 3), round(-max(ys), 3), round(max(xs), 3), round(max(zs), 3), round(-min(ys), 3)]


def main_blender():
    import importlib
    from blender import plan as P
    from blender.cams import CAMS
    from blender.common import ROOT
    out_dir = HERE
    sc = bpy.context.scene
    for o in bpy.data.objects:          # the rest state: rest-hidden dyns hidden (see-through to the checks)
        if o.get("rest_hidden"):
            for x in [o] + list(o.children_recursive):
                x.hide_render = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    marks = {}
    for modname in ("dress_home", "dress_kitchen", "dress_rooms", "dress_garage", "diner"):
        try:
            mod = importlib.import_module("blender." + modname)
        except ModuleNotFoundError:
            continue
        marks.update(getattr(mod, "MARKS", {}))
    print("MARKS", len(marks), "marks,", len(CAMS), "cams", flush=True)
    t0 = time.time()
    tiles = ground_tiles(0.1)
    print("MARKS ground", len(tiles), "tiles", f"{time.time() - t0:.0f}s", flush=True)
    out = {}
    for st in P.ROOMS:
        rooms = dict(P.ROOMS[st]); rooms.update(P.OUTDOOR.get(st, {}))
        out[st] = dict(rooms=rooms, marks={}, spots={}, dyns={})
    for nm, m in marks.items():
        room = nm.split(".")[0]
        st = P.set_of(room)
        if st is None:
            print("WARN mark in an unknown room:", nm)
            continue
        d = dict(m)
        p = list(d["p"])
        if d.get("kind") == "stand":
            g = ground_at(tiles, p[0], p[2])
            if g is not None:
                p[1] = round(g, 4)
            else:
                print("WARN no ground under", nm)
        d["p"] = p
        out[st]["marks"][nm] = d
    lines = []
    for nm, c in CAMS.items():
        room = nm.split(".")[0]
        st = P.set_of(room)
        rc = resolve_cam(nm, c)
        if rc is None:
            lines.append(f"WARN {nm}: target {c.get('target')} not found")
            continue
        # cameras that need a dyn pose for the check (hoods open, closet open, tarp off) are checked in that pose
        saved = []
        for dn in set(rc.get("hide", [])) | set(rc.get("show", [])) | set(rc.get("dyn", {})):
            ob = bpy.data.objects.get("dyn_" + dn)
            if ob is None:
                continue
            saved.append((ob, [x.hide_render for x in [ob] + list(ob.children_recursive)], tuple(ob.rotation_euler)))
            if dn in rc.get("hide", []):
                for x in [ob] + list(ob.children_recursive):
                    x.hide_render = True
            if dn in rc.get("show", []):
                for x in [ob] + list(ob.children_recursive):
                    x.hide_render = False
            if dn in rc.get("dyn", {}):
                ax = {"x": 0, "y": 2, "z": 1}[ob.get("axis", "y")]
                sgn = (-1.0 if ob.get("axis", "y") == "z" else 1.0) * float(ob.get("open_sign", 1.0))
                ob.rotation_euler[ax] += math.radians(rc["dyn"][dn]) * sgn
        if saved:
            bpy.context.view_layer.update()
        dgc = bpy.context.evaluated_depsgraph_get()
        issues, near = check_cam(sc, dgc, rc)
        for ob, hid, rot in saved:
            for x, h in zip([ob] + list(ob.children_recursive), hid):
                x.hide_render = h
            ob.rotation_euler = rot
        if saved:
            bpy.context.view_layer.update()
        rc["kind"] = "cam"
        rc["check"] = "OK" if not issues else "; ".join(issues)
        rc["near_m"] = near
        out[st]["marks"][nm] = rc
        lines.append(("OK   " if not issues else "WARN ") + f"{nm}: " + ("near %.2f m" % near if not issues else rc["check"]))
    # dyn spots and motion
    for o in bpy.data.objects:
        if o.get("kind") != "dyn":
            continue
        room = o.get("room") or ""
        st = P.set_of(room) or ("diner" if o.matrix_world.translation.x > 100 else "home")
        dn = o["dyn"]
        out[st]["spots"][dn] = three(o.matrix_world.translation)
        info = dict(room=room, rest_hidden=bool(o.get("rest_hidden", False)))
        for k in ("axis", "open_sign", "open_max", "open"):
            if k in o:
                info[k] = o[k] if not hasattr(o[k], "to_list") else o[k].to_list()
        info["parent"] = o.parent["dyn"] if o.parent is not None and o.parent.get("kind") == "dyn" else None
        out[st]["dyns"][dn] = info
        if dn == "garage_door":
            info["motion"] = "lift"          # job key "lift" = metres up (open_max)
        elif "open_max" in o:
            info["motion"] = "rot"           # job key "rot" = opening degrees (x open_sign about axis)
        else:
            info["motion"] = "prop"          # job keys "p" / "yaw" / "hidden"
    # lights (job "lights" names): logical name -> rest level per rig
    from blender.rigs import RIGS as _RIGS
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith("L_") and "power" in o:
            st = "diner" if o.matrix_world.translation.x > 100 else "home"
            nm = o.get("light", o.name[2:])
            out[st].setdefault("lights", {})[nm] = {r: float(o.get("on_" + r, 0.0)) for r in _RIGS}
    json.dump(out, open(out_dir / "marks.json", "w"), indent=1)
    json.dump({"tiles": tiles}, open(out_dir / "ground.json", "w"))
    (out_dir / "cam_check.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    for ln in lines:
        if ln.startswith("WARN"):
            print(ln, flush=True)
    # layout: rooms, walls, openings, doors, occluders (one box per top-level prop group of the dress collections)
    lay = dict(H=P.H, ceil=P.CEIL, rooms={st: dict(P.ROOMS[st], **P.OUTDOOR.get(st, {})) for st in P.ROOMS}, walls=[], openings=P.OPENINGS,
               doors=[], occluders=[])
    for o in bpy.data.objects:
        if o.get("kind") == "wall" and o.type == 'MESH' and o.name == o.get("wall"):
            lay["walls"].append(dict(name=o.name, room=o.get("room"), box=aabb([o])))
        if o.get("kind") == "dyn" and ("open_max" in o):
            lay["doors"].append(dict(name=o["dyn"], room=o.get("room"), pivot=three(o.matrix_world.translation),
                                     axis=o.get("axis", "y"), open_sign=o.get("open_sign", 1.0), open_max=o["open_max"]))
    for c in bpy.data.collections:
        if ".dress" not in c.name:
            continue
        for o in c.objects:
            if o.parent is None and o.type == 'EMPTY':
                bb = aabb(list(o.children_recursive))
                if bb and (bb[3] - bb[0]) * (bb[4] - bb[1]) * (bb[5] - bb[2]) > 0.02:
                    lay["occluders"].append(dict(name=o.name, room=o.get("room"), dyn=o.get("dyn"), box=bb))
    json.dump(lay, open(out_dir / "layout.json", "w"), indent=1)
    nw = sum(1 for ln in lines if ln.startswith("WARN"))
    print(f"MARKS wrote marks.json ({sum(len(v['marks']) for v in out.values())} marks), ground.json, layout.json; {nw} camera warnings", flush=True)


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]) and not IN_BLENDER:
        print(__doc__)
        sys.exit(0)
    if IN_BLENDER:
        main_blender()
    else:
        launcher()
