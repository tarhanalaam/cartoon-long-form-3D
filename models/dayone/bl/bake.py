"""Bake a set's lighting for one rig into textures (Cycles), and export the set as a GLB for the three.js path.

usage: blender -b <world.blend> --gpu-backend opengl -P models/dayone/bl/bake.py --
           <set> <rig> <out.glb> [rooms=all|kitchen,hallway] [tex=4096] [samples=256] [outside_tex=1024]

What gets baked ("full bake": paint x light + the toon ambient floor + emission, no specular, linear radiance):
  - every static and dyn mesh of the chosen rooms -> one atlas (lightmap UV "LM", lightmap_pack), <tex> px;
  - pieces outside the house (room "out")         -> a second atlas, <outside_tex> px;
  - every sign quad (calendar, notice)             -> its own image on its 0..1 UV at the sign PNG's size (readable);
  - NOT baked: ink (constant colour), glows (exported as emissive, HDR in three.js), glass (dark, see-through).
Images store HEADROOM x less light (values up to HEADROOM survive 8 bits; three.js multiplies back): sRGB JPEG.
Props (dyn_) are baked but cast no shadow in the bake: a hidden prop must not leave its shadow behind.
Writes <out.glb> + <out>.json (contracts.md section 5) + the atlas images next to it. Prints BAKE_TIME per atlas.
"""
import importlib
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bpy
import numpy as np

bl = importlib.import_module(os.path.basename(HERE))
look = importlib.import_module(bl.__name__ + ".look")
MT = importlib.import_module(bl.__name__ + ".materials")
LY = importlib.import_module(bl.__name__ + ".layout")

HEADROOM = 2.0
argv = sys.argv[sys.argv.index('--') + 1:]
set_, rig, out = argv[0], argv[1], os.path.abspath(argv[2])
rooms = None if len(argv) <= 3 or argv[3] == "all" else set(argv[3].split(","))
TEX = int(argv[4]) if len(argv) > 4 else 4096
SAMPLES = int(argv[5]) if len(argv) > 5 else 256
OTEX = int(argv[6]) if len(argv) > 6 else 1024
os.makedirs(os.path.dirname(out), exist_ok=True)
stem = os.path.splitext(out)[0]
T0 = time.time()

# ---------------------------------------------------------------- scene: rig, cycles on the GPU, haze off
look.setup(1.0, 16)
look.apply_rig(rig)
MT.set_haze(aK=0.0, fogMax=0.0)            # view-dependent haze has no meaning in a bake
# Cycles on this GPU (RTX 3050 Ti, Blender 5.3) dies with CUDA 715 in the AO node's raytrace kernel: drop the AO
# from the TOON ambient floor for the bake (AO = 1; the bake's real bounce light darkens the corners anyway)
_tg = bpy.data.node_groups["TOON"]
for n in [n for n in _tg.nodes if n.type == 'AMBIENT_OCCLUSION']:
    for l in list(n.outputs['AO'].links):
        l.to_socket.default_value = 1.0
        _tg.links.remove(l)
    _tg.nodes.remove(n)
_r = look.RIGS[rig]
FLOOR = np.array(look.hexcol(_r.get("amb", "#9aa6e0"))[:3], np.float32) * _r.get("ambK", 0.3)   # TOON ambient floor
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for dev in (os.environ.get('BAKE_DEVICE', 'CUDA'), 'CUDA', 'OPTIX'):   # OptiX baking died with CUDA 715 here
    try:
        prefs.compute_device_type = dev
        prefs.get_devices()
        if any(d.type == dev for d in prefs.devices):
            break
    except Exception:
        continue
for d in prefs.devices:
    d.use = d.type == prefs.compute_device_type
sc.cycles.device = 'GPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4; sc.cycles.glossy_bounces = 0; sc.cycles.transparent_max_bounces = 8
bk = sc.render.bake
bk.use_pass_direct = True; bk.use_pass_indirect = True
bk.use_pass_diffuse = True; bk.use_pass_glossy = False; bk.use_pass_transmission = False; bk.use_pass_emit = True
bk.margin = 6; bk.margin_type = 'EXTEND'
print("BAKE devices:", prefs.compute_device_type, [d.name for d in prefs.devices if d.use], flush=True)

setc = bpy.data.collections["set_" + set_]
for c in bpy.data.collections["sets"].children:
    c.hide_render = c != setc
meshes = [o for o in setc.all_objects if o.type == 'MESH']


def is_ink(o):
    return o.name.endswith("_ink") or (o.data.materials and all(m and m.name.startswith("ink") for m in o.data.materials))


