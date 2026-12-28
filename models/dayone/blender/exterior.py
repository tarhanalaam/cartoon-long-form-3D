"""Outside `home` (room `driveway`): the house's roof and front trim, the front lawn and path, the driveway, the
sidewalk, the curb, the street, the street lamp, a row of pastel houses across the street, trees, a fence, a far
ground plane. Seen through every front window and in the driveway scenes.
"""
import math

import bpy
import numpy as np

from . import geo, ink, mats, props as Pp
from .common import b as tob, hexcol
from . import plan as P

R = np.random.default_rng(31)


def grass_mat(name="grass", col="#5f8a4a"):
    m, nt = mats._new(name)
    if nt is None:
        return m
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = hexcol("#4f7a3e"); ramp.color_ramp.elements[1].color = hexcol("#7aa058")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    # mowing stripes along x (1.2 m)
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    wv = N.new('ShaderNodeMath'); wv.operation = 'SINE'
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = math.pi / 1.2
    L.new(sep.outputs['Y'], mul.inputs[0]); L.new(mul.outputs[0], wv.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['To Min'].default_value = 0.94; mr.inputs['To Max'].default_value = 1.05
    L.new(wv.outputs[0], mr.inputs['Value'])
    cc = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(mr.outputs[0], cc.inputs[i])
    col_s = mats._mul(nt, ramp.outputs['Color'], cc.outputs[0])
    fine = N.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 60; L.new(tc.outputs['Object'], fine.inputs['Vector'])
    nrm = mats._bump(nt, fine.outputs['Fac'], 0.15, 0.01)
    mats._out(nt, mats._toon(nt, col_s, 0.95, 0.05, normal=nrm))
    return m


def asphalt():
    m, nt = mats._new("asphalt")
    if nt is None:
        return m
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.2; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = hexcol("#4a4a54"); ramp.color_ramp.elements[1].color = hexcol("#5e5e68")
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    mats._out(nt, mats._toon(nt, ramp.outputs['Color'], 0.9, 0.1))
    return m


def window_glow(name, on):
    """lit windows of the houses across the street: warm emission, on-level per rig stored on the material"""
    m = mats.glow(name, "#ffcf8a", 3.0, base="#2a2a3a")
    for k, v in on.items():
        m["on_" + k] = v
    return m


def house(name, x, z, w, d, col, roof="#7a4a4a", seed=0, facing=-1):
    """a two-window bungalow across the street, front facing -z (toward our house)"""
    r = np.random.default_rng(seed)
    g = Pp.grp(name, (x, 0, z), 0)
    sid = mats.textured("siding_" + col.strip("#"), "siding", tile=(1.8, 1.8), tint=col, mottle=0.05, rough=0.85)
    trim = mats.wood("trim_f0ebe0", "#f0ebe0", tile=1.2, rough=0.45)
    rf = mats.textured("roof_" + roof.strip("#"), "shingles", tile=(1.6, 1.6), tint=roof, mottle=0.08, rough=0.9)
    hgt = 3.0
    body = geo.box(name + ".body", [-w / 2, 0, -d / 2, w / 2, hgt, d / 2], sid)
    Pp.put(g, body, inked=True, angle=40)
    # gable roof, ridge along x
    ov = 0.45
    ridge = hgt + d * 0.36
    V = [(-w / 2 - ov, hgt - 0.15, -d / 2 - ov), (w / 2 + ov, hgt - 0.15, -d / 2 - ov), (w / 2 + ov, ridge, 0), (-w / 2 - ov, ridge, 0),
         (-w / 2 - ov, hgt - 0.15, d / 2 + ov), (w / 2 + ov, hgt - 0.15, d / 2 + ov)]
    F = [[0, 3, 2, 1], [4, 5, 2, 3]]
    uv = [(V[k][0], V[k][1] + V[k][2]) for f in F for k in f]
    ro = geo.mesh(name + ".roof", V, F, [rf], uv)
    ro.modifiers.new("t", 'SOLIDIFY').thickness = 0.12
    Pp.put(g, ro, inked=True, angle=30)
    gab = geo.mesh(name + ".gable", [(-w / 2, hgt, -d / 2), (-w / 2, ridge - 0.1, 0), (-w / 2, hgt, d / 2), (w / 2, hgt, -d / 2), (w / 2, ridge - 0.1, 0), (w / 2, hgt, d / 2)],
                   [[0, 2, 1], [3, 4, 5]], [sid], [(0, 0), (1, 0), (0.5, 1), (0, 0), (1, 0), (0.5, 1)])
    Pp.put(g, gab, inked=False)
    fz = -d / 2 * (1 if facing < 0 else -1)
    wg = window_glow("winglow_" + str(seed % 3), dict(night=1.0 if seed % 2 == 0 else 0.0, morning=0.0, day=0.0, sunset=0.6 if seed % 3 == 0 else 0.0))
    dk = mats.glass("glass_far", "#9ab0c8", refl=0.25, dark=0.55)
    for k, wx in enumerate((-w * 0.28, w * 0.28)):
        Pp.B(g, name + ".wframe", [wx - 0.62, 0.9, fz - 0.06, wx + 0.62, 2.25, fz], trim, bevel=0.01)
        pane = geo.box(name + ".pane", [wx - 0.54, 0.98, fz - 0.07, wx + 0.54, 2.17, fz - 0.06], wg if (k == 0 and seed % 2 == 0) else dk)
        Pp.put(g, pane, inked=False)
        Pp.B(g, name + ".mullion", [wx - 0.02, 0.98, fz - 0.085, wx + 0.02, 2.17, fz - 0.07], trim, bevel=0.0)
        Pp.B(g, name + ".mullion2", [wx - 0.54, 1.56, fz - 0.085, wx + 0.54, 1.6, fz - 0.07], trim, bevel=0.0)
        for sx in (-1, 1):   # shutters
            sh = mats.wood("shutter_" + roof.strip("#"), roof, tile=0.6)
            Pp.B(g, name + ".shutter", [wx + sx * 0.66 - 0.16, 0.9, fz - 0.05, wx + sx * 0.66 + 0.16, 2.25, fz - 0.02], sh, bevel=0.005)
    door = mats.wood("door_far_" + str(seed), ["#3a5a7a", "#8a3a3a", "#3a6a4a", "#f0ebe0"][seed % 4], tile=0.8)
    Pp.B(g, name + ".door", [-0.48, 0, fz - 0.05, 0.48, 2.1, fz], door, bevel=0.006)
    Pp.B(g, name + ".step", [-0.9, 0, fz - 0.9, 0.9, 0.18, fz], mats.paint("step", "#b8b0a4"), bevel=0.01)
    Pp.B(g, name + ".chimney", [w * 0.25, ridge - 0.8, -0.4, w * 0.25 + 0.6, ridge + 0.6, 0.2], mats.textured("brick", "tile_kitchen", tile=(0.6, 0.6), tint="#a05a48"), bevel=0.01)
    return g


def tree(name, loc, h=5.0, r=1.6, col="#5a8a4a", seed=0):
    g = Pp.grp(name, loc, 0)
    tr = mats.wood("bark", "#5a4232", tile=0.5, rot=1.5708)
    lf = mats.flat("foliage_" + col.strip("#"), col, 0.9, 0.05)
    lf2 = mats.flat("foliage_" + col.strip("#") + "_dk", Pp._shade(col, 0.82), 0.9, 0.05)
    Pp.CY(g, name + ".trunk", (0, 0, 0), 0.16, h * 0.55, tr, n=10, r2=0.1, hull=0.006)
    rr = np.random.default_rng(seed)
    for k in range(4):
        s = r * rr.uniform(0.55, 0.85)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=s)
        ob = bpy.context.active_object
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        (geo._CTX["coll"] or bpy.context.scene.collection).objects.link(ob)
        ob.location = tob((rr.uniform(-0.6, 0.6) * r * 0.6, h * 0.62 + rr.uniform(-0.3, 0.5) * r * 0.6, rr.uniform(-0.6, 0.6) * r * 0.6))
        ob.data.materials.append(lf if k % 2 == 0 else lf2)
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        ob.name = name + ".leaves"
        if geo._CTX["room"]:
            ob["room"] = geo._CTX["room"]
        Pp.put(g, ob, inked=False, hull=0.03)
    return g


