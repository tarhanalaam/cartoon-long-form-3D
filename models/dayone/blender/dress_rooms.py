"""Dressing of Rosie's room and the bathroom (start of episode 1, bible "Dressing state").

Rosie's room is the one warm, cared-for room in the house: star-and-cloud wallpaper, a made bed with a patchwork quilt
and a plush bunny, fairy lights over the bed, the star nightlight (L_rosie_nightlight), picture books, her drawings
taped up, a desk under the window, the closet with the hidden suitcase (dyns closet_door, suitcase, suitcase_lid),
and the toy truck on the rug with its wheel lying apart (dyns toy_truck, toy_wheel).
  room (inner faces): x -2.6 .. 2.4, z -11.0 .. -6.14; door on the south wall x 0.45-1.33 (hinge at 0.45, swings in);
  window on the west wall z -9.7 .. -8.1, sill 0.85.

The bathroom: a vanity with a real mirror on the north wall (Cycles reflects it; cards are camera-only, so a mirror
shot uses a card with rays "reflection", see world_to_lead.md), the mirror bar light (L_bath_mirror), a tub with a
shower curtain, a toilet, towels.
  room: x 2.54 .. 4.6, z -11.0 .. -6.14; door on the south wall x 3.3-4.12 (hinge at 4.12, swings in).
"""
import math

import bpy

from . import geo, mats, props as Pp
from .common import b as tob, hexcol
from .dress_kitchen import disc

NIGHTLIGHT_ON = dict(night=1.0, morning=0.0, day=0.0, sunset=0.5)
MIRROR_ON = dict(night=1.0, morning=0.6, day=0.0, sunset=0.8)

MARKS = {
    "rosie_room.bed": dict(p=(0.86, 0.0, -9.75), yaw=-90, kind="sit", seat=0.46),
    "rosie_room.bed_lie": dict(p=(1.4, 0.47, -10.05), yaw=180, kind="lie", head=(1.4, 0.55, -10.65)),
    "rosie_room.chair": dict(p=(-1.68, 0.0, -8.9), yaw=-90, kind="sit", seat=0.36),
    "rosie_room.closet": dict(p=(1.35, 0.0, -7.95), yaw=90, kind="stand"),
    "rosie_room.door": dict(p=(0.9, 0.0, -6.75), yaw=180, kind="stand"),
    "bathroom.mirror": dict(p=(3.6, 0.0, -10.05), yaw=180, kind="stand"),
}


def mirror_mat():
    m = bpy.data.materials.get("mirror")
    if m:
        return m
    m, nt = mats._new("mirror")
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = hexcol("#e8eef2"); p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = 0.015
    mats._out(nt, p.outputs[0])
    m["kind"] = "mirror"
    return m


# ================================================================ Rosie's room
def rosie_room(c):
    with geo.room("rosie_room", c):
        bed("rosie.bed", (1.4, 0.0, -10.0))
        nightstand("rosie.nightstand", (2.12, 0.0, -10.72))
        fairy_lights("rosie.fairy", [(0.55, 2.05, -10.97), (0.95, 1.86, -10.97), (1.4, 1.8, -10.97), (1.85, 1.86, -10.97),
                                     (2.25, 2.02, -10.97), (2.37, 1.85, -10.6)])
        closet("rosie.closet", (2.12, 0.0, -7.95))
        desk_area()
        Pp.rug("rosie.rug", (-0.3, 0.0, -8.6), 0, 1.7, 1.15, "rug_rosie")
        toy_truck("toy_truck", (-0.55, 0.0, -8.55), 30)
        toy_wheel("toy_wheel", (-0.12, 0.0, -8.2))
        Pp.bookshelf("rosie.books", (-1.5, 0.0, -10.82), 0, w=0.95, h=1.05, d=0.3, col="#e8dcc8", fill=0.9, seed=31)
        plush("rosie.bear", (-1.75, 1.05, -10.82), "#b08050", 0.16)
        plush("rosie.cat", (-1.3, 1.05, -10.85), "#e8e0d4", 0.13, ears="cat")
        toybox("rosie.toybox", (-2.25, 0.0, -10.2))
        Pp.curtain("rosie.curtain_l", (-2.55, 2.25, -9.95), 90, 0.55, 1.5, "#f2d8a0", folds=6)
        Pp.curtain("rosie.curtain_r", (-2.55, 2.25, -7.85), 90, 0.55, 1.5, "#f2d8a0", folds=6)
        rod = geo.cyl("rosie.rod", (0, 0, 0), 0.01, 2.5, mats.metal("rod_white", "#f0ece4", 0.3, 0.1, scratch=False), n=8)
        rod.rotation_euler[0] = math.radians(90); rod.location = tob((-2.53, 2.26, -7.65))
        Pp.put(Pp.grp("rosie.rod_g", (0, 0, 0), 0), rod, inked=False, hull=0.002)
        # her drawings taped on the wall over the desk, a framed boat print, a ceiling star mobile
        for k, (z, y, rot) in enumerate(((-7.75, 1.55, -5), (-7.45, 1.74, 4), (-7.15, 1.5, -2))):
            dg = Pp.grp(f"rosie.drawing{k}", (-2.6 + 0.002, y, z), 90)
            dg.rotation_euler[1] = math.radians(rot)
            q = geo.quad(f"rosie.drawing{k}.q", [(-0.105, -0.075, 0), (0.105, -0.075, 0), (0.105, 0.075, 0), (-0.105, 0.075, 0)],
                         mats.sign("sign_rosie_drawing", "rosie_drawing.png"))
            Pp.put(dg, q, inked=False)
        Pp.picture("rosie.boat", (2.4, 1.6, -9.6), -90, 0.32, 0.4, "art_boat", frame="#f0e6d0", tilt=0)
        mobile("rosie.mobile", (0.4, 2.7, -8.6))
        Pp.switch_plate("rosie.switch", (0.25, 1.15, -6.14), 180)


