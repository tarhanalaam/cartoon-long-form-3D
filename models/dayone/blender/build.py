"""Build the Day One world from scratch, headless, with one command:

    py models/dayone/blender/build.py [--sets home,diner] [--rooms hallway,kitchen,...] [--out path.blend]

Outside Blender it (re)generates the textures and signs if missing, then runs itself inside Blender
(`blender -b --factory-startup --gpu-backend opengl -P build.py -- ...`). Inside Blender it builds the sets
(architecture from plan.py, dressing, exterior), sets up Cycles and the rigs, and saves
models/assets/dayone/blender/world.blend. A build is CPU only (no GPU lock needed).
"""
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))           # models/dayone -> `import blender`

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def launcher():
    import subprocess
    from blender.common import BLENDER, TEX, TMP
    if not (TEX / "wall_hall.png").exists() or "--textures" in sys.argv:
        subprocess.run([sys.executable, str(HERE / "textures.py")], check=True)
    sg = HERE / "signs.py"
    if sg.exists() and ("--signs" in sys.argv or not (TEX.parent / "signs").exists()):
        subprocess.run([sys.executable, str(sg)], check=True)
    TMP.mkdir(parents=True, exist_ok=True)
    args = [a for a in sys.argv[1:] if a not in ("--textures", "--signs")]
    log = TMP / "build.log"
    cmd = [BLENDER, "-b", "--factory-startup", "--gpu-backend", "opengl", "-P", str(HERE / "build.py"), "--"] + args
    t0 = time.time()
    with open(log, "w", encoding="utf8") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
    txt = log.read_text(encoding="utf8", errors="replace")
    errs = [ln for ln in txt.splitlines() if "Error" in ln or "Traceback" in ln or "FAILED" in ln]
    print("\n".join(errs[-30:]))
    print([ln for ln in txt.splitlines() if ln.startswith("WORLD_")])
    print(f"blender exit {r.returncode}, {time.time() - t0:.0f} s, log {log}")
    if r.returncode == 0:      # no practical may be boxed in by its own fixture (capped shades once were)
        from blender.common import BLEND
        out = Path(args[args.index("--out") + 1]) if "--out" in args else BLEND
        lc = subprocess.run([BLENDER, "-b", str(out), "--factory-startup", "-P", str(HERE / "light_check.py")],
                            capture_output=True, text=True, errors="replace")
        print("\n".join(ln for ln in lc.stdout.splitlines() if ln.startswith(("LIGHT_BLOCKED", "LIGHT_CHECK", "IMAGES_CHECK"))))
    sys.exit(r.returncode)


def build(sets, rooms, out):
    import bpy
    from blender import arch, dress_home, exterior, geo, rigs
    from blender.common import BLEND
    t0 = time.time()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    root = geo.coll("sets")
    if "home" in sets:
        c = geo.coll("set_home", root)
        ca = geo.coll("home.arch", c)
        arch.build_rooms("home", ca)
        cd = geo.coll("home.dress", c)
        jobs = [("hallway", "hallway", dress_home.hallway), ("kitchen", "living", dress_home.living)]
        import importlib
        for modname in ("dress_kitchen", "dress_rooms", "dress_garage"):     # each exports ROOMS = {room: fn}
            try:
                mod = importlib.import_module("blender." + modname)
            except ModuleNotFoundError:
                continue
            for room, fn in mod.ROOMS.items():
                jobs.append((room, fn.__name__, fn))
        for room, part, fn in jobs:
            if rooms and room not in rooms:
                continue
            nm = f"home.dress.{room}" if part in (room, "hallway") else f"home.dress.{room}.{part}"
            fn(geo.coll(nm, cd))
        ce = geo.coll("home.exterior", c)
        exterior.roof_and_trim(ce)
        exterior.ground(ce)
        print("WORLD_HOME", len(bpy.data.objects), "objects", f"{time.time() - t0:.0f}s", flush=True)
    if "diner" in sets:
        try:
            from blender import diner
            diner.build(geo.coll("set_diner", root))
            print("WORLD_DINER", len(bpy.data.objects), flush=True)
        except ImportError:
            print("WORLD_DINER skipped (no diner.py yet)", flush=True)
    rigs.setup()
    rigs.apply_rig("night")
    out = Path(out) if out else BLEND
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.make_paths_absolute()       # absolute texture paths: the .blend may be copied or moved
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=False)
    print("WORLD_SAVED", out, len(bpy.data.objects), "objects", f"{time.time() - t0:.0f}s", flush=True)


def main_blender():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sets, rooms, out = ["home", "diner"], [], None
    i = 0
    while i < len(argv):
        if argv[i] == "--sets":
            sets = argv[i + 1].split(","); i += 2
        elif argv[i] == "--rooms":
            rooms = argv[i + 1].split(","); i += 2
        elif argv[i] == "--out":
            out = argv[i + 1]; i += 2
        else:
            i += 1
    build(sets, rooms, out)


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]) and not IN_BLENDER:
        print(__doc__)
        sys.exit(0)
    if IN_BLENDER:
        main_blender()
    else:
        launcher()
