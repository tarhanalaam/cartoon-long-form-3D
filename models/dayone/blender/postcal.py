"""Measure Blender's post chain so comp.py reproduces it exactly in numpy (runs inside a CPU Blender, ~1 min).

    py models/dayone/blender/postcal.py            (launches: blender -b --factory-startup -P postcal.py)

The chain (rigs.compositor + the view transform): Glare/Bloom -> Color Balance -> Hue/Sat -> vignette multiply ->
exposure + Khronos PBR Neutral -> sRGB. Per rig it writes models/assets/dayone/blender/post/:
  vig.npy            the vignette factor per pixel (1080x1920 float32)
  lut1_<rig>.npy     Color Balance + Hue/Sat as a 3D LUT on a log-shaped lattice (linear in -> linear out)
  lut2_<rig>.npy     exposure + view transform + display encoding (linear in -> display 0..1)
  bloom.npz          the bloom response: point-spread function + threshold law, for strength 1
  grid.json          the lattice (N, vmax, k)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

N, VMAX, K = 40, 64.0, 32.0


def grid():
    import numpy as np
    i = np.arange(N) / (N - 1)
    return (np.power(2.0, i * np.log2(1 + VMAX * K)) - 1) / K


if "bpy" not in sys.modules and __name__ == "__main__":
    try:
        import bpy  # noqa
    except ImportError:
        from common import BLENDER, ROOT
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(Path(__file__).resolve())], cwd=str(ROOT),
                           capture_output=True, text=True, errors="replace")
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("CAL", "Traceback", "  File", "Error")) or "Error" in l))
        sys.exit(r.returncode)

import bpy                      # noqa: E402
import numpy as np              # noqa: E402
import OpenImageIO as oiio      # noqa: E402
from blender import rigs        # noqa: E402
from blender.common import ASSETS, FRAME  # noqa: E402

OUT = ASSETS / "post"; OUT.mkdir(parents=True, exist_ok=True)
TMPD = Path(__file__).resolve().parents[3] / "video_1" / "tmp" / "world" / "postcal"; TMPD.mkdir(parents=True, exist_ok=True)
W, H = FRAME["w"], FRAME["h"]
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.world = None
for o in list(bpy.data.objects):
    if o.type != 'CAMERA':
        bpy.data.objects.remove(o)
sc.render.use_compositing = True
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'


def wr(path, arr):
    hh, ww, c = arr.shape
    spec = oiio.ImageSpec(ww, hh, c, oiio.FLOAT)
    o = oiio.ImageOutput.create(str(path)); o.open(str(path), spec)
    o.write_image(np.ascontiguousarray(arr, dtype=np.float32)); o.close()


def rd(path):
    return oiio.ImageBuf(str(path)).get_pixels(oiio.FLOAT)


def chain(bloom, sat, vignette=0.28, passthrough=False, glare_only=False):
    ng = rigs.compositor(bloom=bloom, vignette=vignette)
    N_, L = ng.nodes, ng.links
    rl = N_["RL"]
    im = N_.new('CompositorNodeImage'); im.name = "IN"
    for l in list(rl.outputs['Image'].links):
        L.new(im.outputs['Image'], l.to_socket)
    rigs._set(N_["SAT"], "Saturation", sat)
    out = [n for n in N_ if n.bl_idname == 'NodeGroupOutput'][0]
    if passthrough:
        L.new(im.outputs['Image'], out.inputs[0])
    elif glare_only:
        L.new(N_["GLARE"].outputs['Image'], out.inputs[0])
    return ng, im


def run(img_arr, name, png=False, exposure=0.0, **kw):
    p = TMPD / f"in_{name}.exr"
    wr(p, np.concatenate([img_arr, np.ones_like(img_arr[..., :1])], 2))
    ng, im = chain(**kw)
    im.image = bpy.data.images.load(str(p), check_existing=False)
    sc.view_settings.exposure = exposure
    s = sc.render.image_settings
    s.media_type = 'IMAGE'
    if png:
        s.file_format = 'PNG'; s.color_depth = '16'; s.color_mode = 'RGB'
        sc.render.filepath = str(TMPD / f"out_{name}.png")
    else:
        s.file_format = 'OPEN_EXR'; s.color_depth = '32'; s.color_mode = 'RGB'
        sc.render.filepath = str(TMPD / f"out_{name}.exr")
    bpy.ops.render.render(write_still=True)
    return rd(sc.render.filepath)[..., :3]


g = grid()
lat = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)        # r slowest
side = int(np.ceil(np.sqrt(len(lat))))
y0, x0 = (H - side) // 2, (W - side) // 2


def lattice_image():
    img = np.zeros((H, W, 3), np.float32)
    blk = np.zeros((side * side, 3), np.float32); blk[:len(lat)] = lat
    img[y0:y0 + side, x0:x0 + side] = blk.reshape(side, side, 3)
    return img


def read_lattice(out):
    return out[y0:y0 + side, x0:x0 + side].reshape(-1, 3)[:len(lat)].reshape(N, N, N, 3)


# 1) vignette: a flat 0.5 grey, no bloom (below threshold), neutral saturation
flat = np.full((H, W, 3), 0.5, np.float32)
o = run(flat, "vig", bloom=0.0, sat=1.0)
vig = o.mean(axis=2)
vig = vig / vig[H // 2 - 20:H // 2 + 20, W // 2 - 20:W // 2 + 20].mean()
np.save(str(OUT / "vig.npy"), vig.astype(np.float32))
print(f"CAL vig min={vig.min():.3f} max={vig.max():.3f}", flush=True)

# 2) per rig: LUT1 (grade, before the vignette) and LUT2 (exposure + view transform)
li = lattice_image()
for rig, R in rigs.RIGS.items():
    o = run(li, "l1_" + rig, bloom=0.0, sat=R["look_sat"])
    l1 = read_lattice(o / np.maximum(vig, 1e-6)[..., None])
    np.save(str(OUT / f"lut1_{rig}.npy"), l1.astype(np.float32))
    o = run(li, "l2_" + rig, png=True, exposure=R["exposure"], bloom=0.0, sat=1.0, passthrough=True)
    np.save(str(OUT / f"lut2_{rig}.npy"), read_lattice(o).astype(np.float32))
    print(f"CAL {rig} lut1 mid={l1[N // 2, N // 2, N // 2]} lut2 done", flush=True)

# 3) bloom: impulses of several strengths, glare node only, strength 1
res = {}
for V in (1.5, 3.0, 10.0, 40.0):
    img = np.zeros((H, W, 3), np.float32)
    img[H // 2, W // 2] = V
    o = run(img, f"bl_{V}", bloom=1.0, sat=1.0, glare_only=True)
    d = o.copy(); d[H // 2, W // 2] -= V
    res[V] = d
    print(f"CAL bloom V={V} sum={d.sum(axis=(0, 1))} centre={o[H // 2, W // 2]}", flush=True)
# a flat field above threshold (tells how the threshold is applied to large areas)
img = np.full((H, W, 3), 2.0, np.float32)
o = run(img, "bl_flat2", bloom=1.0, sat=1.0, glare_only=True)
print(f"CAL bloom flat2 centre={o[H // 2, W // 2]} corner={o[5, 5]}", flush=True)
np.savez(str(OUT / "bloom.npz"), **{f"v{str(V).replace('.', '_')}": res[V].astype(np.float32) for V in res},
         flat2=o.astype(np.float32))
(OUT / "grid.json").write_text(json.dumps({"N": N, "vmax": VMAX, "k": K}))
print("CAL done", flush=True)
sys.stdout.flush()
os._exit(0)