def bed(name, loc):
    """a child's bed 0.95 x 1.9 m, headboard against the north wall: white frame, mattress, patchwork quilt, pillow, bunny"""
    g = Pp.grp(name, loc, 0)
    fr = mats.wood("paintwood_f2ece0", "#f2ece0", tile=0.8, rough=0.5, spec=0.3)
    w, l = 0.95, 1.9
    hw, hl = w / 2, l / 2
    Pp.B(g, name + ".head", [-hw - 0.03, 0.0, -hl - 0.04, hw + 0.03, 0.95, -hl], fr, bevel=0.012)
    for k in range(5):                                                   # headboard spindles cut-outs read as slats
        x = -hw + 0.1 + k * (w - 0.2) / 4
        Pp.B(g, name + ".slat", [x - 0.025, 0.55, -hl + 0.001, x + 0.025, 0.88, -hl + 0.012], mats.wood("paintwood_e4d8c4", "#e4d8c4", tile=0.8), bevel=0.003, inked=False)
    Pp.B(g, name + ".foot", [-hw - 0.03, 0.0, hl, hw + 0.03, 0.58, hl + 0.04], fr, bevel=0.012)
    for sx in (-1, 1):
        Pp.B(g, name + ".rail", [sx * hw - 0.025, 0.18, -hl, sx * hw + 0.025, 0.3, hl], fr, bevel=0.006)
    mt = mats.paint("mattress", "#f4f0e8", plaster=0.2, bump=0.05)
    Pp.put(g, Pp.rounded_box(name + ".mattress", [-hw + 0.01, 0.26, -hl + 0.01, hw - 0.01, 0.42, hl - 0.01], mt, 0.04, 3), inked=False, hull=0.003)
    # quilt: the printed top + soft fabric sides that drape over the edges
    qm = mats.decal("quilt", "quilt.png", folder=mats.SIGNS, rough=0.9, sheen=0.4, bump=0.15)
    side = mats.fabric("fab_f4b6c2", "#f4b6c2", tile=0.05)
    qz0 = -hl + 0.38
    Pp.put(g, Pp.rounded_box(name + ".quilt_body", [-hw - 0.04, 0.24, qz0, hw + 0.04, 0.465, hl + 0.02], side, 0.035, 3), inked=False, hull=0.004)
    top = geo.quad(name + ".quilt_top", [(-hw - 0.02, 0.4665, hl), (hw + 0.02, 0.4665, hl), (hw + 0.02, 0.4665, qz0 + 0.02), (-hw - 0.02, 0.4665, qz0 + 0.02)], qm)
    Pp.put(g, top, inked=False)
    Pp.put(g, Pp.rounded_box(name + ".fold", [-hw - 0.045, 0.43, qz0 - 0.02, hw + 0.045, 0.5, qz0 + 0.12], mats.fabric("fab_fbf4e6", "#fbf4e6", tile=0.05), 0.03, 3), inked=False, hull=0.004)
    pm = mats.fabric("fab_fbf4e6", "#fbf4e6", tile=0.05)
    pil = Pp.cushion(g, name + ".pillow", [-0.33, 0.42, -hl + 0.06, 0.33, 0.56, -hl + 0.34], pm, 0.06)
    pil.rotation_euler[0] = math.radians(-8)
    plush_b = plush("rosie.bunny", (0.18, 0.47, -hl + 0.5), "#f0e8e0", 0.13, ears="bunny")
    plush_b.parent = g; plush_b.matrix_parent_inverse.identity(); plush_b.location = tob((0.18, 0.47, -hl + 0.5))
    plush_b.rotation_euler[2] = math.radians(-25)
    return g


