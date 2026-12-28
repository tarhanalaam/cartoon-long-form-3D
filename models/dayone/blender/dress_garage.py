"""Dressing of the garage and the driveway, start-of-episode-1 state (bible): Frank's father's old tow truck under a
dusty tarp, a whole wall of good tools (a painted shadow board), the workbench, the HALE AUTO sign face-down on the
floor, Rosie's little purple tools; outside, Jen's tired hatchback on the driveway, Gloria's sedan (shown only in
her scenes), the empty sign mount on the garage's false front and the lit sign (hidden until the finale).

Garage (inner faces): x 11.74 .. 18.4, z -9.0 .. 0.0, ceiling 3.4. The roll-up door is the south wall (x 12.5-17.7),
the side door from the kitchen is on the west wall (z -8.65 .. -7.8, swings in: keep x < 12.6 there clear), the
window is on the east wall (z -6.4 .. -4.6).

Lights: L_garage_lamp (the hanging caged work lamp), L_garage_tubes (two dusty fluorescent fixtures, extra),
L_sign_glow (the lit HALE AUTO sign: off in every rig, the shot turns it on with sign_wall shown), car lights
L_jen_car_lights / L_gloria_car_lights / L_truck_lights, L_truck_beacon (all off in every rig).
Dyns: truck + truck_hood, tarp (on the truck) + tarp_pile (hidden at rest), sign_floor, wrench, jen_car +
jen_car_hood, gloria_car + gloria_car_hood, sign_wall (hidden at rest). Hoods: rotate about local x, open = -55.
"""
import math

import bpy
import numpy as np

from . import geo, ink, mats, props as Pp, vehicles as Vh
from .common import SIGNS, b as tob

R = np.random.default_rng(77)

LAMP_ON = dict(night=1.0, morning=0.7, day=0.7, sunset=0.9)
TUBES_ON = dict(night=0.0, morning=0.8, day=0.8, sunset=0.0)

WEST, EAST, NORTH, SOUTH = 11.74, 18.4, -9.0, 0.0
TRUCK = (16.1, 0.0, -5.1)

MARKS = {
    "garage.truck_front": dict(p=(16.1, 0.0, -1.35), yaw=180, kind="stand"),
    "garage.bench": dict(p=(12.95, 0.0, -5.2), yaw=-90, kind="stand"),
    "garage.tarp": dict(p=(14.55, 0.0, -4.6), yaw=90, kind="stand"),
    "garage.rosie_tools": dict(p=(13.25, 0.0, -2.55), yaw=-90, kind="stand"),
    "garage.side_door": dict(p=(12.35, 0.0, -7.2), yaw=-90, kind="stand"),
    "garage.sign_floor": dict(p=(13.05, 0.0, -6.0), yaw=90, kind="stand"),
    "garage.door_in": dict(p=(14.2, 0.0, -0.7), yaw=180, kind="stand"),
    "driveway.gloria_car": dict(p=(13.3, 0.0, 3.25), yaw=0, kind="stand"),
    "driveway.gloria_side": dict(p=(12.05, 0.0, 4.7), yaw=90, kind="stand"),
    "driveway.jen_car": dict(p=(16.7, 0.0, 2.25), yaw=0, kind="stand"),
    "driveway.jen_door": dict(p=(17.75, 0.0, 4.2), yaw=-90, kind="stand"),
    "driveway.curb": dict(p=(14.2, 0.0, 9.9), yaw=180, kind="stand"),
    "driveway.sign_mount": dict(p=(15.05, 0.0, 2.2), yaw=180, kind="stand"),
    "driveway.garage_door": dict(p=(15.0, 0.0, 0.8), yaw=0, kind="stand"),
}


# --------------------------------------------------------------------------------------------- garage
def garage(c):
    with geo.room("garage", c):
        truck = Vh.tow_truck("garage.truck", TRUCK, 0, col="#c99a3a", dyn="truck")
        joists()
        lamp()
        tubes()
        bench()
        pegboard()
        rosie_tools()
        shelves()
        north_wall()
        east_wall()
        floor_things()
        sign_floor()
        bpy.context.view_layer.update()
        tarp(truck)
        tarp_pile()


def joists():
    wd = mats.wood("joist", "#b8925e", tile=0.8, rough=0.8, spec=0.1, rot=1.5708)
    g = Pp.grp("gar.joists", (0, 0, 0), 0)
    z = NORTH + 0.3
    while z < SOUTH - 0.1:
        Pp.B(g, "gar.joist", [WEST, 3.18, z - 0.025, EAST, 3.4, z + 0.025], wd, bevel=0.004, angle=40)
        z += 0.6
    # storage boards laid over the joists in the north-west corner, a box and a spare tyre on them
    Pp.B(g, "gar.loft", [WEST, 3.4, NORTH, 14.6, 3.42, NORTH + 1.8], wd, bevel=0.003)
    for k in range(4):
        Pp.B(g, "gar.loftboard", [WEST + 0.02, 3.4 - 0.0, NORTH + 0.05 + k * 0.45, 14.55, 3.42, NORTH + 0.45 + k * 0.45], wd, bevel=0.002)


def lamp():
    """the hanging caged work lamp: a ceiling hook, its cord, a red-free yellow cage, a reflector, the bulb"""
    hx, hz = 13.6, -4.7
    y0 = 2.25
    g = Pp.grp("gar.lamp", (hx, y0, hz), 0)
    cord = mats.flat("cord", "#2a2a2e", 0.6, 0.2)
    Pp.CY(g, "gar.lamp.cord", (0, 0.22, 0), 0.006, 3.18 - y0 - 0.22, cord, n=8, hull=0)
    yel = mats.plastic("lamp_cage", "#e8b83a", 0.5)
    met = mats.metal("lamp_reflector", "#c8ccd0", 0.25, 0.2, metal_k=0.9, scratch=False)
    Pp.LA(g, "gar.lamp.handle", [(0.0, 0.12), (0.03, 0.12), (0.03, 0.25), (0.0, 0.25)], (0, 0, 0), yel, n=12, hull=0.003)
    Pp.LA(g, "gar.lamp.refl", [(0.03, 0.12), (0.07, 0.1), (0.1, 0.05), (0.11, 0.02), (0.105, 0.01)], (0, 0, 0), met, n=24, hull=0.003, cap=False)
    bulb = mats.glow("glow_garage_lamp", "#fff0c8", 30.0, light="garage_lamp", base="#f2ead0")
    Pp.LA(g, "gar.lamp.bulb", [(0.0, -0.08), (0.03, -0.075), (0.045, -0.04), (0.04, 0.0), (0.02, 0.06), (0.0, 0.07)],
          (0, 0, 0), bulb, n=16, hull=0)
    for k in range(5):       # the cage: rings + ribs
        yy = -0.09 + k * 0.045
        rr = 0.06 + 0.01 * math.sin(k / 4 * math.pi)
        Pp.LA(g, "gar.lamp.ring", [(rr - 0.004, yy - 0.003), (rr + 0.004, yy - 0.003), (rr + 0.004, yy + 0.003), (rr - 0.004, yy + 0.003)],
              (0, 0, 0), yel, n=18, hull=0, cap=False)      # open rings (a capped ring is a disc that blocks the bulb)
    for k in range(6):
        a = k * math.pi / 3
        Pp.B(g, "gar.lamp.rib", [0.064 * math.cos(a) - 0.003, -0.1, 0.064 * math.sin(a) - 0.003, 0.064 * math.cos(a) + 0.003, 0.03,
                                  0.064 * math.sin(a) + 0.003], yel, bevel=0, inked=False)
    Pp.CY(g, "gar.lamp.hook", (0, 3.18 - y0 - 0.02, 0), 0.02, 0.04, met, n=8, hull=0.002)
    L = Pp.light("garage_lamp", (hx, y0 - 0.01, hz), 85, "#ffd9a0", 0.05, on=LAMP_ON)
    return g


