"""Material library for the Day One world (Cycles). Stylised, never photoreal: flat-ish colour + a printed or drawn
pattern (our own images from textures.py, or procedural nodes) + a faint large-scale mottle so repeats never show.

Every surface ends in the TOON group: a lit Principled BSDF plus an ambient floor (colour x rig ambient; no AO node: see toon_group), so
shadows go to the rig's colour, never black (SKILL.md "Lighting and colour"). rigs.py sets the ambient per rig.

  paint(name, col)                    painted plaster (roller mottle, faint bump)
  textured(name, tex, tile)           an image in metres (wallpaper, planks, tile, concrete); tint multiplies
  decal(name, tex)                    an image on 0..1 UVs (rugs, signs, posters); alpha optional
  wood(name, col) / fabric(name, col) / metal(name, col) / carpaint(name, col) / plastic(name, col)
  glass(name) / mirror_glass() / glow(name, col, k, light=None) / flat(name, col)
"""
import bpy

from .common import TEX, SIGNS, hexcol

_CACHE = {}


def _new(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt


def toon_group():
    g = bpy.data.node_groups.get("TOON")
    if g:
        return g
    g = bpy.data.node_groups.new("TOON", 'ShaderNodeTree')
    for nm, kind in (("Color", 'NodeSocketColor'), ("Rough", 'NodeSocketFloat'), ("Spec", 'NodeSocketFloat'),
                     ("Metal", 'NodeSocketFloat'), ("Coat", 'NodeSocketFloat'), ("Normal", 'NodeSocketVector'),
                     ("Sheen", 'NodeSocketFloat')):
        s = g.interface.new_socket(nm, in_out='INPUT', socket_type=kind)
    g.interface.items_tree["Rough"].default_value = 0.85
    g.interface.items_tree["Spec"].default_value = 0.2
    g.interface.items_tree["Normal"].hide_value = True
    g.interface.new_socket("Shader", in_out='OUTPUT', socket_type='NodeSocketShader')
    N, L = g.nodes, g.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    p = N.new('ShaderNodeBsdfPrincipled')
    L.new(gi.outputs['Color'], p.inputs['Base Color']); L.new(gi.outputs['Rough'], p.inputs['Roughness'])
    L.new(gi.outputs['Spec'], p.inputs['Specular IOR Level']); L.new(gi.outputs['Metal'], p.inputs['Metallic'])
    L.new(gi.outputs['Coat'], p.inputs['Coat Weight']); L.new(gi.outputs['Normal'], p.inputs['Normal'])
    L.new(gi.outputs['Sheen'], p.inputs['Sheen Weight'])
    amb = N.new('ShaderNodeRGB'); amb.name = amb.label = "ambCol"; amb.outputs[0].default_value = hexcol("#8a7ac8")
    k = N.new('ShaderNodeValue'); k.name = k.label = "ambK"; k.outputs[0].default_value = 0.12
    # no AO node: it runs Cycles' surface-raytrace kernel, which faults on this GPU (CUDA 'Illegal instruction')
    import os
    if os.environ.get("DAYONE_AO"):     # experiment switch
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.5; ao.samples = 8
        L.new(gi.outputs['Color'], ao.inputs['Color'])
    m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1
    L.new(gi.outputs['Color'], m1.inputs[6]); L.new(amb.outputs[0], m1.inputs[7])
    kao = N.new('ShaderNodeMath'); kao.operation = 'MULTIPLY'; kao.inputs[1].default_value = 1.0
    L.new(k.outputs[0], kao.inputs[0])
    if os.environ.get("DAYONE_AO"):
        L.new(ao.outputs['AO'], kao.inputs[1])
    em = N.new('ShaderNodeEmission'); L.new(m1.outputs[2], em.inputs['Color']); L.new(kao.outputs[0], em.inputs['Strength'])
    # the ambient floor is for the eye only: camera rays and mirror/gloss reflections (so a mirror shows the room as the
    # camera would); diffuse bounce rays see just the BSDF (no light leaking into GI)
    lp = N.new('ShaderNodeLightPath')
    eye = N.new('ShaderNodeMath'); eye.operation = 'MAXIMUM'
    L.new(lp.outputs['Is Camera Ray'], eye.inputs[0]); eye.inputs[1].default_value = 0.0
    if os.environ.get("DAYONE_EYE_GLOSSY", "1") != "0":      # experiment switch (GPU-fault A/B)
        L.new(lp.outputs['Is Glossy Ray'], eye.inputs[1])
    ms = N.new('ShaderNodeMixShader')
    tr = N.new('ShaderNodeEmission'); tr.inputs['Strength'].default_value = 0.0
    L.new(eye.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    add = N.new('ShaderNodeAddShader'); L.new(p.outputs[0], add.inputs[0]); L.new(ms.outputs[0], add.inputs[1])
    L.new(add.outputs[0], go.inputs[0])
    return g


def set_ambient(col, k):
    g = toon_group()
    g.nodes["ambCol"].outputs[0].default_value = hexcol(col)
    g.nodes["ambK"].outputs[0].default_value = k


def _out(nt, shader):
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(shader, o.inputs['Surface'])
    return o


def _toon(nt, col_socket, rough=0.85, spec=0.2, metal=0.0, coat=0.0, normal=None, sheen=0.0):
    t = nt.nodes.new('ShaderNodeGroup'); t.node_tree = toon_group()
    if isinstance(col_socket, tuple):
        t.inputs['Color'].default_value = col_socket
    else:
        nt.links.new(col_socket, t.inputs['Color'])
    t.inputs['Rough'].default_value = rough; t.inputs['Spec'].default_value = spec
    t.inputs['Metal'].default_value = metal; t.inputs['Coat'].default_value = coat
    t.inputs['Sheen'].default_value = sheen
    if normal is not None:
        nt.links.new(normal, t.inputs['Normal'])
    return t.outputs[0]


def _img(nt, fname, folder=TEX, non_color=False, extend=False, interp='Linear'):
    path = folder / fname
    im = bpy.data.images.get(fname) or bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        im.colorspace_settings.name = 'Non-Color'
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = im
    n.extension = 'EXTEND' if extend else 'REPEAT'
    n.interpolation = interp
    return n


def _uvmap(nt, tile=(1.0, 1.0), rot=0.0, offset=(0.0, 0.0)):
    uv = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0 / tile[0], 1.0 / tile[1], 1.0)
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    mp.inputs['Location'].default_value = (offset[0], offset[1], 0)
    nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
    return mp.outputs[0], uv


def _mul(nt, a, b_):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs['Factor'].default_value = 1
    for s, v in ((6, a), (7, b_)):
        if isinstance(v, tuple):
            m.inputs[s].default_value = v
        else:
            nt.links.new(v, m.inputs[s])
    return m.outputs[2]


def _mottle(nt, col, amt=0.07, scale=0.6, uvsock=None):
    """col x (1 +- amt) large soft noise (object space), so tiled patterns never repeat visibly"""
    if amt <= 0:
        return col
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 3.0; nz.inputs['Roughness'].default_value = 0.5
    nt.links.new(tc.outputs['Object'] if uvsock is None else uvsock, nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7
    mr.inputs['To Min'].default_value = 1 - amt; mr.inputs['To Max'].default_value = 1 + amt
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3):
        nt.links.new(mr.outputs[0], cc.inputs[i])
    return _mul(nt, col, cc.outputs[0])


def _bump(nt, height_sock, strength=0.05, dist=0.002):
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = dist
    nt.links.new(height_sock, bp.inputs['Height'])
    return bp.outputs['Normal']


def flat(name, col, rough=0.85, spec=0.2):
    m, nt = _new(name)
    if nt is None:
        return m
    _out(nt, _toon(nt, hexcol(col), rough, spec))
    return m


def paint(name, col, rough=0.8, plaster=0.35, mottle=0.06, bump=0.06, tile=0.9, spec=0.15):
    """painted plaster: col x roller mottle (plaster.png) + soft noise; a faint bump from the same image"""
    m, nt = _new(name)
    if nt is None:
        return m
    vec, _ = _uvmap(nt, (tile, tile))
    im = _img(nt, "plaster.png", non_color=True); nt.links.new(vec, im.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.55; mr.inputs['From Max'].default_value = 0.95
    mr.inputs['To Min'].default_value = 1 - plaster * 0.5; mr.inputs['To Max'].default_value = 1 + plaster * 0.25
    nt.links.new(im.outputs['Color'], mr.inputs['Value'])
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3):
        nt.links.new(mr.outputs[0], cc.inputs[i])
    col_s = _mottle(nt, _mul(nt, hexcol(col), cc.outputs[0]), mottle)
    nrm = _bump(nt, im.outputs['Color'], bump) if bump else None
    _out(nt, _toon(nt, col_s, rough, spec, normal=nrm))
    return m


def textured(name, tex, tile=(1.0, 1.0), tint=None, mottle=0.07, rough=0.8, spec=0.2, bump=0.0, rot=0.0,
             mottle_scale=0.6, coat=0.0, sheen=0.0):
    """an image texture mapped in metres (one image = tile[0] x tile[1] m)"""
    m, nt = _new(name)
    if nt is None:
        return m
    vec, _ = _uvmap(nt, tile if isinstance(tile, tuple) else (tile, tile), rot)
    im = _img(nt, tex + ".png"); nt.links.new(vec, im.inputs['Vector'])
    col = im.outputs['Color']
    if tint:
        col = _mul(nt, col, hexcol(tint))
    col = _mottle(nt, col, mottle, mottle_scale)
    nrm = None
    if bump:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(im.outputs['Color'], bw.inputs[0])
        nrm = _bump(nt, bw.outputs[0], bump)
    _out(nt, _toon(nt, col, rough, spec, coat=coat, normal=nrm, sheen=sheen))
    return m


def decal(name, tex, folder=TEX, rough=0.9, spec=0.1, alpha=False, mottle=0.0, emit=0.0, sheen=0.0, bump=0.0):
    """an image on 0..1 UVs (a rug, a sign page, a poster); alpha=True cuts out transparent pixels"""
    m, nt = _new(name)
    if nt is None:
        return m
    uv = nt.nodes.new('ShaderNodeTexCoord')
    im = _img(nt, tex if tex.endswith(".png") else tex + ".png", folder, extend=True)
    nt.links.new(uv.outputs['UV'], im.inputs['Vector'])
    col = _mottle(nt, im.outputs['Color'], mottle) if mottle else im.outputs['Color']
    nrm = None
    if bump:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(im.outputs['Color'], bw.inputs[0])
        nrm = _bump(nt, bw.outputs[0], bump, 0.003)
    sh = _toon(nt, col, rough, spec, normal=nrm, sheen=sheen)
    if emit:
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(col, e.inputs['Color']); e.inputs['Strength'].default_value = emit
        a = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(sh, a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1]); sh = a.outputs[0]
    if alpha:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        ms = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(im.outputs['Alpha'], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(sh, ms.inputs[2])
        sh = ms.outputs[0]
    _out(nt, sh)
    return m


def wood(name, col, tile=0.7, rough=0.55, spec=0.3, mottle=0.06, rot=0.0, coat=0.0):
    """painted-look wood: col x drawn grain (grain.png, u = along the grain)"""
    m, nt = _new(name)
    if nt is None:
        return m
    vec, _ = _uvmap(nt, (tile, tile), rot)
    im = _img(nt, "grain.png", non_color=True); nt.links.new(vec, im.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.55; mr.inputs['From Max'].default_value = 0.9
    mr.inputs['To Min'].default_value = 0.78; mr.inputs['To Max'].default_value = 1.04
    nt.links.new(im.outputs['Color'], mr.inputs['Value'])
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3):
        nt.links.new(mr.outputs[0], cc.inputs[i])
    col_s = _mottle(nt, _mul(nt, hexcol(col), cc.outputs[0]), mottle)
    _out(nt, _toon(nt, col_s, rough, spec, coat=coat))
    return m


def fabric(name, col, tile=0.05, rough=0.95, mottle=0.08, sheen=0.4, bump=0.25):
    """woven fabric: col x weave.png (+ bump from it) + sheen"""
    m, nt = _new(name)
    if nt is None:
        return m
    vec, _ = _uvmap(nt, (tile, tile))
    im = _img(nt, "weave.png", non_color=True); nt.links.new(vec, im.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.6; mr.inputs['From Max'].default_value = 0.95
    mr.inputs['To Min'].default_value = 0.8; mr.inputs['To Max'].default_value = 1.05
    nt.links.new(im.outputs['Color'], mr.inputs['Value'])
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3):
        nt.links.new(mr.outputs[0], cc.inputs[i])
    col_s = _mottle(nt, _mul(nt, hexcol(col), cc.outputs[0]), mottle, 0.9)
    nrm = _bump(nt, im.outputs['Color'], bump, 0.001)
    _out(nt, _toon(nt, col_s, rough, 0.05, normal=nrm, sheen=sheen))
    return m


def metal(name, col, rough=0.38, worn=0.35, metal_k=0.75, scratch=True):
    """worn metal: col, darker grime in noise blotches, lighter scuffs; partly metallic, still toon-lit"""
    m, nt = _new(name)
    if nt is None:
        return m
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.75
    c0 = hexcol(col); dk = tuple(v * (1 - worn * 0.6) for v in c0[:3]) + (1,)
    ramp.color_ramp.elements[0].color = c0; ramp.color_ramp.elements[1].color = dk
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    col_s = ramp.outputs['Color']
    nrm = None
    if scratch:
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 18; wv.inputs['Distortion'].default_value = 12
        wv.inputs['Detail'].default_value = 4
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        nrm = _bump(nt, wv.outputs['Fac'], 0.04, 0.001)
    _out(nt, _toon(nt, col_s, rough, 0.5, metal=metal_k, normal=nrm))
    return m


def carpaint(name, col, rough=0.28):
    m, nt = _new(name)
    if nt is None:
        return m
    col_s = _mottle(nt, hexcol(col), 0.04, 1.5)
    _out(nt, _toon(nt, col_s, rough, 0.5, metal=0.25, coat=0.7))
    return m


def plastic(name, col, rough=0.4, spec=0.45):
    return flat(name, col, rough, spec)


def glass(name="glass", tint="#c8d8e8", refl=0.08, dark=0.0):
    """window glass: see-through (thin, no refraction) with a faint fresnel reflection; dark (0..1) darkens what is
    seen through it (night windows)."""
    m, nt = _new(name)
    if nt is None:
        return m
    N, L = nt.nodes, nt.links
    tr = N.new('ShaderNodeBsdfTransparent')
    c = hexcol(tint); k = 1 - dark
    tr.inputs['Color'].default_value = (c[0] * k, c[1] * k, c[2] * k, 1)
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.05
    fr = N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.45
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = refl * 4
    L.new(fr.outputs[0], mul.inputs[0])
    ms = N.new('ShaderNodeMixShader'); L.new(mul.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(gl.outputs[0], ms.inputs[2])
    _out(nt, ms.outputs[0])
    m["kind"] = "glass"
    return m


def glow(name, col, k=6.0, light=None, base=None, off=0.0):
    """an emissive (bulb, lamp shade, screen); light = the L_<name> it belongs to (rigs/shot switch it: strength =
    k when on, off when off). base = a lit colour under the glow (a shade's cloth)."""
    m, nt = _new(name)
    if nt is None:
        return m
    N, L = nt.nodes, nt.links
    e = N.new('ShaderNodeEmission'); e.name = "glowEm"
    e.inputs['Color'].default_value = hexcol(col); e.inputs['Strength'].default_value = k
    sh = e.outputs[0]
    if base:
        t = _toon(nt, hexcol(base), 0.9, 0.1)
        a = N.new('ShaderNodeAddShader'); L.new(t, a.inputs[0]); L.new(sh, a.inputs[1]); sh = a.outputs[0]
    _out(nt, sh)
    m["glow_k"] = k
    m["glow_off"] = off
    if light:
        m["glow_of"] = light
    return m


def sign(name, png, rough=0.85, emit=0.0):
    """a sign page drawn by signs.py (models/assets/dayone/blender/signs/<png>)"""
    return decal(name, png, folder=SIGNS, rough=rough, emit=emit)
