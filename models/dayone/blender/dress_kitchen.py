"""Dressing of the kitchen half of the open-plan `kitchen` room (z < -5.55), start-of-episode-1 state (bible):
dirty dishes in the sink, the red bank notice and the clinic leaflet on the side counter, bottles hidden behind the
cereal, the sober calendar (DAY 1 / 2 / 3 pages the story swaps) and Rosie's drawing on the fridge, the table with
three places (Ben, Jen, Rosie) under the pendant, the glazed back door and the side door into the garage.

Lights: L_kitchen_pendant (over the table), L_fridge_glow (the lit dispenser panel on the freezer door: a cool glow).
Dyns (contracts §4): bottle_3/4/5 (behind the cereal), notice, leaflet, letter, pill_bottle, sixpack, plate_1/2/3,
calendar_day1/2/3 (2 and 3 hidden at rest).

Kitchen zone (inner faces): x 4.74 .. 11.6, z -11.0 .. -5.55 (open to the living half at z > -5.55). The north wall
z = -11 holds the window (x 6.7-8.3, sill 1.05) and the back door (x 10.35-11.25, hinge at 11.25, swings in); the east
wall x = 11.6 holds the side door (z -8.65 .. -7.8, swings into the garage). MARKS below feed marks.py.
"""
import math

from . import geo, mats, props as Pp
from .common import b as tob

PENDANT_ON = dict(night=1.0, morning=0.0, day=0.0, sunset=0.6)
FRIDGE_ON = dict(night=0.8, morning=0.25, day=0.0, sunset=0.4)

NORTH = -11.0            # inner face of the north wall
WEST = 4.74
EAST = 11.6
CTR_H = 0.92             # worktop height
CTR_D = 0.62             # base cabinet depth

# floor marks (p at floor level, yaw: 0 = facing +z); sit marks = the seat's front edge (contracts §3)
MARKS = {
    "kitchen.sink": dict(p=(7.5, 0.0, -10.05), yaw=180, kind="stand"),
    "kitchen.counter": dict(p=(5.75, 0.0, -8.5), yaw=-90, kind="stand"),
    "kitchen.fridge": dict(p=(5.2, 0.0, -9.8), yaw=180, kind="stand"),
    "kitchen.table_ben": dict(p=(8.0, 0.0, -8.42), yaw=0, kind="sit", seat=0.47),
    "kitchen.table_jen": dict(p=(7.12, 0.0, -7.9), yaw=90, kind="sit", seat=0.47),
    "kitchen.table_rosie": dict(p=(8.88, 0.0, -7.9), yaw=-90, kind="sit", seat=0.47),
    "kitchen.back_door": dict(p=(10.8, 0.0, -9.85), yaw=180, kind="stand"),
    "kitchen.back_door_out": dict(p=(10.8, 0.0, -11.75), yaw=0, kind="stand"),
}


def disc(g, name, c, r, h, mat, n=16, hull=0.002, rx=90.0):
    """a cylinder with its origin at its base centre c, rotated rx degrees about x (90 = its axis along +z)"""
    ob = geo.cyl(name, (0, 0, 0), r, h, mat, n=n, loc=c)
    ob.rotation_euler[0] = math.radians(rx)
    return Pp.put(g, ob, inked=bool(hull), hull=hull if hull else None)


def _worktop():
    return mats.textured("worktop", "plaster", tile=(0.6, 0.6), tint="#e6dcc6", mottle=0.05, rough=0.4, spec=0.4, coat=0.15)


def kitchen(c):
    with geo.room("kitchen", c):
        north_run()
        fridge("kit.fridge", (5.17, 0.0, NORTH + 0.36))
        side_counter()
        table_area()
        back_corner()
        walls_and_window()