def street_lamp(name, loc, light_name="street_lamp"):
    g = Pp.grp(name, loc, 180)
    m = mats.metal("lamppost", "#3a4048", 0.4, 0.3)
    Pp.CY(g, name + ".post", (0, 0, 0), 0.07, 4.3, m, n=12, r2=0.05, hull=0.006)
    Pp.CY(g, name + ".base", (0, 0, 0), 0.14, 0.5, m, n=12, r2=0.1, hull=0.006)
    arm = geo.box(name + ".arm", [-0.04, 4.2, -0.04, 0.04, 4.28, 1.0], m)
    Pp.put(g, arm, inked=True)
    head = geo.box(name + ".head", [-0.22, 4.05, 0.75, 0.22, 4.25, 1.25], m)
    Pp.put(g, head, inked=True)
    gl = mats.glow("lamp_" + light_name, "#ffc070", 18.0, light=light_name)
    ln = Pp.B(g, name + ".lens", [-0.18, 4.02, 0.79, 0.18, 4.06, 1.21], gl, bevel=0, inked=False)
    ln.visible_shadow = False
    L = Pp.light(light_name, (0, 3.95, 1.0), 2500, "#ffb468", 0.15, on=dict(night=1.0, morning=0.0, day=0.0, sunset=0.8))
    L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((0, 3.95, 1.0))
    return g