def nightstand(name, loc):
    g = Pp.cabinet(name, loc, 0, 0.42, 0.52, 0.36, col="#f2ece0", top="#d8c0a0", doors=0, drawers=2)
    # the star nightlight: a glowing star on a little base (L_rosie_nightlight), a picture book, a cup
    sm = mats.glow("star_glow", "#ffd27a", 6.0, light="rosie_nightlight", base="#f8e0a0", off=0.25)
    star = geo.prism("rosie.star", star_poly(0.085, 0.038), 0.0, 0.04, sm, loc=(0, 0, 0))
    star.rotation_euler[0] = math.radians(90)                            # stand the star up, facing +z
    sg = Pp.grp("rosie.starlamp", (-0.06, 0.55, 0.02), -15)
    sg.parent = g; sg.matrix_parent_inverse.identity(); sg.location = tob((-0.06, 0.55, 0.02))
    star.location = tob((0, 0.11, -0.02))
    Pp.put(sg, star, inked=False, hull=0.003)
    Pp.B(sg, "rosie.starlamp.base", [-0.05, 0.0, -0.04, 0.05, 0.03, 0.04], mats.plastic("star_base", "#f2ece0", 0.3, 0.4), bevel=0.006)
    L = Pp.light("rosie_nightlight", (0, 0, 0), 9.0, "#ffc870", 0.06, on=NIGHTLIGHT_ON)
    L.parent = sg; L.matrix_parent_inverse.identity(); L.location = tob((0, 0.11, 0.05))
    bk = Pp.grp("rosie.picturebook", (0.08, 0.55, 0.02), 20)
    bk.parent = g; bk.matrix_parent_inverse.identity(); bk.location = tob((0.08, 0.55, 0.02))
    Pp.B(bk, "rosie.picturebook.b", [-0.09, 0.0, -0.11, 0.09, 0.015, 0.11], mats.flat("book_cover", "#5a8ad8", 0.6), bevel=0.003)
    return g


def star_poly(r, ri, n=5):
    pts = []
    for k in range(2 * n):
        a = math.pi / 2 + k * math.pi / n
        rr = r if k % 2 == 0 else ri
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def fairy_lights(name, pts):
    """a string of small warm bulbs sagging between nails (glow tied to L_rosie_nightlight: on together)"""
    g = Pp.grp(name, (0, 0, 0), 0)
    wire = mats.flat("fairy_wire", "#3a4a3a", 0.6)
    bulb = mats.glow("fairy_bulb", "#ffd890", 9.0, light="rosie_nightlight", base="#f8e8c0", off=0.3)
    cols = ["#ffd890", "#ffb0c8", "#b8e0ff", "#c8f0b0"]
    k = 0
    for a, b_ in zip(pts, pts[1:]):
        n = 6
        prev = a
        for i in range(1, n + 1):
            t = i / n
            sag = 0.06 * math.sin(math.pi * t)
            p = (a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t - sag, a[2] + (b_[2] - a[2]) * t)
            seg = math.dist(prev, p)
            cy_ = geo.cyl(name + ".w", (0, 0, 0), 0.0025, seg, wire, n=5, caps=False, loc=prev)
            d = [p[j] - prev[j] for j in range(3)]
            from mathutils import Vector
            cy_.rotation_mode = 'QUATERNION'                             # the cylinder's axis (Blender +z) onto d
            cy_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(tob(d)))
            Pp.put(g, cy_, inked=False)
            col = cols[k % len(cols)]
            bm = mats.glow("fairy_" + col.strip("#"), col, 9.0, light="rosie_nightlight", base="#f8f0e0", off=0.3)
            bb = geo.lathe(name + ".b", [(0.0, -0.022), (0.009, -0.016), (0.01, -0.006), (0.004, 0.0), (0.0, 0.0)], (0, 0, 0), bm, n=10, loc=p)
            bb.visible_shadow = False
            Pp.put(g, bb, inked=False)
            prev = p; k += 1
    return g


