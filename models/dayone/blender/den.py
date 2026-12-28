"""Merge a unit's sample pieces and denoise them into its plate (runs inside a CPU-only Blender; render_jobs.py starts it).

    blender -b --factory-startup -P den.py -- <key> [<key> ...]

Per unit (video_1/tmp/frames/_units/<key>/): mean of the Combined pieces (equal sample counts; a firefly = one piece
far brighter than the mean of the others takes that mean), mean of the albedo
(diffuse + glossy + transmission colour, clipped to 0..1) and normal passes of the first pieces, then Blender's
compositor Denoise node (OpenImageDenoise on the CPU, HDR, accurate prefilter, high quality) -> plate.npy (float16
linear RGB, 1080 rows top first). The pieces are deleted once the plate is on disk.
"""
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import json                   # noqa: E402
from jobs import units_root   # noqa: E402
from blender import rigs      # noqa: E402

keys = sys.argv[sys.argv.index("--") + 1:]


def rd(p):
    return oiio.ImageBuf(str(p)).get_pixels(oiio.FLOAT)


def wr(path, arr):
    H, W, C = arr.shape
    spec = oiio.ImageSpec(W, H, C, oiio.FLOAT)
    o = oiio.ImageOutput.create(str(path)); o.open(str(path), spec)
    o.write_image(np.ascontiguousarray(arr, dtype=np.float32)); o.close()


def scene(W, H):
    den = bpy.data.scenes.get("DEN")
    if den:
        den.render.resolution_x = W; den.render.resolution_y = H
        return den
    den = bpy.data.scenes.new("DEN")
    cd = bpy.data.cameras.new("DENCAM"); co = bpy.data.objects.new("DENCAM", cd); den.collection.objects.link(co); den.camera = co
    den.render.engine = 'CYCLES'; den.cycles.device = 'CPU'; den.cycles.samples = 1; den.cycles.use_denoising = False
    den.render.resolution_x = W; den.render.resolution_y = H; den.render.resolution_percentage = 100
    den.render.use_compositing = True
    den.view_settings.view_transform = 'Standard'
    ng = bpy.data.node_groups.new("DENC", 'CompositorNodeTree'); den.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    N, L = ng.nodes, ng.links
    ims = {}
    for nm in ("comb", "alb", "nrm"):
        n = N.new('CompositorNodeImage'); n.name = nm; ims[nm] = n
    dn = N.new('CompositorNodeDenoise')
    L.new(ims["comb"].outputs['Image'], dn.inputs['Image'])
    L.new(ims["alb"].outputs['Image'], dn.inputs['Albedo'])
    L.new(ims["nrm"].outputs['Image'], dn.inputs['Normal'])
    dn.inputs['Prefilter'].default_value = 'Accurate'; dn.inputs['Quality'].default_value = 'High'; dn.inputs['HDR'].default_value = True
    out = N.new('NodeGroupOutput'); L.new(dn.outputs['Image'], out.inputs[0])
    s = den.render.image_settings
    s.media_type = 'IMAGE'; s.file_format = 'OPEN_EXR'; s.color_depth = '32'; s.color_mode = 'RGB'; s.exr_codec = 'ZIP'
    return den


def bloom_scene(W, H):
    b = bpy.data.scenes.get("BLM")
    if b is None:
        b = bpy.data.scenes.new("BLM")
        cd = bpy.data.cameras.new("BLMCAM"); co = bpy.data.objects.new("BLMCAM", cd); b.collection.objects.link(co); b.camera = co
        b.render.engine = 'CYCLES'; b.cycles.device = 'CPU'; b.cycles.samples = 1; b.cycles.use_denoising = False
        b.render.resolution_percentage = 100; b.render.use_compositing = True
        b.view_settings.view_transform = 'Standard'
        ng = bpy.data.node_groups.new("BLMC", 'CompositorNodeTree'); b.compositing_node_group = ng
        ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        im = ng.nodes.new('CompositorNodeImage'); im.name = "IN"
        gl = ng.nodes.new('CompositorNodeGlare'); gl.name = "GLARE"
        rigs._set(gl, "Type", 'Bloom'); rigs._set(gl, "Quality", 'High')
        for k, v in (("Threshold", 1.0), ("Strength", 1.0), ("Size", 0.55), ("Saturation", 1.0)):
            rigs._set(gl, k, v)
        ng.links.new(im.outputs['Image'], rigs._sock(gl, "Image"))
        out = ng.nodes.new('NodeGroupOutput'); ng.links.new(gl.outputs['Image'], out.inputs[0])
        s = b.render.image_settings
        s.media_type = 'IMAGE'; s.file_format = 'OPEN_EXR'; s.color_depth = '32'; s.color_mode = 'RGB'; s.exr_codec = 'ZIP'
    b.render.resolution_x = W; b.render.resolution_y = H
    return b


def bloom(u, plate_path, rig):
    """Blender's own Bloom glare on the plate (it is not linear: it suppresses point highlights), strength of the rig;
    comp.py adds it over the cards like a lens glow"""
    d = u / "_den"; d.mkdir(exist_ok=True)
    pl = np.load(str(plate_path)).astype(np.float32)
    H, W = pl.shape[:2]
    wr(d / "plate.exr", pl)
    b = bloom_scene(W, H)
    ng = b.compositing_node_group
    rigs._set(ng.nodes["GLARE"], "Strength", float(rigs.RIGS[rig]["bloom"]))
    im = ng.nodes["IN"]
    if im.image:
        bpy.data.images.remove(im.image)
    im.image = bpy.data.images.load(str(d / "plate.exr"), check_existing=False)
    b.render.filepath = str(d / "bloom.exr")
    bpy.ops.render.render(write_still=True, scene=b.name)
    add = rd(d / "bloom.exr")[..., :3] - pl
    np.save(str(u / "bloom.part.npy"), add.astype(np.float16))
    os.replace(u / "bloom.part.npy", u / "bloom.npy")
    for f in list(d.iterdir()):
        f.unlink()
    d.rmdir()