def roof_and_trim(c):
    """the house's gable roof, fascia, the porch light by the front door, the garage's flat roof + false front"""
    rf = mats.textured("roof_5a4a5a", "shingles", tile=(1.6, 1.6), tint="#5a4a5a", mottle=0.08, rough=0.9)
    trim = mats.wood("trim_f0ebe0", "#f0ebe0", tile=1.2, rough=0.45)
    sid = mats.textured("ext_siding", "siding", tile=(1.8, 1.8), tint="#9fb2c6", mottle=0.06, rough=0.8)
    x0, x1, z0, z1 = -2.8 - 0.4, 11.8 + 0.4, -11.2 - 0.45, 0.2 + 0.45
    eave, ridge, zr = 2.82, 5.0, -5.5
    V = [(x0, eave, z0), (x1, eave, z0), (x1, ridge, zr), (x0, ridge, zr), (x0, eave, z1), (x1, eave, z1)]
    F = [[0, 3, 2, 1], [4, 5, 2, 3]]
    uv = [(V[k][0], V[k][1] * 1.6 + V[k][2]) for f in F for k in f]
    ro = geo.mesh("house.roof", V, F, [rf], uv, coll=c)
    ro.modifiers.new("t", 'SOLIDIFY').thickness = 0.15
    ro["room"] = "driveway"
    ink.edges(ro, angle=30)
    for gx in (-2.8, 11.8):
        gb = geo.mesh("house.gable", [(gx, 2.7, -11.2), (gx, ridge - 0.05, zr), (gx, 2.7, 0.2)], [[0, 2, 1]], [sid],
                      [(-11.2, 2.7), (zr, ridge), (0.2, 2.7)], coll=c)
        gb["room"] = "driveway"
        gb.modifiers.new("t", 'SOLIDIFY').thickness = 0.2
    fa = geo.box("house.fascia", [x0, eave - 0.22, z1 - 0.04, x1, eave, z1], trim, coll=c)
    ink.edges(fa, angle=40)
    fa["room"] = "driveway"
    gut = mats.metal("gutter", "#e8e4dc", 0.4, 0.2, metal_k=0.2)
    gu = geo.box("house.gutter", [x0, eave - 0.3, z1, x1, eave - 0.18, z1 + 0.12], gut, coll=c)
    ink.edges(gu, angle=40); gu["room"] = "driveway"
    # front door: exterior casing, a step, a porch light
    for bb in ([0.58, 0.0, 0.2, 0.70, 2.24, 0.25], [1.66, 0.0, 0.2, 1.78, 2.24, 0.25], [0.55, 2.12, 0.2, 1.81, 2.28, 0.26]):
        o = geo.box("house.door_trim", bb, trim, coll=c, bevel=0.004); ink.edges(o, angle=40); o["room"] = "driveway"
    st = geo.box("house.step", [0.45, -0.02, 0.2, 1.9, 0.06, 0.85], mats.paint("concrete_step", "#b0aaa0"), coll=c, bevel=0.01)
    ink.edges(st, angle=40); st["room"] = "driveway"
    with geo.room("driveway", c):
        g = Pp.grp("house.porchlight", (2.0, 1.95, 0.24), 0)
        Pp.B(g, "porch.box", [-0.07, -0.12, 0.0, 0.07, 0.12, 0.06], mats.metal("porch_metal", "#2a2a30", 0.4, 0.2), bevel=0.005)
        pl = Pp.B(g, "porch.lens", [-0.05, -0.09, 0.06, 0.05, 0.09, 0.1], mats.glow("lens_porch", "#ffd8a0", 8.0, light="porch_light"), bevel=0.004, inked=False)
        pl.visible_shadow = False
        L = Pp.light("porch_light", (0, 0, 0.22), 90, "#ffcf90", 0.05, on=dict(night=1.0, morning=0.0, day=0.0, sunset=0.5))
        L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((0, 0, 0.22))
        # window boxes / shrubs along the front
        shrub = mats.flat("shrub", "#4a7a42", 0.9)
        for k, x in enumerate((2.4, 3.3, 4.2, 5.5, 6.6, 7.7, 8.8, 9.9, 10.9)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.38 + 0.08 * (k % 3))
            ob = bpy.context.active_object
            for cc in list(ob.users_collection):
                cc.objects.unlink(ob)
            c.objects.link(ob)
            ob.location = tob((x, 0.25, 0.75)); ob.scale = (1.2, 0.9, 0.8)
            ob.data.materials.append(shrub); ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
            ob.name = "house.shrub"; ob["room"] = "driveway"
            ink.hull(ob, 0.012)
    # garage flat roof + false front (the HALE AUTO sign mount)
    gr = geo.box("garage.roof", [11.6, 3.4, -9.3, 18.7, 3.6, 0.3], mats.paint("garage_roof", "#6a6660"), coll=c)
    gr["room"] = "driveway"
    ff = geo.box("garage.false_front", [11.6, 3.4, 0.2, 18.7, 4.4, 0.36], sid, coll=c, fmats=[sid, sid, trim, trim, trim, trim])
    ff["room"] = "driveway"
    cap = geo.box("garage.ff_cap", [11.5, 4.4, 0.15, 18.8, 4.5, 0.42], trim, coll=c)
    ink.edges(cap, angle=40); cap["room"] = "driveway"