# ---------------------------------------------------------------- the north counter run, sink, stove, uppers
def north_run():
    cab = "#7a8a78"                                                     # sage paint, chipped
    x0, x1 = 5.62, 10.22                                                # fridge left of x0, back door right of x1
    zc = NORTH + CTR_D / 2
    # base cabinets in 0.6 m modules; the sink module (x 7.2-7.8) has doors only, the stove module is the range
    xs = [5.62, 6.22, 6.82, 7.2, 7.8, 8.4, 9.0, 9.62, 10.22]
    for a, b_ in zip(xs, xs[1:]):
        mid = (a + b_) / 2
        if 9.0 <= mid <= 9.62:
            continue                                                    # the range goes here
        sink_mod = 7.2 <= mid <= 7.8
        Pp.cabinet(f"kit.base_{a:.2f}", (mid, 0.0, zc), 0, b_ - a, 0.68 if sink_mod else CTR_H - 0.04, CTR_D, col=cab,
                   doors=1 if b_ - a < 0.45 else 2, drawers=0 if sink_mod else 1, legs=0.0, knob="#c8c0a0")
        if sink_mod:
            ff = Pp.grp("kit.sink_front", (0, 0, 0), 0)
            Pp.B(ff, "kit.sink_front.p", [a + 0.006, 0.686, NORTH + CTR_D - 0.022, b_ - 0.006, CTR_H - 0.046, NORTH + CTR_D - 0.004],
                 mats.wood("paintwood_" + cab.strip("#"), cab, tile=0.8, rough=0.55, spec=0.3), bevel=0.004)
    # toe kick shadow line
    tk = mats.flat("toekick", "#2e2a2c", 0.9)
    g = Pp.grp("kit.toekick", (0, 0, 0), 0)
    Pp.B(g, "kit.toekick.b", [x0, 0.0, NORTH + CTR_D - 0.08, 9.0, 0.08, NORTH + CTR_D - 0.06], tk, bevel=0, inked=False)
    Pp.B(g, "kit.toekick.b2", [9.62, 0.0, NORTH + CTR_D - 0.08, x1, 0.08, NORTH + CTR_D - 0.06], tk, bevel=0, inked=False)
    # worktop with the sink cut-out (x 7.22-7.78, z -10.88 .. -10.48)
    wt = _worktop()
    g = Pp.grp("kit.worktop", (0, 0, 0), 0)
    zt0, zt1 = NORTH, NORTH + CTR_D + 0.03
    for bb in ([x0, CTR_H - 0.04, zt0, 7.22, CTR_H, zt1], [7.78, CTR_H - 0.04, zt0, 9.0, CTR_H, zt1],
               [9.62, CTR_H - 0.04, zt0, x1, CTR_H, zt1],
               [7.22, CTR_H - 0.04, zt0, 7.78, CTR_H, NORTH + 0.12], [7.22, CTR_H - 0.04, NORTH + 0.52, 7.78, CTR_H, zt1]):
        Pp.B(g, "kit.worktop.s", bb, wt, bevel=0.006)
    sink("kit.sink", (7.5, CTR_H, NORTH + 0.32))
    stove("kit.stove", (9.31, 0.0, NORTH + 0.33))
    # upper cabinets left of the window and right of it (over the stove: the hood)
    for a, b_ in ((5.62, 6.62), (8.38, 9.0), (9.62, 10.22)):
        Pp.cabinet(f"kit.upper_{a:.2f}", ((a + b_) / 2, 1.5, NORTH + 0.18), 0, b_ - a, 0.68, 0.34, col=cab,
                   doors=2 if b_ - a > 0.7 else 1, drawers=0, knob="#c8c0a0")
    hood("kit.hood", (9.31, 1.62, NORTH + 0.25))
    # backsplash: square tiles between worktop and uppers, around the window
    bs = mats.textured("tiles_backsplash", "tile_kitchen", tile=(0.6, 0.6), mottle=0.03, rough=0.25, spec=0.5, coat=0.3)
    g = Pp.grp("kit.backsplash", (0, 0, 0), 0)
    for bb in ([x0, CTR_H, NORTH, 6.66, 1.5, NORTH + 0.012], [8.34, CTR_H, NORTH, 9.0, 1.5, NORTH + 0.012],
               [9.0, CTR_H, NORTH, 9.62, 1.62, NORTH + 0.012], [9.62, CTR_H, NORTH, x1, 1.5, NORTH + 0.012],
               [6.66, CTR_H, NORTH, 8.34, 1.03, NORTH + 0.012]):
        Pp.B(g, "kit.backsplash.s", bb, bs, bevel=0, inked=False)
    clutter_north()


def sink(name, loc):
    g = Pp.grp(name, loc, 0)
    st = mats.metal("steel_sink", "#b8bcc0", rough=0.22, worn=0.25, metal_k=0.85)
    # the basin: an open box 0.54 x 0.38, 0.2 deep, its rim on the worktop
    w, d, h = 0.27, 0.19, 0.2
    for bb in ([-w, -h, -d, w, -h + 0.012, d], [-w, -h, -d, -w + 0.012, 0.0, d], [w - 0.012, -h, -d, w, 0.0, d],
               [-w, -h, -d, w, 0.0, -d + 0.012], [-w, -h, d - 0.012, w, 0.0, d]):
        Pp.B(g, name + ".basin", bb, st, bevel=0.003, angle=40)
    Pp.B(g, name + ".rim", [-w - 0.02, 0.0, -d - 0.02, w + 0.02, 0.006, -d], st, bevel=0.002)
    # faucet: a post and a goose-neck arc, two handles
    Pp.CY(g, name + ".tap_post", (0, 0.0, -d - 0.06), 0.018, 0.22, st, n=14, hull=0.003)
    arc = [(0.0, 0.22, -d - 0.06), (0.0, 0.29, -d - 0.02), (0.0, 0.28, -d + 0.07), (0.0, 0.22, -d + 0.1)]
    for a, b_ in zip(arc, arc[1:]):
        L = math.dist(a, b_)
        ob = geo.cyl(name + ".tap_arc", (0, 0, 0), 0.011, L, st, n=10)
        mid = [(a[i] + b_[i]) / 2 for i in range(3)]
        ob.location = tob((mid[0], mid[1] - L / 2 * 0, mid[2]))
        # orient the cylinder (built along +y) along a->b
        dy, dz = b_[1] - a[1], b_[2] - a[2]
        ob.rotation_euler[0] = math.atan2(dz, dy)
        ob.location = tob((a[0], a[1], a[2]))
        Pp.put(g, ob, inked=False, hull=0.003)
    for sx in (-0.09, 0.09):
        Pp.CY(g, name + ".handle", (sx, 0.0, -d - 0.06), 0.016, 0.05, st, n=10, hull=0.003)
    # the dirty dishes: a stack of plates tipped in the basin, two mugs, a pot with a ladle
    for k in range(4):
        p = Pp.plate(name + f".dish{k}", (-0.08 + 0.01 * k, -h + 0.014 + 0.024 * k, 0.02), col="#f2eee6", r=0.12, dirty=True)
        p.parent = g; p.matrix_parent_inverse.identity(); p.location = tob((-0.08 + 0.01 * k, -h + 0.014 + 0.024 * k, 0.02))
        p.rotation_euler[0] = math.radians(14 + 3 * k)
    for k, (x, col) in enumerate(((0.15, "#3a6a8a"), (0.13, "#e8d8b8"))):
        m = Pp.mug(name + f".mug{k}", (x, -h + 0.014, -0.08 + 0.12 * k), 40 * k, col=col)
        m.parent = g; m.matrix_parent_inverse.identity(); m.location = tob((x, -h + 0.014, -0.08 + 0.12 * k))
        if k:
            m.rotation_euler[1] = math.radians(70)
    return g


