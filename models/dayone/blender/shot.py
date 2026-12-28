"""The Cycles worker of the shot renderer (runs inside Blender; render_jobs.py starts it, never by hand).

    blender -b world.blend --gpu-backend opengl -P shot.py -- <queue.json> [--deadline S] [--cpu] [--pause S]
                                                             [--standby --parent PID]
  --standby: load the world and set up, then wait until <queue.json> appears (render_jobs keeps one such worker
  loaded so a crashed chunk resumes at once); exits when PARENT is gone or after an hour.

queue.json = {"units": [{"key", "state", "pieces": [k, ...], "data": bool}, ...]}. For each unit it applies the state
(rig, practicals, walls hidden from the camera, dyn props, camera, DOF, camera motion blur) and renders:
  - data (first, for every unit that needs it): a 3x-resolution, 1-sample pass with a flat override material:
    view-axis depth (float16) + an index (6 = glass, 7 = mirror) -> <unit>/data.npz, plus <unit>/meta.json
    (camera, lights) for comp.py;
  - pieces: PIECE_SPP samples each with a sample offset (piece k covers samples k*PIECE_SPP .. (k+1)*PIECE_SPP-1), undenoised,
    Combined -> <unit>/pieces/c<k>.exr; pieces 0-3 also write the denoiser's albedo/normal passes.
Short pieces are the answer to this GPU's random CUDA faults (one every ~30-40 s of work): a fault loses one piece,
the launcher restarts a fresh Blender and the worker resumes from the files on disk. den.py merges and denoises.
A fresh process faults on ~58 % of its first pieces, one that did 8 pieces on ~3 %: so with --hold a worker is kept
alive across chunks: CHUNK_END, no GPU use, then <queue>.go (go on) or <queue>.stop (exit).
Exit codes: 0 = queue done or deadline reached, 3 = a GPU fault (restart me).
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from blender import rigs                       # noqa: E402
from blender.common import FRAME, b as tob     # noqa: E402
from jobs import PIECE_SPP, WORLD_STAMP, units_root   # noqa: E402
from rigdefs import rig_stamp                  # noqa: E402

DATA_SCALE = 3
AUX_PIECES = 4
IDX_GLASS, IDX_MIRROR = 6, 7
LG = bool(os.environ.get("SHOT_LG"))      # calibration only: light-group passes of pieces 0-1 -> <unit>/lg/

argv = sys.argv[sys.argv.index("--") + 1:]
QUEUE = Path(argv[0])
DEADLINE = float(argv[argv.index("--deadline") + 1]) if "--deadline" in argv else 1e9
CPU = "--cpu" in argv
PAUSE = float(argv[argv.index("--pause") + 1]) if "--pause" in argv else 0.0   # GPU rest between pieces
HOLD = "--hold" in argv            # at the deadline wait for the parent (it hands the GPU lock over) instead of exiting
STANDBY = "--standby" in argv      # load + set up, then wait for the queue file (render_jobs keeps one ready)
PARENT = int(argv[argv.index("--parent") + 1]) if "--parent" in argv else 0
T0 = time.time()
sc = bpy.context.scene
vl = sc.view_layers[0]
_missing = [im.name for im in bpy.data.images
            if im.source == 'FILE' and im.packed_file is None and not os.path.exists(bpy.path.abspath(im.filepath))]
if _missing:      # a texture Blender cannot find renders flat magenta: never render such a world
    print("MISSING_IMAGES", len(_missing), _missing[:8], flush=True)
    os._exit(4)


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ one-time setup
_passes = [None]


def passes(aux, data):
    """only the passes a render needs (fewer passes = less GPU work per sample)"""
    if _passes[0] == (aux, data):
        return
    for p in ("use_pass_normal", "use_pass_diffuse_color", "use_pass_glossy_color", "use_pass_transmission_color"):
        setattr(vl, p, aux)
    for p in ("use_pass_z", "use_pass_object_index") + (("use_pass_position",) if os.environ.get("SHOT_DATA_DEBUG") else ()):
        setattr(vl, p, data)
    _passes[0] = (aux, data)


def setup():
    rigs.setup(samples=PIECE_SPP, res_scale=1.0, denoise=False)
    # persistent data keeps the GPU scene between renders; on this CUDA setup the 2nd render of a process often
    # faults (Illegal address/instruction in shade_surface) -> SHOT_PERSIST=0 rebuilds the device scene every render
    sc.render.use_persistent_data = os.environ.get("SHOT_PERSIST", "1") != "0"
    log("PERSIST", sc.render.use_persistent_data)
    cy = sc.cycles
    cy.use_adaptive_sampling = False
    cy.seed = 0
    if CPU:
        cy.device = 'CPU'
    passes(aux=True, data=True)
    for o in bpy.data.objects:
        o["_vis_cam"] = bool(o.visible_camera)
        o["_hide_r"] = bool(o.hide_render)
        if o.type == 'MESH':
            k = o.get("kind")
            ms = [m for m in o.data.materials if m]
            if k == "glass" or any(m.get("kind") == "glass" for m in ms):
                o.pass_index = IDX_GLASS
            elif k == "mirror" or any(m.get("kind") == "mirror" for m in ms):
                o.pass_index = IDX_MIRROR
            else:
                o.pass_index = 0
        if o.get("kind") == "dyn":
            o["_rest_loc"] = list(o.location); o["_rest_rot"] = list(o.rotation_euler)
    lgs = []
    if LG:                     # calibration: one light group per practical (+ sun, world); the rest = ambient + glows
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.name.startswith("L_") and "power" in o:
                nm = "".join(ch if ch.isalnum() else "_" for ch in o.get("light", o.name[2:])); o.lightgroup = nm
                if nm not in lgs:
                    lgs.append(nm)
        bpy.data.objects["SUN"].lightgroup = "sun"; sc.world.lightgroup = "world"
        lgs += ["sun", "world"]
        for nm in lgs:
            vl.lightgroups.add(name=nm)
    # compositor: Combined straight out (linear), aux passes and data passes through File Output nodes
    ng = bpy.data.node_groups.new("SHOTC", 'CompositorNodeTree')
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    out = ng.nodes.new('NodeGroupOutput')
    ng.links.new(rl.outputs['Image'], out.inputs[0])

    def fo(name, items, mode='RGB', codec='ZIP'):
        n = ng.nodes.new('CompositorNodeOutputFile'); n.name = name
        n.format.media_type = 'IMAGE'; n.format.file_format = 'OPEN_EXR'; n.format.color_depth = '32'
        n.format.exr_codec = codec; n.format.color_mode = mode
        for nm, st in items:
            src = rl.outputs.get(nm) or rl.outputs.get("Combined_" + nm)
            if src is None:
                log(f"NO_PASS {nm}: {[o.name for o in rl.outputs]}"); continue
            n.file_output_items.new(st, nm)
            ng.links.new(src, n.inputs[nm])
        return n
    fo("AUX", (("Normal", 'VECTOR'), ("Diffuse Color", 'RGBA'), ("Glossy Color", 'RGBA'), ("Transmission Color", 'RGBA')))
    dbg = os.environ.get("SHOT_DATA_DEBUG")
    fo("DATA", (("Depth", 'FLOAT'), ("Alpha", 'FLOAT'), ("Object Index", 'FLOAT')) + ((("Position", 'VECTOR'),) if dbg else ()),
       mode='BW', codec='NONE')
    if LG:
        fo("LG", [(nm, 'RGBA') for nm in lgs]).mute = True
    sc.render.use_compositing = True
    s = sc.render.image_settings
    s.media_type = 'IMAGE'; s.file_format = 'OPEN_EXR'; s.color_depth = '16'; s.exr_codec = 'ZIP'; s.color_mode = 'RGBA'
    flat = bpy.data.materials.new("DATA_FLAT"); flat.use_nodes = True
    nt = flat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.0
    mo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], mo.inputs['Surface'])
    return ng


def mode(kind):
    """'pieces' or 'data' render settings"""
    ng = sc.compositing_node_group
    cy = sc.cycles
    if kind == "data":
        passes(aux=False, data=True)
        vl.material_override = bpy.data.materials["DATA_FLAT"]
        cy.samples = 1; cy.sample_offset = 0
        sc.render.resolution_percentage = 100 * DATA_SCALE
        sc.render.filter_size = 0.01
        sc.render.film_transparent = True
        sc.render.use_motion_blur = False
        bpy.data.objects["CAM"].data.dof.use_dof = False
        ng.nodes["AUX"].mute = True; ng.nodes["DATA"].mute = False
        cy.max_bounces = 0
    else:
        vl.material_override = None
        cy.samples = PIECE_SPP
        sc.render.resolution_percentage = 100
        sc.render.filter_size = 1.2
        sc.render.film_transparent = False
        ng.nodes["DATA"].mute = True
        cy.max_bounces = 8


# ------------------------------------------------------------------ state
_wall_objs = {}


def wall_objects(name, set_):
    """everything that belongs to a wall: its tagged pieces + dressing hung within 0.15 m of its inner face"""
    if name in _wall_objs:
        return _wall_objs[name]
    L = json.loads((HERE / "layout.json").read_text())
    w = next((w for w in L["walls"] if w["name"] == name), None)
    obs = [o for o in bpy.data.objects if o.get("wall") == name]
    if w is not None:
        bx = w["box"]; side = name.rsplit("_", 1)[-1]
        lo = Vector(tob((bx[0], bx[1], bx[5]))); hi = Vector(tob((bx[3], bx[4], bx[2])))
        lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi))
        grow = {"n": (0, -0.15, 0), "s": (0, 0.15, 0), "w": (0.15, 0, 0), "e": (-0.15, 0, 0)}.get(side, (0, 0, 0))
        # three: n wall at -z (Blender +y side of the room is north) -> inward is three +z = Blender -y
        g = Vector(grow)
        lo2 = Vector((min(lo.x, lo.x + g.x), min(lo.y, lo.y + g.y), lo.z - 0.01))
        hi2 = Vector((max(hi.x, hi.x + g.x), max(hi.y, hi.y + g.y), hi.z + 0.01))
        for o in bpy.data.objects:
            if o.type != 'MESH' or o in obs or o.get("kind") in ("dyn", "floor", "ceiling", "wall"):
                continue
            if any(p.get("kind") == "dyn" for p in _parents(o)):
                continue
            cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if all(lo2.x - 1e-3 <= c.x <= hi2.x + 1e-3 and lo2.y - 1e-3 <= c.y <= hi2.y + 1e-3 and lo2.z <= c.z <= hi2.z for c in cs):
                obs.append(o)
    _wall_objs[name] = obs
    return obs


def _parents(o):
    p = o.parent
    while p is not None:
        yield p
        p = p.parent


def apply_state(st):
    # the unit's key was made from the world file + rig numbers the parent saw: never render it with others
    # (an edit of rigdefs.py or a rebuilt world.blend during a run would mix looks inside one plate)
    if st.get("rigv") and st["rigv"] != rig_stamp(st["rig"]) or st.get("world") not in (None, WORLD_STAMP):
        log("STALE_STATE rig/world changed since the plan: restart render_jobs")
        sys.stdout.flush(); os._exit(5)
    # only the set being shot is rendered (less to sync after a restart)
    for nm in ("home", "diner"):
        c = bpy.data.collections.get("set_" + nm)
        if c is not None and c.hide_render != (nm != st["set"]):
            c.hide_render = nm != st["set"]
    # rig + practicals (job lights override the rig's rest levels)
    rigs.apply_rig(st["rig"], dict(st.get("lights", {})))
    # walls: camera-invisible (they still cast light and shadow)
    for o in bpy.data.objects:
        if "_vis_cam" in o and o.visible_camera != o["_vis_cam"]:
            o.visible_camera = o["_vis_cam"]
    for wn in st.get("walls", []):
        for o in wall_objects(wn, st["set"]):
            o.visible_camera = False
    # dyn props: back to rest, then the job's values
    props = st.get("props", {})
    for o in bpy.data.objects:
        if o.get("kind") != "dyn":
            continue
        o.location = o["_rest_loc"]; o.rotation_euler = o["_rest_rot"]
        s = props.get(o["dyn"], {})
        vis = not s.get("hidden", bool(o.get("rest_hidden", False)))
        for x in [o] + list(o.children_recursive):
            if x.type == 'LIGHT':
                continue
            x.hide_render = (not vis) or bool(x.get("_hide_r", False)) and x is not o
        if "rot" in s:
            ax = {"x": 0, "y": 2, "z": 1}[o.get("axis", "y")]
            sgn = (-1.0 if o.get("axis", "y") == "z" else 1.0) * float(o.get("open_sign", 1.0))
            r = list(o["_rest_rot"]); r[ax] += math.radians(s["rot"]) * sgn
            o.rotation_euler = r
        if "lift" in s:
            l = list(o["_rest_loc"]); l[2] += s["lift"]; o.location = l
        if "p" in s or "yaw" in s:
            M = o.matrix_world.copy()
            loc = Vector(tob(s["p"])) if "p" in s else M.translation
            rot = M.to_euler()
            if "yaw" in s:
                rot.z = math.radians(s["yaw"])
            o.matrix_world = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    # camera
    cam = st["cam"]; dof = st.get("dof") or {}
    co = bpy.data.objects["CAM"]
    if co.animation_data:
        co.animation_data_clear(); co.data.animation_data_clear()
    if st.get("mb"):
        for fr, c in ((0, st["mb"][0]), (2, st["mb"][1]), (1, cam)):
            rigs.look_at(c["p"], c["look"], c["fov"], roll=c.get("roll", 0.0))
            co.keyframe_insert("location", frame=fr); co.keyframe_insert("rotation_quaternion", frame=fr)
            co.data.keyframe_insert("lens", frame=fr)
        sc.frame_set(1)
        sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.2
    else:
        sc.frame_set(1)
        sc.render.use_motion_blur = False
    rigs.look_at(cam["p"], cam["look"], cam["fov"], dof.get("focus"), dof.get("fstop"), roll=cam.get("roll", 0.0))
    if st.get("mb"):
        co.keyframe_insert("location", frame=1); co.keyframe_insert("rotation_quaternion", frame=1)
    bpy.context.view_layer.update()          # matrix_world is stale until the depsgraph updates


def write_meta(udir, st):
    co = bpy.data.objects["CAM"]
    M = co.matrix_world
    lights = []
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith("L_") and "power" in o:
            lights.append({"name": o.get("light", o.name[2:]), "obj": o.name, "pos": list(o.matrix_world.translation),
                           "color": list(o.data.color), "power": float(o["power"]), "rest": float(o.get("on_" + st["rig"], 0.0))})
    meta = {"key": udir.name, "state": st, "w": FRAME["w"], "h": FRAME["h"], "data_scale": DATA_SCALE,
            "cam": {"loc": list(M.translation), "right": list(M.col[0][:3]), "up": list(M.col[1][:3]),
                    "back": list(M.col[2][:3]), "lens": co.data.lens, "sensor_h": co.data.sensor_height,
                    "fov": st["cam"]["fov"]},
            "dof": st.get("dof"), "lights": lights}
    tmp = udir / "meta.json.part"
    tmp.write_text(json.dumps(meta, indent=1)); os.replace(tmp, udir / "meta.json")


def render_data(udir):
    d = udir / "_data"; d.mkdir(parents=True, exist_ok=True)
    ng = sc.compositing_node_group
    ng.nodes["DATA"].directory = str(d) + os.sep; ng.nodes["DATA"].file_name = "d_"
    t = time.time()
    log(f"START_DATA {udir.name}")
    bpy.ops.render.render(write_still=False)
    Zp = oiio.ImageBuf(str(d / "d_Depth.exr")).get_pixels(oiio.FLOAT)[..., 0]
    A = oiio.ImageBuf(str(d / "d_Alpha.exr")).get_pixels(oiio.FLOAT)[..., 0]
    I = oiio.ImageBuf(str(d / "d_Object Index.exr")).get_pixels(oiio.FLOAT)[..., 0]
    if os.environ.get("SHOT_DATA_DEBUG"):
        P = oiio.ImageBuf(str(d / "d_Position.exr")).get_pixels(oiio.FLOAT)[..., :3]
        co = bpy.data.objects["CAM"]
        C = np.array(co.matrix_world.translation); fwd = -np.array(co.matrix_world.col[2][:3])
        zz = (P - C) @ fwd
        m = A > 0.5
        dd = np.abs(zz - Zp)[m]
        log(f"DATA_DEBUG depth vs position-derived: mean {dd.mean():.5f} p99 {np.percentile(dd, 99):.5f} max {dd.max():.4f}")
    z = np.where(A > 0.5, Zp, 65000.0)
    z = np.clip(z, 0.0, 65000.0).astype(np.float16)
    idx = np.where(A > 0.5, np.rint(I), 0).astype(np.uint8)
    np.savez(str(udir / "data.part.npz"), z=z, idx=idx)
    os.replace(udir / "data.part.npz", udir / "data.npz")
    for f in d.iterdir():
        f.unlink()
    d.rmdir()
    log(f"DONE_DATA {udir.name} {time.time() - t:.1f}s")


def render_piece(udir, k, seed=0):
    pd = udir / "pieces"; pd.mkdir(parents=True, exist_ok=True)
    ng = sc.compositing_node_group
    aux = ng.nodes["AUX"]
    aux.mute = k >= AUX_PIECES
    passes(aux=k < AUX_PIECES, data=False)
    aux.directory = str(pd) + os.sep; aux.file_name = f"a{k:03d}_"
    if LG:
        lg = ng.nodes["LG"]; lg.mute = k >= 2
        (udir / "lg").mkdir(exist_ok=True); lg.directory = str(udir / "lg") + os.sep; lg.file_name = f"p{k}_"
    sc.cycles.sample_offset = k * PIECE_SPP
    sc.cycles.seed = seed          # a piece that faulted is retried with other random paths (the faults are path-bound)
    if _dbg.get("bounces0"):
        sc.cycles.max_bounces = 0
    if _dbg.get("noaux"):
        aux.mute = True; passes(aux=False, data=False)
    log(f"START_PIECE {udir.name} {k} seed={seed}")
    part = pd / f"c{k:03d}.part.exr"
    sc.render.filepath = str(part)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    a = oiio.ImageBuf(str(part)).get_pixels(oiio.FLOAT)[::7, ::7, :3]
    m = float(np.mean(a))
    if not np.isfinite(m) or m > 50.0 or float(np.max(a)) <= 0.0:
        part.unlink()
        log(f"BAD_PIECE {udir.name} {k} mean={m}")
        sys.exit(3)
    os.replace(part, pd / f"c{k:03d}.exr")
    log(f"DONE_PIECE {udir.name} {k} {time.time() - t:.1f}s mean={m:.4f}")
    if PAUSE > 0 and not CPU:
        time.sleep(PAUSE)


def _alive(pid):
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return bool(ok) and code.value == 259


def wait_for_queue():
    """standby: the world is loaded and set up; wait (no GPU use) until the parent drops the queue file in place"""
    global T0
    log("STANDBY_READY")
    t = time.time()
    while not QUEUE.exists():
        if time.time() - t > 3600 or (PARENT and os.name == "nt" and not _alive(PARENT)):
            log("STANDBY_EXIT"); return False
        time.sleep(0.1)
    T0 = time.time()           # the chunk deadline counts from activation
    log("STANDBY_GO")
    return True


_dbg = {}


def debug_mats(spec):
    """GPU-fault hunting only (env SHOT_DEBUG_MATS, comma list): replace material classes with a grey diffuse or
    drop lights. mirror | glass | metal | glow | toon | all | lights | sun | world"""
    parts = set(spec.split(","))
    grey = bpy.data.materials.new("DBG_GREY"); grey.use_nodes = True
    def has(m, idn):
        return m.node_tree is not None and any(n.bl_idname == idn for n in m.node_tree.nodes)
    def metal(m):
        return m.node_tree is not None and any(n.bl_idname == 'ShaderNodeBsdfPrincipled' and
                                               n.inputs['Metallic'].default_value >= 0.5 for n in m.node_tree.nodes)
    def toon(m):
        return m.node_tree is not None and any(n.bl_idname == 'ShaderNodeGroup' for n in m.node_tree.nodes)
    n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(o.data.materials):
            if m is None:
                continue
            hit = ("all" in parts or ("mirror" in parts and m.get("kind") == "mirror")
                   or ("glass" in parts and (m.get("kind") == "glass" or has(m, 'ShaderNodeBsdfTransparent')))
                   or ("metal" in parts and metal(m)) or ("glow" in parts and has(m, 'ShaderNodeEmission') and not toon(m))
                   or ("toon" in parts and toon(m)))
            if hit:
                o.data.materials[i] = grey; n += 1
    if "nohull" in parts:      # the camera-only ink shells
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.visible_camera and not (o.visible_diffuse or o.visible_glossy or o.visible_shadow):
                o.hide_render = True; o["_hide_r"] = True
    if "camamb" in parts:      # the toon ambient floor back to camera rays only (drop the glossy-ray branch)
        for g in bpy.data.node_groups:
            for l in list(g.links):
                if l.from_node.bl_idname == 'ShaderNodeLightPath' and l.from_socket.name == 'Is Glossy Ray':
                    sock = l.to_socket
                    g.links.remove(l); sock.default_value = 0.0; n += 1
    if "noemis" in parts:      # the toon ambient floor never light-sampled (not a mesh light in the light tree)
        for m in bpy.data.materials:
            if toon(m) and m.cycles.emission_sampling != 'NONE':
                m.cycles.emission_sampling = 'NONE'; n += 1
    if "nocatch" in parts:
        for o in bpy.data.objects:
            o.is_shadow_catcher = False
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and ("lights" in parts and o.name.startswith("L_") or "sun" in parts and o.data.type == 'SUN'):
            o.hide_render = True; o["_dbg_off"] = True
    if "world" in parts and sc.world is not None:
        sc.world.use_nodes = False
    for x in parts:            # cy.<attr>=<v> / r.<attr>=<v>: Cycles / render settings (bvh, tiles...)
        if x.startswith(("cy.", "r.")) and "=" in x:
            a, v = x.split("=", 1)
            tgt = sc.cycles if a.startswith("cy.") else sc.render
            cur = getattr(tgt, a.split(".", 1)[1])
            v = (v in ("1", "True", "true")) if isinstance(cur, bool) else type(cur)(v)
            setattr(tgt, a.split(".", 1)[1], v)
            log("DEBUG_SET", a, v)
    _dbg["bounces0"] = "bounces0" in parts
    _dbg["noaux"] = "noaux" in parts
    log("DEBUG_MATS", spec, n, "slots replaced")


def chunk_over():
    """past the chunk deadline -> True = exit; with --hold: idle until the parent has the GPU lock again"""
    global T0
    if time.time() - T0 <= DEADLINE:
        return False
    if not HOLD:
        log("DEADLINE"); return True
    go, stop = QUEUE.with_suffix(".go"), QUEUE.with_suffix(".stop")
    log("CHUNK_END")
    t = time.time()
    while not go.exists():
        if stop.exists() or time.time() - t > 600 or (PARENT and os.name == "nt" and not _alive(PARENT)):
            stop.unlink(missing_ok=True); log("DEADLINE"); return True
        time.sleep(0.1)
    go.unlink()
    T0 = time.time(); log("CHUNK_GO")
    return False


def warm_up():
    """ramp the GPU up with small throwaway renders of the current view (env SHOT_WARM = percentages, e.g. 10,25,50)"""
    spec = os.environ.get("SHOT_WARM", "")
    if CPU or not spec:
        return
    ng = sc.compositing_node_group
    ng.nodes["AUX"].mute = True
    passes(aux=True, data=False)
    full = sc.render.resolution_percentage
    t = time.time()
    for x in spec.split(","):
        sc.render.resolution_percentage = max(1, int(full * int(x) / 100))
        log("WARM", x); bpy.ops.render.render(write_still=False)
    sc.render.resolution_percentage = full
    log(f"WARM_DONE {time.time() - t:.1f}s")


def main():
    setup()
    if os.environ.get("SHOT_DEBUG_MATS"):
        debug_mats(os.environ["SHOT_DEBUG_MATS"])
    if STANDBY and not wait_for_queue():
        return 0
    q = json.loads(QUEUE.read_text())
    root = units_root()
    work = q["units"]
    warmed = False
    try:
        for phase in ("data", "pieces"):
            todo = [u for u in work if (u["data"] if phase == "data" else u["pieces"])]
            if not todo:
                continue
            mode(phase)
            for u in todo:
                udir = root / u["key"]; udir.mkdir(parents=True, exist_ok=True)
                apply_state(u["state"])
                if phase == "data":
                    mode("data")
                    if chunk_over():
                        return 0
                    write_meta(udir, u["state"])
                    render_data(udir)
                else:
                    if not (udir / "meta.json").exists():
                        write_meta(udir, u["state"])
                    if not warmed:
                        warm_up(); warmed = True
                    for k in u["pieces"]:
                        if (udir / "pieces" / f"c{k:03d}.exr").exists():
                            continue
                        if not CPU and (udir / "pieces" / f"c{k:03d}.claim").exists():
                            continue          # the CPU worker is rendering this piece

                        if chunk_over():
                            return 0
                        render_piece(udir, k, int(u.get("seeds", {}).get(str(k), 0)))
    except RuntimeError as ex:
        log("GPU_FAULT", str(ex).splitlines()[0][:200])
        return 3
    log("QUEUE_DONE")
    return 0


rc = main()
sys.stdout.flush()
os._exit(rc)
