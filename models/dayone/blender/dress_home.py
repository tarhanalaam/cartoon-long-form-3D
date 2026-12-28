"""Dressing of the `home` set, room by room, in the start-of-episode-1 state (bible "Dressing state"):
a cold, neglected house that tells Frank's story through props; Rosie's room is the one warm, cared-for room.
Nothing reads as blood. Every dyn prop from contracts §4 is a group named dyn_<name> at its rest spot.
"""
import math

import bpy

from . import geo, ink, mats, props as Pp
from . import hole
from .common import b as tob

# lights: power (W) at full, and on-level per rig (rigs.py reads on_<rig>)
NIGHT_ONLY = dict(night=1.0, morning=0.0, day=0.0, sunset=0.0)

# floor marks (p at floor level; yaw 0 = facing +z; sit marks = the seat's front edge, seat = its height)
MARKS = {
    "hallway.floor": dict(p=(0.55, 0.0, -2.25), yaw=180, kind="lie", head=(0.55, 0.06, -4.05), note="Ben on the floor, head under the hole"),
    "hallway.jen": dict(p=(1.35, 0.0, -0.95), yaw=180, kind="stand"),
    "hallway.rosie_behind": dict(p=(1.0, 0.0, -0.38), yaw=180, kind="stand"),
    "hallway.window": dict(p=(3.1, 0.0, -0.6), yaw=0, kind="stand"),
    "hallway.patch": dict(p=(0.62, 0.0, -3.3), yaw=-90, kind="stand"),
    "hallway.front_door": dict(p=(1.18, 0.0, -0.45), yaw=0, kind="stand"),
    "hallway.rosie_door": dict(p=(0.9, 0.0, -5.5), yaw=180, kind="stand"),
    "kitchen.couch": dict(p=(8.2, 0.0, -1.08), yaw=180, kind="sit", seat=0.45),
    "kitchen.couch_l": dict(p=(7.55, 0.0, -1.08), yaw=180, kind="sit", seat=0.45),
    "kitchen.recliner": dict(p=(6.31, 0.0, -1.61), yaw=140, kind="sit", seat=0.45),
    "kitchen.living_window": dict(p=(9.2, 0.0, -0.9), yaw=0, kind="stand"),
}