def stove(name, loc):
    """a 60 cm range: white enamel body, oven door with a dark window, four coil burners, a back panel with knobs"""
    g = Pp.grp(name, loc, 0)
    en = mats.plastic("enamel_white", "#eeeae0", 0.25, 0.5)
    dk = mats.plastic("enamel_dark", "#2a2a2e", 0.35, 0.4)
    gl = mats.glass("oven_glass", "#1a1a20", refl=0.4, dark=True)
    chrome = mats.metal("chrome", "#d8dade", rough=0.15, worn=0.1, metal_k=0.9, scratch=False)
    Pp.B(g, name + ".body", [-0.3, 0.0, -0.31, 0.3, CTR_H - 0.01, 0.31], en, bevel=0.01)
    Pp.B(g, name + ".top", [-0.31, CTR_H - 0.01, -0.32, 0.31, CTR_H + 0.01, 0.32], en, bevel=0.006)
    Pp.B(g, name + ".door", [-0.27, 0.12, 0.31, 0.27, 0.72, 0.33], en, bevel=0.008)
    Pp.B(g, name + ".window", [-0.19, 0.3, 0.332, 0.19, 0.6, 0.336], gl, bevel=0.0)
    Pp.B(g, name + ".handle", [-0.22, 0.66, 0.35, 0.22, 0.68, 0.37], chrome, bevel=0.006)
    for sx in (-0.21, 0.21):
        Pp.B(g, name + ".hpost", [sx - 0.01, 0.66, 0.33, sx + 0.01, 0.68, 0.36], chrome, bevel=0.003, inked=False)
    Pp.B(g, name + ".drawer", [-0.27, 0.02, 0.31, 0.27, 0.1, 0.325], en, bevel=0.006)
    coil = mats.metal("coil", "#2e2a2a", rough=0.4, worn=0.4, scratch=False)
    for (bx, bz, r) in ((-0.15, -0.14, 0.085), (0.15, -0.14, 0.07), (-0.15, 0.13, 0.07), (0.15, 0.13, 0.085)):
        Pp.CY(g, name + ".drip", (bx, CTR_H + 0.01, bz), r + 0.02, 0.004, chrome, n=24, hull=0.002)
        for k in range(3):
            rr = r * (0.4 + 0.3 * k)
            ring = geo.lathe(name + ".coil", [(rr - 0.006, 0.0), (rr + 0.006, 0.0), (rr + 0.006, 0.01), (rr - 0.006, 0.01)], (0, 0, 0), coil, n=24)
            ring.location = tob((bx, CTR_H + 0.014, bz))
            Pp.put(g, ring, inked=False)
    Pp.B(g, name + ".panel", [-0.31, CTR_H + 0.01, -0.32, 0.31, CTR_H + 0.16, -0.27], en, bevel=0.006)
    for k in range(4):
        disc(g, name + ".knob", (-0.22 + 0.147 * k, CTR_H + 0.07, -0.27), 0.02, 0.025, dk, n=14, hull=0.003)
    # a pot on the back left burner, a frying pan front right (empty, greasy)
    pot = mats.metal("pot", "#a8acb2", rough=0.3, worn=0.35, metal_k=0.8)
    Pp.LA(g, name + ".pot", [(0.0, 0.0), (0.1, 0.0), (0.105, 0.01), (0.105, 0.15), (0.11, 0.155), (0.095, 0.155), (0.095, 0.012), (0.0, 0.012)],
          (-0.15, CTR_H + 0.015, -0.14), pot, n=24, hull=0.003)
    Pp.LA(g, name + ".pan", [(0.0, 0.0), (0.11, 0.0), (0.13, 0.04), (0.122, 0.042), (0.105, 0.008), (0.0, 0.008)],
          (0.15, CTR_H + 0.015, 0.13), dk, n=24, hull=0.003)
    Pp.B(g, name + ".pan_handle", [0.27, CTR_H + 0.04, 0.115, 0.46, CTR_H + 0.055, 0.145], dk, bevel=0.006)
    return g


def hood(name, loc):
    g = Pp.grp(name, loc, 0)
    m = mats.metal("hood_metal", "#c8c4bc", rough=0.35, worn=0.3, metal_k=0.6)
    V = [(-0.33, 0.0, -0.25), (0.33, 0.0, -0.25), (0.33, 0.0, 0.2), (-0.33, 0.0, 0.2),
         (-0.25, 0.28, -0.25), (0.25, 0.28, -0.25), (0.25, 0.28, 0.0), (-0.25, 0.28, 0.0)]
    F = [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2]]
    ob = geo.outward(geo.mesh(name + ".body", V, F, [m], [(v[0], v[1] + v[2]) for f in F for v in (V[i] for i in f)]))
    Pp.put(g, ob, inked=True, angle=30)
    Pp.B(g, name + ".duct", [-0.12, 0.28, -0.25, 0.12, 1.08, -0.05], m, bevel=0.004)
    return g