def kind(o):
    """glow / glass by material (dress.py pieces carry no kind tag), else the layout kind"""
    names = [m.name for m in o.data.materials if m]
    if any(n.startswith("glow_") for n in names):
        return "glow"
    if any(n.startswith("glass") for n in names):
        return "glass"
    return o.get("kind", "")


def under_dyn(o):
    p = o.parent
    while p is not None:
        if p.name.startswith("dyn_"):
            return True
        p = p.parent
    return False


def room_of(o):
    r = o.get("room")
    p = o.parent
    while r is None and p is not None:
        r = p.get("room"); p = p.parent
    return r


main, outside, signs = [], [], []
for o in meshes:
    if is_ink(o) or kind(o) in ("glow", "glass"):
        continue
    r = room_of(o)
    if kind(o) == "sign" and o.get("tex"):
        if rooms is None or r in rooms:
            signs.append(o)
        continue
    if r == "out":
        outside.append(o)
    elif rooms is None or r in rooms or False:
        main.append(o)
if os.environ.get("BAKE_RANGE"):                 # debugging: bake main[a:b] only, nothing else, no export
    a_, b_ = map(int, os.environ["BAKE_RANGE"].split(":"))
    main, outside, signs = main[a_:b_], [], []
    print("BAKE_RANGE", [o.name for o in main], flush=True)
print(f"BAKE objects: main {len(main)}, outside {len(outside)}, signs {len(signs)}", flush=True)

# ---------------------------------------------------------------- explicit UVMap in every material (LM becomes active)
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'UVMAP' and not n.uv_map:
            n.uv_map = "UVMap"
        if n.type == 'TEX_IMAGE' and not n.inputs['Vector'].is_linked and n.name != "BAKE_TGT":
            u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = "UVMap"; nt.links.new(u.outputs[0], n.inputs['Vector'])
for m in bpy.data.materials:              # Cubic image lookups crashed the CUDA bake kernel (CUDA 715) on the calendar
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.interpolation == 'Cubic':
                n.interpolation = 'Linear'
hulls = [md for o in meshes for md in o.modifiers if md.name == "ink_hull"]
for md in hulls:                       # hull shells share the base UVs: they would scribble over the atlas
    md.show_render = False; md.show_viewport = False
shadow_was = {}
for o in meshes:
    if under_dyn(o):
        shadow_was[o.name] = o.visible_shadow; o.visible_shadow = False


def lm_layer(o, copy_uvmap=False):
    me = o.data
    lm = me.uv_layers.get("LM") or me.uv_layers.new(name="LM")
    if copy_uvmap and "UVMap" in me.uv_layers:
        src = me.uv_layers["UVMap"].data
        buf = np.empty(len(src) * 2, np.float32); src.foreach_get("uv", buf); lm.data.foreach_set("uv", buf)
    me.uv_layers.active = lm
    if "UVMap" in me.uv_layers:
        me.uv_layers["UVMap"].active_render = True
    return lm


def target(objs, img):
    """point every material of objs at img (active Image node fed by LM)"""
    for o in objs:
        for m in o.data.materials:
            if m is None or not m.use_nodes:
                continue
            nt = m.node_tree
            n = nt.nodes.get("BAKE_TGT") or nt.nodes.new('ShaderNodeTexImage')
            n.name = "BAKE_TGT"; n.image = img
            if not n.inputs['Vector'].is_linked:
                u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = "LM"; nt.links.new(u.outputs[0], n.inputs['Vector'])
            nt.nodes.active = n


BLUR = float(os.environ.get("BAKE_BLUR", 3.0))   # lighting blur radius in px at 2048 (box x3 ~ gaussian)


def _box(a, r, axis):
    """box blur of radius r along axis (cumulative sums, edges clamped)"""
    if r < 1:
        return a
    n = a.shape[axis]
    c = np.cumsum(a, axis=axis, dtype=np.float64)
    c = np.concatenate([np.zeros_like(np.take(c, [0], axis=axis)), c], axis=axis)
    i = np.arange(n)
    hi = np.minimum(i + r + 1, n); lo = np.maximum(i - r, 0)
    return (np.take(c, hi, axis=axis) - np.take(c, lo, axis=axis)).astype(np.float32)


