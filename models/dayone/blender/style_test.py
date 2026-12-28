"""Style test (the gate): render the reference framings in the full set with test cards, at 1920x1080.

usage: py models/dayone/blender/style_test.py [shot ...] [--scale 1.0] [--samples 256] [--blend path.blend]
Writes video_1/tmp/world/style/<shot>.png and a timing line per shot. Takes the GPU lock.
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
sys.path.insert(0, str(HERE))

try:
    import bpy  # noqa
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

C = "video_1/tmp/world/cards/"
SHOTS = {
    # the opening: Ben on the hall floor under the hole, Jen by the front door, Rosie half behind her
    "open_wide": dict(rig="night", cam=dict(p=(5.45, 1.3, -2.85), look=(0.8, 0.62, -2.45), fov=40),
                      cards=[dict(img="sil_man", p=(0.55, 0, -2.25), h=1.85, lie=dict(yaw=180)),
                             dict(img="sil_woman", p=(1.35, 0.012, -0.95), h=1.68),
                             dict(img="sil_child", p=(1.0, 0.012, -0.38), h=1.15)]),
    "open_push_end": dict(rig="night", cam=dict(p=(1.75, 0.78, -3.55), look=(0.5, 0.2, -3.85), fov=30, focus=1.35, fstop=2.8),
                          cards=[dict(img="sil_man", p=(0.55, 0, -2.25), h=1.85, lie=dict(yaw=180)),
                                 dict(img="sil_woman", p=(1.35, 0.012, -0.95), h=1.68),
                                 dict(img="sil_child", p=(1.0, 0.012, -0.38), h=1.15)]),
    "jen_single": dict(rig="night", cam=dict(p=(1.95, 1.42, -2.85), look=(1.3, 1.32, -0.9), fov=28, focus=2.05, fstop=4.0),
                       cards=[dict(img="sil_woman", p=(1.35, 0.012, -0.95), h=1.68),
                              dict(img="sil_child", p=(1.0, 0.012, -0.38), h=1.15)]),
    "two_shot": dict(rig="night", cam=dict(p=(2.35, 1.3, -3.55), look=(1.12, 0.95, -0.75), fov=36),
                     cards=[dict(img="sil_woman", p=(1.35, 0.012, -0.95), h=1.68),
                            dict(img="sil_child", p=(1.0, 0.012, -0.38), h=1.15)]),
    "hole_insert": dict(rig="night", cam=dict(p=(0.66, 1.36, -2.72), look=(0.0, 1.18, -3.3), fov=30, focus=0.9, fstop=5.6),
                        cards=[]),
    "kit_night": dict(rig="night", cam=dict(p=(8.0, 1.55, -4.4), look=(7.7, 1.0, -10.0), fov=50), cards=[]),
    "kit_rev": dict(rig="day", cam=dict(p=(10.9, 1.6, -10.4), look=(6.6, 0.9, -6.4), fov=52), cards=[]),
    "kit_side": dict(rig="day", cam=dict(p=(9.7, 1.45, -6.9), look=(5.2, 1.15, -9.1), fov=46), cards=[]),
    "kit_cal": dict(rig="morning", cam=dict(p=(5.45, 1.05, -9.55), look=(5.22, 0.86, -10.29), fov=34), cards=[]),
    "rosie_night": dict(rig="night", cam=dict(p=(1.15, 1.45, -6.45), look=(-0.4, 0.75, -9.9), fov=58), cards=[]),
    "rosie_day": dict(rig="day", cam=dict(p=(-1.85, 1.5, -9.95), look=(1.6, 0.75, -7.4), fov=58), cards=[]),
    "bath_wide": dict(rig="morning", cam=dict(p=(3.75, 1.55, -6.45), look=(3.45, 1.05, -10.6), fov=58), cards=[]),
    "day_wide": dict(rig="day", cam=dict(p=(10.5, 1.55, -5.05), look=(7.6, 0.95, -0.6), fov=42),
                     cards=[dict(img="sil_man", p=(7.05, 0.012, -2.65), h=1.85),
                            dict(img="sil_child", p=(9.3, 0.012, -1.95), h=1.15)]),
    "dbg_house_day": dict(rig="day", cam=dict(p=(8.0, 1.7, 14.0), look=(7.0, 1.6, 0.0), fov=50), cards=[]),
    "dbg_top_day": dict(rig="day", cam=dict(p=(8.0, 2.55, -4.5), look=(8.0, 0.0, -1.5), fov=70), cards=[]),
    "gar_wide": dict(rig="day", cam=dict(p=(13.0, 1.6, -0.6), look=(14.6, 1.1, -6.2), fov=55), cards=[]),
    "gar_night": dict(rig="night", cam=dict(p=(13.0, 1.6, -0.6), look=(14.6, 1.1, -6.2), fov=55), cards=[]),
    "gar_rev": dict(rig="day", cam=dict(p=(12.4, 1.65, -8.3), look=(15.2, 1.0, -0.8), fov=58), cards=[]),
    "gar_tools": dict(rig="day", cam=dict(p=(13.4, 1.55, -5.0), look=(11.76, 1.6, -5.1), fov=50), cards=[]),
    "gar_open": dict(rig="day", cam=dict(p=(14.2, 1.7, -0.4), look=(16.1, 1.0, -3.2), fov=50), cards=[],
                     hide=["tarp"], show=["tarp_pile"], dyn={"truck_hood": 55}),
    "drive_day": dict(rig="day", cam=dict(p=(12.6, 1.55, 11.6), look=(15.2, 1.5, 1.0), fov=50), cards=[]),
    "drive_night": dict(rig="night", cam=dict(p=(11.2, 1.5, 9.2), look=(16.2, 1.0, 3.2), fov=50), cards=[], lights={"jen_car_lights": 1.0}),
    "drive_sunset": dict(rig="sunset", cam=dict(p=(14.0, 1.2, 8.5), look=(15.05, 2.9, 0.4), fov=48), cards=[],
                         show=["sign_wall"], lights={"sign_glow": 1.0}, dyn={"jen_car_hood": 55}),
    "diner_wide": dict(rig="diner", cam=dict(p=(205.2, 1.6, -3.0), look=(198.0, 1.0, 1.2), fov=55), cards=[]),
    "diner_booth": dict(rig="diner", cam=dict(p=(197.75, 1.2, 0.15), look=(199.5, 0.85, 1.6), fov=48), cards=[]),
    "diner_rev": dict(rig="diner", cam=dict(p=(200.0, 1.6, 1.4), look=(200.0, 1.45, -6.0), fov=60), cards=[]),
    "night_living": dict(rig="night", cam=dict(p=(7.4, 1.5, -4.45), look=(8.3, 1.05, 0.0), fov=42),
                         cards=[dict(img="sil_man", p=(7.25, 0, -1.25), h=1.85)]),
}


def launcher():
    from common import BLENDER, ROOT, TMP
    from gpulock import gpu
    args = sys.argv[1:]
    out = TMP / "style"; out.mkdir(parents=True, exist_ok=True)
    cmd = [BLENDER, "-b", str(ROOT / "models/assets/dayone/blender/world.blend"), "--gpu-backend", "opengl",
           "-P", str(HERE / "style_test.py"), "--"] + args
    blend = str(ROOT / "models/assets/dayone/blender/world.blend")
    if "--blend" in args:
        i = args.index("--blend"); blend = str(Path(args[i + 1]).resolve()); args = args[:i] + args[i + 2:]
    names = [a for a in args if not a.startswith("--") and a in SHOTS] or list(SHOTS)
    opts = [a for a in args if a.startswith("--")]
    opts = args[[i for i, a in enumerate(args) if a.startswith("--")][0]:] if opts else []
    todo = list(names)
    t0 = time.time()
    for attempt in range(4):
        if not todo:
            break
        with gpu("world", "style test " + ",".join(todo)):
            log = out / f"log{attempt}.txt"
            cmd = [BLENDER, "-b", blend, "--gpu-backend", "opengl", "-P", str(HERE / "style_test.py"), "--"] + todo + opts
            with open(log, "w", encoding="utf8") as f:
                r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=str(ROOT))
        txt = log.read_text(encoding="utf8", errors="replace")
        done = set()
        for ln in txt.splitlines():
            if ln.startswith("SHOT"):
                print(ln); done.add(ln.split()[1])
            elif "Error" in ln or "Traceback" in ln or "FAILED" in ln:
                print("  ", ln[:160])
        todo = [n for n in todo if n not in done]
        if todo:
            print("retrying in a fresh Blender:", todo)
    print(f"done {time.time() - t0:.0f} s, missing {todo}")


def run_blender():
    import bpy
    from blender import cards, rigs
    from blender.common import ROOT, TMP
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    scale, samples = 1.0, 256
    if "--scale" in argv:
        scale = float(argv[argv.index("--scale") + 1])
    if "--samples" in argv:
        samples = int(argv[argv.index("--samples") + 1])
    names = [a for a in argv if a in SHOTS] or list(SHOTS)
    rigs.setup(samples=samples, res_scale=scale)
    sc = bpy.context.scene
    if "--tile" in argv:                # stability experiments (CUDA 715)
        sc.cycles.use_auto_tile = True; sc.cycles.tile_size = int(argv[argv.index("--tile") + 1])
    if "--nopersist" in argv:
        sc.render.use_persistent_data = False
    if "--cpu" in argv:                 # the CPU path (stable, slower)
        sc.cycles.device = 'CPU'; sc.cycles.denoising_use_gpu = False
    if "--cpudenoise" in argv:
        sc.cycles.denoising_use_gpu = False
    if "--noao" in argv:                # experiment: the AO shader node runs the raytrace kernel that faults on CUDA
        g = bpy.data.node_groups["TOON"]
        for n in [n for n in g.nodes if n.bl_idname == 'ShaderNodeAmbientOcclusion']:
            for l in list(n.outputs['AO'].links):
                l.to_socket.default_value = 1.0
            g.nodes.remove(n)
    cc = bpy.data.collections.get("cards") or bpy.data.collections.new("cards")
    if cc.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(cc)
    for o in bpy.data.objects:          # rest-hidden dyns (the patch) stay hidden in the style test
        if o.get("rest_hidden"):
            for x in [o] + list(o.children_recursive):
                x.hide_render = True
    for nm in names:
        s = SHOTS[nm]
        for o in list(cc.objects):
            bpy.data.objects.remove(o)
        for o in bpy.data.objects:      # per-shot dyn visibility and poses (a job does this in the renderer)
            if o.get("kind") == "dyn":
                vis = (not o.get("rest_hidden")) if o["dyn"] not in s.get("show", []) + s.get("hide", []) else o["dyn"] in s.get("show", [])
                for x in [o] + list(o.children_recursive):
                    x.hide_render = not vis
                if "rest_rot" not in o:
                    o["rest_rot"] = list(o.rotation_euler)
                o.rotation_euler = o["rest_rot"]
                if o["dyn"] in s.get("dyn", {}):
                    ax = {"x": 0, "y": 2, "z": 1}[o.get("axis", "y")]
                    sgn = (-1.0 if o.get("axis", "y") == "z" else 1.0) * float(o.get("open_sign", 1.0))
                    o.rotation_euler[ax] = o["rest_rot"][ax] + math.radians(s["dyn"][o["dyn"]]) * sgn
        rigs.apply_rig(s["rig"], s.get("lights"))
        cam = s["cam"]
        rigs.look_at(cam["p"], cam["look"], cam["fov"], cam.get("focus"), cam.get("fstop"))
        for i, cd in enumerate([] if "--nocards" in argv else s["cards"]):
            ob = cards.make_card(f"card{i}", ROOT / (C + cd["img"] + ".png"), cc)
            cards.place(ob, cd["p"], cd["h"], cam["p"], lie=cd.get("lie"))
            cards.set_tint(ob, cards.tint_for(s["rig"], cd["p"]))
            sh = cards.make_shadow(f"shadow{i}", cc, 0.42 if not cd.get("lie") else 0.35)
            cards.place_shadow(sh, cd["p"], cd["h"], cam["p"], cd.get("lie"), ground=cd["p"][1], card=ob)
        bpy.context.scene.render.filepath = str(TMP / "style" / (nm + ".png"))
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        px = bpy.data.images.load(bpy.context.scene.render.filepath, check_existing=False)
        import numpy as np
        a = np.array(px.pixels[:]).reshape(-1, 4)[::97, :3].mean()
        bpy.data.images.remove(px)
        if a > 0.97 or a < 0.004:
            print(f"BAD {nm} mean {a:.3f}: GPU fault frame, will retry", flush=True)
            os.remove(bpy.context.scene.render.filepath)
            continue
        print(f"SHOT {nm} {time.time() - t0:.1f}s rig={s['rig']} mean={a:.3f}", flush=True)


if __name__ == "__main__":
    if IN_BLENDER:
        run_blender()
    else:
        launcher()