def clutter_north():
    """what is on the north worktop: a dish rack, takeout boxes, a toaster, a cold coffee maker, paper towels"""
    y = CTR_H
    g = Pp.grp("kit.rack", (8.1, y, NORTH + 0.3), 0)
    wire = mats.metal("rack_wire", "#d0d4d8", rough=0.3, worn=0.1, scratch=False)
    Pp.B(g, "kit.rack.tray", [-0.2, 0.0, -0.15, 0.2, 0.02, 0.15], mats.plastic("rack_tray", "#8ab0c8", 0.4), bevel=0.006)
    for k in range(7):
        Pp.B(g, "kit.rack.w", [-0.19 + k * 0.063, 0.02, -0.14, -0.185 + k * 0.063, 0.14, 0.14], wire, bevel=0, inked=False)
    for k in range(2):
        p = Pp.plate(f"kit.rack.plate{k}", (0, 0, 0), r=0.11)
        p.parent = g; p.matrix_parent_inverse.identity(); p.location = tob((-0.06 + 0.07 * k, 0.12, 0.0))
        p.rotation_euler[1] = math.radians(90); p.rotation_euler[0] = math.radians(8)
    # takeout boxes (white folded cartons, one open)
    tm = mats.flat("takeout", "#f2eee6", 0.8)
    for k, (x, z, yaw) in enumerate(((6.0, NORTH + 0.32, 15), (6.25, NORTH + 0.42, -20), (8.75, NORTH + 0.38, 40))):
        g = Pp.grp(f"kit.takeout{k}", (x, y, z), yaw)
        V = [(-0.06, 0.0, -0.05), (0.06, 0.0, -0.05), (0.06, 0.0, 0.05), (-0.06, 0.0, 0.05),
             (-0.08, 0.1, -0.07), (0.08, 0.1, -0.07), (0.08, 0.1, 0.07), (-0.08, 0.1, 0.07)]
        F = [[0, 3, 2, 1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]] + ([[4, 5, 6, 7]] if k != 1 else [])
        ob = geo.outward(geo.mesh(f"kit.takeout{k}.b", V, F, [tm], [(v[0] + v[2], v[1]) for f in F for v in (V[i] for i in f)]))
        Pp.put(g, ob, inked=True, angle=30)
        Pp.B(g, f"kit.takeout{k}.h", [-0.002, 0.1, -0.04, 0.002, 0.14, 0.04], mats.metal("wire_h", "#b0b4b8", 0.3, 0.1, scratch=False), bevel=0, inked=False)
    # toaster and coffee maker by the uppers
    g = Pp.grp("kit.toaster", (6.0, y, NORTH + 0.14), 0)
    chrome = mats.metal("chrome", "#d8dade", rough=0.15, worn=0.1, metal_k=0.9, scratch=False)
    Pp.put(g, Pp.rounded_box("kit.toaster.b", [-0.14, 0.0, -0.08, 0.14, 0.19, 0.08], chrome, 0.03, 3), inked=False, hull=0.003)
    for sx in (-0.05, 0.05):
        Pp.B(g, "kit.toaster.slot", [sx - 0.015, 0.185, -0.06, sx + 0.015, 0.192, 0.06], mats.flat("slot", "#1a1a1c"), bevel=0, inked=False)
    g = Pp.grp("kit.coffee", (6.42, y, NORTH + 0.15), 0)
    blk = mats.plastic("coffee_black", "#2a2a2e", 0.35, 0.4)
    Pp.B(g, "kit.coffee.base", [-0.1, 0.0, -0.1, 0.1, 0.03, 0.12], blk, bevel=0.008)
    Pp.B(g, "kit.coffee.tower", [-0.1, 0.0, -0.12, 0.1, 0.34, -0.03], blk, bevel=0.01)
    Pp.B(g, "kit.coffee.head", [-0.1, 0.28, -0.12, 0.1, 0.34, 0.1], blk, bevel=0.01)
    Pp.LA(g, "kit.coffee.pot", [(0.0, 0.03), (0.07, 0.03), (0.075, 0.08), (0.06, 0.17), (0.04, 0.19), (0.0, 0.19)],
          (0, 0, 0.03), mats.glass("carafe", "#3a2a20", refl=0.35, dark=True), n=20, hull=0.003)
    # paper towels on a holder, a dish soap bottle by the tap
    g = Pp.grp("kit.towels", (8.85, y, NORTH + 0.14), 0)
    Pp.CY(g, "kit.towels.roll", (0, 0.0, 0), 0.06, 0.26, mats.paint("towel_paper", "#f4f2ec", plaster=0.6, bump=0.2), n=20, hull=0.003)
    Pp.CY(g, "kit.towels.pin", (0, 0.0, 0), 0.008, 0.3, chrome, n=8, hull=0.0)
    Pp.LA(Pp.grp("kit.soap", (7.86, y, NORTH + 0.1), 0), "kit.soap.b",
          [(0.0, 0.0), (0.03, 0.0), (0.03, 0.15), (0.012, 0.18), (0.008, 0.21), (0.0, 0.21)], (0, 0, 0),
          mats.plastic("soap", "#5ab05a", 0.2, 0.5), n=14, hull=0.003)