def tubes():
    hous = mats.metal("tube_housing", "#d8d4cc", 0.5, 0.3, metal_k=0.3)
    for k, (x, z) in enumerate(((13.4, -6.0), (16.1, -3.0))):
        g = Pp.grp(f"gar.tubes{k}", (x, 3.12, z), 0)
        Pp.B(g, f"gar.tubes{k}.box", [-0.12, 0.0, -0.65, 0.12, 0.06, 0.65], hous, bevel=0.008)
        gl = mats.glow("glow_garage_tubes", "#f4f6ff", 10.0, light="garage_tubes", base="#e8ecf0")
        for dx in (-0.05, 0.05):
            t = geo.cyl(f"gar.tubes{k}.t", (0, 0, 0), 0.016, 1.22, gl, n=10, loc=(dx, -0.02, -0.61))
            t.rotation_euler[0] = math.radians(90)
            o = Pp.put(g, t, inked=False)
            o.visible_shadow = False
        L = Pp.light("garage_tubes", (x, 3.07, z), 160, "#eef2ff", kind='AREA', size=(0.2, 1.25), on=TUBES_ON)


def bench():
    top = mats.wood("butcher_block", "#b48450", tile=0.6, rough=0.6, spec=0.25)
    frame = mats.wood("bench_frame", "#8a6a48", tile=0.8, rough=0.8)
    met = mats.metal("vise", "#4a6a7a", 0.45, 0.4, metal_k=0.6)
    z0, z1, x1 = -6.9, -3.3, 12.5
    g = Pp.grp("gar.bench", (0, 0, 0), 0)
    Pp.B(g, "gar.bench.top", [WEST + 0.01, 0.86, z0, x1, 0.93, z1], top, bevel=0.008)
    for z in (z0 + 0.06, (z0 + z1) / 2, z1 - 0.06):
        for x in (WEST + 0.06, x1 - 0.06):
            Pp.B(g, "gar.bench.leg", [x - 0.045, 0.0, z - 0.045, x + 0.045, 0.86, z + 0.045], frame, bevel=0.006)
    Pp.B(g, "gar.bench.apron", [x1 - 0.04, 0.74, z0, x1, 0.86, z1], frame, bevel=0.004)
    Pp.B(g, "gar.bench.shelf", [WEST + 0.02, 0.18, z0 + 0.02, x1 - 0.02, 0.21, z1 - 0.02], frame, bevel=0.004)
    # vise at the south end of the front edge
    vg = Pp.grp("gar.vise", (x1 - 0.05, 0.93, z1 + 0.3), 0)
    Pp.B(vg, "gar.vise.base", [-0.1, 0.0, -0.08, 0.06, 0.04, 0.08], met, bevel=0.008)
    Pp.B(vg, "gar.vise.body", [-0.08, 0.04, -0.06, 0.04, 0.14, 0.06], met, bevel=0.01)
    Pp.B(vg, "gar.vise.jaw", [0.04, 0.06, -0.07, 0.13, 0.16, 0.07], met, bevel=0.01)
    sc = geo.cyl("gar.vise.screw", (0, 0, 0), 0.012, 0.3, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), n=10, loc=(0.13, 0.1, 0))
    sc.rotation_euler = (0, math.radians(90), 0)
    Pp.put(vg, sc, inked=True, hull=0.002)
    tb = geo.cyl("gar.vise.bar", (0, 0, 0), 0.008, 0.26, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), n=8, loc=(0.42, 0.1, -0.13))
    tb.rotation_euler = (math.radians(90), 0, 0)
    Pp.put(vg, tb, inked=True, hull=0.002)
    # on the bench: a teal tool chest, a coffee can of bolts, a radio, a rag, an oil can, a mug, a parts tray, papers
    chest = mats.metal("tool_chest", "#3a8a8a", 0.35, 0.3, metal_k=0.5)
    cg = Pp.grp("gar.chest", (12.1, 0.93, -6.35), 0)
    Pp.B(cg, "gar.chest.box", [-0.3, 0.0, -0.22, 0.3, 0.32, 0.22], chest, bevel=0.01)
    for k in range(3):
        Pp.B(cg, "gar.chest.drawer", [0.3, 0.03 + k * 0.095, -0.2, 0.305, 0.11 + k * 0.095, 0.2], chest, bevel=0.003)
        Pp.B(cg, "gar.chest.pull", [0.305, 0.06 + k * 0.095, -0.08, 0.315, 0.075 + k * 0.095, 0.08], mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), bevel=0.002, inked=False)
    Pp.B(cg, "gar.chest.handle", [-0.12, 0.32, -0.015, 0.12, 0.36, 0.015], mats.flat("car_trim", "#2a2a2e", 0.6, 0.3), bevel=0.006)
    can = mats.metal("coffee_can", "#5a7a9a", 0.4, 0.4, metal_k=0.5)
    Pp.CY(Pp.grp("gar.boltcan", (12.2, 0.93, -5.75), 0), "gar.boltcan.c", (0, 0, 0), 0.075, 0.17, can, n=20, hull=0.003)
    bolts = mats.metal("bolts", "#8a8c90", 0.4, 0.3, metal_k=0.8)
    bg = Pp.grp("gar.bolts", (12.2, 1.09, -5.75), 0)
    for k in range(9):
        a = k * 2.4
        o = Pp.CY(bg, "gar.bolt", (0.04 * math.cos(a), 0.0, 0.04 * math.sin(a)), 0.012, 0.03, bolts, n=6, hull=0)
    radio(Pp.grp("gar.radio", (12.0, 0.93, -5.15), 70))
    Pp.papers("gar.receipts", (12.25, 0.932, -4.55), 20, n=4, seed=21, size=(0.21, 0.14), colors=["#f2eee4", "#f6e6b8", "#e8eef2"])
    rag = mats.fabric("rag", "#5a7aa8", 0.05, 0.95, 0.12, 0.2, 0.3)
    rg = Pp.grp("gar.rag", (12.3, 0.93, -4.05), 15)
    for k in range(3):
        Pp.B(rg, "gar.rag.f", [-0.12 + k * 0.03, k * 0.012, -0.08 - k * 0.01, 0.1 + k * 0.02, 0.012 + k * 0.012, 0.08 - k * 0.02], rag, bevel=0.006)
    oil = mats.metal("oil_can", "#c8a040", 0.4, 0.4, metal_k=0.5)
    og = Pp.grp("gar.oilcan", (11.95, 0.93, -3.75), 0)
    Pp.LA(og, "gar.oilcan.b", [(0.0, 0.0), (0.07, 0.0), (0.075, 0.02), (0.07, 0.08), (0.03, 0.11), (0.012, 0.12), (0.0, 0.12)], (0, 0, 0), oil, n=20, hull=0.003)
    Vh._cyl_between(og, "gar.oilcan.spout", (0.0, 0.11, 0.0), (0.0, 0.2, 0.16), 0.006, oil, hull=0.002)
    Pp.mug("gar.mug", (12.35, 0.93, -3.6), 30, col="#e8e0d0")
    tray = mats.metal("parts_tray", "#7a7c80", 0.4, 0.4, metal_k=0.6)
    tg = Pp.grp("gar.tray", (12.25, 0.93, -6.75), 0)
    Pp.B(tg, "gar.tray.b", [-0.12, 0.0, -0.08, 0.12, 0.012, 0.08], tray, bevel=0.002)
    for k in range(7):
        Pp.CY(tg, "gar.tray.nut", (R.uniform(-0.09, 0.09), 0.012, R.uniform(-0.06, 0.06)), 0.01, 0.008, bolts, n=6, hull=0)
    # under the bench: boxes and a jug on the shelf
    box = mats.textured("cardboard", "plaster", tile=(0.5, 0.5), tint="#b8905e", mottle=0.08, rough=0.9)
    for k, z in enumerate((-6.6, -6.05, -4.2)):
        Pp.B(g, "gar.box", [WEST + 0.06, 0.21, z, WEST + 0.5, 0.21 + 0.28 + 0.04 * k, z + 0.45], box, bevel=0.006)
    jug = mats.plastic("antifreeze", "#6ac04a", 0.4)
    Pp.B(g, "gar.jug", [12.0, 0.21, -5.0, 12.2, 0.5, -4.85], jug, bevel=0.02)