def closet(name, loc):
    """a built-in closet on the east wall (front facing -x): a hinged door (dyn closet_door) and a fixed panel;
    inside a rail with small dresses, a shelf with folded clothes, and the suitcase on the floor (dyns suitcase,
    suitcase_lid)"""
    g = Pp.grp(name, loc, -90)                                           # local +z = world -x (into the room)
    w, d, h = 1.3, 0.56, 2.2                                             # along world z, depth along x, height
    m = mats.wood("paintwood_f2ece0", "#f2ece0", tile=0.8, rough=0.5, spec=0.3)
    inside = mats.paint("closet_in", "#e4dccb", plaster=0.3, bump=0.04)
    hw = w / 2
    # carcass: sides, top, back (open front), floor
    for bb in ([-hw, 0.0, -d / 2, -hw + 0.02, h, d / 2], [hw - 0.02, 0.0, -d / 2, hw, h, d / 2],
               [-hw, h - 0.02, -d / 2, hw, h, d / 2], [-hw, 0.0, -d / 2, hw, 0.02, d / 2]):
        Pp.B(g, name + ".carcass", bb, m, bevel=0.004)
    Pp.B(g, name + ".back", [-hw, 0.0, -d / 2, hw, h, -d / 2 + 0.01], inside, bevel=0, inked=False)
    Pp.B(g, name + ".lintel", [-hw, 2.0, d / 2 - 0.02, hw, h, d / 2], m, bevel=0.004)
    Pp.B(g, name + ".shelf", [-hw + 0.02, 1.72, -d / 2, hw - 0.02, 1.745, d / 2 - 0.04], m, bevel=0.003)
    # the fixed panel (left part seen from the room = local +x side, toward the north)... the door hinges at the
    # south edge (local x = -hw + 0.02), 0.78 wide; the fixed panel covers the rest
    dw = 0.78
    Pp.B(g, name + ".panel", [-hw + 0.02 + dw, 0.02, d / 2 - 0.02, hw - 0.02, 2.0, d / 2], m, bevel=0.006)
    door = Pp.grp("closet_door", (-hw + 0.02, 0.02, d / 2), 0, dyn="closet_door")
    door.parent = g; door.matrix_parent_inverse.identity(); door.location = tob((-hw + 0.02, 0.02, d / 2))
    door["open_sign"] = -1; door["open_max"] = 100
    Pp.B(door, "closet_door.leaf", [0.0, 0.0, -0.022, dw, 1.98, 0.0], m, bevel=0.006)
    for (ya, yb) in ((0.12, 0.92), (1.06, 1.86)):
        Pp.B(door, "closet_door.panel", [0.08, ya, -0.0005, dw - 0.08, yb, 0.006], mats.wood("paintwood_e8e0d0", "#e8e0d0", tile=0.8), bevel=0.004)
    disc(door, "closet_door.knob", (dw - 0.07, 1.0, 0.0), 0.022, 0.035, mats.metal("knob_brass", "#c8a860", 0.3, 0.1, scratch=False), n=14, hull=0.002)
    # hanging clothes on a rail
    rail = geo.cyl(name + ".rail", (0, 0, 0), 0.012, w - 0.06, mats.metal("rail", "#c8ccd0", 0.3, 0.1, scratch=False), n=8)
    rail.rotation_euler[1] = math.radians(90)
    rail.location = tob((-hw + 0.03, 1.62, 0.0))
    rail.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, rail, inked=False, hull=0.002)
    # two winter coats (thick; the suitcase hides under and behind them) and dresses
    for k, (x, col, ln, th) in enumerate(((-0.5, "#3f5f9a", 0.98, 0.06), (-0.34, "#b8d8f0", 0.58, 0.02), (-0.2, "#c8473c", 0.92, 0.06),
                                      (-0.04, "#f8e0a0", 0.66, 0.02), (0.12, "#c8e6c0", 0.5, 0.02), (0.3, "#e0c8f0", 0.6, 0.02))):
        dm = mats.fabric("fab_" + col.strip("#"), col, tile=0.04)
        V = [(-0.03, 0.0, -0.04), (0.03, 0.0, -0.04), (0.03, 0.0, 0.04), (-0.03, 0.0, 0.04),
             (-th, -ln, -0.17), (th, -ln, -0.17), (th, -ln, 0.17), (-th, -ln, 0.17)]
        F = [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2]]
        dress = geo.outward(geo.mesh(name + f".dress{k}", V, F, [dm], [(v[0] + v[2], v[1]) for f in F for v in (V[i] for i in f)]))
        dress.location = tob((x, 1.58, 0.0))
        dress.modifiers.new("b", 'BEVEL').width = 0.02
        Pp.put(g, dress, inked=False, hull=0.003)
        Pp.B(g, name + f".hanger{k}", [x - 0.004, 1.58, -0.09, x + 0.004, 1.62, 0.09], mats.wood("hanger", "#c89a64", tile=0.2), bevel=0.002, inked=False)
    for k, col in enumerate(("#f4b6c2", "#b8d8f0", "#fbf4e6")):
        Pp.B(g, name + f".folded{k}", [-0.5 + 0.02 * k, 1.745 + 0.06 * k, -0.18, -0.15 + 0.02 * k, 1.805 + 0.06 * k, 0.12],
             mats.fabric("fab_" + col.strip("#"), col, tile=0.04), bevel=0.012, angle=30)
    # a stick-on closet light under the shelf front (off by default; the suitcase insert switches it on)
    pk = mats.glow("closet_puck", "#ffe0b0", 7.0, light="closet_light", base="#f8f0e0", off=0.0)
    Pp.B(g, name + ".puck", [-0.26, 1.70, 0.175, -0.18, 1.72, 0.235], pk, bevel=0.006, inked=False)
    cl = Pp.light("closet_light", (0, 0, 0), 16.0, "#ffd8a4", 0.05, on=dict(night=0.0, morning=0.0, day=0.0, sunset=0.0))
    cl.parent = g; cl.matrix_parent_inverse.identity(); cl.location = tob((-0.22, 1.66, 0.225))
    # the suitcase on the closet floor inside the door opening (front toward the room), its lid hinged at the back
    sc = suitcase("suitcase", (-0.22, 0.02, 0.02))
    sc.parent = g; sc.matrix_parent_inverse.identity(); sc.location = tob((-0.22, 0.02, 0.02))
    return g