# ---------------------------------------------------------------- the fridge: calendar pages + Rosie's drawing
def fridge(name, loc):
    """a fridge-freezer in the north-west corner, front facing +z: freezer door on top with the lit dispenser panel,
    the fridge door below with the sober calendar (calendar_day1/2/3) and Rosie's drawing under magnets"""
    g = Pp.grp(name, loc, 0)
    en = mats.plastic("fridge_enamel", "#e8e6dc", 0.3, 0.45)
    seal = mats.flat("fridge_seal", "#3a3a3c", 0.7)
    chrome = mats.metal("chrome", "#d8dade", rough=0.15, worn=0.1, metal_k=0.9, scratch=False)
    w, d, h = 0.76, 0.7, 1.78
    Pp.B(g, name + ".body", [-w / 2, 0.0, -d / 2, w / 2, h, d / 2 - 0.05], en, bevel=0.02)
    Pp.B(g, name + ".freezer", [-w / 2 + 0.01, 1.2, d / 2 - 0.05, w / 2 - 0.01, h - 0.01, d / 2], en, bevel=0.015)
    Pp.B(g, name + ".door", [-w / 2 + 0.01, 0.06, d / 2 - 0.05, w / 2 - 0.01, 1.18, d / 2], en, bevel=0.015)
    Pp.B(g, name + ".seal", [-w / 2 + 0.01, 1.18, d / 2 - 0.045, w / 2 - 0.01, 1.2, d / 2 - 0.005], seal, bevel=0, inked=False)
    for (ya, yb) in ((1.26, 1.5), (0.75, 1.12)):
        Pp.B(g, name + ".handle", [w / 2 - 0.08, ya, d / 2 + 0.02, w / 2 - 0.055, yb, d / 2 + 0.045], chrome, bevel=0.008)
    # the dispenser panel: a dark recess with a softly lit display (L_fridge_glow)
    Pp.B(g, name + ".disp", [-0.22, 1.32, d / 2 + 0.0005, 0.0, 1.62, d / 2 + 0.004], mats.plastic("disp", "#3a4048", 0.3, 0.4), bevel=0.004)
    pm = mats.glow("fridge_display", "#bfe0ff", 3.0, light="fridge_glow", base="#2a3440", off=0.15)
    Pp.B(g, name + ".display", [-0.19, 1.55, d / 2 + 0.004, -0.03, 1.6, d / 2 + 0.006], pm, bevel=0, inked=False)
    L = Pp.light("fridge_glow", (0, 0, 0), 3.5, "#cfe4ff", kind='AREA', size=(0.18, 0.08), on=FRIDGE_ON)
    L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((-0.11, 1.5, d / 2 + 0.08))
    L.rotation_euler = (math.radians(-90), 0, 0)              # an area light shines along its local -Z: -90 about x faces three +z
    L.data.spread = math.radians(140)
    # the calendar pages on the fridge door (0.30 x 0.40 m), one dyn per page; 2 and 3 hidden at rest
    zf = d / 2 + 0.0015
    for day in (1, 2, 3):
        pg = Pp.grp(f"calendar_day{day}", (0.05, 0.86, zf), 0, dyn=f"calendar_day{day}")
        pg.parent = g; pg.matrix_parent_inverse.identity(); pg.location = tob((0.05, 0.86, zf))
        if day > 1:
            pg["rest_hidden"] = True
        m = mats.sign(f"sign_calendar_day{day}", f"calendar_day{day}.png", rough=0.85)
        q = geo.quad(f"calendar_day{day}.page", [(-0.15, -0.2, 0.0), (0.15, -0.2, 0.0), (0.15, 0.2, 0.0), (-0.15, 0.2, 0.0)], m)
        Pp.put(pg, q, inked=False)
    # Rosie's drawing, a takeout menu, magnets
    for nm, png, (x, y_, w_, h_, rot) in (("kit.drawing", "rosie_drawing.png", (-0.16, 0.42, 0.21, 0.15, -6)),):
        dg = Pp.grp(nm, (x, y_, zf + 0.0006), 0)
        dg.parent = g; dg.matrix_parent_inverse.identity(); dg.location = tob((x, y_, zf + 0.0006))
        dg.rotation_euler[1] = math.radians(rot)
        q = geo.quad(nm + ".q", [(-w_ / 2, -h_ / 2, 0), (w_ / 2, -h_ / 2, 0), (w_ / 2, h_ / 2, 0), (-w_ / 2, h_ / 2, 0)],
                     mats.sign("sign_" + png[:-4], png))
        Pp.put(dg, q, inked=False)
    for k, (x, y_, col) in enumerate(((0.05, 1.07, "#d8402a"), (-0.2, 0.5, "#3a8ad8"), (-0.1, 0.5, "#f2c43a"), (0.27, 0.3, "#5ab05a"))):
        disc(g, name + f".magnet{k}", (x, y_, d / 2 + 0.002), 0.016, 0.012, mats.plastic("magnet_" + col.strip("#"), col, 0.3, 0.4), n=12)
    # on top of the fridge: a dusty cereal box and a basket
    Pp.B(g, name + ".basket", [-0.3, h, -0.2, 0.05, h + 0.12, 0.15], mats.wood("basket", "#b08a5a", tile=0.1), bevel=0.01)
    return g