def denoise(comb, alb, mask, r):
    """light = combined / albedo, blurred only over covered texels (normalized convolution), times albedo again.
    Where the albedo is near black the combined value is kept (it is mostly the emission floor there anyway)."""
    r = int(round(r))
    a = np.maximum(alb, 1e-4)
    lit = (alb.max(-1) > 0.03) & mask
    ratio = comb / a
    # texels whose sample point sits inside other geometry (wall tops under the ceiling, feet in the floor) get the
    # emission floor and no light at all: keep them out of the blur and fill them from their lit neighbours
    buried = np.all(ratio <= FLOOR * 1.04 + 1e-4, axis=-1) if FLOOR is not None else np.zeros(lit.shape, bool)
    ok = lit & ~buried
    light = np.where(ok[..., None], ratio, 0.0).astype(np.float32)
    wgt = ok.astype(np.float32)
    for _ in range(3):
        for ax in (0, 1):
            light = _box(light, r, ax); wgt = _box(wgt, r, ax)
    light = light / np.maximum(wgt, 1e-6)[..., None]
    fill = lit & (wgt > 1e-3)
    print(f"BAKE denoise: {int(buried.sum())} buried texels refilled", flush=True)
    return np.where(fill[..., None], light * alb, comb).astype(np.float32)


CPU_MAX = 1600 * 1600   # bakes up to this size fall back to the CPU in-process when the GPU dies (CUDA 715)


def run_bake(kind, px):
    """the bake operator, GPU first; a small bake that crashes the GPU is redone on the CPU in this same process
    (a dead CUDA context cannot be reused, but the CPU device still works). A big one re-raises: bake_run.py retries."""
    if sc.cycles.device == 'CPU':
        bpy.ops.object.bake(type=kind, use_clear=True, margin=6)
        return
    try:
        bpy.ops.object.bake(type=kind, use_clear=True, margin=6)
    except RuntimeError as e:
        if px > CPU_MAX:
            raise
        print(f"BAKE gpu died ({str(e)[:60]}): redo {kind} on the CPU, CPU from here on", flush=True)
        sc.cycles.device = 'CPU'
        bpy.ops.object.bake(type=kind, use_clear=True, margin=6)


def bake(objs, name, w, h, pack=True):
    if not objs:
        return None
    for o in objs:
        lm_layer(o, copy_uvmap=not pack)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if pack:
        tp = time.time()
        bpy.ops.uv.lightmap_pack(PREF_CONTEXT='ALL_FACES', PREF_PACK_IN_ONE=True, PREF_NEW_UVLAYER=False,
                                 PREF_BOX_DIV=12, PREF_MARGIN_DIV=0.12)
        print(f"BAKE pack {name}: {time.time() - tp:.1f} s", flush=True)
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    # bake ONE joined copy (Cycles re-syncs the scene per selected object: ~1.3 s each, and a 240-object batch died
    # with CUDA 715); the originals keep the same LM UVs for export and are hidden from the bake meanwhile
    dg = bpy.context.evaluated_depsgraph_get()
    parts = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        c = bpy.data.objects.new("BAKEPART_" + o.name, me); sc.collection.objects.link(c)
        c.visible_shadow = o.visible_shadow
        parts.append(c)
    for o in objs:
        o.hide_render = True
    joined = []
    for grp in ([c for c in parts if c.visible_shadow], [c for c in parts if not c.visible_shadow]):  # props: no shadow
        if not grp:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        for c in grp:
            c.select_set(True)
        bpy.context.view_layer.objects.active = grp[0]
        if len(grp) > 1:
            bpy.ops.object.join()
        J = bpy.context.view_layer.objects.active
        J.data.uv_layers.active = J.data.uv_layers["LM"]
        joined.append(J)
    target(joined, img)
    bpy.ops.object.select_all(action='DESELECT')
    for J in joined:
        J.select_set(True)
    bpy.context.view_layer.objects.active = joined[0]
    t = time.time()
    run_bake('COMBINED', w * h)
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    comb = px.reshape(h, w, 4).copy()
    # albedo pass (noise-free: paint stripes, tiles, sign text) for the denoise below
    bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
    smp = sc.cycles.samples; sc.cycles.samples = 4
    run_bake('DIFFUSE', w * h)
    sc.cycles.samples = smp
    bk.use_pass_direct = True; bk.use_pass_indirect = True
    img.pixels.foreach_get(px)
    alb = px.reshape(h, w, 4)[..., :3].copy()
    dt = time.time() - t
    td = time.time()
    rgb = denoise(comb[..., :3], alb, comb[..., 3] > 0.5, BLUR * w / 2048)
    img.pixels.foreach_set(np.concatenate([rgb, np.ones((h, w, 1), np.float32)], 2).ravel())
    print(f"BAKE denoise {name}: {time.time() - td:.1f} s", flush=True)
    for J in joined:
        bpy.data.objects.remove(J)
    for o in objs:
        o.hide_render = False
    print(f"BAKE_TIME {name} {w}x{h} {len(objs)} objects {dt:.1f} s", flush=True)
    # linear radiance / HEADROOM -> sRGB bytes -> JPEG next to the GLB
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    lin = np.clip(px[:, :3] / HEADROOM, 0, 1)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    out_img = bpy.data.images.new(name + "_8", w, h, alpha=False, float_buffer=False)
    out_img.colorspace_settings.name = 'sRGB'
    out_img.pixels.foreach_set(np.concatenate([srgb, np.ones((len(srgb), 1), np.float32)], 1).ravel())
    out_img.filepath_raw = f"{stem}_{name}.jpg"; out_img.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    out_img.save()
    return out_img, dt