def radio(g):
    body = mats.plastic("radio_body", "#d8c8a8", 0.5)
    Pp.B(g, "gar.radio.b", [-0.16, 0.0, -0.06, 0.16, 0.16, 0.06], body, bevel=0.015)
    Pp.B(g, "gar.radio.grill", [-0.14, 0.03, 0.06, 0.0, 0.13, 0.065], mats.flat("radio_grill", "#5a4a3a", 0.8), bevel=0.003)
    Pp.B(g, "gar.radio.dial", [0.02, 0.09, 0.06, 0.14, 0.13, 0.066], mats.flat("radio_dial", "#f2e8c8", 0.5), bevel=0.002)
    Pp.CY(g, "gar.radio.knob", (0.08, 0.05, 0.06), 0.018, 0.015, mats.flat("car_trim", "#2a2a2e", 0.6, 0.3), n=12, hull=0.002).rotation_euler[0] = math.radians(90)
    Vh._cyl_between(g, "gar.radio.ant", (0.12, 0.16, -0.03), (0.2, 0.5, -0.03), 0.003, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), hull=0)


# ------------------------------------------------------------------------------------- the shadow board
def _scaled(poly, k, c):
    return [(c[0] + (z - c[0]) * k, c[1] + (y - c[1]) * k) for z, y in poly]


def _piece(g, name, poly, mat, x0, t=0.008, shadow=True):
    """a flat tool part lying on the board (the zy plane at x0), and its painted outline a little larger behind it"""
    ob = geo.loft_x(name, poly, x0 + 0.001, x0 + 0.001 + t, [mat])
    geo.round_edges(ob, 0.002, 1, 30, 55)
    Pp.put(g, ob, inked=True, hull=0.002)
    if shadow:
        cz = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        ext = max(max(abs(p[0] - cz) for p in poly), max(abs(p[1] - cy) for p in poly)) + 1e-6
        sh = geo.loft_x(name + ".outline", _scaled(poly, (ext + 0.007) / ext, (cz, cy)), x0, x0 + 0.0008, [mats.flat("shadowboard_paint", "#2e3a44", 0.9)])
        Pp.put(g, sh, inked=False)


def _circle(c, r, n=16, a0=0.0, a1=2 * math.pi):
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * k / n), c[1] + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def _jaw(c, r, up):
    """an open-end wrench head (a C shape) centred at c=(z, y), opening toward +y (up) or -y"""
    j = r * 0.55
    th0 = math.asin(j / 2 / r) if j / 2 < r else 0.5
    s = 1 if up else -1
    # angles measured from the opening direction
    pts = []
    for k in range(17):
        a = th0 + (2 * math.pi - 2 * th0) * k / 16
        pts.append((c[0] + r * math.sin(a), c[1] + s * r * math.cos(a)))
    pts.append((c[0] - j / 2, c[1] + s * r * 0.15))
    pts.append((c[0] + j / 2, c[1] + s * r * 0.15))
    return pts


def wrench(g, name, z, y, L, mat, x0, shadow=True):
    r = 0.012 + L * 0.06
    w = 0.008 + L * 0.04
    _piece(g, name + ".handle", [(z - w / 2, y - L / 2 + r), (z + w / 2, y - L / 2 + r), (z + w / 2, y + L / 2 - r), (z - w / 2, y + L / 2 - r)], mat, x0, shadow=shadow)
    _piece(g, name + ".head_t", _jaw((z, y + L / 2 - r), r, True), mat, x0, shadow=shadow)
    _piece(g, name + ".head_b", _jaw((z, y - L / 2 + r), r * 0.85, False), mat, x0, shadow=shadow)