# ---------------------------------------------------------------- the side counter on the west wall: cereal, notice
def side_counter():
    cab = "#7a8a78"
    zc0, zc1 = -9.4, -7.7                                             # along the west wall
    xc = WEST + CTR_D / 2
    Pp.cabinet("kit.side_base", (xc, 0.0, (zc0 + zc1) / 2), 90, zc1 - zc0, CTR_H - 0.04, CTR_D, col=cab, doors=2, drawers=1, knob="#c8c0a0")
    g = Pp.grp("kit.side_top", (0, 0, 0), 0)
    Pp.B(g, "kit.side_top.s", [WEST, CTR_H - 0.04, zc0 - 0.02, WEST + CTR_D + 0.03, CTR_H, zc1 + 0.02], _worktop(), bevel=0.006)
    bs = mats.textured("tiles_backsplash", "tile_kitchen", tile=(0.6, 0.6))
    Pp.B(g, "kit.side_splash", [WEST, CTR_H, zc0, WEST + 0.012, 1.28, zc1], bs, bevel=0, inked=False)
    # the open cereal shelf above: two boards on brackets; cereal boxes in front, three bottles hidden behind them
    sh = mats.wood("shelf_pine", "#c89a64", tile=0.6)
    for y in (1.42, 1.84):
        Pp.B(g, "kit.shelf", [WEST, y - 0.025, -9.2, WEST + 0.3, y, -7.9], sh, bevel=0.004)
        for z in (-9.05, -8.05):
            Pp.B(g, "kit.bracket", [WEST, y - 0.18, z - 0.012, WEST + 0.22, y - 0.025, z + 0.012], mats.metal("bracket", "#3a3436", 0.4, 0.2, scratch=False), bevel=0.003)
    # cereal boxes face +x (into the room); bottles 3-5 behind them (x nearer the wall)
    for k, (z, png, hh) in enumerate(((-8.87, "cereal_a.png", 0.3), (-8.63, "cereal_b.png", 0.3), (-8.4, "cereal_a.png", 0.27))):
        cg = Pp.grp(f"kit.cereal{k}", (WEST + 0.2, 1.42, z), 90 + (k - 1) * 4)
        box_m = mats.flat("cereal_side_" + str(k), ["#f2c43a", "#3a8a5a", "#f2c43a"][k], 0.7)
        Pp.B(cg, f"kit.cereal{k}.b", [-0.1, 0.0, -0.035, 0.1, hh, 0.035], box_m, bevel=0.003)
        q = geo.quad(f"kit.cereal{k}.front", [(-0.1, 0.0, 0.0355), (0.1, 0.0, 0.0355), (0.1, hh, 0.0355), (-0.1, hh, 0.0355)],
                     mats.sign("sign_" + png[:-4], png))
        Pp.put(cg, q, inked=False)
    for k, z in enumerate((-8.83, -8.6, -8.43)):
        Pp.bottle(f"bottle_{k + 3}", (WEST + 0.07, 1.42, z), 10 * k, col="#5a3a1a" if k != 1 else "#3f6a3a", h=0.27, dyn=f"bottle_{k + 3}")
    # top shelf: jars, a radio
    for k, z in enumerate((-9.05, -8.9)):
        Pp.LA(Pp.grp(f"kit.jar{k}", (WEST + 0.15, 1.84, z), 0), f"kit.jar{k}.g",
              [(0.0, 0.0), (0.05, 0.0), (0.055, 0.01), (0.055, 0.15), (0.045, 0.16), (0.0, 0.16)], (0, 0, 0),
              mats.glass("jar_glass", "#e8eef0", refl=0.25), n=18, hull=0.003)
    rg = Pp.grp("kit.radio", (WEST + 0.15, 1.84, -8.3), 90)
    Pp.put(rg, Pp.rounded_box("kit.radio.b", [-0.15, 0.0, -0.06, 0.15, 0.16, 0.06], mats.plastic("radio", "#c86a3a", 0.35, 0.4), 0.02, 3), inked=False, hull=0.003)
    disc(rg, "kit.radio.dial", (0.08, 0.08, 0.06), 0.035, 0.01, mats.flat("dial", "#f2e6c8", 0.5), n=18)
    # on the worktop: the red bank notice (face up), the clinic leaflet half under it, the pill bottle, the six-pack
    y = CTR_H
    paper("notice", (WEST + 0.32, y, -9.0), 100, 0.21, 0.28, "notice.png", dyn="notice")
    paper("leaflet", (WEST + 0.38, y - 0.0004, -8.7), 70, 0.14, 0.21, "leaflet.png", dyn="leaflet")
    pill_bottle("pill_bottle", (WEST + 0.2, y, -8.4))
    sixpack("sixpack", (WEST + 0.3, y, -8.0), 95)
    Pp.mug("kit.mug_side", (WEST + 0.5, y, -9.27), 30, col="#3a8a8a")


def paper(name, loc, yaw, w, h, png, dyn=None, lift=0.0):
    """a sheet of paper lying face up (top edge toward -z before yaw), a slight curl"""
    g = Pp.grp(name, loc, yaw, dyn=dyn)
    m = mats.sign("sign_" + png[:-4], png, rough=0.85)
    V = [(-w / 2, 0.0015, -h / 2), (w / 2, 0.0015, -h / 2), (w / 2, 0.0015 + 0.004, h / 2), (-w / 2, 0.0015 + 0.004, h / 2)]
    q = geo.mesh(name + ".sheet", V, [[3, 2, 1, 0]], [m], [(0, 1), (1, 1), (1, 0), (0, 0)][::-1])
    Pp.put(g, q, inked=False)
    back = mats.flat("paper_back", "#f2eee4", 0.9)
    Vb = [(x, y_ - 0.0006, z) for (x, y_, z) in V]
    qb = geo.mesh(name + ".back", Vb, [[0, 1, 2, 3]], [back])
    Pp.put(g, qb, inked=False)
    return g