def suitcase(name, loc):
    """a small hard suitcase lying flat (0.55 x 0.38 x 0.2): base shell + lid (dyn suitcase_lid, hinge at the back,
    rotates about +x), clasps, a handle; inside, a few packed clothes (seen when the lid opens)"""
    g = Pp.grp(name, loc, 0, dyn=name)
    shell = mats.plastic("suitcase_shell", "#5a7ab0", 0.35, 0.45)
    trim = mats.metal("suitcase_trim", "#c8ccd0", 0.3, 0.1, scratch=False)
    w, d = 0.55, 0.38
    Pp.put(g, Pp.rounded_box(name + ".base", [-w / 2, 0.0, -d / 2, w / 2, 0.1, d / 2], shell, 0.025, 3), inked=False, hull=0.004)
    Pp.B(g, name + ".lining", [-w / 2 + 0.015, 0.06, -d / 2 + 0.015, w / 2 - 0.015, 0.1, d / 2 - 0.015], mats.fabric("fab_c8a0b8", "#c8a0b8", tile=0.04), bevel=0, inked=False)
    for k, col in enumerate(("#f4b6c2", "#fbf4e6", "#b8d8f0")):
        Pp.B(g, name + f".clothes{k}", [-0.2 + 0.13 * k, 0.07, -0.13, -0.08 + 0.13 * k, 0.11, 0.12],
             mats.fabric("fab_" + col.strip("#"), col, tile=0.04), bevel=0.01, inked=False)
    lid = Pp.grp("suitcase_lid", (0.0, 0.1, -d / 2), 0, dyn="suitcase_lid")
    lid.parent = g; lid.matrix_parent_inverse.identity(); lid.location = tob((0.0, 0.1, -d / 2))
    lid["axis"] = "x"; lid["open_max"] = 100
    Pp.put(lid, Pp.rounded_box("suitcase_lid.shell", [-w / 2, 0.0, 0.0, w / 2, 0.1, d], shell, 0.025, 3), inked=False, hull=0.004)
    for sx in (-0.17, 0.17):
        Pp.B(lid, "suitcase_lid.clasp", [sx - 0.025, 0.02, d - 0.004, sx + 0.025, 0.05, d + 0.01], trim, bevel=0.003)
    Pp.B(g, name + ".handle", [-0.08, 0.06, d / 2 + 0.005, 0.08, 0.08, d / 2 + 0.03], mats.plastic("handle_dk", "#2a2a30", 0.4), bevel=0.006)
    # stickers: a star and a heart (Rosie's)
    return g


def desk_area():
    tm = "#f2ece0"
    Pp.table_rect("rosie.desk", (-2.3, 0.0, -8.9), 90, 1.1, 0.55, 0.62, top="#e8d4b0", legs=tm)
    Pp.chair("rosie.chair", (-1.78, 0.0, -8.9), -90, col="#f2ece0", seat="#f4b6c2")
    y = 0.62
    cup = Pp.grp("rosie.crayons", (-2.42, y, -9.25), 0)
    Pp.CY(cup, "rosie.crayons.cup", (0, 0, 0), 0.04, 0.1, mats.plastic("cup_y", "#f2c43a", 0.3, 0.4), n=16, hull=0.003)
    for k, col in enumerate(("#d8402a", "#3a8ad8", "#5ab05a", "#8a4ac8", "#f08a2a")):
        a = k * 1.25
        cr = geo.cyl(f"rosie.crayon{k}", (0, 0, 0), 0.006, 0.12, mats.flat("crayon_" + col.strip("#"), col, 0.6), n=8,
                     loc=(0.018 * math.cos(a), 0.02, 0.018 * math.sin(a)))
        cr.rotation_euler[0] = math.radians(8 * math.cos(a)); cr.rotation_euler[1] = math.radians(8 * math.sin(a))
        Pp.put(cup, cr, inked=False, hull=0.0015)
    Pp.papers("rosie.desk_paper", (-2.25, y, -8.85), 0, n=3, spread=0.08, seed=41, size=(0.21, 0.15), colors=["#fbfaf4"])
    dg = Pp.grp("rosie.desk_drawing", (-2.22, y + 0.006, -8.7), 90 + 8)
    q = geo.quad("rosie.desk_drawing.q", [(-0.105, 0.0, 0.075), (0.105, 0.0, 0.075), (0.105, 0.0, -0.075), (-0.105, 0.0, -0.075)],
                 mats.sign("sign_rosie_drawing", "rosie_drawing.png"))
    Pp.put(dg, q, inked=False)
    lamp = Pp.grp("rosie.desklamp", (-2.42, y, -8.45), 0)
    pm = mats.plastic("lamp_pink", "#f08ab0", 0.3, 0.45)
    Pp.CY(lamp, "rosie.desklamp.base", (0, 0, 0), 0.07, 0.02, pm, n=18, hull=0.003)
    Pp.CY(lamp, "rosie.desklamp.arm", (0, 0.02, 0), 0.008, 0.3, pm, n=8, hull=0.002)
    Pp.LA(lamp, "rosie.desklamp.shade", [(0.02, 0.36), (0.09, 0.26), (0.085, 0.255), (0.015, 0.355)], (0.04, 0, 0), pm, n=20, hull=0.003)