def pegboard():
    x0 = WEST + 0.025
    hb = mats.textured("pegboard", "pegboard", tile=(0.6, 0.6), tint="#c8a878", mottle=0.08, rough=0.85)
    g = Pp.grp("gar.pegboard", (0, 0, 0), 0)
    Pp.B(g, "gar.peg.board", [WEST + 0.018, 1.0, -6.88, x0, 2.3, -3.32], hb, bevel=0.002)
    fr = mats.wood("peg_frame", "#8a6a48", tile=0.8, rough=0.8)
    for bb in ([WEST, 0.98, -6.92, x0 + 0.008, 1.02, -3.28], [WEST, 2.28, -6.92, x0 + 0.008, 2.32, -3.28],
               [WEST, 0.98, -6.92, x0 + 0.008, 2.32, -6.88], [WEST, 0.98, -3.32, x0 + 0.008, 2.32, -3.28]):
        Pp.B(g, "gar.peg.frame", bb, fr, bevel=0.003)
    steel = mats.metal("tool_steel", "#b8bcc2", 0.28, 0.25, metal_k=0.85, scratch=True)
    xt = x0 + 0.004
    # a graded set of wrenches, longest on the left
    for k in range(9):
        L = 0.3 - k * 0.018
        wrench(g, f"gar.wrench{k}", -6.7 + k * 0.07, 1.95, L, steel, xt)
    # hammers (wood handle, steel head)
    hw_ = mats.wood("tool_handle", "#c89a60", tile=0.3, rough=0.6)
    for k, z in enumerate((-5.95, -5.72)):
        _piece(g, f"gar.hammer{k}.h", [(z - 0.014, 1.66), (z + 0.014, 1.66), (z + 0.012, 1.98), (z - 0.012, 1.98)], hw_, xt)
        _piece(g, f"gar.hammer{k}.head", [(z - 0.07, 1.98), (z + 0.06, 1.98), (z + 0.06, 2.03), (z - 0.07, 2.03)] if k == 0 else
               [(z - 0.05, 1.98), (z + 0.05, 1.98), (z + 0.05, 2.03), (z - 0.05, 2.03)], steel, xt)
    # screwdrivers: handle up, shaft down
    cols = ["#e8c43a", "#3a6ab8", "#4a9a5a", "#2a2a2e", "#e88a3a", "#8a5ab8"]
    for k, colr in enumerate(cols):
        z = -5.45 + k * 0.065
        _piece(g, f"gar.sd{k}.h", [(z - 0.014, 1.86), (z + 0.014, 1.86), (z + 0.016, 1.96), (z - 0.016, 1.96)], mats.plastic("sd_" + colr.strip("#"), colr, 0.4), xt)
        _piece(g, f"gar.sd{k}.s", [(z - 0.004, 1.66 + 0.02 * (k % 3)), (z + 0.004, 1.66 + 0.02 * (k % 3)), (z + 0.004, 1.86), (z - 0.004, 1.86)], steel, xt)
    # pliers (two crossed arms)
    grip = mats.plastic("pliers_grip", "#3a6ab8", 0.5)
    for k, z in enumerate((-4.98, -4.84)):
        for s_ in (1, -1):
            _piece(g, f"gar.pliers{k}.{s_}", [(z + s_ * 0.002, 2.04), (z + s_ * 0.012, 2.04), (z + s_ * 0.03, 1.8), (z + s_ * 0.018, 1.8)], steel if s_ > 0 else steel, xt)
        _piece(g, f"gar.pliers{k}.g", [(z - 0.03, 1.8), (z + 0.03, 1.8), (z + 0.026, 1.88), (z - 0.026, 1.88)], grip, xt, shadow=False)
    # hand saw, horizontal
    _piece(g, "gar.saw.blade", [(-4.55, 1.98), (-4.0, 2.02), (-4.0, 2.12), (-4.55, 2.1)], steel, xt)
    _piece(g, "gar.saw.handle", [(-4.0, 1.98), (-3.86, 1.98), (-3.84, 2.14), (-4.0, 2.14)], hw_, xt)
    # a long yellow level and a socket rail low on the board
    _piece(g, "gar.level", [(-6.75, 1.2), (-5.95, 1.2), (-5.95, 1.26), (-6.75, 1.26)], mats.plastic("level", "#e8c43a", 0.4), xt)
    Pp.B(g, "gar.level.bubble", [xt + 0.009, 1.215, -6.38, xt + 0.012, 1.245, -6.32], mats.glass("bubble", "#b8e86a", 0.2), bevel=0, inked=False)
    _piece(g, "gar.sockrail", [(-5.55, 1.3), (-4.65, 1.3), (-4.65, 1.32), (-5.55, 1.32)], steel, xt)
    for k in range(11):
        z = -5.5 + k * 0.083
        r = 0.011 + k * 0.0018
        sk = geo.cyl(f"gar.socket{k}", (0, 0, 0), r, 0.035 + k * 0.002, steel, n=12, loc=(xt + 0.01, 1.32, z))
        Pp.put(g, sk, inked=True, hull=0.0015)
    # C-clamps and a coil of extension cord on a hook
    for k, z in enumerate((-4.42, -4.3)):
        _piece(g, f"gar.clamp{k}", _circle((z, 1.55), 0.05, 12, -1.2, 4.4) + _circle((z, 1.55), 0.035, 12, 4.4, -1.2), mats.metal("clamp", "#4a6a7a", 0.4, 0.3), xt)
    cord = mats.plastic("ext_cord", "#e88a3a", 0.5)
    cg = Pp.grp("gar.cordcoil", (xt + 0.03, 1.55, -3.62), 0)
    for k in range(5):
        tor = geo.lathe(f"gar.cord{k}", [(0.11 + 0.006 * k, -0.008), (0.118 + 0.006 * k, 0.0), (0.11 + 0.006 * k, 0.008), (0.102 + 0.006 * k, 0.0)],
                        (0, 0, 0), cord, n=24, loc=(0.0, -0.01 * k, 0.0))
        tor.rotation_euler = (0, math.radians(90), 0)
        tor.rotation_euler[0] = math.radians(8 * k - 16)
        Pp.put(cg, tor, inked=True, hull=0.002)
    # the old photo of the garage in its day, pinned
    ph = mats.sign("sign_hale_photo", "hale_photo.png", rough=0.6)
    q = geo.quad("gar.photo", [(xt + 0.002, 1.1, -3.75), (xt + 0.002, 1.1, -3.9), (xt + 0.002, 1.2, -3.9), (xt + 0.002, 1.2, -3.75)], ph)
    q.rotation_euler = (math.radians(4), 0, 0)
    Pp.put(g, q, inked=False)
    Pp.CY(g, "gar.photo.pin", (xt + 0.004, 1.19, -3.825), 0.006, 0.008, mats.plastic("pin", "#3a8ae8"), n=8, hull=0).rotation_euler = (0, math.radians(90), 0)


# ------------------------------------------------------------------------------------- Rosie's corner
def rosie_tools():
    """a low wooden step stool by the bench's south end with Rosie's little purple toolbox and her purple wrench"""
    wd = mats.wood("stool_wood", "#d8b07a", tile=0.4, rough=0.6)
    g = Pp.grp("gar.stool", (12.75, 0.0, -2.85), 10)
    Pp.B(g, "gar.stool.top", [-0.22, 0.26, -0.16, 0.22, 0.3, 0.16], wd, bevel=0.006)
    for x in (-0.18, 0.18):
        Pp.B(g, "gar.stool.leg", [x - 0.02, 0.0, -0.15, x + 0.02, 0.26, 0.15], wd, bevel=0.004)
    pur = mats.plastic("rosie_purple", "#9a6ad8", 0.4, 0.5)
    lid = mats.plastic("rosie_purple_lid", "#b48ae8", 0.4, 0.5)
    tg = Pp.grp("gar.rosiebox", (12.7, 0.3, -2.9), 10)
    Pp.B(tg, "gar.rosiebox.b", [-0.13, 0.0, -0.08, 0.13, 0.11, 0.08], pur, bevel=0.012)
    Pp.B(tg, "gar.rosiebox.lid", [-0.135, 0.11, -0.085, 0.135, 0.13, 0.085], lid, bevel=0.008)
    Pp.B(tg, "gar.rosiebox.handle", [-0.07, 0.13, -0.012, 0.07, 0.16, 0.012], lid, bevel=0.008)
    Pp.B(tg, "gar.rosiebox.latch", [-0.02, 0.08, 0.08, 0.02, 0.12, 0.09], mats.plastic("cap_yellow", "#e8c43a"), bevel=0.003)
    # a toy-size screwdriver and pliers beside it, her purple wrench (dyn) on the stool
    sd = Pp.grp("gar.rosie_sd", (12.92, 0.3, -2.78), 75)
    Pp.CY(sd, "gar.rosie_sd.h", (0, 0.012, 0), 0.012, 0.07, pur, n=10, hull=0.002).rotation_euler[0] = math.radians(90)
    wr = Pp.grp("wrench", (12.6, 0.302, -2.72), -20, dyn="wrench")
    steel = mats.metal("tool_steel", "#b8bcc2", 0.28, 0.25, metal_k=0.85, scratch=True)
    # lying flat: build in the zy plane then tip onto the stool (rotate about z by 90: the board plane becomes the floor)
    parts = []
    L = 0.19
    r = 0.012 + L * 0.06
    w = 0.008 + L * 0.04
    for nm, poly, m in ((".grip", [(-w / 2 - 0.004, -L / 2 + r), (w / 2 + 0.004, -L / 2 + r), (w / 2 + 0.004, 0.02), (-w / 2 - 0.004, 0.02)], pur),
                        (".handle", [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, L / 2 - r), (-w / 2, L / 2 - r)], steel),
                        (".head", _jaw((0, L / 2 - r), r, True), steel)):
        ob = geo.loft_x("wrench" + nm, poly, 0.0, 0.007 if m is steel else 0.012, [m])
        geo.round_edges(ob, 0.002, 1, 30, 55)
        ob.rotation_euler = (0, 0, 0)
        Pp.put(wr, ob, inked=True, hull=0.002)
        parts.append(ob)
    for ob in parts:   # lay the wrench down: its board normal (+x) becomes +y
        ob.rotation_euler[1] = math.radians(-90)