def pill_bottle(name, loc):
    g = Pp.grp(name, loc, 25, dyn=name)
    am = mats.glass("pill_amber", "#d8822a", refl=0.3)
    Pp.LA(g, name + ".b", [(0.0, 0.0), (0.022, 0.0), (0.024, 0.006), (0.024, 0.075), (0.0, 0.075)], (0, 0, 0), am, n=18, hull=0.002)
    Pp.LA(g, name + ".cap", [(0.0, 0.075), (0.027, 0.075), (0.027, 0.095), (0.0, 0.095)], (0, 0, 0),
          mats.plastic("pill_cap", "#f2f2ee", 0.3, 0.4), n=18, hull=0.002)
    Pp.LA(g, name + ".label", [(0.0245, 0.02), (0.0245, 0.06)], (0, 0, 0), mats.flat("pill_label", "#f6f4ee", 0.8), n=18, hull=0)
    return g


def sixpack(name, loc, yaw):
    """a cardboard six-pack carrier (COPPER CREEK, made up) with six brown bottles"""
    g = Pp.grp(name, loc, yaw, dyn=name)
    cb = mats.flat("carton_card", "#2a5a8a", 0.8)
    side = mats.sign("sign_carton", "carton.png", rough=0.8)
    w, d, h = 0.27, 0.18, 0.12
    Pp.B(g, name + ".base", [-w / 2, 0.0, -d / 2, w / 2, 0.006, d / 2], cb, bevel=0.002)
    for sz in (-1, 1):
        q = geo.quad(name + ".side", [(-w / 2 * sz, 0.0, sz * d / 2), (w / 2 * sz, 0.0, sz * d / 2), (w / 2 * sz, h, sz * d / 2), (-w / 2 * sz, h, sz * d / 2)], side)
        Pp.put(g, q, inked=True, angle=30)
    for sx in (-1, 1):
        Pp.B(g, name + ".end", [sx * w / 2 - 0.002, 0.0, -d / 2, sx * w / 2 + 0.002, h, d / 2], cb, bevel=0, inked=True)
    Pp.B(g, name + ".divider", [-w / 2, 0.0, -0.002, w / 2, 0.2, 0.002], cb, bevel=0.002)
    for i in range(3):
        for j in range(2):
            bt = Pp.bottle(f"{name}.b{i}{j}", (0, 0, 0), 0, col="#5a3a1a", h=0.23, r=0.031, label="#d89a3a")
            bt.parent = g; bt.matrix_parent_inverse.identity(); bt.location = tob((-0.085 + 0.085 * i, 0.006, -0.045 + 0.09 * j))
    return g


# ---------------------------------------------------------------- the table, three places, the pendant
def table_area():
    tx, tz = 8.0, -7.9
    Pp.table_rect("kit.table", (tx, 0.0, tz), 0, 1.3, 0.82, 0.76, top="#b08a5a", legs="#8a6a44")
    for nm, (x, z, yaw) in (("kit.chair_ben", (tx, tz - 0.62, 0)), ("kit.chair_jen", (tx - 0.88, tz, 90)),
                            ("kit.chair_rosie", (tx + 0.88, tz, -90))):
        Pp.chair(nm, (x, 0.0, z), yaw, col="#8a6a44", seat="#a85a3a")
    y = 0.76
    for k, (x, z) in enumerate(((tx, tz - 0.24), (tx - 0.42, tz), (tx + 0.42, tz))):
        Pp.plate(f"plate_{k + 1}", (x, y, z), col="#f2eee6", r=0.12, dyn=f"plate_{k + 1}")
    # the Child Services letter by Jen's place (sc. 13); unopened mail, a cereal bowl and a mug by Ben's
    paper("letter", (tx - 0.3, y, tz + 0.26), 12, 0.21, 0.28, "cps_letter.png", dyn="letter")
    Pp.papers("kit.table_mail", (tx + 0.3, y, tz + 0.25), 0, n=4, spread=0.06, seed=21, colors=["#f2eee4", "#e8dcc8", "#ffd8c8"])
    bowl = mats.plastic("bowl_blue", "#4a7ab8", 0.3, 0.4)
    Pp.LA(Pp.grp("kit.bowl", (tx + 0.2, y, tz - 0.25), 0), "kit.bowl.b",
          [(0.0, 0.0), (0.04, 0.0), (0.075, 0.05), (0.078, 0.055), (0.0, 0.03)], (0, 0, 0), bowl, n=24, hull=0.003)
    Pp.mug("kit.mug_ben", (tx - 0.2, y, tz - 0.3), -30, col="#e8e0d0")
    # the pendant: an enamel cone on a cord (L_kitchen_pendant)
    pendant("kit.pendant", (tx, 2.7, tz), "kitchen_pendant", power=240, on=PENDANT_ON, drop=0.95)


