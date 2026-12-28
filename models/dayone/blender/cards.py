"""Character cards in the Blender scene: the cast's flat 2D figures as camera-facing planes.

Design space (contracts §2/§7): 600x1000 units, soles at (300, 975), the figure 950 units crown to soles; metres
per unit = heightM / 950. A card is an upright plane through its soles, turned about +y to face the camera;
`lie` cards are laid on the floor along a head direction and tilted slightly up toward the camera (default 25 deg,
the user's choice) so the body reads. Cards are emission (image x rig tint), cut out by alpha, seen by the camera
only (no shadows, no bounce, no ink); a soft contact shadow sits on the floor under each one.
"""
import math

import bpy
from mathutils import Matrix, Vector

from .common import b as tob, hexcol

UNIT = 1.0 / 950.0
LIE_TILT = 25.0


def card_mat(name, image_path, seq=False):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    tc = N.new('ShaderNodeTexCoord')
    it = N.new('ShaderNodeTexImage'); it.name = "IMG"; it.interpolation = 'Cubic'; it.extension = 'CLIP'
    img = bpy.data.images.load(str(image_path), check_existing=False)
    img.alpha_mode = 'STRAIGHT'
    if seq:
        img.source = 'SEQUENCE'
    it.image = img
    L.new(tc.outputs['UV'], it.inputs['Vector'])
    tint = N.new('ShaderNodeRGB'); tint.name = "TINT"; tint.outputs[0].default_value = (1, 1, 1, 1)
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(it.outputs['Color'], mul.inputs[6]); L.new(tint.outputs[0], mul.inputs[7])
    em = N.new('ShaderNodeEmission'); L.new(mul.outputs[2], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    tr = N.new('ShaderNodeBsdfTransparent')
    dim = N.new('ShaderNodeMath'); dim.name = "ALPHA"; dim.operation = 'MULTIPLY'; dim.inputs[1].default_value = 1.0
    L.new(it.outputs['Alpha'], dim.inputs[0])
    ms = N.new('ShaderNodeMixShader'); L.new(dim.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    o = N.new('ShaderNodeOutputMaterial'); L.new(ms.outputs[0], o.inputs['Surface'])
    return m


def make_card(name, image_path, coll=None, seq=False):
    """a plane in local Blender coords: x -300..300 units, z -25..975 units (soles at the origin), facing local -Y"""
    me = bpy.data.meshes.new(name)
    s = UNIT
    V = [(-300 * s, 0, -25 * s), (300 * s, 0, -25 * s), (300 * s, 0, 975 * s), (-300 * s, 0, 975 * s)]
    me.from_pydata(V, [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UVMap")
    for li, (u, v) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = (u, v)
    me.materials.append(card_mat(name + "_mat", image_path, seq))
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(ob, attr, False)
    ob["kind"] = "card"
    return ob


def place(ob, p, heightM, cam_pos, lie=None, lift=0.0):
    """soles at p (three.js); scale to heightM; face the camera (cam_pos three.js).
    lie: None, True, or dict(head="left"|"right" | yaw=deg (three.js yaw of the head direction), tilt=deg)"""
    k = heightM
    P = Vector(tob(p))
    C = Vector(tob(cam_pos))
    to_cam = C - P
    h = Vector((to_cam.x, to_cam.y, 0.0))
    if h.length < 1e-6:
        h = Vector((0, -1, 0))
    h.normalize()
    if not lie:
        # local -Y must point at the camera (horizontally): rotation about Blender z
        yaw = math.atan2(-h.x, h.y) + math.pi
        ob.matrix_world = Matrix.Translation(P + Vector((0, 0, lift))) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4)
        return ob
    opts = lie if isinstance(lie, dict) else {}
    tilt = math.radians(opts.get("tilt", LIE_TILT))
    right = Vector((h.y, -h.x, 0.0)) * -1.0      # camera's right, horizontal (h points toward the camera)
    right = Vector((-h.y, h.x, 0.0))
    if "yaw" in opts:
        a = math.radians(opts["yaw"])
        d = Vector(tob((math.sin(a), 0.0, math.cos(a))))
    else:
        d = right if opts.get("head", "right") == "right" else -right
    d = Vector((d.x, d.y, 0.0)).normalized()
    side = Vector((0, 0, 1)).cross(d).normalized()      # horizontal, perpendicular to the body
    if side.dot(h) < 0:
        side = -side                                    # the side toward the camera
    n = (Vector((0, 0, 1)) * math.cos(tilt) + side * math.sin(tilt)).normalized()
    Zw = d
    Yw = -n
    Xw = Yw.cross(Zw).normalized()
    Yw = Zw.cross(Xw).normalized()
    R = Matrix((Xw, Yw, Zw)).transposed().to_4x4()
    # keep the body's lower edge on the floor: raise by the tilt over the figure's half-width
    rise = abs(Xw.z) * 150 * UNIT * k + 0.012
    ob.matrix_world = Matrix.Translation(P + Vector((0, 0, rise + lift))) @ R @ Matrix.Scale(k, 4)
    return ob


def set_tint(ob, rgb, alpha=1.0):
    m = ob.data.materials[0]
    m.node_tree.nodes["TINT"].outputs[0].default_value = (rgb[0], rgb[1], rgb[2], 1)
    m.node_tree.nodes["ALPHA"].inputs[1].default_value = alpha


def shadow_mat(strength=0.45):
    name = f"card_shadow_{int(strength * 100)}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    tc = N.new('ShaderNodeTexCoord')
    gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-0.5, -0.5, 0); mp.inputs['Scale'].default_value = (2, 2, 1)
    L.new(tc.outputs['UV'], mp.inputs['Vector']); L.new(mp.outputs[0], gr.inputs['Vector'])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    L.new(gr.outputs['Fac'], pw.inputs[0])
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = -strength; k.inputs[2].default_value = 1.0
    L.new(pw.outputs[0], k.inputs[0])
    cc = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(k.outputs[0], cc.inputs[i])
    tr = N.new('ShaderNodeBsdfTransparent'); L.new(cc.outputs[0], tr.inputs['Color'])
    o = N.new('ShaderNodeOutputMaterial'); L.new(tr.outputs[0], o.inputs['Surface'])
    return m


def make_shadow(name, coll=None, strength=0.45):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UVMap")
    for li, (u, v) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = (u, v)
    me.materials.append(shadow_mat(strength))
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(ob, attr, False)
    ob["kind"] = "card_shadow"
    return ob


def place_shadow(sh, p, heightM, cam_pos, lie=None, ground=0.0, card=None):
    """a soft ellipse under the feet (standing) or under the whole body (lying)"""
    P = Vector(tob(p)); P.z = ground + 0.003
    if lie and card is not None:
        Zw = card.matrix_world.to_3x3() @ Vector((0, 0, 1))
        d = Vector((Zw.x, Zw.y, 0)).normalized()
        centre = P + d * heightM * 0.48
        yaw = math.atan2(d.y, d.x)
        sh.matrix_world = Matrix.Translation(centre) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((heightM * 1.15, 0.55 * heightM * 0.45 + 0.15, 1, 1))
    else:
        w = 0.36 * heightM + 0.12
        sh.matrix_world = Matrix.Translation(P) @ Matrix.Diagonal((w, w * 0.62, 1, 1))
    return sh


def tint_for(rig, p, base=None):
    """a card's light: the rig's base colour + nearby practicals that are on (inverse square, capped), so a card
    never glows in a dark room and warms up next to a lamp. p three.js. Returns linear RGB."""
    from .rigs import RIGS
    B = {"night": (0.50, 0.44, 0.66), "morning": (0.92, 0.82, 0.74), "day": (0.95, 0.92, 0.88),
         "sunset": (0.82, 0.62, 0.62), "diner": (1.0, 0.98, 0.95)}
    c = Vector(base or B.get(rig, (1, 1, 1)))
    P = Vector(tob(p)) + Vector((0, 0, 1.2))
    for o in bpy.data.objects:
        if o.type != 'LIGHT' or not o.name.startswith("L_") or o.hide_render or o.data.energy <= 0:
            continue
        dist = (o.matrix_world.translation - P).length
        e = o.data.energy / (4 * math.pi * max(dist, 0.6) ** 2)
        k = min(0.45, e * 0.12)
        col = Vector(o.data.color)
        c += col * k
    m = max(c)
    if m > 1.05:
        c *= 1.05 / m
    return (c.x, c.y, c.z)