def ground(c):
    with geo.room("driveway", c):
        g = grass_mat()
        # front lawn (house front at z = 0.2) and the far ground
        o = geo.box("out.lawn", [-60.0, -0.08, 0.2, 80.0, -0.02, 9.0], g); o["walkable"] = True
        far = geo.box("out.far_ground", [-80.0, -0.1, 19.6, 100.0, -0.02, 90.0], g); far["walkable"] = True
        back = geo.box("out.back_ground", [-80.0, -0.1, -60.0, 100.0, -0.02, 0.2], g)
        back["walkable"] = True
        conc = mats.textured("concrete_out", "concrete", tile=(4.0, 4.0), tint="#d8d4cc", mottle=0.06, rough=0.85)
        dw = geo.box("out.driveway", [11.6, -0.06, 0.2, 18.6, 0.0, 10.6], conc); dw["walkable"] = True
        pv = mats.textured("pavers", "tile_kitchen", tile=(1.2, 1.2), tint="#c8bcae", mottle=0.08, rough=0.9)
        path = geo.box("out.path", [0.7, -0.06, 0.85, 1.65, -0.005, 9.0], pv); path["walkable"] = True
        sw = mats.textured("sidewalk", "tile_kitchen", tile=(3.0, 3.0), tint="#d0ccc4", mottle=0.06, rough=0.85)
        s1 = geo.box("out.sidewalk", [-60.0, -0.06, 9.0, 80.0, 0.0, 10.5], sw); s1["walkable"] = True
        curb = mats.paint("curb", "#b8b4ac", plaster=0.3)
        cb = geo.box("out.curb", [-60.0, -0.2, 10.5, 80.0, 0.0, 10.65], curb); ink.edges(cb, angle=40)
        st = geo.box("out.street", [-60.0, -0.22, 10.65, 80.0, -0.15, 17.95], asphalt()); st["walkable"] = True
        lm = mats.flat("lane_paint", "#e8d890", 0.8)
        for x in range(-40, 70, 6):
            geo.box("out.lane", [x, -0.149, 14.24, x + 3.0, -0.148, 14.36], lm)
        cb2 = geo.box("out.curb2", [-60.0, -0.2, 17.95, 80.0, 0.0, 18.1], curb); ink.edges(cb2, angle=40)
        s2 = geo.box("out.sidewalk2", [-60.0, -0.06, 18.1, 80.0, 0.0, 19.6], sw)
        # a low picket fence along the front lawn, open at the path and the driveway
        fm = mats.wood("picket", "#f0ebe0", tile=0.6, rough=0.6)
        for (xa, xb) in ((-8.0, 0.5), (1.85, 11.4)):
            fg = Pp.grp("out.fence", (0, 0, 8.7), 0)
            Pp.B(fg, "out.fence.rail", [xa, 0.35, -0.02, xb, 0.42, 0.02], fm, bevel=0.003)
            Pp.B(fg, "out.fence.rail2", [xa, 0.72, -0.02, xb, 0.79, 0.02], fm, bevel=0.003)
            x = xa
            while x < xb:
                Pp.put(fg, geo.prism("out.picket", [(x, -0.012), (x + 0.07, -0.012), (x + 0.07, 0.012), (x, 0.012)], 0.0, 0.92, fm), inked=True, angle=40)
                x += 0.14
        street_lamp("out.streetlamp", (8.6, 0, 9.95))
        cols = ["#f2b8c0", "#f6e0a0", "#b8e0c8", "#c8b8e8", "#f6c8a0", "#a8d0e8", "#f0d0d8"]
        roofs = ["#6a4a5a", "#5a5a6a", "#7a5a4a", "#4a5a6a", "#6a4a4a", "#5a4a6a", "#7a6a5a"]
        xs = [-14.0, -4.5, 5.0, 14.5, 24.0, 33.5, -23.5]
        for k, x in enumerate(xs):
            house(f"out.house{k}", x, 25.5, 7.4, 7.0, cols[k], roofs[k], seed=k)
        for k, (x, z) in enumerate(((-9.3, 21.0), (0.3, 21.2), (9.8, 21.0), (19.2, 21.3), (28.7, 21.0), (-3.0, 7.2), (14.2, 12.0 - 2.5))):
            if k == 6:
                continue
            tree(f"out.tree{k}", (x, 0, z), h=5.2 if k < 5 else 4.2, r=1.7 if k < 5 else 1.4, col=["#5a8a4a", "#6a9a50", "#4f7f45"][k % 3], seed=k)
        # distant tree line beyond the houses
        for k in range(26):
            x = -40 + k * 5.2 + R.uniform(-1, 1)
            tree(f"out.bgtree{k}", (x, 0, 36 + R.uniform(0, 6)), h=R.uniform(6, 9), r=R.uniform(2.0, 2.8), col=["#4a7a4a", "#5a8a5a", "#3f6f4a"][k % 3], seed=100 + k)
