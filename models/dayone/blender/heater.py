"""Keep the GPU awake with a light, steady load (CUDA memset on 64 MB) while a parent process runs.

usage: py models/dayone/blender/heater.py <parent pid>        (render_jobs.py starts and stops it with the GPU lock)

Why: Cycles faulted ("Illegal instruction in CUDA queue") on ~60 % of the first pieces of a fresh Blender on this PC.
Measured 2026-12-24 (video_1/tmp/world/start_test.py, door view, 7 interleaved rounds of 2 pieces): with this load
7/7 processes finished, without it 1/7, with a warm-up render instead 1/7. Our reading: the jump from idle to full
load is what upsets the card. Strength "N,R" = N memsets, then R ms rest (env SHOT_HEAT, or a line on stdin changes it
while running). Second test, 6 rounds each: 1,4 -> 4/6 processes fine, 4.3 s per piece; 2,2 -> 5/6, 5.2 s; 10,2 -> 6/6,
7.2 s; 40,2 -> 7/7, 12.7 s. So render_jobs.py runs 10,2 for a fresh Blender's first pieces and 1,4 afterwards. No packages needed: nvcuda.dll through ctypes.
"""
import ctypes as C
import os
import sys
import threading
import time


def main(parent):
    cu = C.WinDLL("nvcuda.dll")
    dev, ctx, p = C.c_int(), C.c_void_p(), C.c_uint64()
    size = 64 << 20
    lv = [1, 4.0]

    def level(txt):
        n, r = txt.strip().split(",")
        lv[:] = [int(n), float(r) / 1000]

    def listen():
        for ln in sys.stdin:
            if ln.strip():
                level(ln)
    level(os.environ.get("SHOT_HEAT", "10,2"))
    if sys.stdin is not None:
        threading.Thread(target=listen, daemon=True).start()
    for rc in (cu.cuInit(0), cu.cuDeviceGet(C.byref(dev), 0), cu.cuCtxCreate_v2(C.byref(ctx), 0, dev),
               cu.cuMemAlloc_v2(C.byref(p), C.c_size_t(size))):
        if rc:
            print("HEATER_FAILED CUDA error", rc, flush=True); return 1
    k = C.windll.kernel32
    h = k.OpenProcess(0x100000, False, parent)
    print("HEATER_ON", flush=True)
    while k.WaitForSingleObject(h, 0) == 258:           # WAIT_TIMEOUT = the parent is alive
        for _ in range(lv[0]):
            if cu.cuMemsetD32_v2(p, 0x5a5a5a5a, C.c_size_t(size >> 2)):
                print("HEATER_FAILED memset", flush=True); return 1
        cu.cuCtxSynchronize()
        time.sleep(lv[1])
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    sys.exit(main(int(sys.argv[1])))
