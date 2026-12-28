"""Render settings, sky, sun and the time-of-day rigs (Cycles on CUDA), plus the post chain (bloom, grade, vignette).

Targets (reference report §8, SKILL.md "Lighting and colour"):
  night   violet-blue ambient + warm lamp pools; picture luma ~0.15, sat ~0.6; never a murky dark-blue haze
  morning low warm sun through the front windows (from the south-east), hard orange floor patches; luma ~0.30-0.35
  day     warm sun from the south-west, pastel street; luma ~0.35
  sunset  red-orange key, pink sky, strong lamp blooms; luma ~0.18-0.22
  diner   the bright breath: luma ~0.6, low saturation, a dusky street in the windows
Lights L_<name> carry ["power"] and ["on_<rig>"] (0..1); glow materials follow their light (["glow_of"]) or carry
their own ["on_<rig>"]. A job can override any light per frame (shot.py).
"""
import math

import bpy
from mathutils import Vector

from . import mats
from .common import FRAME, b as tob, hexcol

from .rigdefs import RIGS, light_k  # noqa: E402,F401  (the rig numbers live in rigdefs.py, bpy-free)


def setup(samples=256, res_scale=1.0, threshold=0.008, denoise=True):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'   # OptiX always fails on this PC
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'CUDA'
    cy = sc.cycles
    cy.device = 'GPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = threshold
    cy.use_denoising = denoise
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.denoising_prefilter = 'ACCURATE'
        cy.denoising_quality = 'HIGH'
        cy.denoising_use_gpu = True
    except Exception as ex:
        print("denoise setting:", ex)
    cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 8
    cy.transparent_max_bounces = 24; cy.volume_bounces = 0
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8.0
    cy.blur_glossy = 1.0
    try:
        cy.use_light_tree = True
    except Exception:
        pass
    sc.render.use_persistent_data = True
    sc.render.resolution_x = FRAME["w"]; sc.render.resolution_y = FRAME["h"]
    sc.render.resolution_percentage = int(round(res_scale * 100))
    sc.render.fps = FRAME["fps"]
    sc.render.film_transparent = False
    sc.render.filter_size = 1.2
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    for vt in ('Khronos PBR Neutral', 'AgX', 'Standard'):
        try:
            sc.view_settings.view_transform = vt
            break
        except Exception:
            continue
    sc.view_settings.look = 'None'
    camera(); sun(); world(); compositor()


def camera():
    cam = bpy.data.objects.get("CAM")
    if cam is None:
        cd = bpy.data.cameras.new("CAM"); cam = bpy.data.objects.new("CAM", cd); bpy.context.scene.collection.objects.link(cam)
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24.0; cam.data.sensor_width = 24.0 * FRAME["w"] / FRAME["h"]
    cam.data.clip_start = 0.05; cam.data.clip_end = 600
    bpy.context.scene.camera = cam
    return cam


def look_at(p, target, fov, focus=None, fstop=None, roll=0.0):
    """aim CAM: p and target in three.js coords, fov vertical degrees; focus (m) + fstop enable DOF"""
    cam = bpy.data.objects["CAM"]
    P, T = Vector(tob(p)), Vector(tob(target))
    cam.location = P
    d = (T - P).normalized()
    cam.rotation_mode = 'QUATERNION'
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_quaternion = q
    cam.data.lens = 12.0 / math.tan(math.radians(fov) / 2)
    dof = cam.data.dof
    if focus and fstop:
        dof.use_dof = True; dof.focus_distance = focus; dof.aperture_fstop = fstop
        dof.aperture_blades = 0
    else:
        dof.use_dof = False
    return cam


def sun():
    s = bpy.data.objects.get("SUN")
    if s is None:
        ld = bpy.data.lights.new("SUN", 'SUN'); s = bpy.data.objects.new("SUN", ld); bpy.context.scene.collection.objects.link(s)
    return s