# ------------------------------------------------------------------------------------- shelves and walls
def shelves():
    met = mats.metal("shelf_steel", "#7a8088", 0.45, 0.4, metal_k=0.6)
    x0, x1, z0, z1 = WEST + 0.01, WEST + 0.47, -2.65, -1.05
    g = Pp.grp("gar.shelves", (0, 0, 0), 0)
    for x in (x0 + 0.02, x1 - 0.02):
        for z in (z0 + 0.02, z1 - 0.02):
            Pp.B(g, "gar.shelves.post", [x - 0.018, 0.0, z - 0.018, x + 0.018, 2.15, z + 0.018], met, bevel=0.003)
    oilm = mats.sign("sign_oilcan", "oilcan.png", rough=0.5)
    paint = mats.metal("paint_can", "#b8bcc0", 0.35, 0.3, metal_k=0.7)
    box = mats.textured("cardboard", "plaster", tile=(0.5, 0.5), tint="#b8905e", mottle=0.08, rough=0.9)
    jugc = ["#6ac04a", "#e8e4d4", "#3a6ab8"]
    for j, y in enumerate((0.12, 0.62, 1.12, 1.62, 2.1)):
        Pp.B(g, "gar.shelves.board", [x0, y - 0.025, z0, x1, y, z1], met, bevel=0.004)
        if y > 2.0:
            continue
        z = z0 + 0.06
        kind = j % 3
        while z < z1 - 0.12:
            if kind == 0:        # quarts of oil with the TRUGRADE label facing the room
                bw = 0.1
                o = Pp.B(g, "gar.quart", [x1 - 0.12, y, z, x1 - 0.04, y + 0.2, z + bw - 0.01], mats.plastic("quart", "#2a5a9a", 0.4), bevel=0.012)
                q = geo.quad("gar.quart.label", [(x1 - 0.039, y + 0.04, z + bw - 0.015), (x1 - 0.039, y + 0.04, z + 0.005),
                                                 (x1 - 0.039, y + 0.16, z + 0.005), (x1 - 0.039, y + 0.16, z + bw - 0.015)], oilm)
                Pp.put(g, q, inked=False)
                z += bw
            elif kind == 1:      # paint cans
                rr = 0.085
                Pp.CY(g, "gar.paintcan", (x1 - 0.14, y, z + rr), rr, 0.19, paint, n=18, hull=0.003)
                Pp.CY(g, "gar.paintlid", (x1 - 0.14, y + 0.19, z + rr), rr * 0.96, 0.008, mats.plastic("paint_drip_" + ("a" if z < -1.8 else "b"),
                      "#e8dcc0" if z < -1.8 else "#9ab8c8"), n=18, hull=0.002)
                z += 2 * rr + 0.03
            else:                # cardboard boxes and a jug
                bw = R.uniform(0.25, 0.4)
                Pp.B(g, "gar.box", [x0 + 0.03, y, z, x1 - 0.03, y + R.uniform(0.22, 0.4), z + bw], box, bevel=0.006)
                z += bw + 0.03
                if z < z1 - 0.25:
                    Pp.B(g, "gar.jug", [x1 - 0.22, y, z, x1 - 0.04, y + 0.3, z + 0.16], mats.plastic("jug_" + jugc[int(z * 10) % 3].strip("#"), jugc[int(z * 10) % 3], 0.4), bevel=0.02)
                    z += 0.2
    # a shop broom leaning on the shelf end, a bucket
    br = Pp.grp("gar.broom", (12.3, 0.0, -0.95), 0)
    Vh._cyl_between(br, "gar.broom.h", (0.0, 0.08, 0.0), (-0.32, 1.4, -0.06), 0.013, mats.wood("tool_handle", "#c89a60", 0.3, 0.6), hull=0.002)
    Pp.B(br, "gar.broom.head", [-0.25, 0.0, -0.05, 0.25, 0.08, 0.05], mats.flat("broom_head", "#3a3a3e", 0.8), bevel=0.01)
    bk = Pp.grp("gar.bucket", (13.05, 0.0, -0.55), 0)
    Pp.LA(bk, "gar.bucket.b", [(0.0, 0.0), (0.13, 0.0), (0.16, 0.3), (0.15, 0.3), (0.12, 0.012), (0.0, 0.012)], (0, 0, 0),
          mats.plastic("bucket", "#e8a040", 0.5), n=24, hull=0.003)


def north_wall():
    rub = mats.flat("tyre_rubber", "#2a2a2e", 0.92, 0.12)
    for k in range(4):     # a stack of old tyres
        t = geo.lathe(f"gar.tyre{k}", [(0.2, 0.0), (0.3, 0.0), (0.33, 0.04), (0.335, 0.1), (0.33, 0.16), (0.3, 0.2), (0.2, 0.2), (0.22, 0.1)],
                      (0, 0, 0), rub, n=32, loc=(13.25 + R.uniform(-0.02, 0.02), 0.2 * k, NORTH + 0.42))
        Pp.put(Pp.grp(f"gar.tyres{k}", (0, 0, 0), 0), t, inked=True, hull=0.005)
    dr = Pp.grp("gar.drum", (14.15, 0.0, NORTH + 0.4), 0)
    drm = mats.metal("drum_blue", "#3a5a8a", 0.4, 0.5, metal_k=0.5)
    Pp.CY(dr, "gar.drum.b", (0, 0, 0), 0.29, 0.88, drm, n=28, hull=0.005)
    for yy in (0.28, 0.6):
        Pp.CY(dr, "gar.drum.ring", (0, yy, 0), 0.3, 0.03, drm, n=28, hull=0.002)
    Pp.CY(dr, "gar.drum.bung", (0.12, 0.88, 0.05), 0.03, 0.015, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), n=10, hull=0.002)
    # air compressor (green tank on wheels)
    cp = Pp.grp("gar.compressor", (12.45, 0.0, NORTH + 1.1), 90)
    cm = mats.metal("compressor", "#4a8a5a", 0.35, 0.4, metal_k=0.4)
    t = geo.cyl("gar.comp.tank", (0, 0, 0), 0.17, 0.62, cm, n=20, loc=(-0.31, 0.25, 0))
    t.rotation_euler = (0, math.radians(90), 0)
    Pp.put(cp, t, inked=True, hull=0.004)
    Pp.B(cp, "gar.comp.motor", [-0.15, 0.42, -0.1, 0.15, 0.6, 0.1], mats.flat("car_trim", "#2a2a2e", 0.6, 0.3), bevel=0.02)
    Pp.CY(cp, "gar.comp.gauge", (0.2, 0.45, 0.12), 0.035, 0.02, mats.flat("gauge", "#f2eee4", 0.5), n=14, hull=0.002).rotation_euler[0] = math.radians(90)
    # the old parts calendar and a hand-written price list
    cal = mats.sign("sign_parts_calendar", "parts_calendar.png", rough=0.8)
    q = geo.quad("gar.calendar", [(12.75, 1.35, NORTH + 0.004), (13.05, 1.35, NORTH + 0.004), (13.05, 1.8, NORTH + 0.004), (12.75, 1.8, NORTH + 0.004)], cal)
    Pp.put(Pp.grp("gar.calendar_g", (0, 0, 0), 0), q, inked=False)
    ng = Pp.grp("gar.notes", (0, 0, 0), 0)
    for k, (x, y, colr, tilt) in enumerate(((13.55, 1.5, "#f6e6b8", 3), (13.78, 1.56, "#f2eee4", -4), (13.66, 1.28, "#e8eef2", 6))):
        m = mats.paint("note_" + colr.strip("#"), colr, plaster=0.2, mottle=0.04)
        q = geo.quad(f"gar.note{k}", [(x - 0.075, y - 0.1, NORTH + 0.003 + k * 0.001), (x + 0.075, y - 0.1, NORTH + 0.003 + k * 0.001),
                                      (x + 0.075, y + 0.1, NORTH + 0.003 + k * 0.001), (x - 0.075, y + 0.1, NORTH + 0.003 + k * 0.001)], m)
        Pp.put(ng, q, inked=True, angle=40)