def toy_truck(name, loc, yaw):
    """Rosie's toy tow truck (her father's trade): red cab, yellow bed with a little crane; one wheel missing
    (the front-left one lies apart as dyn toy_wheel)"""
    g = Pp.grp(name, loc, yaw, dyn=name)
    red = mats.plastic("toy_red", "#d8402a", 0.3, 0.45)
    yel = mats.plastic("toy_yellow", "#f2c43a", 0.3, 0.45)
    blk = mats.plastic("toy_tyre", "#2a2a2e", 0.5, 0.2)
    win = mats.plastic("toy_window", "#a8d8f0", 0.2, 0.5)
    Pp.put(g, Pp.rounded_box(name + ".cab", [-0.06, 0.04, 0.04, 0.06, 0.15, 0.14], red, 0.012, 2), inked=False, hull=0.003)
    Pp.B(g, name + ".window", [-0.055, 0.1, 0.141, 0.055, 0.135, 0.143], win, bevel=0, inked=False)
    Pp.put(g, Pp.rounded_box(name + ".bed", [-0.065, 0.04, -0.16, 0.065, 0.09, 0.04], yel, 0.01, 2), inked=False, hull=0.003)
    Pp.B(g, name + ".crane", [-0.01, 0.09, -0.1, 0.01, 0.22, -0.08], red, bevel=0.004)
    Pp.B(g, name + ".boom", [-0.008, 0.2, -0.2, 0.008, 0.215, -0.08], red, bevel=0.003)
    for (sx, sz) in ((1, 0.09), (-1, -0.11), (1, -0.11)):            # three wheels on: front-left is missing
        x0 = 0.066 if sx > 0 else -0.091                                 # axle along x: a cylinder 0.025 long
        wh = geo.cyl(name + ".wheel", (0, 0, 0), 0.035, 0.025, blk, n=16, loc=(x0, 0.035, sz))
        wh.rotation_euler = (0, math.radians(90), 0)                     # Blender z (three y) -> three +x
        Pp.put(g, wh, inked=False, hull=0.002)
    return g


def toy_wheel(name, loc):
    g = Pp.grp(name, loc, 0, dyn=name)
    blk = mats.plastic("toy_tyre", "#2a2a2e", 0.5, 0.2)
    hub = mats.plastic("toy_hub", "#e8e4dc", 0.3, 0.4)
    Pp.CY(g, name + ".tyre", (0, 0, 0), 0.035, 0.025, blk, n=18, hull=0.002)
    Pp.CY(g, name + ".hub", (0, 0.0255, 0), 0.016, 0.002, hub, n=12, hull=0)
    return g


def plush(name, loc, col, size, ears="bear"):
    """a soft toy sitting up: body, head, ears (bear/cat/bunny), button eyes"""
    g = Pp.grp(name, loc, 0)
    m = mats.fabric("fab_" + col.strip("#"), col, tile=0.02, sheen=0.6)
    s = size
    for nm, bb in (("body", [-0.45 * s, 0.0, -0.38 * s, 0.45 * s, 0.95 * s, 0.38 * s]), ("head", [-0.42 * s, 0.85 * s, -0.36 * s, 0.42 * s, 1.55 * s, 0.36 * s])):
        ob = Pp.rounded_box(name + "." + nm, bb, m, 0.3 * s, 3)
        ob.modifiers.new("s", 'SUBSURF').levels = 2
        Pp.put(g, ob, inked=False, hull=0.003)
    if ears == "bunny":
        ear_bb = [(-0.25 * s, 1.4 * s, -0.08 * s, -0.08 * s, 2.25 * s, 0.08 * s), (0.08 * s, 1.4 * s, -0.08 * s, 0.25 * s, 2.2 * s, 0.08 * s)]
    elif ears == "cat":
        ear_bb = [(-0.38 * s, 1.45 * s, -0.08 * s, -0.16 * s, 1.75 * s, 0.08 * s), (0.16 * s, 1.45 * s, -0.08 * s, 0.38 * s, 1.75 * s, 0.08 * s)]
    else:
        ear_bb = [(-0.42 * s, 1.38 * s, -0.08 * s, -0.18 * s, 1.62 * s, 0.08 * s), (0.18 * s, 1.38 * s, -0.08 * s, 0.42 * s, 1.62 * s, 0.08 * s)]
    for k, bb in enumerate(ear_bb):
        ob = Pp.rounded_box(name + f".ear{k}", list(bb), m, 0.07 * s, 3)
        ob.modifiers.new("s", 'SUBSURF').levels = 1
        Pp.put(g, ob, inked=False, hull=0.003)
    eye = mats.flat("button_eye", "#1a1a1e", 0.4, 0.5)
    for sx in (-0.15, 0.15):
        disc(g, name + ".eye", (sx * s, 1.25 * s, 0.355 * s), 0.05 * s, 0.03 * s, eye, n=10, hull=0)
    disc(g, name + ".nose", (0, 1.12 * s, 0.37 * s), 0.06 * s, 0.03 * s, mats.flat("plush_nose", "#d88a9a", 0.5), n=10, hull=0)
    return g


def toybox(name, loc):
    g = Pp.grp(name, loc, 20)
    m = mats.wood("paintwood_8ab8d8", "#8ab8d8", tile=0.6, rough=0.5, spec=0.3)
    Pp.B(g, name + ".box", [-0.3, 0.0, -0.2, 0.3, 0.38, 0.2], m, bevel=0.012)
    Pp.B(g, name + ".lid", [-0.31, 0.38, -0.21, 0.31, 0.41, 0.21], mats.wood("paintwood_f2c43a", "#f2c43a", tile=0.6), bevel=0.01)
    # a ball and blocks on the lid
    Pp.put(g, Pp.rounded_box(name + ".block1", [-0.2, 0.41, -0.1, -0.12, 0.49, -0.02], mats.plastic("blk_r", "#d8402a", 0.3, 0.4), 0.008, 2), inked=False, hull=0.002)
    Pp.put(g, Pp.rounded_box(name + ".block2", [-0.1, 0.41, 0.0, -0.02, 0.49, 0.08], mats.plastic("blk_g", "#5ab05a", 0.3, 0.4), 0.008, 2), inked=False, hull=0.002)
    ball = geo.lathe(name + ".ball", [(0.0, 0.0)] + [(0.09 * math.sin(math.pi * t / 8), 0.09 - 0.09 * math.cos(math.pi * t / 8)) for t in range(1, 8)] + [(0.0, 0.18)],
                     (0.15, 0.41, 0.02), mats.plastic("ball_pink", "#f08ab0", 0.3, 0.45), n=20)
    Pp.put(g, ball, inked=False, hull=0.003)
    return g


