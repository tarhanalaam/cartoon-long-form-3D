"""Run bl/bake.py in Blender, retrying in a fresh process when Cycles dies (CUDA 715 "illegal instruction" comes and
goes on this laptop GPU; a dead CUDA context cannot be reused inside the same Blender).

usage: py models/dayone/bl/bake_run.py <world.blend> <set> <rig> <out.glb> [rooms] [tex] [samples] [outside_tex]
                                          [--tries 4] [--log log.txt]
Prints the BAKE_DONE json of the run that worked; exit 1 when every try failed.
"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "scripts")))
from common import BLENDER  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("blend"); ap.add_argument("set"); ap.add_argument("rig"); ap.add_argument("out")
ap.add_argument("rest", nargs="*", help="rooms tex samples outside_tex (as bake.py)")
ap.add_argument("--tries", type=int, default=4)
ap.add_argument("--log", default=None)
a = ap.parse_args()
log = a.log or os.path.splitext(a.out)[0] + "_bake_log.txt"
cmd = [BLENDER, "-b", a.blend, "--gpu-backend", "opengl", "-P", os.path.join(HERE, "bake.py"), "--",
       a.set, a.rig, a.out, *a.rest]
for t in range(1, a.tries + 1):
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"\n===== try {t} {time.strftime('%Y-%m-%d %H:%M:%S')}\n" + out)
    done = [ln for ln in out.splitlines() if ln.startswith("BAKE_DONE")]
    bad = "Traceback" in out or r.returncode != 0   # a GPU death the CPU fallback recovered from is fine
    print(f"try {t}: exit {r.returncode}, {time.time() - t0:.0f} s, {'ok' if done and not bad else 'FAILED'}", flush=True)
    for ln in out.splitlines():
        if ln.startswith(("BAKE_TIME", "BAKE gpu died", "EXPORT")):
            print("  " + ln)
    if done and not bad:
        print(done[-1])
        sys.exit(0)
sys.exit(1)