def hallway(c):
    with geo.room("hallway", c):
        Pp.bare_bulb("hall.bulb", (2.3, 2.7, -3.0), "hall_bulb", power=160, on=dict(night=1.0, morning=0.0, day=0.0, sunset=0.7))
        Pp.rug("hall.runner", (1.78, 0, -3.15), 90, 3.2, 0.85, "runner_hall")
        Pp.rug("hall.doormat", (1.18, 0, -0.55), 0, 0.9, 0.55, "rug_diner_mat", fringe=None)
        # west wall: console by the door, the hole, a shoe bench at the back
        Pp.table_rect("hall.console", (0.19, 0, -1.3), 90, 0.95, 0.34, 0.8, top="#5a3a2a", apron=True)
        Pp.papers("hall.console_mail", (0.22, 0.8, -1.55), 0, n=4, spread=0.06, seed=3, colors=["#f2eee4", "#e8dcc8", "#f6f0e0"])
        bowl = mats.plastic("bowl_teal", "#3a7a7a", 0.3, 0.4)
        g = Pp.grp("hall.bowl", (0.2, 0.8, -1.05), 0)
        Pp.LA(g, "hall.bowl.b", [(0.0, 0.0), (0.05, 0.0), (0.1, 0.04), (0.11, 0.05), (0.0, 0.03)], (0, 0, 0), bowl, n=24, hull=0.003)
        keys("keys", (0.2, 0.84, -1.03))
        wallet("wallet", (0.22, 0.8, -1.32))
        Pp.picture("hall.print", (0.0, 1.55, -1.3), 90, 0.62, 0.48, "art_landscape", frame="#2e2420")
        # the wall past the hole (kept clear 0.9 m around it so the hole stays the read): family photos over the bench
        Pp.picture("hall.family2", (0.0, 1.74, -4.5), 90, 0.34, 0.42, "art_family", frame="#c8b890", tilt=-3)
        Pp.picture("hall.boat2", (0.0, 1.52, -5.05), 90, 0.3, 0.24, "art_boat", frame="#2e2420", tilt=2)
        Pp.picture("hall.land2", (0.0, 1.9, -5.45), 90, 0.26, 0.2, "art_landscape", frame="#6a4a3a")
        Pp.switch_plate("hall.switch", (0.0, 1.15, -0.25), 90)
        Pp.switch_plate("hall.outlet", (0.0, 0.3, -2.0), 90, kind="outlet")
        Pp.cabinet("hall.shoebench", (0.19, 0, -5.05), 90, 0.9, 0.46, 0.34, col="#6a5a4a", top="#5a3a2a", doors=0, drawers=1)
        Pp.shoes("hall.boots", (0.55, 0, -5.45), 75, col="#4a3424", boot=True)
        Pp.shoes("hall.sneakers", (0.2, 0.49, -4.85), 90, col="#e8e4dc")
        Pp.shoes("hall.rosie_shoes", (0.5, 0, -4.55), 100, col="#f0a0b0")
        hole.build(c)
        # a framed photo knocked down: face-down on the floor by the wall, a few glass shards
        broken_frame("hall.broken_frame", (0.42, 0, -4.35), 20)
        Pp.bottle("bottle_6", (0.95, 0, -2.15), 35, col="#5a3a1a", label="#d8c8a0", dyn="bottle_6", lying=True)
        # south wall: front door, coats between the door and the window, a radiator under the window
        coats("hall.coats", (2.06, 1.72, 0.0))
        Pp.radiator("hall.radiator", (3.1, 0, -0.08), 180, w=1.0, h=0.55)
        Pp.papers("hall.mail_floor", (1.25, 0, -0.32), 0, n=7, spread=0.22, seed=8, colors=["#f2eee4", "#e8dcc8", "#f6e0c8", "#dce4ec"])
        # north wall between the doors: a crooked family photo, a little table with a dead plant and unopened mail
        Pp.picture("hall.family", (2.3, 1.6, -6.0), 0, 0.42, 0.36, "art_family", frame="#6a4a3a", tilt=7)
        Pp.picture("hall.boat", (2.95, 1.45, -6.0), 0, 0.3, 0.38, "art_boat", frame="#c8b890", tilt=-2)
        sm = Pp.grp("hall.sidetable", (2.3, 0, -5.75), 0)
        mt = mats.wood("wood_5a3a2a", "#5a3a2a", tile=0.8)
        Pp.CY(sm, "hall.sidetable.top", (0, 0.68, 0), 0.24, 0.03, mt, n=28, hull=0.004)
        Pp.CY(sm, "hall.sidetable.leg", (0, 0.0, 0), 0.03, 0.68, mt, n=10, hull=0.003)
        Pp.CY(sm, "hall.sidetable.foot", (0, 0.0, 0), 0.16, 0.025, mt, n=20, hull=0.003)
        Pp.plant("hall.deadplant", (2.36, 0.71, -5.78), 0, pot="#c8b8a0", wilted=0.9, h=0.32, seed=4)
        Pp.papers("hall.unopened", (2.18, 0.71, -5.66), 30, n=3, spread=0.03, seed=9, colors=["#f2eee4", "#ffd8c8"])
        Pp.switch_plate("hall.thermo", (3.7, 1.45, -6.0), 0)
        # east wall corners: an umbrella stand by the door, a tall dead palm at the back
        um = Pp.grp("hall.umbrella", (4.38, 0, -0.32), 0)
        Pp.CY(um, "hall.umbrella.pot", (0, 0, 0), 0.11, 0.5, mats.metal("umb_stand", "#4a5a6a", 0.4, 0.3), n=20, hull=0.004)
        Pp.CY(um, "hall.umbrella.u", (0.03, 0.0, 0.02), 0.015, 0.85, mats.flat("umb", "#7a2a3a", 0.6), n=8, hull=0.003)
        Pp.plant("hall.palm", (4.3, 0, -5.65), 0, pot="#8a5a3a", wilted=0.5, h=1.2, seed=7)


def keys(name, loc):
    g = Pp.grp(name, loc, 20, dyn=name)
    m = mats.metal("keys_metal", "#c8c0a8", rough=0.25, worn=0.1, scratch=False)
    ring = geo.lathe(name + ".ring", [(0.016, -0.002), (0.019, -0.002), (0.019, 0.002), (0.016, 0.002)], (0, 0, 0), m, n=16)
    Pp.put(g, ring, inked=False)
    for k, a in enumerate((0.3, 1.1, 2.0)):
        kk = geo.box(name + ".key", [0.0, -0.002, -0.006, 0.06, 0.002, 0.006], m, loc=(0.017 * math.cos(a), 0, 0.017 * math.sin(a)))
        kk.rotation_euler[2] = a
        Pp.put(g, kk, inked=True, angle=40)
    fob = geo.box(name + ".fob", [-0.025, -0.004, -0.012, 0.025, 0.006, 0.012], mats.plastic("fob", "#d84a3a", 0.4))
    fob.location = tob((-0.04, 0, 0.01))
    Pp.put(g, fob, inked=True)
    return g