def east_wall():
    al = mats.metal("ladder", "#c8ccd0", 0.35, 0.3, metal_k=0.8)
    g = Pp.grp("gar.ladder", (EAST - 0.12, 2.45, -7.6), 0)
    for yy in (0.0, 0.38):
        Pp.B(g, "gar.ladder.rail", [-0.03, yy, -1.0, 0.03, yy + 0.07, 1.0], al, bevel=0.004)
    for k in range(8):
        zz = -0.9 + k * 0.257
        Pp.CY(g, "gar.ladder.rung", (0, 0.07, zz), 0.014, 0.31, al, n=8, hull=0.002)
    for zz in (-0.7, 0.7):
        Pp.B(g, "gar.ladder.hook", [-0.0, -0.06, zz - 0.02, 0.12, 0.0, zz + 0.02], mats.flat("car_trim", "#2a2a2e", 0.6, 0.3), bevel=0.003)
    # tall grey locker at the south-east corner
    Pp.cabinet("gar.locker", (EAST - 0.27, 0.0, -1.45), -90, 0.75, 1.9, 0.5, col="#8a9098", doors=2, drawers=0, knob="#d8dce0")
    # a coiled garden hose on a wall hook
    hose = mats.plastic("garden_hose", "#4a9a5a", 0.5)
    cg = Pp.grp("gar.hose", (EAST - 0.05, 1.45, -3.5), 0)
    for k in range(6):
        tor = geo.lathe(f"gar.hosec{k}", [(0.17 + 0.008 * k, -0.01), (0.18 + 0.008 * k, 0.0), (0.17 + 0.008 * k, 0.01), (0.16 + 0.008 * k, 0.0)],
                        (0, 0, 0), hose, n=26, loc=(-0.012 * k, 0.0, 0.0))
        tor.rotation_euler = (0, math.radians(90), 0)
        Pp.put(cg, tor, inked=True, hull=0.002)


def floor_things():
    met = mats.metal("jack_red_free", "#3a6ab8", 0.4, 0.4, metal_k=0.5)
    jk = Pp.grp("gar.floorjack", (13.7, 0.0, -1.2), -35)
    Pp.B(jk, "gar.jack.body", [-0.14, 0.04, -0.35, 0.14, 0.16, 0.25], met, bevel=0.015)
    Pp.B(jk, "gar.jack.arm", [-0.05, 0.12, 0.15, 0.05, 0.2, 0.45], met, bevel=0.01)
    Pp.CY(jk, "gar.jack.saddle", (0, 0.2, 0.42), 0.05, 0.03, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), n=12, hull=0.002)
    Vh._cyl_between(jk, "gar.jack.handle", (0.0, 0.14, -0.33), (0.0, 0.85, -0.85), 0.012, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), hull=0.002)
    for x, z in ((-0.12, -0.3), (0.12, -0.3), (-0.1, 0.22), (0.1, 0.22)):
        Pp.CY(jk, "gar.jack.wheel", (x, 0.0, z), 0.04, 0.04, mats.flat("tyre_rubber", "#2a2a2e", 0.92, 0.12), n=10, hull=0.002)
    for k, (x, z) in enumerate(((14.6, -1.75), (14.75, -1.3))):
        js = Pp.grp(f"gar.jackstand{k}", (x, 0.0, z), 20 * k)
        Pp.LA(js, "gar.js.b", [(0.0, 0.0), (0.12, 0.0), (0.04, 0.3), (0.0, 0.3)], (0, 0, 0), met, n=4, hull=0.003)
        Pp.CY(js, "gar.js.post", (0, 0.28, 0), 0.02, 0.15, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), n=8, hull=0.002)
    # a creeper half under the truck's west side
    cr = Pp.grp("gar.creeper", (14.45, 0.0, -3.4), 5)
    Pp.B(cr, "gar.creeper.deck", [-0.22, 0.07, -0.48, 0.22, 0.1, 0.48], mats.wood("creeper", "#8a5a3a", 0.5, 0.6), bevel=0.01)
    Pp.B(cr, "gar.creeper.pad", [-0.16, 0.1, 0.22, 0.16, 0.14, 0.44], mats.fabric("creeper_pad", "#2a2a2e", 0.05, 0.9), bevel=0.02)
    for x, z in ((-0.18, -0.4), (0.18, -0.4), (-0.18, 0.4), (0.18, 0.4)):
        Pp.CY(cr, "gar.creeper.caster", (x, 0.0, z), 0.03, 0.07, mats.flat("tyre_rubber", "#2a2a2e", 0.92, 0.12), n=8, hull=0.002)
    # oil stains on the concrete under the engine and the deck (dark grey, never red)
    st = mats.decal("decal_oil_stain", "oil_stain.png", folder=SIGNS, alpha=True, rough=0.4)
    for k, (x, z, s) in enumerate(((16.0, -2.9, 1.1), (16.3, -6.6, 0.8), (13.4, -2.0, 0.6))):
        q = geo.quad(f"gar.stain{k}", [(x - s / 2, 0.002, z + s / 2), (x + s / 2, 0.002, z + s / 2), (x + s / 2, 0.002, z - s / 2), (x - s / 2, 0.002, z - s / 2)], st)
        q.visible_shadow = False
    # a floor drain
    Pp.CY(Pp.grp("gar.drain", (15.0, 0.0, -0.9), 0), "gar.drain.c", (0, 0.0, 0), 0.12, 0.004, mats.metal("drain", "#5a5c60", 0.5, 0.4), n=20, hull=0.002)


def sign_floor():
    """the HALE AUTO sign (3.0 x 0.6 m) lying face-down on two scrap boards: the galvanized back with FRANK '98"""
    g = Pp.grp("sign_floor", (13.75, 0.0, -6.0), 82, dyn="sign_floor")
    wd = mats.wood("scrap_wood", "#9a7a52", tile=0.5, rough=0.85)
    for z in (-0.32, 0.32):
        Pp.B(g, "sign_floor.board", [-1.0, 0.0, z - 0.05, 1.0, 0.04, z + 0.05], wd, bevel=0.004)
    back = mats.sign("sign_haleauto_back", "haleauto_back.png", rough=0.55)
    front = mats.sign("sign_haleauto", "haleauto.png", rough=0.6)
    edge = mats.metal("sign_edge", "#8a8c90", 0.4, 0.4, metal_k=0.7)
    # a slab: top = the back (seen), bottom = the face (on the floor)
    ob = geo.box("sign_floor.slab", [-1.5, 0.04, -0.3, 1.5, 0.1, 0.3], None, fmats=[edge, edge, edge, edge, back, front])
    # UVs of the top/bottom faces must span the sign: remap them 0..1
    me = ob.data
    uvl = me.uv_layers[0].data
    for poly in me.polygons:
        if abs(poly.normal.z) > 0.9:   # top or bottom (Blender z = three y)
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                u = (v.x + 1.5) / 3.0
                w = (-v.y + 0.3) / 0.6       # three z = -Blender y
                uvl[li].uv = (u, 1 - w) if poly.normal.z > 0 else (u, w)
    Pp.put(g, ob, inked=True, angle=40)
    # dust on the back
    d = Pp.decal_quad("sign_floor.dust", (0.0, 0.101, 0.0), 0, 2.6, 0.5, "dust", up=True, z=0.0)
    d.parent = g; d.matrix_parent_inverse.identity()


# ------------------------------------------------------------------------------------- the tarp (cloth sim)
def _proxy(name, bb):
    o = geo.box(name, bb, None)
    o.modifiers.new("col", 'COLLISION')
    o.collision.thickness_outer = 0.02
    o.collision.cloth_friction = 8.0
    o.hide_render = True
    return o