def mobile(name, loc):
    """a star-and-moon mobile hanging from the ceiling"""
    g = Pp.grp(name, loc, 0)
    thread = mats.flat("thread", "#e8e4dc", 0.6)
    yel = mats.plastic("mobile_y", "#f8d870", 0.4, 0.3)
    Pp.CY(g, name + ".str", (0, -0.4, 0), 0.002, 0.4, thread, n=4, hull=0)
    bar = geo.cyl(name + ".bar", (0, 0, 0), 0.004, 0.5, mats.wood("mobile_bar", "#c89a64", tile=0.2), n=6, loc=(-0.25, -0.4, 0))
    bar.rotation_euler[1] = math.radians(90)
    bar.rotation_mode = 'XYZ'
    Pp.put(g, bar, inked=False)
    for k, x in enumerate((-0.22, 0.0, 0.22)):
        L = 0.15 + 0.1 * (k % 2)
        Pp.CY(g, name + f".s{k}", (x, -0.4 - L, 0), 0.0015, L, thread, n=4, hull=0)
        st = geo.prism(name + f".star{k}", star_poly(0.06, 0.026), 0.0, 0.012, yel, loc=(0, 0, 0))
        st.rotation_euler[0] = math.radians(90)
        st.location = tob((x, -0.4 - L - 0.06, 0.0))
        Pp.put(g, st, inked=False, hull=0.002)
    return g