times = {}
res = {}
r = bake(main, "atlas", TEX, TEX); res["atlas"] = r; times["atlas"] = r[1] if r else 0
r = bake(outside, "outside", OTEX, OTEX); res["outside"] = r; times["outside"] = r[1] if r else 0
sc.cycles.samples = min(SAMPLES, 48)   # a sign is one flat quad: its light is smooth (the PNG carries the detail)
for o in signs:
    src = bpy.data.images.load(LY.sign_path(o["tex"]), check_existing=True)
    w, h = src.size
    r = bake([o], "sign_" + o["tex"] + "_" + o.name, min(w, 1024), int(min(w, 1024) * h / w), pack=False)
    res[o.name] = r; times[o.name] = r[1]
sc.cycles.samples = SAMPLES

if os.environ.get("BAKE_RANGE"):
    print("BAKE_RANGE_OK", flush=True)
    sys.exit(0)
# ---------------------------------------------------------------- export materials: baked image on LM, unlit in three.js
for md in hulls:
    md.show_render = True; md.show_viewport = True
for n, v in shadow_was.items():
    bpy.data.objects[n].visible_shadow = v


def baked_mat(name, img):
    m = bpy.data.materials.get("BAKED_" + name)
    if m:
        return m
    m = bpy.data.materials.new("BAKED_" + name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = "LM"
    nt.links.new(u.outputs[0], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(b.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


def swap(objs, m):
    for o in objs:
        for i, s in enumerate(o.material_slots):
            if s.material and not s.material.name.startswith("ink"):
                # on the mesh data too: the glTF exporter reads a multi-material mesh's (ink-hull objects') data
                # slots, so an object-only swap left the tarp, bottles and round toys unbaked (white in three.js)
                o.data.materials[i] = m
                o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m


if res.get("atlas"):
    swap(main, baked_mat("atlas", res["atlas"][0]))
if res.get("outside"):
    swap(outside, baked_mat("outside", res["outside"][0]))
for o in signs:
    swap([o], baked_mat("sign_" + o.name, res[o.name][0]))

# what to export: baked objects + ink + glows + glass of those rooms (+ dyn empties and the root for the hierarchy)
keep = set(o.name for o in main + outside + signs)
for o in meshes:
    r = room_of(o)
    inroom = rooms is None or r in rooms or r == "out"
    if inroom and (is_ink(o) or kind(o) in ("glow", "glass")):
        keep.add(o.name)
bpy.ops.object.select_all(action='DESELECT')
for n in keep:
    o = bpy.data.objects[n]; o.select_set(True)
    p = o.parent
    while p is not None:
        p.select_set(True); p = p.parent
t = time.time()
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_image_format='JPEG', export_jpeg_quality=92,
                          export_texcoords=True, export_normals=False, export_materials='EXPORT', export_extras=True)
print(f"EXPORT {out} {time.time() - t:.1f} s", flush=True)
practicals = {}
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name.startswith("L_") and o.users_collection and o.users_collection[0] == setc:
        practicals[o.name[2:]] = float(o.get("on_" + rig, 0.0))
info = dict(set=set_, rig=rig, baked=datetime.now(timezone.utc).isoformat(timespec="seconds"), tex=TEX, practicals=practicals,
            rooms=sorted(rooms) if rooms else sorted(r for r in LY.ROOMS[set_] if r != "out"), samples=SAMPLES, headroom=HEADROOM, bake_s={k: round(v, 1) for k, v in times.items()},
            total_s=round(time.time() - T0, 1))
json.dump(info, open(stem + ".json", "w"), indent=1)
print("BAKE_DONE", json.dumps(info), flush=True)