def one(key):
    u = units_root() / key
    pd = u / "pieces"
    rig = json.loads((u / "meta.json").read_text())["state"]["rig"]
    if (u / "plate.npy").exists():
        if not (u / "bloom.npy").exists():
            bloom(u, u / "plate.npy", rig); print("DONE_BLOOM", key, flush=True)
        return
    cs = sorted(pd.glob("c[0-9][0-9][0-9].exr"))
    if not cs:
        print("NO_PIECES", key, flush=True); return
    t = time.time()
    # every piece of a unit renders the same picture: a piece whose mean is > 10 % off the median is wrong (a GPU
    # fault that still wrote a file, a state mix-up). Move it aside; the GPU loop renders it again.
    means = [float(rd(p)[::5, ::5, :3].mean()) for p in cs]
    if len(cs) >= 2:
        med = float(np.median(means))
        bad = [p for p, m in zip(cs, means) if abs(m - med) > 0.10 * max(med, 1e-4)]
        if bad and (len(cs) == 2 or len(bad) * 2 >= len(cs)):
            bad = list(cs)          # no clear majority: render them all again
        if bad:
            bd = u / "pieces_bad"; bd.mkdir(exist_ok=True)
            for p in bad:
                k = int(p.stem[1:])
                for f in [p] + list(pd.glob(f"a{k:03d}_*.exr")):
                    os.replace(f, bd / f"{int(time.time())}_{f.name}")
            print(f"PIECE_OUTLIER {key} moved {[int(p.stem[1:]) for p in bad]} means "
                  f"{[round(m, 4) for m in means]}", flush=True)
            return
    acc = None; mx = None; mxl = None
    W = np.array([0.2126, 0.7152, 0.0722], np.float32)
    for p in cs:
        a = rd(p)[..., :3]
        la = a @ W
        if acc is None:
            acc = a.copy(); mx = a.copy(); mxl = la
        else:
            acc += a
            up = la > mxl
            mx[up] = a[up]; mxl = np.where(up, la, mxl)
    comb = acc / len(cs)
    if len(cs) >= 3:
        # fireflies: a pixel where one piece is far brighter than the mean of all the others takes the others' mean
        rest = (acc - mx) / (len(cs) - 1)
        fly = mxl > 4.0 * (rest @ W) + 1.0
        comb[fly] = rest[fly]
        nfly = int(fly.sum())
    else:
        nfly = 0
    alb, nrm, na = 0.0, 0.0, 0
    for k in range(4):
        fs = [pd / f"a{k:03d}_{n}.exr" for n in ("Diffuse Color", "Glossy Color", "Transmission Color", "Normal")]
        if not all(f.exists() for f in fs):
            continue
        alb = alb + np.clip(rd(fs[0])[..., :3] + rd(fs[1])[..., :3] + rd(fs[2])[..., :3], 0, 1)
        nrm = nrm + rd(fs[3])[..., :3]
        na += 1
    H, W = comb.shape[:2]
    d = u / "_den"; d.mkdir(exist_ok=True)
    wr(d / "comb.exr", comb)
    if na:
        wr(d / "alb.exr", alb / na); wr(d / "nrm.exr", nrm / na)
    den = scene(W, H)
    ng = den.compositing_node_group
    for nm in ("comb", "alb", "nrm"):
        n = ng.nodes[nm]
        p = d / f"{nm}.exr"
        if not p.exists():
            n.image = None; continue
        if n.image:
            bpy.data.images.remove(n.image)
        n.image = bpy.data.images.load(str(p), check_existing=False)
        if nm == "nrm":
            n.image.colorspace_settings.name = 'Non-Color'
    if not na:   # no aux passes: denoise on colour alone
        for l in list(ng.links):
            if l.to_socket.name in ("Albedo", "Normal"):
                ng.links.remove(l)
    den.render.filepath = str(d / "den.exr")
    bpy.ops.render.render(write_still=True, scene=den.name)
    res = rd(d / "den.exr")[..., :3]
    if not np.isfinite(res).all() or abs(float(res.mean()) - float(comb.mean())) > 0.25 * float(comb.mean()) + 1e-3:
        print(f"DEN_BAD {key} den={res.mean():.4f} noisy={comb.mean():.4f}", flush=True)
        return
    np.save(str(u / "plate.part.npy"), res.astype(np.float16))
    os.replace(u / "plate.part.npy", u / "plate.npy")
    for f in list(d.iterdir()):
        f.unlink()
    d.rmdir()
    if os.environ.get("DEN_KEEP"):           # tests: keep the pieces (e.g. to merge a subset for a sample-count A/B)
        os.replace(pd, u / "pieces_kept")
    else:
        for f in list(pd.iterdir()):
            f.unlink()
        pd.rmdir()
    bloom(u, u / "plate.npy", rig)
    print(f"DONE_PLATE {key} {len(cs)} pieces {time.time() - t:.1f}s mean={res.mean():.4f} aux={na} fireflies={nfly}", flush=True)


for k in keys:
    try:
        one(k)
    except Exception as ex:
        print("DEN_ERROR", k, repr(ex)[:300], flush=True)
sys.stdout.flush()
os._exit(0)