# ================================================================ the bathroom
def bathroom(c):
    with geo.room("bathroom", c):
        N = -11.0
        # vanity under the mirror on the north wall
        Pp.cabinet("bath.vanity", (3.62, 0.0, N + 0.25), 0, 1.0, 0.8, 0.5, col="#e8e4dc", top=None, doors=2, drawers=0, knob="#c8c0a0")
        top = mats.textured("worktop_bath", "plaster", tile=(0.5, 0.5), tint="#f2f0ea", mottle=0.03, rough=0.3, spec=0.5, coat=0.2)
        g = Pp.grp("bath.vtop", (0, 0, 0), 0)
        Pp.B(g, "bath.vtop.l", [3.1, 0.8, N, 3.38, 0.83, N + 0.53], top, bevel=0.005)
        Pp.B(g, "bath.vtop.r", [3.86, 0.8, N, 4.14, 0.83, N + 0.53], top, bevel=0.005)
        Pp.B(g, "bath.vtop.b", [3.38, 0.8, N, 3.86, 0.83, N + 0.07], top, bevel=0.005)
        Pp.B(g, "bath.vtop.f", [3.38, 0.8, N + 0.43, 3.86, 0.83, N + 0.53], top, bevel=0.005)
        basin = Pp.grp("bath.basin", (3.62, 0.83, N + 0.25), 0)
        porc = mats.plastic("porcelain", "#f4f4f0", 0.15, 0.6)
        Pp.LA(basin, "bath.basin.b", [(0.0, -0.14), (0.12, -0.13), (0.2, -0.07), (0.235, 0.0), (0.24, 0.01), (0.22, 0.01), (0.19, -0.06), (0.11, -0.12), (0.0, -0.125)],
              (0, 0, 0), porc, n=32, hull=0.003)
        chrome = mats.metal("chrome", "#d8dade", rough=0.15, worn=0.1, metal_k=0.9, scratch=False)
        Pp.CY(basin, "bath.tap", (0, 0.0, -0.2), 0.016, 0.16, chrome, n=12, hull=0.002)
        spout = geo.box("bath.spout", [-0.012, 0.13, -0.2, 0.012, 0.155, -0.08], chrome)
        Pp.put(basin, spout, inked=False, hull=0.002)
        # the mirror (a real mirror in Cycles) in a white frame, the bar light over it (L_bath_mirror)
        mg = Pp.grp("bath.mirror", (3.62, 1.5, N), 0)
        fr = mats.wood("paintwood_f2ece0", "#f2ece0", tile=0.8)
        for bb in ([-0.46, -0.4, 0.0, 0.46, -0.36, 0.04], [-0.46, 0.36, 0.0, 0.46, 0.4, 0.04], [-0.46, -0.4, 0.0, -0.42, 0.4, 0.04], [0.42, -0.4, 0.0, 0.46, 0.4, 0.04]):
            Pp.B(mg, "bath.mirror.frame", bb, fr, bevel=0.005)
        mq = geo.quad("bath.mirror.glass", [(-0.42, -0.36, 0.03), (0.42, -0.36, 0.03), (0.42, 0.36, 0.03), (-0.42, 0.36, 0.03)], mirror_mat())
        mq["kind"] = "mirror"
        Pp.put(mg, mq, inked=False)
        bar = Pp.grp("bath.bar", (3.62, 2.0, N + 0.06), 0)
        Pp.B(bar, "bath.bar.b", [-0.36, -0.04, -0.06, 0.36, 0.04, 0.02], chrome, bevel=0.01)
        bm = mats.glow("bath_bulbs", "#fff0d8", 20.0, light="bath_mirror")
        for k in range(4):
            gb = geo.lathe(f"bath.bar.bulb{k}", [(0.0, -0.09), (0.035, -0.075), (0.04, -0.045), (0.02, -0.04), (0.0, -0.04)], (0, 0, 0), bm, n=14,
                           loc=(-0.27 + 0.18 * k, 0.0, 0.0))
            gb.visible_shadow = False
            Pp.put(bar, gb, inked=False)
        L = Pp.light("bath_mirror", (0, 0, 0), 45.0, "#ffe2b8", kind='AREA', size=(0.7, 0.1), on=MIRROR_ON)
        L.parent = bar; L.matrix_parent_inverse.identity(); L.location = tob((0, -0.08, 0.08))
        L.rotation_euler = (math.radians(-45), 0, 0)                     # down and into the room
        # toothbrush cup, soap
        cupg = Pp.grp("bath.cup", (3.25, 0.83, N + 0.18), 0)
        Pp.CY(cupg, "bath.cup.c", (0, 0, 0), 0.035, 0.1, mats.plastic("cup_teal", "#5ab0b0", 0.3, 0.4), n=16, hull=0.002)
        for k, col in enumerate(("#f08ab0", "#3a8ad8")):
            tb = geo.cyl(f"bath.brush{k}", (0, 0, 0), 0.006, 0.18, mats.plastic("brush_" + col.strip("#"), col, 0.3, 0.4), n=8, loc=(0.01 * (2 * k - 1), 0.03, 0))
            tb.rotation_euler[1] = math.radians(10 * (2 * k - 1))
            Pp.put(cupg, tb, inked=False, hull=0.0015)
        # the tub along the west wall with a shower curtain on a rail
        tub = Pp.grp("bath.tub", (2.92, 0.0, -8.75), 0)
        Pp.put(tub, Pp.rounded_box("bath.tub.body", [-0.36, 0.0, -0.82, 0.36, 0.55, 0.82], porc, 0.06, 3), inked=False, hull=0.004)
        Pp.B(tub, "bath.tub.water", [-0.3, 0.12, -0.76, 0.3, 0.56, 0.76], mats.paint("tub_inner", "#eef0ee", plaster=0.05, bump=0.0), bevel=0.04, inked=False)
        Pp.CY(tub, "bath.tub.tap", (-0.3, 0.6, -0.78), 0.018, 0.12, chrome, n=10, hull=0.002)
        rail = geo.cyl("bath.rail", (0, 0, 0), 0.012, 1.7, chrome, n=8, loc=(3.3, 2.0, -9.6))
        rail.rotation_euler[0] = math.radians(90)                        # axis to three +z: z -9.6 .. -7.9
        Pp.put(Pp.grp("bath.rail_g", (0, 0, 0), 0), rail, inked=False, hull=0.002)
        Pp.curtain("bath.showercurtain", (3.3, 2.0, -9.05), 90, 0.9, 1.55, "#b8d8e8", folds=9)
        Pp.rug("bath.mat", (3.55, 0.0, -8.75), 90, 0.75, 0.5, "rug_rosie", fringe=None)
        # toilet by the east wall
        tg = Pp.grp("bath.toilet", (4.28, 0.0, -9.6), -90)
        Pp.LA(tg, "bath.toilet.bowl", [(0.0, 0.0), (0.14, 0.0), (0.16, 0.2), (0.19, 0.38), (0.2, 0.4), (0.0, 0.4)], (0, 0, 0.05), porc, n=28, hull=0.004)
        Pp.put(tg, Pp.rounded_box("bath.toilet.seat", [-0.2, 0.4, -0.18, 0.2, 0.43, 0.3], porc, 0.08, 3), inked=False, hull=0.003)
        Pp.put(tg, Pp.rounded_box("bath.toilet.tank", [-0.22, 0.4, -0.3, 0.22, 0.78, -0.12], porc, 0.03, 3), inked=False, hull=0.004)
        # towels on a rail by the door, a laundry hamper
        tr = Pp.grp("bath.towels", (4.6, 1.2, -7.4), -90)
        Pp.B(tr, "bath.towels.rail", [-0.3, -0.01, 0.06, 0.3, 0.01, 0.08], chrome, bevel=0.004)
        for k, col in enumerate(("#f08ab0", "#5a8ad8")):
            Pp.put(tr, Pp.rounded_box(f"bath.towel{k}", [-0.26 + 0.27 * k, -0.45, 0.04, -0.02 + 0.27 * k, 0.02, 0.1], mats.fabric("fab_" + col.strip("#"), col, tile=0.03, sheen=0.5), 0.02, 2), inked=False, hull=0.003)
        Pp.switch_plate("bath.switch", (3.1, 1.15, -6.14), 180)


ROOMS = {"rosie_room": rosie_room, "bathroom": bathroom}