def wallet(name, loc):
    g = Pp.grp(name, loc, -15, dyn=name)
    m = mats.plastic("wallet_leather", "#4a3226", 0.6, 0.2)
    Pp.put(g, Pp.rounded_box(name + ".body", [-0.055, 0.0, -0.045, 0.055, 0.018, 0.045], m, 0.006, 2), inked=False, hull=0.003)
    return g


def broken_frame(name, loc, yaw):
    g = Pp.grp(name, loc, yaw)
    fm = mats.wood("frame_6a4a3a", "#6a4a3a", tile=0.3)
    back = mats.flat("frame_back", "#8a7a64", 0.9)
    Pp.B(g, name + ".back", [-0.2, 0.0, -0.16, 0.2, 0.012, 0.16], back, bevel=0.002)
    for bb in ([-0.22, 0, -0.18, -0.19, 0.03, 0.18], [0.19, 0, -0.18, 0.22, 0.03, 0.18], [-0.22, 0, -0.18, 0.22, 0.03, -0.15], [-0.22, 0, 0.15, 0.22, 0.03, 0.18]):
        Pp.B(g, name + ".fr", bb, fm, bevel=0.003)
    gl = mats.glass("glass_shard", "#dce8f0", refl=0.3)
    import numpy as np
    r = np.random.default_rng(3)
    for k in range(6):
        x, z = r.uniform(-0.45, 0.35), r.uniform(-0.3, 0.3)
        s = r.uniform(0.02, 0.06)
        sh = geo.mesh(name + ".shard", [(x, 0.002, z), (x + s, 0.002, z + s * 0.3), (x + s * 0.2, 0.002, z + s)], [[0, 2, 1]], [gl])
        Pp.put(g, sh, inked=True, angle=10)
    return g


def coat_shape(name, x, col, ln, w=0.4, hood=False):
    """a hanging coat: a narrow neck at the hook, sloped shoulders, a slightly flared hem, sleeves hanging at the
    sides, a darker collar, a front placket and two pockets. Bevelled (not subsurf: that melts it into an oval)."""
    m = mats.fabric("fab_" + col.strip("#"), col, tile=0.04)
    dk = mats.fabric("fab_" + col.strip("#") + "_dk", Pp._shade(col, 0.72), tile=0.04)
    hw = w * 0.5
    poly = [(x - 0.06, 0.0), (x + 0.06, 0.0), (x + hw * 0.62, -0.06), (x + hw * 0.9, -0.15), (x + hw * 0.92, -ln * 0.45),
            (x + hw * 1.0, -ln * 0.85), (x + hw * 1.06, -ln), (x + hw * 0.3, -ln * 1.01), (x - hw * 0.3, -ln * 1.01),
            (x - hw * 1.06, -ln), (x - hw * 1.0, -ln * 0.85), (x - hw * 0.92, -ln * 0.45), (x - hw * 0.9, -0.15),
            (x - hw * 0.62, -0.06)]

    def slab(nm, pts, z0, z1, mat, bev=0.018):
        n = len(pts)
        V = [(px, py, z0) for px, py in pts] + [(px, py, z1) for px, py in pts]
        F = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        uv = [(V[k][0] + V[k][2], V[k][1]) for f in F for k in f]
        ob = geo.outward(geo.mesh(nm, V, F, [mat], uv))
        bv = ob.modifiers.new("b", 'BEVEL'); bv.width = bev; bv.segments = 3; bv.limit_method = 'ANGLE'
        return ob

    parts = [slab(name + ".body", poly, 0.03, 0.12, m, 0.03)]
    for sx in (-1, 1):
        sv = [(x + sx * hw * 0.78, -0.07), (x + sx * hw * 1.12, -0.13), (x + sx * hw * 1.2, -ln * 0.66),
              (x + sx * hw * 0.92, -ln * 0.68), (x + sx * hw * 0.86, -0.2)]
        parts.append(slab(name + ".sleeve", sv, 0.05, 0.15, m, 0.025))
        # cuff
        cv = [(x + sx * hw * 1.2, -ln * 0.6), (x + sx * hw * 1.2, -ln * 0.66), (x + sx * hw * 0.92, -ln * 0.68),
              (x + sx * hw * 0.93, -ln * 0.62)]
        parts.append(slab(name + ".cuff", cv, 0.048, 0.153, dk, 0.008))
    collar = [(x - 0.1, 0.01), (x + 0.1, 0.01), (x + 0.13, -0.07), (x + 0.03, -0.16), (x - 0.03, -0.16), (x - 0.13, -0.07)]
    parts.append(slab(name + ".collar", collar, 0.1, 0.14, dk, 0.012))
    plk = [(x - 0.016, -0.14), (x + 0.016, -0.14), (x + 0.02, -ln * 1.0), (x - 0.02, -ln * 1.0)]
    parts.append(slab(name + ".placket", plk, 0.115, 0.13, dk, 0.004))
    for sx in (-1, 1):
        pk = [(x + sx * hw * 0.25, -ln * 0.6), (x + sx * hw * 0.7, -ln * 0.6), (x + sx * hw * 0.72, -ln * 0.78),
              (x + sx * hw * 0.27, -ln * 0.78)]
        parts.append(slab(name + ".pocket", pk, 0.112, 0.128, dk, 0.004))
    return parts