def pendant(name, loc, light_name, power=120, on=None, drop=0.9):
    g = Pp.grp(name, loc, 0)
    mc = mats.flat("cord", "#2a2228", 0.6)
    Pp.CY(g, name + ".rose", (0, -0.03, 0), 0.05, 0.03, mats.flat("rose", "#e8e2d4"), n=16, hull=0.003)
    Pp.CY(g, name + ".cord", (0, -drop, 0), 0.004, drop, mc, n=6, hull=0.0)
    sh = mats.glow("shade_" + light_name, "#ffd9a0", 1.2, light=light_name, base="#3a6a5a", off=0.0)
    Pp.LA(g, name + ".shade", [(0.03, -drop), (0.05, -drop - 0.02), (0.2, -drop - 0.2), (0.21, -drop - 0.215),
                               (0.195, -drop - 0.21), (0.045, -drop - 0.03)], (0, 0, 0), sh, n=32, hull=0.004, cap=False)
    inner = mats.glow("shadein_" + light_name, "#fff0d0", 4.0, light=light_name, base="#f2ead8", off=0.0)
    Pp.LA(g, name + ".inner", [(0.047, -drop - 0.025), (0.193, -drop - 0.205)], (0, 0, 0), inner, n=32, hull=0, cap=False)
    bulb = mats.glow("bulb_" + light_name, "#fff2d8", 30.0, light=light_name)
    bo = Pp.LA(g, name + ".bulb", [(0.0, -drop - 0.16), (0.03, -drop - 0.145), (0.035, -drop - 0.11), (0.017, -drop - 0.07), (0.0, -drop - 0.06)],
               (0, 0, 0), bulb, n=14, hull=0.0)
    bo.visible_shadow = False                                  # the spot sits inside the bulb: it must not block it
    L = Pp.light(light_name, (0, 0, 0), power, "#ffd29a", 0.05, kind='SPOT', spot=(120, 0.6), on=on)
    L.parent = g; L.matrix_parent_inverse.identity(); L.location = tob((0, -drop - 0.11, 0))
    L.rotation_euler = (0, 0, 0)                               # a spot shines along its local -Z = Blender -Z = three -y: down
    return g


# ---------------------------------------------------------------- the back corner: trash, broom, mat
def back_corner():
    bin_ = Pp.grp("kit.bin", (EAST - 0.25, 0.0, -9.85), -90)
    Pp.CY(bin_, "kit.bin.b", (0, 0, 0), 0.17, 0.6, mats.metal("bin", "#b8bcc0", rough=0.3, worn=0.3, metal_k=0.7), n=24, r2=0.15, hull=0.004)
    disc(bin_, "kit.bin.lid", (0, 0.6, 0), 0.18, 0.04, mats.metal("bin_lid", "#a8acb2", rough=0.3, worn=0.3), n=24, hull=0.003, rx=-12)
    Pp.bottle("kit.bin_bottle", (EAST - 0.27, 0.48, -9.83), 0, col="#3f6a3a", h=0.27)
    bag = mats.plastic("trashbag", "#2a2a30", 0.35, 0.5)
    ob = Pp.rounded_box("kit.bag", [-0.2, 0.0, -0.18, 0.2, 0.5, 0.18], bag, 0.12, 3)
    ob.modifiers.new("s", 'SUBSURF').levels = 1
    g = Pp.grp("kit.bag_g", (EAST - 0.28, 0.0, -9.3), 20)
    Pp.put(g, ob, inked=False, hull=0.004)
    Pp.rug("kit.backmat", (10.8, 0.0, -10.35), 0, 0.8, 0.5, "rug_diner_mat", fringe=None)
    # a broom leaning by the side door
    g = Pp.grp("kit.broom", (EAST - 0.05, 0.0, -8.92), 0)
    stick = geo.cyl("kit.broom.stick", (0, 0, 0), 0.012, 1.3, mats.wood("broom", "#c8a068", tile=0.3), n=8)
    stick.rotation_euler[0] = math.radians(-10)
    Pp.put(g, stick, inked=False, hull=0.003)
    Pp.B(g, "kit.broom.head", [-0.14, 0.0, -0.04, 0.14, 0.16, 0.0], mats.flat("bristle", "#d8b860", 0.9), bevel=0.01)


# ---------------------------------------------------------------- walls: window curtain, sill plant, switch, picture
def walls_and_window():
    rod = mats.metal("rod_small", "#c8c0a8", 0.3, 0.2, scratch=False)
    g = Pp.grp("kit.cafe_rod", (0, 0, 0), 0)
    rd = geo.cyl("kit.cafe_rod.c", (0, 0, 0), 0.008, 1.7, rod, n=8)
    rd.rotation_euler[1] = math.radians(90); rd.location = tob((6.65, 1.62, NORTH + 0.05))
    Pp.put(g, rd, inked=False, hull=0.002)
    for x in (7.1, 7.9):
        Pp.curtain(f"kit.cafe{x}", (x, 1.62, NORTH + 0.06), 0, 0.82, 0.55, "#e8c86a", folds=7)
    Pp.plant("kit.basil", (7.95, 1.05, NORTH + 0.1), 0, pot="#c86a3a", wilted=0.95, h=0.22, seed=11)
    Pp.switch_plate("kit.switch", (EAST, 1.15, -7.5), -90)
    Pp.switch_plate("kit.outlet", (5.9, 1.12, NORTH), 0, kind="outlet")
    Pp.picture("kit.plate_art", (EAST, 1.7, -6.6), -90, 0.34, 0.34, "art_landscape", frame="#c8b890", tilt=3)


ROOMS = {"kitchen": kitchen}