def _simulate(cloth, proxies, frames, settle_mass=0.35, bending=2.5):
    sc = bpy.context.scene
    md = cloth.modifiers.new("cloth", 'CLOTH')
    s = md.settings
    s.quality = 8
    s.mass = settle_mass
    s.tension_stiffness = 25; s.compression_stiffness = 25; s.shear_stiffness = 10
    s.bending_stiffness = bending
    s.air_damping = 2.0
    cs = md.collision_settings
    cs.distance_min = 0.012
    cs.use_self_collision = False
    md.point_cache.frame_start = 1
    md.point_cache.frame_end = frames
    sc.frame_start, sc.frame_end = 1, frames
    sc.frame_set(1)
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(cloth.evaluated_get(dg))
    sc.frame_set(1)
    name = cloth.name
    for o in proxies + [cloth]:
        bpy.data.objects.remove(o, do_unlink=True)
    return name, me


def _grid(name, x0, x1, z0, z1, y, step, mat, jitter=0.0):
    nx = int(round((x1 - x0) / step)) + 1
    nz = int(round((z1 - z0) / step)) + 1
    V, F, UV = [], [], []
    for j in range(nz):
        for i in range(nx):
            V.append((x0 + i * step, y + (R.uniform(-jitter, jitter) if jitter else 0.0), z0 + j * step))
    for j in range(nz - 1):
        for i in range(nx - 1):
            a = j * nx + i
            F.append([a, a + 1, a + nx + 1, a + nx])
    for f in F:
        for k in f:
            UV.append((V[k][0], V[k][2]))
    return geo.mesh(name, V, F, [mat], UV, smooth=True)


def _finish_cloth(name, me, mat, dyn, loc, hidden=False):
    ob = bpy.data.objects.new(name, me)
    (geo._CTX["coll"] or bpy.context.scene.collection).objects.link(ob)
    ob["room"] = geo._CTX["room"]
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    sol = ob.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.006; sol.offset = 1.0
    ink.hull(ob, 0.007)
    g = Pp.grp(dyn, loc, 0, dyn=dyn)
    geo.parent_keep(ob, g)
    if hidden:
        g["rest_hidden"] = True
    return g


def tarp(truck):
    """the dusty canvas tarp dropped over the truck (cloth sim on simple collision proxies of the truck)"""
    tx, _, tz = TRUCK
    P = []
    hw = 1.07
    P.append(_proxy("px.cab", [tx - hw, 0.0, tz - 0.76, tx + hw, 2.33, tz + 0.93]))
    P.append(_proxy("px.bar", [tx - 0.62, 2.3, tz - 0.22, tx + 0.62, 2.45, tz + 0.02]))
    P.append(_proxy("px.hood", [tx - hw, 0.0, tz + 0.93, tx + hw, 1.43, tz + 3.0]))
    P.append(_proxy("px.bumper", [tx - hw - 0.08, 0.5, tz + 2.95, tx + hw + 0.08, 0.72, tz + 3.12]))
    P.append(_proxy("px.deck", [tx - hw, 0.0, tz - 3.02, tx + hw, 1.3, tz - 0.8]))
    P.append(_proxy("px.headboard", [tx - hw, 1.0, tz - 0.84, tx + hw, 1.96, tz - 0.76]))
    P.append(_proxy("px.turret", [tx - 0.3, 1.0, tz - 1.46, tx + 0.3, 1.52, tz - 0.98]))
    for s in (1, -1):
        P.append(_proxy("px.mirror", [tx + s * (hw + 0.22) - 0.05, 1.5, tz + 0.53, tx + s * (hw + 0.22) + 0.05, 1.97, tz + 0.67]))
    for k in range(6):       # the boom as a chain of boxes from the pivot to the tip
        t0, t1 = k / 6, (k + 1) / 6
        y0, y1 = 1.45 + 1.1 * t0, 1.45 + 1.1 * t1
        z0, z1 = tz - 1.25 - 1.85 * t0, tz - 1.25 - 1.85 * t1
        P.append(_proxy("px.boom", [tx - 0.11, min(y0, y1) - 0.13, min(z0, z1), tx + 0.11, max(y0, y1) + 0.13, max(z0, z1)]))
    P.append(_proxy("px.floor", [tx - 4, -0.3, tz - 5, tx + 4, 0.0, tz + 5]))
    P.append(_proxy("px.wall_n", [tx - 4, 0.0, NORTH - 0.2, tx + 4, 3.0, NORTH]))
    P.append(_proxy("px.wall_e", [EAST, 0.0, tz - 5, EAST + 0.2, 3.0, tz + 5]))
    tm = mats.textured("tarp", "tarp", tile=(1.2, 1.2), mottle=0.06, rough=0.95, spec=0.08, bump=0.04, sheen=0.2)
    cl = _grid("garage.tarp", tx - 2.22, tx + 2.22, tz - 3.75, tz + 3.55, 2.75, 0.07, tm)
    name, me = _simulate(cl, P, 80)
    return _finish_cloth(name, me, tm, "tarp", (tx, 0.0, tz))


def tarp_pile():
    """the tarp pulled off and dumped beside the truck (shown after the uncovering scene)"""
    cx, cz = 17.85, -2.9
    P = []
    for k, (dx, dz, r, h) in enumerate(((0, 0, 0.28, 0.42), (0.18, 0.3, 0.2, 0.3), (-0.15, -0.28, 0.22, 0.34), (0.05, 0.5, 0.15, 0.22))):
        P.append(_proxy("px.lump", [cx + dx - r, 0.0, cz + dz - r, cx + dx + r, h, cz + dz + r]))
    P.append(_proxy("px.floor2", [cx - 2, -0.3, cz - 2, cx + 2, 0.0, cz + 2]))
    P.append(_proxy("px.wall_e", [EAST, 0.0, cz - 2, EAST + 0.2, 2.0, cz + 2]))
    tm = mats.textured("tarp", "tarp", tile=(1.2, 1.2), mottle=0.06, rough=0.95, spec=0.08, bump=0.04, sheen=0.2)
    cl = _grid("garage.tarp_pile", cx - 0.6, cx + 0.5, cz - 0.95, cz + 0.95, 0.9, 0.045, tm, jitter=0.02)
    name, me = _simulate(cl, P, 70, settle_mass=0.3, bending=0.6)
    return _finish_cloth(name, me, tm, "tarp_pile", (cx, 0.0, cz), hidden=True)


# --------------------------------------------------------------------------------------------- driveway
def driveway(c):
    with geo.room("driveway", c):
        Vh.car("jen_car", (16.75, 0.0, 4.55), 180, "hatch", col="#d8c8a0", plate="plate_jen", seat="#4a5a6a")
        Vh.car("gloria_car", (13.3, 0.0, 5.75), 180, "sedan", col="#8fb4c8", plate="plate_gloria", seat="#6a4a3a")
        sign_wall()
        extras()


def _lit_sign_mat():
    """the HALE AUTO face: the printed sign, plus an emission of the same image that follows L_sign_glow"""
    m, nt = mats._new("sign_haleauto_lit")
    if nt is None:
        return m
    N, L = nt.nodes, nt.links
    uv = N.new('ShaderNodeTexCoord')
    im = mats._img(nt, "haleauto.png", SIGNS, extend=True)
    L.new(uv.outputs['UV'], im.inputs['Vector'])
    sh = mats._toon(nt, im.outputs['Color'], 0.5, 0.3)
    e = N.new('ShaderNodeEmission'); e.name = "glowEm"
    L.new(im.outputs['Color'], e.inputs['Color'])
    e.inputs['Strength'].default_value = 0.0
    a = N.new('ShaderNodeAddShader'); L.new(sh, a.inputs[0]); L.new(e.outputs[0], a.inputs[1])
    mats._out(nt, a.outputs[0])
    m["glow_k"] = 2.2; m["glow_off"] = 0.0; m["glow_of"] = "sign_glow"
    return m