def coats(name, loc):
    g = Pp.grp(name, loc, 180)
    rail = mats.wood("wood_4a3424", "#4a3424", tile=0.5)
    Pp.B(g, name + ".rail", [-0.34, -0.02, 0.0, 0.34, 0.08, 0.022], rail, bevel=0.004)
    hm = mats.metal("hooks", "#3a3436", 0.3, 0.2, scratch=False)
    for x in (-0.22, 0.0, 0.22):
        Pp.B(g, name + ".hook", [x - 0.008, 0.02, 0.02, x + 0.008, 0.06, 0.07], hm, bevel=0.003)
    for (x, col, ln) in ((-0.2, "#6a6a74", 0.82), (0.05, "#5a4232", 0.98)):   # Jen's grey cardigan, Frank's jacket
        for p_ in coat_shape(name, x, col, ln):
            Pp.put(g, p_, inked=True, angle=40, hull=0.004)
    # a cap on the third hook, a scarf hanging
    cap = mats.fabric("fab_3a4a6a", "#3a4a6a", tile=0.03)
    Pp.put(g, Pp.rounded_box(name + ".cap", [0.14, -0.06, 0.03, 0.3, 0.05, 0.2], cap, 0.05, 3), inked=False, hull=0.004)
    sc = mats.fabric("fab_c9a23a", "#c9a23a", tile=0.03)   # mustard: never a red drip
    Pp.put(g, Pp.rounded_box(name + ".scarf", [0.19, -0.6, 0.03, 0.25, 0.0, 0.07], sc, 0.02, 2), inked=False, hull=0.003)
    return g


def living(c):
    """the living half of the open-plan `kitchen` room (z > -5.55)"""
    with geo.room("kitchen", c):
        Pp.couch("liv.couch", (8.2, 0, -0.6), 180, w=2.3, col="#5a76a6")
        rod = mats.metal("rod", "#4a3a30", 0.3, 0.2, scratch=False)
        g = Pp.grp("liv.rod", (0, 0, 0), 0)
        ob = geo.cyl("liv.rod.c", (0, 0, 0), 0.016, 5.2, rod, n=10)
        ob.rotation_euler[1] = math.radians(90); ob.location = tob((5.6, 2.5, -0.1))
        Pp.put(g, ob, inked=False, hull=0.003)
        for x in (5.95, 10.45):
            Pp.curtain("liv.curtain", (x, 2.48, -0.12), 180, 0.7, 2.42, "#b86a44", folds=6)   # terracotta
        Pp.rug("liv.rug", (8.2, 0, -2.05), 0, 2.6, 1.8, "rug_living")
        Pp.coffee_table("liv.coffee", (8.2, 0, -2.05), 0)
        Pp.bottle("bottle_1", (7.95, 0.42, -2.12), 0, col="#3f6a34", dyn="bottle_1")
        Pp.can("liv.can1", (8.35, 0.42, -1.9), 0, band="#c83a3a", crushed=True)
        Pp.can("liv.can2", (8.55, 0.42, -2.18), 0, band="#3a6aa8")
        Pp.can("liv.can3", (7.6, 0, -1.45), 40, band="#c83a3a", lying=True)
        pizza_box("liv.pizza", (8.5, 0.425, -2.05), 12)
        Pp.mug("liv.mug", (7.7, 0.42, -1.95), 30, col="#d8d0c0")
        remote("liv.remote", (8.05, 0.425, -1.84), 70)
        Pp.bottle("bottle_2", (9.5, 0, -1.2), 0, col="#5a3a1a", label="#c84a3a", dyn="bottle_2", h=0.3, r=0.04)
        Pp.floor_lamp("liv.lamp", (9.82, 0, -0.42), 0, "living_lamp", power=260, on=dict(night=1.0, morning=0.0, day=0.0, sunset=1.0))
        Pp.armchair("liv.recliner", (6.05, 0, -1.3), 140, col="#7a5a3a")
        Pp.table_rect("liv.side", (5.3, 0, -0.55), 0, 0.45, 0.45, 0.55, top="#6a4a32", apron=False)
        Pp.mug("liv.mug2", (5.25, 0.55, -0.5), 0, col="#3a6a8a")
        Pp.bottle("liv.bottle_x", (5.4, 0.55, -0.62), 0, col="#3f6a34", label="#e8d8a8")
        laundry("liv.laundry", (6.9, 0, -3.6), 20)
        Pp.cabinet("liv.tvconsole", (8.1, 0, -4.95), 0, 2.0, 0.55, 0.42, col="#5a4030", top="#4a3424", doors=4, legs=0.08)
        tv("liv.tv", (8.1, 0.58, -5.0))
        Pp.bookshelf("liv.shelf", (11.43, 0, -2.75), -90, w=0.95, h=1.95, fill=0.75, seed=5)
        Pp.picture("liv.boat", (11.6, 1.6, -1.1), -90, 0.42, 0.52, "art_boat", frame="#3a2a22")
        Pp.picture("liv.land", (11.6, 1.55, -4.4), -90, 0.6, 0.45, "art_landscape", frame="#c8b890", tilt=-3)
        Pp.plant("liv.plant", (11.15, 0, -0.42), 0, pot="#b0603a", wilted=0.55, h=0.95, seed=11)
        Pp.ceiling_bowl("liv.ceiling", (8.2, 2.7, -2.6), "living_ceiling", power=70, on=dict(night=0.0, morning=0.0, day=0.0, sunset=0.0))
        Pp.switch_plate("liv.switch", (4.74, 1.15, -0.6), 90)