def world():
    w = bpy.data.worlds.get("SKY") or bpy.data.worlds.new("SKY")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputWorld')
    tc = N.new('ShaderNodeTexCoord')
    nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L.new(tc.outputs['Generated'], nrm.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs[0], sep.inputs[0])
    el = N.new('ShaderNodeMath'); el.operation = 'ARCSINE'; L.new(sep.outputs[2], el.inputs[0])
    deg = N.new('ShaderNodeMath'); deg.operation = 'MULTIPLY'; deg.inputs[1].default_value = 180 / math.pi / 50.0; deg.use_clamp = True
    L.new(el.outputs[0], deg.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); ramp.name = "skyRamp"; ramp.color_ramp.interpolation = 'EASE'; L.new(deg.outputs[0], ramp.inputs[0])
    zc = N.new('ShaderNodeMath'); zc.operation = 'MAXIMUM'; zc.inputs[1].default_value = 0.03; L.new(sep.outputs[2], zc.inputs[0])
    px = N.new('ShaderNodeMath'); px.operation = 'DIVIDE'; L.new(sep.outputs[0], px.inputs[0]); L.new(zc.outputs[0], px.inputs[1])
    py = N.new('ShaderNodeMath'); py.operation = 'DIVIDE'; L.new(sep.outputs[1], py.inputs[0]); L.new(zc.outputs[0], py.inputs[1])
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(px.outputs[0], cmb.inputs[0]); L.new(py.outputs[0], cmb.inputs[1])
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 0.8; noise.inputs['Detail'].default_value = 5
    noise.inputs['Roughness'].default_value = 0.5
    L.new(cmb.outputs[0], noise.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.55; cr.color_ramp.elements[1].position = 0.62
    cr.color_ramp.interpolation = 'CONSTANT'   # flat-edged cartoon clouds
    L.new(noise.outputs['Fac'], cr.inputs[0])
    hz = N.new('ShaderNodeMapRange'); hz.inputs[1].default_value = 0.03; hz.inputs[2].default_value = 0.14; L.new(sep.outputs[2], hz.inputs[0])
    ca = N.new('ShaderNodeMath'); ca.operation = 'MULTIPLY'; L.new(cr.outputs['Color'], ca.inputs[0]); L.new(hz.outputs[0], ca.inputs[1])
    sh = N.new('ShaderNodeValToRGB'); sh.name = "cloudCol"; L.new(noise.outputs['Fac'], sh.inputs[0])
    sh.color_ramp.elements[0].position = 0.58; sh.color_ramp.elements[1].position = 0.75
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    L.new(ca.outputs[0], mixc.inputs['Factor']); L.new(ramp.outputs['Color'], mixc.inputs[6]); L.new(sh.outputs['Color'], mixc.inputs[7])
    et = N.new('ShaderNodeRGB'); et.name = "envTint"; et.outputs[0].default_value = (1, 1, 1, 1)
    tinted = N.new('ShaderNodeMix'); tinted.data_type = 'RGBA'; tinted.blend_type = 'MULTIPLY'; tinted.inputs['Factor'].default_value = 1
    L.new(mixc.outputs[2], tinted.inputs[6]); L.new(et.outputs[0], tinted.inputs[7])
    lp = N.new('ShaderNodeLightPath')
    pick = N.new('ShaderNodeMix'); pick.data_type = 'RGBA'
    L.new(lp.outputs['Is Camera Ray'], pick.inputs['Factor']); L.new(tinted.outputs[2], pick.inputs[6]); L.new(mixc.outputs[2], pick.inputs[7])
    bg = N.new('ShaderNodeBackground'); L.new(pick.outputs[2], bg.inputs['Color'])
    envk = N.new('ShaderNodeValue'); envk.name = "envK"
    camk = N.new('ShaderNodeValue'); camk.name = "camK"; camk.outputs[0].default_value = 1.0
    mk = N.new('ShaderNodeMix'); mk.data_type = 'FLOAT'
    L.new(lp.outputs['Is Camera Ray'], mk.inputs['Factor']); L.new(envk.outputs[0], mk.inputs[2]); L.new(camk.outputs[0], mk.inputs[3])
    L.new(mk.outputs[0], bg.inputs['Strength'])
    L.new(bg.outputs[0], out.inputs['Surface'])


def _sock(node, name, kind=None):
    for s in node.inputs:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(f"{node.bl_idname} has no input {name}")


def _set(node, name, v, kind=None):
    try:
        _sock(node, name, kind).default_value = v
    except Exception as ex:
        print(f"COMPOSITOR SETTING FAILED {node.bl_idname}.{name} = {v!r}: {ex}", flush=True)


def compositor(bloom=0.4, vignette=0.28, image_path=None):
    """bloom (Glare/Bloom, HDR threshold) -> mild grade -> vignette. image_path: read a plate EXR instead of the
    render layers (the renderer's composite step builds its own tree in shot.py)."""
    sc = bpy.context.scene
    ng = bpy.data.node_groups.get("COMP") or bpy.data.node_groups.new("COMP", 'CompositorNodeTree')
    sc.compositing_node_group = ng
    N, L = ng.nodes, ng.links
    for n in list(N):
        N.remove(n)
    rl = N.new('CompositorNodeRLayers'); rl.name = "RL"
    gl = N.new('CompositorNodeGlare'); gl.name = "GLARE"
    _set(gl, "Type", 'Bloom'); _set(gl, "Quality", 'High')
    for k, v in (("Threshold", 1.0), ("Strength", bloom), ("Size", 0.55), ("Saturation", 1.0)):
        _set(gl, k, v)
    L.new(rl.outputs['Image'], _sock(gl, "Image"))
    img = gl.outputs['Image']
    cb = N.new('CompositorNodeColorBalance'); cb.name = "GRADE"
    L.new(img, _sock(cb, "Image"))
    _set(cb, "Lift", (0.99, 0.985, 1.02, 1), 'RGBA')
    _set(cb, "Gain", (1.02, 1.0, 0.97, 1), 'RGBA')
    img = cb.outputs['Image']
    hs = N.new('CompositorNodeHueSat'); hs.name = "SAT"
    L.new(img, _sock(hs, "Image")); _set(hs, "Saturation", 1.0)
    img = hs.outputs['Image']
    em = N.new('CompositorNodeEllipseMask')
    _set(em, "Size", (1.3, 1.15)); _set(em, "Position", (0.5, 0.5))
    bl = N.new('CompositorNodeBlur')
    _set(bl, "Size", (int(120 * FRAME["h"] / 1080),) * 2)
    L.new(em.outputs[0], _sock(bl, "Image"))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.name = "VIGNETTE"
    mx.inputs['Factor'].default_value = vignette
    L.new(img, mx.inputs[6]); L.new(bl.outputs[0], mx.inputs[7])
    out = N.new('NodeGroupOutput')
    if not ng.interface.items_tree:
        ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    L.new(mx.outputs[2], out.inputs[0])
    return ng


def apply_rig(name, lights_override=None):
    """sun, sky, ambient, exposure, bloom and the practicals' rest state for a rig"""
    r = RIGS[name]
    s = bpy.data.objects["SUN"]
    d = Vector(tob(r["sun"])).normalized()
    s.rotation_mode = 'QUATERNION'
    s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    s.data.color = hexcol(r["sunCol"])[:3]; s.data.energy = r["sunI"]; s.data.angle = math.radians(r["sunAngle"])
    w = bpy.context.scene.world.node_tree
    ramp = w.nodes["skyRamp"].color_ramp
    while len(ramp.elements) > 2:
        ramp.elements.remove(ramp.elements[-1])
    for i, (c, e) in enumerate(zip(r["sky"], r["skyE"])):
        el = ramp.elements[i] if i < 2 else ramp.elements.new(e / 50)
        el.position = e / 50; el.color = hexcol(c)
    cc = w.nodes["cloudCol"].color_ramp
    cc.elements[0].color = hexcol(r["cloud"][1]); cc.elements[1].color = hexcol(r["cloud"][0])
    w.nodes["envK"].outputs[0].default_value = r["env"]
    w.nodes["envTint"].outputs[0].default_value = hexcol(r.get("envTint", "#ffffff"))
    mats.set_ambient(r["amb"], r["ambK"])
    sc = bpy.context.scene
    sc.view_settings.exposure = r["exposure"]
    ng = sc.compositing_node_group
    if ng and "GLARE" in ng.nodes:
        _set(ng.nodes["GLARE"], "Strength", r["bloom"])
        _set(ng.nodes["SAT"], "Saturation", r["look_sat"])
    practicals(name, lights_override or {})
    sc["rig"] = name


def practicals(rig, override):
    """L_<name>: energy = power x on-level (override {name: level}); glow materials follow"""
    level = {}
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith("L_") and "power" in o:
            nm = o.get("light", o.name[2:])          # several lamps can share one logical light (a car's two beams)
            k = float(override.get(nm, o.get("on_" + rig, 0.0)))
            level[nm] = k
            o.data.energy = o["power"] * k * light_k(rig, nm)
            o.hide_render = k <= 0.0
    for m in bpy.data.materials:
        em = m.node_tree.nodes.get("glowEm") if m.use_nodes and m.node_tree else None
        if em is None or "glow_k" not in m:
            continue
        if "glow_of" in m:
            k = level.get(m["glow_of"], 0.0)
        else:
            k = float(m.get("on_" + rig, 1.0))
        em.inputs['Strength'].default_value = m["glow_k"] * k + m.get("glow_off", 0.0)
    return level