def sign_wall():
    """the empty sign mount on the garage's false front (outer face z = 0.36, y 3.4-4.4) and the mounted sign"""
    met = mats.metal("sign_mount", "#4a4c50", 0.4, 0.4, metal_k=0.7)
    g = Pp.grp("drive.sign_mount", (0, 0, 0), 0)
    for x in (13.85, 16.25):
        Pp.B(g, "drive.mount.plate", [x - 0.06, 3.5, 0.36, x + 0.06, 4.3, 0.38], met, bevel=0.004)
        for yy in (3.62, 4.18):
            Pp.B(g, "drive.mount.arm", [x - 0.02, yy - 0.02, 0.38, x + 0.02, yy + 0.02, 0.5], met, bevel=0.003)
    for x in (13.0, 17.1):   # two gooseneck lamps over the sign (dark, part of the mount)
        Vh._cyl_between(g, "drive.gooseneck", (x, 4.42, 0.37), (x, 4.6, 0.75), 0.015, met, hull=0.002)
        Pp.LA(g, "drive.gooseneck.shade", [(0.0, 0.0), (0.12, -0.08), (0.12, -0.1), (0.0, -0.02)], (x, 4.62, 0.8), met, n=16, hull=0.003)
    sg = Pp.grp("sign_wall", (15.05, 3.9, 0.5), 0, dyn="sign_wall")
    sg["rest_hidden"] = True
    navy = mats.metal("sign_box", "#2e3460", 0.4, 0.3, metal_k=0.4)
    box = geo.box("sign_wall.box", [-1.52, -0.32, -0.08, 1.52, 0.32, 0.0], navy)
    geo.round_edges(box, 0.01, 2, 30, 55)
    Pp.put(sg, box, inked=True, hull=0.006)
    face = geo.quad("sign_wall.face", [(-1.5, -0.3, 0.003), (1.5, -0.3, 0.003), (1.5, 0.3, 0.003), (-1.5, 0.3, 0.003)], _lit_sign_mat())
    Pp.put(sg, face, inked=False)
    # the neon border: four tubes on standoffs, glowing with L_sign_glow
    neon = mats.glow("neon_hale", "#ffb85a", 14.0, light="sign_glow", base="#d8c8a8", off=0.0)
    for a, b_ in (((-1.46, -0.27), (1.46, -0.27)), ((1.46, -0.27), (1.46, 0.27)), ((1.46, 0.27), (-1.46, 0.27)), ((-1.46, 0.27), (-1.46, -0.27))):
        o = Vh._cyl_between(sg, "sign_wall.neon", (a[0], a[1], 0.03), (b_[0], b_[1], 0.03), 0.012, neon, hull=0)
        o.visible_shadow = False
    L = Pp.light("sign_glow", (15.05, 3.9, 1.0), 220, "#ffc27a", kind='AREA', size=(3.0, 0.6),
                 on=dict(night=0.0, morning=0.0, day=0.0, sunset=0.0), rot=(math.radians(-90), 0, 0))


def extras():
    """the mailbox with the house number at the curb, bins by the garage, a hose reel, Rosie's chalk, an oil stain"""
    mb = Pp.grp("drive.mailbox", (2.3, 0.0, 9.85), 180)
    post = mats.wood("mail_post", "#f0ebe0", 0.6, 0.6)
    Pp.B(mb, "drive.mailbox.post", [-0.045, 0.0, -0.045, 0.045, 1.0, 0.045], post, bevel=0.005)
    box = mats.metal("mailbox", "#2f4a3a", 0.4, 0.3, metal_k=0.4)
    prof = [(-0.25, 0.0), (0.25, 0.0)] + [(0.25 * math.cos(k * math.pi / 10), 0.12 + 0.11 * math.sin(k * math.pi / 10)) for k in range(11)]
    mbx = geo.loft_x("drive.mailbox.box", prof, -0.11, 0.11, [box])
    mbx.location = tob((0.0, 1.0, 0.0))
    geo.round_edges(mbx, 0.006, 2, 30, 55)
    Pp.put(mb, mbx, inked=True, hull=0.004)
    hn = mats.sign("sign_house_number", "house_number.png", rough=0.5)
    for s in (1, -1):
        q = geo.quad("drive.mailbox.num", [(s * 0.112, 1.03, -0.12 * s), (s * 0.112, 1.03, 0.12 * s), (s * 0.112, 1.125, 0.12 * s), (s * 0.112, 1.125, -0.12 * s)], hn)
        Pp.put(mb, q, inked=False)
    flag = mats.plastic("mail_flag", "#e8a040", 0.5)
    Pp.B(mb, "drive.mailbox.flag", [0.11, 1.1, -0.05, 0.125, 1.3, -0.02], flag, bevel=0.002)
    # bins beside the garage on the lawn side, lids shut
    for k, (x, colr) in enumerate(((18.95, "#3a6a4a"), (19.65, "#3a5a8a"))):
        bg = Pp.grp(f"drive.bin{k}", (x, 0.0, 0.9), 0)
        bm = mats.plastic("bin_" + colr.strip("#"), colr, 0.55)
        Pp.B(bg, "drive.bin.body", [-0.3, 0.05, -0.35, 0.3, 1.0, 0.35], bm, bevel=0.03)
        Pp.B(bg, "drive.bin.lid", [-0.32, 1.0, -0.38, 0.32, 1.05, 0.37], bm, bevel=0.015)
        for xx in (-0.22, 0.22):
            w = geo.cyl("drive.bin.wheel", (0, 0, 0), 0.08, 0.06, mats.flat("tyre_rubber", "#2a2a2e", 0.92, 0.12), n=14, loc=(xx, 0.08, -0.36))
            w.rotation_euler = (0, math.radians(90), 0)
            Pp.put(bg, w, inked=True, hull=0.002)
    # hose reel on the house wall by the garage
    hr = Pp.grp("drive.hosereel", (11.45, 0.0, 0.42), 0)
    reel = mats.plastic("hose_reel", "#4a9a5a", 0.5)
    for xx in (-0.15, 0.15):
        d = geo.cyl("drive.reel.side", (0, 0, 0), 0.22, 0.02, reel, n=20, loc=(xx, 0.6, 0.0))
        d.rotation_euler = (0, math.radians(90), 0)
        Pp.put(hr, d, inked=True, hull=0.003)
    core = geo.cyl("drive.reel.core", (0, 0, 0), 0.16, 0.28, mats.plastic("garden_hose", "#4a9a5a", 0.5), n=20, loc=(-0.14, 0.6, 0.0))
    core.rotation_euler = (0, math.radians(90), 0)
    Pp.put(hr, core, inked=True, hull=0.003)
    # Rosie's chalk drawing and an oil stain on the driveway
    ch = mats.decal("decal_chalk", "chalk.png", folder=SIGNS, alpha=True, rough=0.9)
    q = geo.quad("drive.chalk", [(12.0, 0.002, 9.0), (13.4, 0.002, 9.0), (13.4, 0.002, 8.0), (12.0, 0.002, 8.0)], ch)
    q.visible_shadow = False
    st = mats.decal("decal_oil_stain", "oil_stain.png", folder=SIGNS, alpha=True, rough=0.4)
    q2 = geo.quad("drive.stain", [(16.2, 0.002, 2.3), (17.2, 0.002, 2.3), (17.2, 0.002, 1.3), (16.2, 0.002, 1.3)], st)
    q2.visible_shadow = False


ROOMS = {"garage": garage, "driveway": driveway}