def pizza_box(name, loc, yaw):
    g = Pp.grp(name, loc, yaw)
    m = mats.flat("cardboard", "#c8a070", 0.9, 0.05)
    Pp.B(g, name + ".box", [-0.19, 0.0, -0.19, 0.19, 0.045, 0.19], m, bevel=0.003)
    lid = mats.flat("cardboard_print", "#d84a3a", 0.8)
    Pp.B(g, name + ".print", [-0.08, 0.045, -0.08, 0.08, 0.047, 0.08], lid, bevel=0, inked=False)
    return g


def remote(name, loc, yaw):
    g = Pp.grp(name, loc, yaw)
    Pp.put(g, Pp.rounded_box(name + ".b", [-0.025, 0.0, -0.09, 0.025, 0.02, 0.09], mats.plastic("remote", "#2a2a30", 0.4), 0.008, 2),
           inked=False, hull=0.002)
    return g


def laundry(name, loc, yaw):
    g = Pp.grp(name, loc, yaw)
    m = mats.plastic("basket", "#e8e0cc", 0.6, 0.2)
    Pp.B(g, name + ".basket", [-0.3, 0.0, -0.2, 0.3, 0.32, 0.2], m, bevel=0.02)
    for k, (col, x) in enumerate((("#6a7a9a", -0.12), ("#e8d8c8", 0.08), ("#8a4a4a", 0.0))):
        cm = mats.fabric("fab_" + col.strip("#"), col, tile=0.04)
        ob = Pp.rounded_box(name + ".cloth", [x - 0.16, 0.25 + 0.03 * k, -0.15, x + 0.16, 0.38 + 0.03 * k, 0.15], cm, 0.05, 3)
        ob.rotation_euler[2] = 0.3 * k
        Pp.put(g, ob, inked=False, hull=0.004)
    return g


def tv(name, loc):
    g = Pp.grp(name, loc, 0)
    m = mats.plastic("tv_body", "#1e1e24", 0.35, 0.4)
    scr = mats.flat("tv_screen", "#101018", 0.1, 0.8)
    Pp.B(g, name + ".stand", [-0.18, 0.0, -0.1, 0.18, 0.02, 0.1], m, bevel=0.004)
    Pp.B(g, name + ".neck", [-0.03, 0.02, -0.02, 0.03, 0.12, 0.02], m, bevel=0.003)
    Pp.B(g, name + ".body", [-0.62, 0.1, -0.035, 0.62, 0.82, 0.02], m, bevel=0.008)
    Pp.B(g, name + ".screen", [-0.59, 0.13, 0.02, 0.59, 0.79, 0.024], scr, bevel=0, inked=False)
    return g
