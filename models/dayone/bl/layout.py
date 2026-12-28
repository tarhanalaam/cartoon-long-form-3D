"""Day One: floor plan of every set, in three.js coordinates (metres, y up). Pure Python, no bpy.

One source for:
  - the Blender build (bl/world.py reads PIECES / LIGHTS, bl/dress.py adds the detail),
  - the three.js blockout (world3/layout.json, read by world3/index.ts loadSet(..., {quality: "blockout"})),
  - models/dayone/marks.json (contracts.md section 3),
  - a box-exact ground.json (build_world.py overwrites it with the real geometry).

usage: py models/dayone/bl/layout.py [--ground]     (writes marks.json + world3/layout.json [+ ground.json])

Plan of `home` (seen from the main wide: the hallway from the front door; +x = screen right, -z = into the frame).
Floors at y = 0; house ceiling 2.6, garage 3.4 (false front 4.4 with the HALE AUTO sign over the roll-up door).

 z=-9.0                         +-[dark window]-+------ rosie_room ------------+
                                |   hallway     | bed   nightstand   window    |
                    (yard)      |               D rosie_door        closet ]D  |  (suitcase on the closet floor)
 z=-7.4  +------ garage ------+ |               |   rug, toy truck    chair     |
         | bench, tools       | |               +----------- bathroom ---------+ z=-4.6
         |  sign face-down    | |  hole (x=0,   D bath_door    tub      mirror |
 z=-5.0  | tow truck | open   +-+--- kitchen ----+  z=-4.3)     |  toilet      |
         | (nose +z) |  bay   | sink+window, fridge+calendar, back door (z=-5) +--------------+ z=-2.2
         |           |        D side_door (x=-6)  ~ opening (z -3.2..-1.2)
         |           |        | table+3 chairs    couch under the front window
 z=+0.6  +==== roll-up door ==+------ front windows ------+--D front door--+
   driveway: apron, Jen's car (x -14.6..-12.8, nose to the house), lawn, sidewalk z 8..9.4, curb,
   street z 9.55..16 (Gloria's car at the curb, nose +x), street lamp, painted houses across the street (z 19).

Rooms: kitchen [-6,-5 .. 0,0.6], hallway [0,-9 .. 1.8,0.6], bathroom [1.8,-4.6 .. 4,-2.2],
rosie_room [1.8,-9 .. 5.6,-4.6], garage [-12.2,-7.4 .. -6,0.6], driveway [-22,0.6 .. 10,16].
`diner` sits at x = 194..206 (origin x = 200), far from home: counter + menu board on the back wall (z=-6),
booths on the left, windows on the front wall (z=2), door on the right wall.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)                       # models/dayone
ROOT = os.path.dirname(os.path.dirname(SERIES))       # project root
SLUG = "dayone"

H = 2.6      # ceiling height (house)
HG = 3.4     # garage ceiling
HF = 4.4     # garage false-front facade
T = 0.12     # wall thickness
HD = 3.2     # diner ceiling
RIG_NAMES = ("night", "morning", "day", "sunset", "diner")

ROOMS = {
    "home": {
        "kitchen": [-6.0, -5.0, 0.0, 0.6],
        "hallway": [0.0, -9.0, 1.8, 0.6],
        "bathroom": [1.8, -4.6, 4.0, -2.2],
        "rosie_room": [1.8, -9.0, 5.6, -4.6],
        "garage": [-12.2, -7.4, -6.0, 0.6],
        "driveway": [-22.0, 0.6, 10.0, 16.0],
    },
    "diner": {"diner": [194.0, -6.0, 206.0, 2.0]},
}

PIECES = []   # dict(name, set, room, kind, box=[x0,y0,z0,x1,y1,z1], col, shape, walkable, dyn, pivot, axis, ink)
LIGHTS = {}   # name -> dict(set, room, p, col, power (W, Blender), radius, kind, on={rig: 0..1})
MARKS = {"home": {}, "diner": {}}
SPOTS = {"home": {}, "diner": {}}   # rest spots of props (where the lead finds them)
DYNS = {}     # dyn name -> dict(set, room, pivot, axis, motion "rotate"|"slide"|"prop", open (deg or m), note)

PAL = {
    # house walls are painted in world.py WALLS; these are the blockout colours
    "wall_kitchen": "#9fae8a", "wall_hallway": "#7f8fa6", "wall_bathroom": "#8fc0c0", "wall_rosie_room": "#f0c0a0",
    "wall_garage": "#9a9a9a", "wall_diner": "#f2e8d6", "wall_out": "#a8a090",
    "floor_lino": "#c9c2a8", "floor_wood": "#8a5a3c", "floor_carpet": "#c8a8c8", "floor_tile_bath": "#d8e4e4",
    "floor_concrete": "#8c8a86", "floor_diner": "#e4e0d8",
    "ceiling": "#d9d2c4", "ceiling_garage": "#8a8780", "ceiling_diner": "#f4f0e8",
    "cab": "#5a7a6a", "top": "#d8cfba", "fridge": "#e8e4da", "steel": "#9aa0a8", "wood": "#6e4a32", "wood_lt": "#a87b52",
    "sofa": "#6a5a4a", "cushion": "#8a6a3a", "rug": "#4a5a7a", "lamp": "#f2e6c8", "bed": "#f6e6d0", "blanket": "#f0a0b0",
    "door": "#7a5238", "frame": "#5a3a28", "glass": "#2a3550", "red": "#c83a32", "prop": "#d8a040",
    "bottle": "#3f7a4a", "bottle_br": "#7a4a22", "paper": "#f2eee4",
    "out_grass": "#4a6a3e", "out_dirt": "#5a4a3a", "fence": "#7a6a58", "street": "#4e4e58", "curb": "#a8a49c",
    "concrete": "#9a968e", "truck": "#d8a030", "truck_dk": "#3a3a40", "tire": "#26242a", "tarp": "#6a7a5a",
    "jen_car": "#6a8aa8", "gloria_car": "#e0d4b0", "block": "#a4a29c", "bench": "#8a6a48", "pegboard": "#c8a878",
    "diner_red": "#c43a3a", "diner_teal": "#3a8a8a", "counter": "#e8e2d4", "chrome": "#c8ccd4",
}


def piece(name, set_, room, kind, box, col, shape="box", walkable=False, dyn=None, pivot=None, axis=None, ink=True):
    x0, y0, z0, x1, y1, z1 = box
    b = [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)]
    PIECES.append(dict(name=name, set=set_, room=room, kind=kind, box=[round(v, 4) for v in b], col=PAL.get(col, col),
                       shape=shape, walkable=walkable, dyn=dyn, pivot=pivot, axis=axis, ink=ink))
    return PIECES[-1]


def wall(set_, room, name, along, c, a0, a1, openings=(), col=None, h=H, t=T, frames=True):
    """A straight wall. along='x': runs along x at z=c from x=a0..a1; along='z': runs along z at x=c.
    openings = [(s0, s1, y0, y1[, frame=True])] along the wall (doors y0=0, windows y0>0). Split into solid boxes."""
    col = col or "wall_" + room
    segs, cur = [], a0
    openings = [tuple(o) + (True,) * (5 - len(o)) for o in openings]
    for s0, s1, y0, y1, _f in sorted(openings):
        if s0 > cur:
            segs.append((cur, s0, 0, h))
        if y0 > 0:
            segs.append((s0, s1, 0, y0))
        if y1 < h:
            segs.append((s0, s1, y1, h))
        cur = s1
    if cur < a1:
        segs.append((cur, a1, 0, h))
    for i, (s0, s1, y0, y1) in enumerate(segs):
        box = [s0, y0, c - t / 2, s1, y1, c + t / 2] if along == "x" else [c - t / 2, y0, s0, c + t / 2, y1, s1]
        piece(f"{name}_{i}", set_, room, "wall", box, col, ink=False)
    if not frames:
        return
    for k, (s0, s1, y0, y1, fr) in enumerate(openings):   # frames round every opening (ink lines)
        if not fr:
            continue
        tk = t + 0.04
        if along == "x":
            fb = lambda a, b, ya, yb: [a, ya, c - tk / 2, b, yb, c + tk / 2]
        else:
            fb = lambda a, b, ya, yb: [c - tk / 2, ya, a, c + tk / 2, yb, b]
        piece(f"{name}_frm{k}a", set_, room, "trim", fb(s0 - 0.06, s0, y0, y1 + 0.06), "frame")
        piece(f"{name}_frm{k}b", set_, room, "trim", fb(s1, s1 + 0.06, y0, y1 + 0.06), "frame")
        piece(f"{name}_frm{k}c", set_, room, "trim", fb(s0 - 0.06, s1 + 0.06, y1, y1 + 0.06), "frame")
        if y0 > 0:
            piece(f"{name}_frm{k}d", set_, room, "trim", fb(s0 - 0.06, s1 + 0.06, y0 - 0.05, y0), "frame")


def floor(set_, room, name, x0, z0, x1, z1, col, y=0.0):
    piece(name, set_, room, "floor", [x0, y - 0.1, z0, x1, y, z1], col, walkable=True, ink=False)


def ceiling(set_, room, name, x0, z0, x1, z1, col="ceiling", y=H):
    piece(name, set_, room, "ceiling", [x0, y, z0, x1, y + 0.1, z1], col, ink=False)


def dyn_info(dyn, set_, room, pivot, axis, motion, open_, note=""):
    DYNS[dyn] = dict(set=set_, room=room, pivot=[round(v, 3) for v in pivot], axis=axis, motion=motion, open=open_, note=note)


def door(set_, room, dyn, hinge, along, width, open_deg, col="door", h=2.08, t=0.045, note=""):
    """A hinged door leaf at rest (closed), pivot = hinge (x, 0, z). along='x' or 'z': the wall's direction;
    width signed along that axis from the hinge. open_deg = rotation about +y (degrees) that opens it the right way."""
    hx, hz = hinge
    if along == "x":
        box = [hx, 0.01, hz - t / 2, hx + width, h, hz + t / 2]
    else:
        box = [hx - t / 2, 0.01, hz, hx + t / 2, h, hz + width]
    piece("dyn_" + dyn, set_, room, "dyn", box, col, dyn=dyn, pivot=[hx, 0.0, hz], axis=[0, 1, 0])
    kx, kz = (hx + width * 0.88, hz) if along == "x" else (hx, hz + width * 0.88)
    piece(f"dyn_{dyn}_knob", set_, room, "dynpart", [kx - 0.06, 0.95, kz - 0.06, kx + 0.06, 1.01, kz + 0.06] if along == "x"
          else [kx - 0.06, 0.95, kz - 0.03, kx + 0.06, 1.01, kz + 0.03], "steel", dyn=dyn, pivot=[hx, 0.0, hz])
    dyn_info(dyn, set_, room, [hx, 0.0, hz], [0, 1, 0], "rotate", open_deg, note)


def prop(set_, room, dyn, p, size, col="prop", shape="box", pivot=None, note=""):
    """a dyn prop at rest: base centre p = (x, y, z), size = (sx, sy, sz); pivot = base centre unless given"""
    x, y, z = p
    sx, sy, sz = size
    pc = piece("dyn_" + dyn, set_, room, "dyn", [x - sx / 2, y, z - sz / 2, x + sx / 2, y + sy, z + sz / 2], col, shape=shape,
               dyn=dyn, pivot=list(pivot or p), axis=[0, 1, 0])
    SPOTS[set_][dyn] = {"p": [round(v, 3) for v in p], "room": room}
    dyn_info(dyn, set_, room, list(pivot or p), [0, 1, 0], "prop", None, note)
    return pc


def part(set_, room, dyn, name, box, col, shape="box", ink=True):
    """an extra mesh of an existing dyn object (moves with it)"""
    return piece(f"dyn_{dyn}_{name}", set_, room, "dynpart", box, col, shape=shape, dyn=dyn, pivot=DYNS[dyn]["pivot"], ink=ink)


def sign(p, tex, face):
    p["tex"] = tex; p["face"] = face
    return p


def light(set_, room, name, p, col, power, radius=0.08, on=None, kind="POINT"):
    LIGHTS[name] = dict(set=set_, room=room, p=list(p), col=col, power=power, radius=radius, kind=kind,
                        on=on or {"night": 1, "morning": 0, "day": 0, "sunset": 1})


def mark(set_, key, p, yaw=0, kind="stand", **extra):
    MARKS[set_][key] = dict(p=[round(v, 3) for v in p], yaw=yaw, kind=kind, **extra)


def cam(set_, key, p, look, fov, note=None):
    """a camera mark: p = lens position, look = target; yaw from the view direction (0 = looking toward +z)"""
    dx, dz = look[0] - p[0], look[2] - p[2]
    ex = {"note": note} if note else {}
    mark(set_, key, p, round(math.degrees(math.atan2(dx, dz)), 1), "cam", look=[round(v, 3) for v in look], fov=fov, **ex)


def chair(set_, room, name, x, z, face, col="wood", seat=0.47):
    """face = yaw the sitter faces (deg, 0 = +z). Back rest on the opposite side."""
    s = 0.21
    piece(name + "_seat", set_, room, "furn", [x - s, seat - 0.05, z - s, x + s, seat, z + s], col, walkable=True)
    for dx in (-1, 1):
        for dz in (-1, 1):
            piece(f"{name}_leg{dx}{dz}", set_, room, "furn", [x + dx * s - 0.025 * (1 + dx), 0, z + dz * s - 0.025 * (1 + dz),
                                                              x + dx * s - 0.025 * (dx - 1), seat - 0.05, z + dz * s - 0.025 * (dz - 1)], col)
    a = math.radians(face)
    bx, bz = x - math.sin(a) * s, z - math.cos(a) * s   # behind the sitter
    if abs(math.sin(a)) > 0.5:
        piece(name + "_back", set_, room, "furn", [bx - 0.025, seat, z - s, bx + 0.025, seat + 0.45, z + s], col)
    else:
        piece(name + "_back", set_, room, "furn", [x - s, seat, bz - 0.025, x + s, seat + 0.45, bz + 0.025], col)


# =================================================================== home
def build_home():
    S = "home"
    K, HW, BA, R, G, D = "kitchen", "hallway", "bathroom", "rosie_room", "garage", "driveway"
    # ---------------- floors and ceilings
    floor(S, K, "floor_kitchen", -6.0, -5.0, 0.0, 0.6, "floor_lino")
    floor(S, HW, "floor_hallway", 0.0, -9.0, 1.8, 0.6, "floor_wood")
    floor(S, BA, "floor_bathroom", 1.8, -4.6, 4.0, -2.2, "floor_tile_bath")
    floor(S, R, "floor_rosie", 1.8, -9.0, 5.6, -4.6, "floor_carpet")
    floor(S, G, "floor_garage", -12.2, -7.4, -6.0, 0.6, "floor_concrete")
    for nm, r in [(K, (-6.0, -5.0, 0.0, 0.6)), (HW, (0.0, -9.0, 1.8, 0.6)), (BA, (1.8, -4.6, 4.0, -2.2)), (R, (1.8, -9.0, 5.6, -4.6))]:
        ceiling(S, nm, "ceil_" + nm, *r)
    ceiling(S, G, "ceil_garage", -12.2, -7.4, -6.0, 0.6, "ceiling_garage", y=HG)
    piece("roof_house_a", S, "out", "outside", [-6.15, H + 0.1, -5.15, 1.95, H + 0.25, 0.75], "#5a4a5a")
    piece("roof_house_b", S, "out", "outside", [-0.15, H + 0.1, -9.15, 5.75, H + 0.25, -2.05], "#5a4a5a")
    piece("roof_garage", S, "out", "outside", [-12.35, HG + 0.1, -7.55, -5.85, HG + 0.22, 0.6], "#4a4a52")

    # ---------------- outside: ground, driveway, street, backdrops
    floor(S, D, "drive_apron", -12.2, 0.6, -6.0, 8.0, "concrete", y=-0.02)
    floor(S, D, "drive_side", -15.0, 0.6, -12.2, 8.0, "concrete", y=-0.02)            # Jen's car stands here
    floor(S, D, "front_path", 0.45, 0.6, 1.35, 8.0, "concrete", y=-0.02)
    floor(S, D, "sidewalk", -22.0, 8.0, 10.0, 9.4, "curb", y=-0.02)
    piece("curb_edge", S, D, "outside", [-22.0, -0.2, 9.4, 10.0, -0.02, 9.55], "curb")
    floor(S, D, "street", -22.0, 9.55, 10.0, 16.0, "street", y=-0.16)
    for nm, (x0, x1) in [("lawn_a", (-22.0, -15.0)), ("lawn_b", (-6.0, 0.45)), ("lawn_c", (1.35, 10.0))]:
        piece(nm, S, D, "outside", [x0, -0.12, 0.6, x1, -0.06, 8.0], "out_grass", ink=False)
    piece("lawn_c_notch", S, D, "outside", [1.8, -0.12, -2.2, 10.0, -0.06, 0.6], "out_grass", ink=False)   # beside the bathroom
    piece("ground_back", S, "out", "outside", [-24, -0.2, -26, 12, -0.12, 0.6], "out_grass", ink=False)
    floor(S, "out", "back_step", -2.15, -5.95, -1.15, -5.06, "concrete", y=0.0)            # Ray stands here (sc. 11)
    piece("fence_back", S, "out", "outside", [-16, -0.15, -13.05, 10, 1.6, -12.95], "fence")
    piece("fence_left", S, "out", "outside", [-16.05, -0.15, -13, -15.95, 1.6, 0.6], "fence")
    piece("fence_right", S, "out", "outside", [9.95, -0.15, -13, 10.05, 1.6, 0.6], "fence")
    for i, (x0, x1, hh, c) in enumerate([(-24, -17, 5.6, "#8a7f9a"), (-16, -9, 6.0, "#9a8070"), (-8, -1, 5.4, "#7a8a96"),
                                         (0, 7, 5.8, "#a0907a"), (8, 15, 5.5, "#8a8f7a")]):
        piece(f"house_front_{i}", S, "out", "outside", [x0, -0.16, 19.0, x1, hh, 20.0], c)
        piece(f"house_front_{i}_roof", S, "out", "outside", [x0 - 0.3, hh, 18.8, x1 + 0.3, hh + 0.5, 20.2], "#4a3f4a")
    for i, (x0, x1, hh, c) in enumerate([(-18, -10, 5.4, "#7a7088"), (-9, -1, 5.8, "#8a7a6a"), (0, 8, 5.2, "#6f7f8a")]):
        piece(f"house_back_{i}", S, "out", "outside", [x0, -0.15, -20.0, x1, hh, -19.0], c)
    for i, (x, z) in enumerate([(-18.5, 4.0), (6.5, 4.5), (-12.0, -10.0), (6.0, -11.0)]):
        rm = "out" if z < 0 else D
        piece(f"tree_{i}_trunk", S, rm, "outside", [x - 0.15, -0.1, z - 0.15, x + 0.15, 2.0, z + 0.15], "wood")
        piece(f"tree_{i}_crown", S, rm, "outside", [x - 1.3, 1.8, z - 1.3, x + 1.3, 4.4, z + 1.3], "#3e5e3a", shape="cyl")
    piece("street_lamp_pole", S, D, "outside", [-16.2, -0.02, 8.6, -16.08, 4.3, 8.72], "#3a3a44")
    piece("street_lamp_arm", S, D, "outside", [-16.2, 4.2, 8.6, -15.3, 4.3, 8.72], "#3a3a44")
    piece("street_lamp_head", S, D, "glow", [-15.55, 4.05, 8.5, -15.15, 4.2, 8.82], "lamp", ink=False)
    light(S, D, "street_lamp", (-15.35, 3.95, 8.66), "#ffc880", 400, 0.2, on={"night": 1, "sunset": 0.6})
    piece("mailbox_post", S, D, "outside", [1.6, -0.02, 7.6, 1.7, 1.0, 7.7], "wood")
    piece("mailbox", S, D, "outside", [1.47, 1.0, 7.45, 1.83, 1.24, 7.85], "#3a5a7a")
    piece("porch_lamp", S, D, "glow", [1.5, 2.1, 0.66, 1.64, 2.3, 0.8], "lamp", ink=False)
    light(S, D, "porch_light", (1.57, 2.2, 0.9), "#ffd8a0", 35, 0.05, on={"night": 1, "sunset": 0.5})

    # ---------------- walls (openings: (s0, s1, y0, y1[, frame]))
    wall(S, K, "w_k_front", "x", 0.6, -6.0, 0.0, [(-5.2, -4.2, 1.0, 2.0), (-2.7, -0.8, 0.85, 2.1)])          # two front windows
    wall(S, K, "w_k_back", "x", -5.0, -6.0, 0.0, [(-5.1, -4.1, 1.1, 2.0), (-2.1, -1.2, 0.0, 2.1)])           # sink window, back door
    wall(S, K, "w_kg", "z", -6.0, -7.4, 0.6, [(-2.4, -1.5, 0.0, 2.1)], h=HG)                                 # kitchen | garage, side door
    wall(S, HW, "w_kh", "z", 0.0, -9.0, 0.6, [(-4.48, -4.14, 0.98, 1.3, False), (-3.2, -1.2, 0.0, 2.2)])    # the hole, kitchen opening
    wall(S, HW, "w_h_front", "x", 0.6, 0.0, 1.8, [(0.45, 1.35, 0.0, 2.1)])                                   # front door
    wall(S, HW, "w_h_end", "x", -9.0, 0.0, 1.8, [(0.5, 1.3, 0.9, 2.0)])                                      # the dark window
    wall(S, HW, "w_hr", "z", 1.8, -9.0, 0.6, [(-6.2, -5.4, 0.0, 2.1), (-4.2, -3.4, 0.0, 2.1)])              # rosie, bathroom doors
    wall(S, BA, "w_b_front", "x", -2.2, 1.8, 4.0, [(2.6, 3.2, 1.3, 1.9)])                                    # frosted window
    wall(S, BA, "w_b_right", "z", 4.0, -4.6, -2.2, [(-3.4, -2.65, 1.1, 1.85, False)])                          # the mirror: see-through
    wall(S, R, "w_r_front", "x", -4.6, 1.8, 5.6)                                                             # rosie | bathroom + outside
    wall(S, R, "w_r_back", "x", -9.0, 1.8, 5.6, [(3.6, 4.6, 0.95, 1.95)])                                    # rosie window
    wall(S, R, "w_r_right", "z", 5.6, -9.0, -4.6)
    wall(S, G, "w_g_back", "x", -7.4, -12.2, -6.0, [(-10.4, -8.4, 2.0, 2.8)], h=HG)                          # high garage window
    wall(S, G, "w_g_left", "z", -12.2, -7.4, 0.6, h=HG)
    wall(S, G, "w_g_front", "x", 0.6, -12.2, -6.0, [(-11.6, -6.6, 0.0, 2.5)], h=HF)                          # roll-up opening, false front
    # the hole: a dark plaster cavity behind the opening (a real recess, ~5 cm deep), broken edges in dress.py
    piece("hole_back", S, HW, "furn", [-0.04, 0.96, -4.5, -0.02, 1.32, -4.12], "#1e1424", ink=False)
    for nm, b in [("glass_k_front_a", [-5.2, 1.0, 0.59, -4.2, 2.0, 0.61]), ("glass_k_front_b", [-2.7, 0.85, 0.59, -0.8, 2.1, 0.61]),
                  ("glass_k_back", [-5.1, 1.1, -5.01, -4.1, 2.0, -4.99]), ("glass_h_end", [0.5, 0.9, -9.01, 1.3, 2.0, -8.99]),
                  ("glass_bath", [2.6, 1.3, -2.21, 3.2, 1.9, -2.19]), ("glass_rosie", [3.6, 0.95, -9.01, 4.6, 1.95, -8.99]),
                  ("glass_garage", [-10.4, 2.0, -7.41, -8.4, 2.8, -7.39])]:
        piece(nm, S, "out", "glass", b, "glass", ink=False)

    # ---------------- hallway (sc. 1, 2, 3, 12): the hole, the front door, the dark window at the end
    door(S, HW, "front_door", (1.35, 0.6), "x", -0.9, -90, note="hinge on the right, opens into the hallway (-z)")
    door(S, HW, "rosie_door", (1.8, -5.4), "z", -0.8, -90, note="opens into Rosie's room (+x)")
    door(S, HW, "bath_door", (1.8, -3.4), "z", -0.8, -90, note="opens into the bathroom (+x); extra to the contract list")
    prop(S, HW, "hole_patch", (0.066, 0.92, -4.31), (0.012, 0.44, 0.46), col="#f2efe6",
         note="fresh white spackle patch over the hole: hidden until sc. 12, then shown (unpainted)")
    piece("hall_console", S, HW, "furn", [0.06, 0.0, -0.7, 0.38, 0.78, 0.2], "wood")
    piece("hall_runner", S, HW, "furn", [0.45, 0.0, -8.0, 1.35, 0.01, -0.4], "#6a3a48", ink=False)
    piece("coat_hooks", S, HW, "furn", [1.7, 1.62, -1.4, 1.74, 1.68, -0.6], "wood")
    piece("hall_bulb", S, HW, "glow", [0.84, 2.36, -3.06, 0.96, 2.5, -2.94], "lamp", shape="cyl", ink=False)
    piece("hall_bulb_wire", S, HW, "furn", [0.895, 2.5, -3.005, 0.905, 2.6, -2.995], "#202020", ink=False)
    light(S, HW, "hall_bulb", (0.9, 2.34, -3.0), "#ffd08a", 70, 0.05)
    prop(S, HW, "keys", (0.22, 0.78, -0.45), (0.1, 0.025, 0.06), col="steel", note="on the hall console; sc. 3 outside Rosie's door (spots keys_rosie_door)")
    prop(S, HW, "wallet", (0.22, 0.78, -0.1), (0.1, 0.02, 0.12), col="#4a3022")
    prop(S, HW, "bottle_6", (0.55, 0.0, -3.75), (0.085, 0.3, 0.085), col="bottle", shape="cyl",
         note="the bottle beside Ben on the hallway floor (sc. 1); the lead may move it to the counter after")
    prop(S, HW, "spackle", (0.3, 0.0, -5.0), (0.2, 0.14, 0.2), col="#e8e4d8", shape="cyl", note="extra: tub + putty knife for sc. 12; hide before")
    SPOTS[S]["keys_rosie_door"] = {"p": [1.62, 0.0, -6.45], "room": HW, "note": "floor outside Rosie's door: keys + wallet (sc. 3)"}
    mark(S, "hallway.floor", (0.42, 0.0, -4.3), 90, "lie", note="Ben lying along the wall under the hole, head toward -z")
    mark(S, "hallway.floor_sit", (0.4, 0.0, -3.9), 90, note="Ben sitting up against the wall (sit pose on the floor)")
    mark(S, "hallway.jen", (0.9, 0.0, -0.3), 180, note="Jen just inside the front door, facing down the hall")
    mark(S, "hallway.rosie_behind", (0.6, 0.0, 0.05), 180, note="half behind Jen")
    mark(S, "hallway.window", (0.9, 0.0, -8.45), 180, note="Ben facing the dark end window (reflection)")
    mark(S, "hallway.patch", (0.5, 0.0, -4.3), -90, note="Ben facing the hole")
    mark(S, "hallway.mid", (0.9, 0.0, -3.0), 0)
    mark(S, "hallway.watch", (0.3, 0.0, -2.8), -90, note="Jen at the kitchen opening edge, watching the back door (sc. 11)")
    mark(S, "hallway.rosie_door", (1.3, 0.0, -5.8), 90, note="outside Rosie's door, facing it")
    mark(S, "hallway.bath_door", (1.3, 0.0, -3.8), 90)
    cam(S, "hallway.cam", (0.9, 1.55, 0.25), (0.8, 0.9, -6.5), 55, "main wide from the front door down the hall")
    cam(S, "hallway.cam_rev", (0.9, 1.55, -8.6), (0.9, 1.0, 0.4), 50, "reverse from the end window to the front door")
    cam(S, "hallway.cam_low", (1.55, 0.45, -1.6), (0.4, 0.55, -4.4), 52, "low over Ben on the floor")
    cam(S, "hallway.cam_jen", (0.55, 1.45, -3.7), (1.0, 1.4, -0.2), 45, "single on the front door from the hole")
    cam(S, "hallway.cam_kitchen", (0.9, 1.5, -2.0), (-1.65, 1.1, -5.0), 52, "over Jen at the opening to the back door")
    cam(S, "hallway.cam_hole", (0.85, 1.18, -4.31), (0.06, 1.14, -4.31), 40, "insert: the hole / the patch")
    cam(S, "hallway.cam_bottle", (1.0, 0.8, -3.2), (0.55, 0.1, -3.75), 40, "insert: the bottle on the floor, 3/4 from above")
    cam(S, "hallway.cam_window", (1.3, 1.6, -7.9), (0.9, 1.5, -9.0), 38, "reflection ECU from beside Ben's head (mirrored card behind the glass)")
    cam(S, "hallway.cam_keys", (1.0, 0.95, -7.2), (1.6, 0.02, -6.45), 42, "insert: keys + wallet outside Rosie's door")
    cam(S, "hallway.cam_console", (0.75, 1.3, -0.3), (0.22, 0.78, -0.3), 42, "insert: keys + wallet on the console")

    # ---------------- kitchen + living (sc. 2, 5, 6, 10, 11, 13, 16)
    door(S, K, "back_door", (-1.2, -5.0), "x", -0.9, 90, note="opens into the kitchen (+z)")
    door(S, K, "side_door", (-6.0, -1.5), "z", -0.9, -90, note="kitchen <-> garage, opens into the kitchen (+x)")
    part(S, K, "back_door", "pane", [-1.95, 1.2, -5.04, -1.35, 1.85, -5.02], "glass", ink=False)["kind"] = "glass"
    piece("fridge_body", S, K, "furn", [-3.62, 0.0, -4.95, -2.88, 1.8, -4.28], "fridge")
    piece("fridge_split", S, K, "furn", [-3.6, 1.18, -4.29, -2.9, 1.2, -4.27], "#b8b4aa")
    light(S, K, "fridge_glow", (-3.25, 1.0, -4.0), "#e8f2ff", 60, 0.25, on={r: 0 for r in RIG_NAMES})
    for d in (1, 2, 3):      # the sober calendar: one page per day, stacked; the story shows one (setCalendarDay)
        sign(prop(S, K, f"calendar_day{d}", (-3.25, 1.24, -4.27 + 0.0015 * d), (0.3, 0.4, 0.004), col="paper",
                  note=f"sober calendar page DAY {d} on the fridge: show one, hide the others (none before sc. 5)"), f"calendar_day{d}", "+z")
    piece("counter_base", S, K, "furn", [-6.0, 0.0, -4.95, -4.2, 0.88, -4.35], "cab")
    piece("counter_top", S, K, "furn", [-6.0, 0.88, -4.97, -3.68, 0.92, -4.33], "top")
    piece("counter_base_l", S, K, "furn", [-5.95, 0.0, -4.35, -5.35, 0.88, -2.75], "cab")           # L-return along the left wall
    piece("counter_top_l", S, K, "furn", [-5.97, 0.88, -4.35, -5.33, 0.92, -2.73], "top")
    piece("sink", S, K, "furn", [-4.9, 0.86, -4.85, -4.3, 0.925, -4.45], "steel")
    piece("stove", S, K, "furn", [-4.2, 0.0, -4.95, -3.7, 0.93, -4.35], "steel")
    piece("cab_upper_0", S, K, "furn", [-4.2, 1.45, -4.95, -3.68, 2.2, -4.62], "cab")
    piece("cereal_shelf", S, K, "furn", [-6.0, 1.5, -4.95, -5.2, 1.53, -4.68], "wood_lt")
    piece("cereal_shelf_2", S, K, "furn", [-6.0, 1.95, -4.95, -5.2, 1.98, -4.68], "wood_lt")
    for i, (x, c) in enumerate([(-5.82, "#e8a030"), (-5.6, "#c83a4a"), (-5.38, "#4a8ac8")]):
        piece(f"cereal_box_{i}", S, K, "furn", [x - 0.1, 1.53, -4.76, x + 0.1, 1.85, -4.68], c)
    for i, x in enumerate((-5.82, -5.59, -5.37)):
        prop(S, K, f"bottle_{i + 3}", (x, 1.53, -4.87), (0.08, 0.3, 0.08), col="bottle" if i != 1 else "bottle_br",
             shape="cyl", note="hidden behind the cereal boxes (sc. 2); poured out in sc. 5")
    piece("table_top", S, K, "furn", [-4.85, 0.72, -2.75, -3.55, 0.76, -1.75], "wood_lt")
    piece("table_leg_a", S, K, "furn", [-4.25, 0.0, -2.3, -4.15, 0.72, -2.2], "wood")
    chair(S, K, "chair_ben", -4.2, -3.0, 0)
    chair(S, K, "chair_jen", -5.15, -2.25, 90)
    chair(S, K, "chair_rosie", -3.25, -2.25, -90, seat=0.6)                                         # booster height
    for i, (x, z) in enumerate([(-4.2, -2.55), (-4.6, -2.25), (-3.8, -2.25)]):
        prop(S, K, f"plate_{i + 1}", (x, 0.76, z), (0.24, 0.02, 0.24), col="#f4f0e8", shape="cyl", note="dinner plate (sc. 10): hide before")
    piece("pendant", S, K, "glow", [-4.42, 1.92, -2.47, -3.98, 2.08, -2.03], "lamp", shape="cyl", ink=False)
    piece("pendant_cord", S, K, "furn", [-4.21, 2.08, -2.26, -4.19, 2.6, -2.24], "#2a2420", ink=False)
    light(S, K, "kitchen_pendant", (-4.2, 1.86, -2.25), "#ffcf8a", 70, 0.2)
    # living: couch under the front window (faces -z), floor lamp, coffee table, TV on the back wall
    piece("sofa_base", S, K, "furn", [-2.75, 0.0, -0.4, -0.55, 0.3, 0.52], "sofa")
    piece("sofa_seat", S, K, "furn", [-2.6, 0.3, -0.4, -0.7, 0.45, 0.28], "sofa", walkable=True)
    piece("sofa_back", S, K, "furn", [-2.75, 0.3, 0.28, -0.55, 0.95, 0.52], "sofa")
    piece("sofa_arm_l", S, K, "furn", [-2.75, 0.3, -0.4, -2.6, 0.62, 0.52], "sofa")
    piece("sofa_arm_r", S, K, "furn", [-0.7, 0.3, -0.4, -0.55, 0.62, 0.52], "sofa")
    piece("rug", S, K, "furn", [-2.9, 0.0, -3.6, -0.5, 0.012, -0.5], "rug", ink=False)
    piece("coffee_table", S, K, "furn", [-2.2, 0.36, -1.5, -1.1, 0.42, -0.9], "wood")
    for dx, dz in ((-2.15, -1.45), (-1.2, -1.45), (-2.15, -1.0), (-1.2, -1.0)):
        piece(f"ct_leg_{dx}_{dz}", S, K, "furn", [dx, 0.0, dz, dx + 0.05, 0.36, dz + 0.05], "wood")
    piece("lamp_pole", S, K, "furn", [-0.33, 0.0, 0.07, -0.27, 1.35, 0.13], "#2a2a30")
    piece("lamp_base", S, K, "furn", [-0.45, 0.0, -0.05, -0.15, 0.04, 0.25], "#2a2a30", shape="cyl")
    piece("lamp_shade", S, K, "glow", [-0.5, 1.35, -0.1, -0.1, 1.66, 0.3], "lamp", shape="cyl")
    light(S, K, "living_lamp", (-0.3, 1.5, 0.1), "#ffc070", 55, 0.15)
    piece("tv_stand", S, K, "furn", [-1.0, 0.0, -4.94, -0.15, 0.5, -4.55], "wood")
    piece("tv", S, K, "furn", [-0.95, 0.5, -4.85, -0.2, 0.95, -4.75], "#1c1c24")
    for i, (x, y, z) in enumerate([(-0.45, 0.0, -0.6), (-1.5, 0.42, -1.2)]):
        prop(S, K, f"bottle_{i + 1}", (x, y, z), (0.08, 0.3, 0.08), col="bottle_br" if i else "bottle",
             shape="cyl", note="by the couch / on the coffee table (sc. 2); gone in sc. 5")
    sign(prop(S, K, "notice", (-5.65, 0.92, -3.6), (0.21, 0.004, 0.28), col="red", note="red bank notice, $4,200 past due (sc. 2, 6)"),
         "notice", "+y")
    sign(prop(S, K, "letter", (-4.0, 0.76, -2.15), (0.21, 0.004, 0.28), col="paper", note="Child Services letter on the table (sc. 13); hide before"),
         "cps_letter", "+y")
    sign(prop(S, K, "leaflet", (-5.65, 0.92, -3.08), (0.14, 0.004, 0.21), col="paper", note="clinic leaflet (sc. 6); hide before"),
         "leaflet", "+y")
    prop(S, K, "pill_bottle", (-5.55, 0.92, -2.88), (0.05, 0.09, 0.05), col="#e88a2a", shape="cyl", note="sc. 6; hide before")
    prop(S, K, "sixpack", (-1.4, 0.0, -5.6), (0.26, 0.2, 0.18), col="#c8a040", note="Ray's six-pack on the back step (sc. 11); hide outside it")
    piece("dishes_sink", S, K, "furn", [-4.85, 0.92, -4.8, -4.4, 1.04, -4.5], "#dcd8e8")
    mark(S, "kitchen.sink", (-4.6, 0.0, -3.95), 180)
    mark(S, "kitchen.counter", (-5.0, 0.0, -3.1), -90, note="facing the L-counter (notice, pills)")
    mark(S, "kitchen.fridge", (-3.25, 0.0, -3.65), 180)
    mark(S, "kitchen.table_ben", (-4.2, 0.47, -3.0), 0, "sit")
    mark(S, "kitchen.table_jen", (-5.15, 0.47, -2.25), 90, "sit")
    mark(S, "kitchen.table_rosie", (-3.25, 0.6, -2.25), -90, "sit", note="higher seat (booster)")
    mark(S, "kitchen.table_stand", (-4.2, 0.0, -1.3), 180, note="standing at the front of the table")
    mark(S, "kitchen.back_door", (-1.65, 0.0, -4.3), 180, note="inside the back door, facing out")
    mark(S, "kitchen.back_door_out", (-1.65, 0.0, -5.55), 0, note="Ray on the back step, facing in")
    mark(S, "kitchen.side_door", (-5.4, 0.0, -1.95), -90, note="at the garage door, facing it")
    mark(S, "kitchen.sofa_1", (-2.1, 0.45, -0.05), 180, "sit")
    mark(S, "kitchen.sofa_2", (-1.2, 0.45, -0.05), 180, "sit")
    mark(S, "kitchen.living", (-1.6, 0.0, -2.4), 0)
    mark(S, "kitchen.opening", (-0.5, 0.0, -2.2), -90)
    cam(S, "kitchen.cam", (-0.3, 1.6, -0.65), (-4.0, 0.95, -4.2), 58, "main wide: kitchen + back door")
    cam(S, "kitchen.cam_rev", (-4.6, 1.5, -4.1), (-1.6, 1.0, 0.3), 55, "reverse from the sink to the couch + front windows")
    cam(S, "kitchen.cam_table", (-4.2, 1.35, -0.6), (-4.2, 1.0, -3.4), 48, "frontal on the table")
    cam(S, "kitchen.cam_backdoor", (-0.9, 1.5, -2.3), (-1.75, 1.2, -5.1), 50, "doorway two-shot at the back door")
    cam(S, "kitchen.cam_ray", (-1.6, 1.5, -3.0), (-1.65, 1.35, -5.6), 45, "Ray in the back doorway")
    cam(S, "kitchen.cam_opening", (-4.5, 1.5, -1.2), (0.3, 1.4, -2.6), 48, "Jen at the hallway opening, seen from the kitchen")
    cam(S, "kitchen.cam_living", (-1.6, 1.4, -3.6), (-1.6, 0.8, 0.4), 52, "frontal on the couch")
    cam(S, "kitchen.cam_calendar", (-3.25, 1.45, -3.55), (-3.25, 1.44, -4.27), 40, "insert: the sober calendar on the fridge")
    cam(S, "kitchen.cam_cereal", (-5.15, 1.8, -4.0), (-5.6, 1.68, -4.85), 42, "insert: the bottles behind the cereal")
    cam(S, "kitchen.cam_notice", (-5.65, 1.5, -3.05), (-5.65, 0.92, -3.62), 36, "insert: the red notice, top-down-ish")
    cam(S, "kitchen.cam_counter", (-5.5, 1.55, -2.45), (-5.65, 0.92, -3.3), 44, "insert: notice + leaflet + pills on the counter")
    cam(S, "kitchen.cam_sink", (-4.6, 1.6, -4.0), (-4.6, 0.9, -4.65), 42, "insert: the sink")
    cam(S, "kitchen.cam_letter", (-4.0, 1.35, -1.55), (-4.0, 0.76, -2.15), 40, "insert: the Child Services letter on the table")
    cam(S, "kitchen.cam_couch", (-1.2, 0.95, -1.9), (-0.8, 0.2, -0.75), 46, "insert: bottles by the couch")
    cam(S, "kitchen.cam_sixpack", (-1.6, 1.3, -3.9), (-1.4, 0.3, -5.6), 40, "insert: the six-pack on the back step (door open)")

    # ---------------- bathroom (sc. 4): mirror on the right wall
    piece("vanity", S, BA, "furn", [3.44, 0.0, -3.5, 3.94, 0.82, -2.55], "#e8e8e0")
    piece("basin", S, BA, "furn", [3.52, 0.82, -3.3, 3.86, 0.88, -2.75], "#f4f4f0")
    # the mirror is see-through glass over a dark box behind the wall: the story stands a mirrored card in it (x ~4.6)
    for nm, b in [("mirror_box_back", [4.9, 1.05, -3.45, 4.95, 1.9, -2.6]), ("mirror_box_top", [4.06, 1.85, -3.45, 4.95, 1.9, -2.6]),
                  ("mirror_box_bottom", [4.06, 1.05, -3.45, 4.95, 1.1, -2.6]), ("mirror_box_l", [4.06, 1.05, -3.45, 4.95, 1.9, -3.4]),
                  ("mirror_box_r", [4.06, 1.05, -2.65, 4.95, 1.9, -2.6])]:
        piece(nm, S, BA, "furn", b, "#2e4a4c", ink=False)
    piece("glass_mirror", S, "out", "glass", [3.89, 1.12, -3.38, 3.9, 1.83, -2.67], "glass", ink=False)
    piece("mirror_bulb", S, BA, "glow", [3.8, 1.9, -3.2, 3.9, 1.98, -2.85], "lamp", ink=False)
    light(S, BA, "bath_mirror", (3.75, 1.92, -3.02), "#ffe0b0", 35, 0.2)
    piece("tub", S, BA, "furn", [2.66, 0.0, -4.54, 3.94, 0.55, -3.85], "#f0f0ea")
    piece("toilet", S, BA, "furn", [1.95, 0.0, -2.75, 2.4, 0.42, -2.3], "#f0f0ea")
    mark(S, "bathroom.mirror", (3.25, 0.0, -3.02), 90, note="Ben facing the mirror (+x)")
    mark(S, "bathroom.door", (2.3, 0.0, -3.8), 90)
    cam(S, "bathroom.cam", (2.05, 1.5, -2.45), (3.9, 1.2, -3.3), 55, "wide from the door corner")
    cam(S, "bathroom.cam_mirror", (2.65, 1.55, -2.7), (3.92, 1.5, -3.02), 42, "mirror shot from beside Ben's head")
    cam(S, "bathroom.cam_single", (3.8, 1.45, -3.75), (3.25, 1.4, -3.0), 45, "single on Ben from the mirror wall")

    # ---------------- Rosie's room (sc. 3, 18): the warm, cared-for room
    door(S, R, "closet_door", (5.0, -7.55), "z", 0.9, -90, note="closet in the right wall, opens toward -x")
    piece("closet_box_back", S, R, "furn", [5.02, 0.0, -7.6, 5.6, 2.2, -7.55], "#e8d8c8")
    piece("closet_box_front", S, R, "furn", [5.02, 0.0, -6.6, 5.6, 2.2, -6.55], "#e8d8c8")
    piece("closet_top", S, R, "furn", [5.02, 2.15, -7.6, 5.6, 2.2, -6.55], "#e8d8c8")
    piece("closet_shelf", S, R, "furn", [5.06, 1.6, -7.55, 5.55, 1.63, -6.6], "wood_lt")
    piece("closet_rail", S, R, "furn", [5.3, 1.52, -7.55, 5.34, 1.55, -6.6], "steel", ink=False)
    prop(S, R, "suitcase", (5.3, 0.0, -7.08), (0.42, 0.14, 0.62), col="#3a5a8a",
         note="Jen's suitcase (packed) on the closet floor; lid = suitcase_lid")
    piece("dyn_suitcase_lid", S, R, "dyn", [5.09, 0.14, -7.39, 5.51, 0.24, -6.77], "#3a5a8a", dyn="suitcase_lid",
          pivot=[5.51, 0.14, -7.08], axis=[0, 0, 1])
    dyn_info("suitcase_lid", S, R, [5.51, 0.14, -7.08], [0, 0, 1], "rotate", -80,
             "hinge on the wall-side long edge: rotate about +z, -80 = open (rest = closed/zipped)")
    piece("bed_frame", S, R, "furn", [1.9, 0.0, -8.9, 2.9, 0.32, -7.3], "#f4f0ea")
    piece("bed_mat", S, R, "furn", [1.95, 0.32, -8.85, 2.85, 0.48, -7.35], "bed", walkable=True)
    piece("bed_blanket", S, R, "furn", [1.94, 0.48, -8.2, 2.86, 0.53, -7.34], "blanket")
    piece("bed_head", S, R, "furn", [1.88, 0.0, -8.98, 2.92, 0.9, -8.9], "#f4f0ea")
    piece("pillow", S, R, "furn", [2.05, 0.48, -8.82, 2.75, 0.6, -8.5], "#ffffff")
    piece("nightstand", S, R, "furn", [3.0, 0.0, -8.9, 3.45, 0.5, -8.5], "#f0c8a0")
    piece("nightlight", S, R, "glow", [3.12, 0.5, -8.8, 3.32, 0.7, -8.6], "lamp", ink=False)
    light(S, R, "rosie_nightlight", (3.22, 0.66, -8.7), "#ffc070", 70, 0.1)
    chair(S, R, "rosie_chair", 4.3, -5.2, 180, col="#f0a0a0", seat=0.38)
    piece("rosie_rug", S, R, "furn", [2.9, 0.0, -7.8, 4.7, 0.012, -5.8], "#f6d26a", ink=False)
    piece("toy_shelf", S, R, "furn", [2.2, 0.0, -4.95, 3.6, 0.9, -4.66], "#f0c8a0")
    prop(S, R, "toy_truck", (3.4, 0.012, -6.9), (0.2, 0.12, 0.3), col="#e8a030", note="Rosie's toy tow truck, one wheel off")
    prop(S, R, "toy_wheel", (3.62, 0.012, -6.68), (0.06, 0.03, 0.06), col="tire", shape="cyl", note="the loose wheel; the lead puts it on when fixed")
    SPOTS[S]["toy_wheel_on"] = {"p": [3.52, 0.04, -6.8], "room": R, "note": "where the wheel sits when mounted (front right axle)"}
    mark(S, "rosie_room.bed", (2.75, 0.48, -7.9), 90, "sit", note="sitting on the bed edge facing +x")
    mark(S, "rosie_room.bed_lie", (2.4, 0.48, -8.2), 0, "lie", note="lying, head toward -z")
    mark(S, "rosie_room.chair", (4.3, 0.38, -5.2), 180, "sit")
    mark(S, "rosie_room.closet", (4.5, 0.0, -7.08), 90, note="facing the closet")
    mark(S, "rosie_room.door", (2.4, 0.0, -5.8), 90, note="just inside the door")
    mark(S, "rosie_room.floor", (3.6, 0.0, -7.2), 0, note="Rosie on the rug with the toy")
    cam(S, "rosie_room.cam", (2.15, 1.45, -4.95), (4.6, 0.8, -8.4), 60, "wide from the door corner")
    cam(S, "rosie_room.cam_rev", (5.1, 1.3, -8.6), (2.2, 1.0, -5.0), 55, "reverse toward the door")
    cam(S, "rosie_room.cam_bed", (4.4, 1.2, -6.4), (2.6, 0.9, -8.1), 48, "frontal-ish on the bed")
    cam(S, "rosie_room.cam_suitcase", (4.25, 1.3, -6.75), (5.3, 0.2, -7.08), 44, "insert: the suitcase in the open closet")
    cam(S, "rosie_room.cam_toy", (3.75, 0.65, -6.35), (3.45, 0.05, -6.85), 40, "insert: the toy truck + loose wheel")

    # ---------------- garage (sc. 7, 9, 14): tow truck left, open bay right (side door from the kitchen)
    piece("dyn_garage_door", S, G, "dyn", [-11.6, 0.0, 0.48, -6.6, 2.5, 0.54], "#c8c0b0", dyn="garage_door", pivot=[-9.1, 0.0, 0.51], axis=[0, 1, 0])
    dyn_info("garage_door", S, G, [-9.1, 0.0, 0.51], [0, 1, 0], "slide", 2.4, "roll-up: translate +y by 0..2.4 (2.4 = open)")
    for i in range(1, 5):
        part(S, G, "garage_door", f"rib{i}", [-11.6, 0.5 * i - 0.01, 0.535, -6.6, 0.5 * i + 0.01, 0.55], "#a8a090")
    part(S, G, "garage_door", "handle", [-9.3, 0.25, 0.54, -8.9, 0.3, 0.58], "steel")
    TX0, TX1 = -11.3, -9.1
    TC = (TX0 + TX1) / 2
    piece("truck_chassis", S, G, "furn", [TX0 + 0.15, 0.35, -6.6, TX1 - 0.15, 0.6, -0.9], "truck_dk")
    piece("truck_cab", S, G, "furn", [TX0, 0.6, -3.2, TX1, 2.25, -1.9], "truck")
    piece("truck_engine_bay", S, G, "furn", [TX0 + 0.05, 0.6, -1.9, TX1 - 0.05, 1.18, -0.85], "truck")
    piece("truck_engine", S, G, "furn", [TX0 + 0.4, 0.65, -1.8, TX1 - 0.4, 1.12, -1.0], "#4a4a52")
    piece("truck_bumper", S, G, "furn", [TX0, 0.45, -0.85, TX1, 0.68, -0.7], "chrome")
    piece("truck_bed", S, G, "furn", [TX0, 0.6, -6.4, TX1, 0.95, -3.3], "truck_dk")
    piece("truck_boom", S, G, "furn", [TC - 0.15, 0.95, -6.2, TC + 0.15, 2.4, -5.6], "truck")
    piece("truck_boom_arm", S, G, "furn", [TC - 0.1, 2.1, -6.3, TC + 0.1, 2.3, -4.0], "truck")
    for i, (z0, z1) in enumerate([(-1.75, -1.0), (-5.9, -5.15)]):
        for j, (x0, x1) in enumerate([(TX0 - 0.05, TX0 + 0.25), (TX1 - 0.25, TX1 + 0.05)]):
            piece(f"truck_wheel_{i}{j}", S, G, "furn", [x0, 0.0, z0, x1, 0.75, z1], "tire")
    piece("dyn_truck_hood", S, G, "dyn", [TX0 + 0.05, 1.18, -1.9, TX1 - 0.05, 1.24, -0.85], "truck", dyn="truck_hood",
          pivot=[TC, 1.21, -0.85], axis=[1, 0, 0])
    dyn_info("truck_hood", S, G, [TC, 1.21, -0.85], [1, 0, 0], "rotate", 60, "hinge at the front of the hood: rotate about +x, +60 = open")
    prop(S, G, "tarp", (TC, 0.0, -3.65), (2.6, 2.45, 6.3), col="tarp", note="dusty tarp over the truck (sc. 7 start); hide = uncovered")
    piece("workbench", S, G, "furn", [-9.0, 0.0, -7.3, -6.2, 0.92, -6.6], "bench")
    piece("pegboard", S, G, "furn", [-8.9, 1.1, -7.34, -6.3, 2.0, -7.3], "pegboard")
    piece("toolbox", S, G, "furn", [-8.7, 0.92, -7.1, -8.15, 1.18, -6.8], "red")
    piece("shelf_garage", S, G, "furn", [-12.14, 0.0, -6.0, -11.8, 2.0, -3.6], "#7a7a80")
    piece("oil_drum", S, G, "furn", [-7.2, 0.0, -0.4, -6.65, 0.9, 0.15], "#3a5a6a", shape="cyl")
    prop(S, G, "wrench", (-7.4, 0.92, -6.85), (0.28, 0.02, 0.06), col="#8a4ac8", note="Rosie's purple wrench on the bench (sc. 9)")
    prop(S, G, "sign_floor", (-7.6, 0.0, -4.4), (2.2, 0.06, 0.45), col="#3a3f6a",
         note="the HALE AUTO sign lying face-down; hide when sign_wall is shown")
    piece("work_lamp", S, G, "glow", [-7.95, 2.55, -3.25, -7.65, 2.75, -2.95], "lamp", shape="cyl", ink=False)
    piece("work_lamp_cord", S, G, "furn", [-7.805, 2.75, -3.105, -7.795, HG, -3.095], "#202020", ink=False)
    light(S, G, "garage_lamp", (-7.8, 2.5, -3.1), "#ffd49a", 110, 0.08, on={"night": 1, "morning": 0.6, "day": 0.6, "sunset": 1})
    mark(S, "garage.truck_front", (TC, 0.0, -0.15), 180, note="in front of the truck's nose, facing it")
    mark(S, "garage.truck_side", (-8.6, 0.0, -1.4), -90, note="beside the open hood, facing the engine")
    mark(S, "garage.bench", (-7.6, 0.0, -6.0), 180, note="at the workbench, facing it")
    mark(S, "garage.rosie_tools", (-6.75, 0.0, -6.1), 180, note="Rosie at the bench end (the purple wrench)")
    mark(S, "garage.tarp", (-8.6, 0.0, -2.6), -90, note="beside the tarp, facing the truck")
    mark(S, "garage.side_door", (-6.6, 0.0, -1.95), -90, note="just inside the side door")
    mark(S, "garage.door_in", (-9.1, 0.0, -0.2), 0, note="just inside the roll-up door")
    mark(S, "garage.sign", (-7.6, 0.0, -3.7), 180)
    cam(S, "garage.cam", (-6.8, 1.6, 0.2), (-10.2, 1.0, -4.2), 58, "wide from the roll-up door corner: truck + bench")
    cam(S, "garage.cam_rev", (-6.9, 1.5, -6.3), (-9.6, 1.1, 0.6), 55, "reverse from the bench to the roll-up door")
    cam(S, "garage.cam_bay", (-6.6, 1.4, -0.6), (-9.7, 1.0, -1.6), 50, "two-shot at the truck's nose")
    cam(S, "garage.cam_engine", (-8.4, 1.9, -1.35), (TC, 0.95, -1.35), 44, "insert: the engine from the side (front-hinged hood)")
    cam(S, "garage.cam_sign", (-7.6, 1.7, -3.3), (-7.6, 0.05, -4.4), 46, "insert: the sign face-down on the floor")
    cam(S, "garage.cam_tools", (-7.6, 1.55, -6.0), (-7.6, 0.95, -6.95), 46, "insert: Ben's father's tools + the purple wrench")
    cam(S, "garage.cam_tarp", (-6.8, 1.3, 0.1), (-10.2, 1.1, -2.8), 52, "the tarp-covered truck")

    # ---------------- driveway (sc. 8, 15, 18): facade + sign, Jen's car, Gloria's car at the curb
    sw = sign(piece("dyn_sign_wall", S, D, "dyn", [-10.6, 2.75, 0.66, -7.6, 3.35, 0.72], "#3a3f6a", dyn="sign_wall",
                    pivot=[-9.1, 2.75, 0.69], axis=[0, 1, 0]), "haleauto", "+z")
    dyn_info("sign_wall", S, D, [-9.1, 2.75, 0.69], [0, 1, 0], "prop", None,
             "HALE AUTO sign over the roll-up door: hidden until sc. 18; lit = world3 setSignGlow(group, true)")
    SPOTS[S]["sign_wall"] = {"p": [-9.1, 2.75, 0.69], "room": D}
    for i, (a, b, c, d) in enumerate([(-10.64, 2.71, -7.56, 2.75), (-10.64, 3.35, -7.56, 3.39), (-10.64, 2.71, -10.6, 3.39), (-7.6, 2.71, -7.56, 3.39)]):
        piece(f"dyn_sign_wall_neon{i}", S, D, "dynpart", [a, b, 0.72, c, d, 0.76], "#7a3a3a", dyn="sign_wall",
              pivot=[-9.1, 2.75, 0.69], ink=False)["neon"] = True
    piece("sign_brackets", S, D, "outside", [-10.4, 2.6, 0.62, -7.8, 2.66, 0.75], "#3a3a44")
    CX0, CX1, CZ0 = -14.6, -12.8, 2.0
    piece("jen_car_body", S, D, "outside", [CX0, 0.3, CZ0, CX1, 0.95, CZ0 + 4.4], "jen_car")
    piece("jen_car_cabin", S, D, "outside", [CX0 + 0.1, 0.95, CZ0 + 1.4, CX1 - 0.1, 1.5, CZ0 + 3.4], "jen_car")
    piece("jen_car_glass", S, "out", "glass", [CX0 + 0.08, 1.0, CZ0 + 1.42, CX1 - 0.08, 1.45, CZ0 + 3.38], "glass", ink=False)
    for i, z in enumerate((CZ0 + 0.4, CZ0 + 3.7)):
        for j, x in enumerate((CX0 - 0.05, CX1 - 0.2)):
            piece(f"jen_car_wheel_{i}{j}", S, D, "outside", [x, -0.02, z - 0.32, x + 0.25, 0.62, z + 0.32], "tire")
    piece("dyn_jen_car_hood", S, D, "dyn", [CX0 + 0.05, 0.95, CZ0 + 0.05, CX1 - 0.05, 1.0, CZ0 + 1.35], "jen_car", dyn="jen_car_hood",
          pivot=[(CX0 + CX1) / 2, 0.97, CZ0 + 0.05], axis=[1, 0, 0])
    dyn_info("jen_car_hood", S, D, [(CX0 + CX1) / 2, 0.97, CZ0 + 0.05], [1, 0, 0], "rotate", -60,
             "car nose toward the house; hinge at the front of the hood: rotate about +x, -60 = open")
    piece("jen_car_engine", S, D, "outside", [CX0 + 0.3, 0.55, CZ0 + 0.15, CX1 - 0.3, 0.92, CZ0 + 1.25], "#4a4a52")
    GZ0, GZ1 = 9.85, 11.55
    prop(S, D, "gloria_car", (-9.4, -0.16, (GZ0 + GZ1) / 2), (4.2, 0.0, 1.7), col="gloria_car",
         note="Gloria's car at the curb (nose +x): hide outside sc. 8, 9, 14, together with gloria_car_hood")
    PIECES.pop()   # the zero-height base box is only a pivot; the parts below are the car
    for nm, b, c in [("body", [-11.5, 0.14, GZ0, -7.3, 0.8, GZ1], "gloria_car"), ("cabin", [-10.7, 0.8, GZ0 + 0.1, -8.6, 1.32, GZ1 - 0.1], "gloria_car"),
                     ("engine", [-8.55, 0.4, GZ0 + 0.3, -7.45, 0.76, GZ1 - 0.3], "#4a4a52"),
                     ("wheel_00", [-11.2, -0.16, GZ0 - 0.05, -10.6, 0.46, GZ0 + 0.2], "tire"), ("wheel_01", [-11.2, -0.16, GZ1 - 0.2, -10.6, 0.46, GZ1 + 0.05], "tire"),
                     ("wheel_10", [-8.3, -0.16, GZ0 - 0.05, -7.7, 0.46, GZ0 + 0.2], "tire"), ("wheel_11", [-8.3, -0.16, GZ1 - 0.2, -7.7, 0.46, GZ1 + 0.05], "tire")]:
        part(S, D, "gloria_car", nm, b, c)
    part(S, D, "gloria_car", "glass", [-10.72, 0.85, GZ0 + 0.08, -8.58, 1.27, GZ1 - 0.08], "glass", ink=False)["kind"] = "glass"
    piece("dyn_gloria_car_hood", S, D, "dyn", [-8.6, 0.8, GZ0 + 0.05, -7.35, 0.85, GZ1 - 0.05], "gloria_car", dyn="gloria_car_hood",
          pivot=[-7.35, 0.82, (GZ0 + GZ1) / 2], axis=[0, 0, 1])
    dyn_info("gloria_car_hood", S, D, [-7.35, 0.82, (GZ0 + GZ1) / 2], [0, 0, 1], "rotate", -60,
             "car along the curb, nose +x; hinge at the front of the hood: rotate about +z (not +x), -60 = open")
    mark(S, "driveway.gloria_car", (-8.0, 0.0, 9.0), 0, note="on the sidewalk beside Gloria's open hood, facing the car")
    mark(S, "driveway.jen_car", (-12.3, 0.0, 2.7), -90, note="beside Jen's open hood, facing the engine")
    mark(S, "driveway.curb", (-10.0, 0.0, 8.7), 180, note="on the sidewalk by Gloria's car, facing the house")
    mark(S, "driveway.sign_mount", (-9.1, 0.0, 1.2), 180, note="under the sign, facing the facade")
    mark(S, "driveway.garage_door", (-9.1, 0.0, 1.0), 0, note="in the roll-up doorway, facing out")
    mark(S, "driveway.apron", (-8.4, 0.0, 3.5), 180, note="on the apron facing the garage")
    mark(S, "driveway.front_path", (0.9, 0.0, 2.2), 180)
    cam(S, "driveway.cam", (-5.2, 1.9, 14.8), (-8.2, 1.5, 0.6), 52, "wide from the street: facade, sign, both cars")
    cam(S, "driveway.cam_rev", (-9.6, 1.5, -0.3), (-8.8, 1.0, 9.5), 55, "from inside the garage door out to the curb")
    cam(S, "driveway.cam_door", (-8.5, 1.5, 5.2), (-9.1, 1.2, 0.8), 50, "doorway two-shot at the roll-up door")
    cam(S, "driveway.cam_jen_car", (-11.0, 1.5, 0.95), (-13.6, 1.0, 3.2), 50, "Jen's car two-shot")
    cam(S, "driveway.cam_sign_lit", (-9.1, 2.1, 4.0), (-9.1, 3.05, 0.7), 36, "insert: the HALE AUTO sign over the door")
    cam(S, "driveway.cam_car_engine", (-8.0, 1.85, 8.85), (-8.0, 0.65, 10.7), 44, "insert: Gloria's engine from the sidewalk side")
    cam(S, "driveway.cam_jen_engine", (-11.9, 1.85, 2.7), (-13.7, 0.75, 2.7), 44, "insert: Jen's engine from the side")


# =================================================================== diner
def build_diner():
    S, R = "diner", "diner"
    floor(S, R, "floor_diner", 194.0, -6.0, 206.0, 2.0, "floor_diner")
    ceiling(S, R, "ceil_diner", 194.0, -6.0, 206.0, 2.0, "ceiling_diner", y=HD)
    wall(S, R, "w_d_back", "x", -6.0, 194.0, 206.0, [(204.4, 205.4, 0.0, 2.1)], h=HD)          # kitchen door
    wall(S, R, "w_d_front", "x", 2.0, 194.0, 206.0, [(194.6, 198.6, 0.85, 2.4), (199.4, 203.4, 0.85, 2.4)], h=HD)
    wall(S, R, "w_d_left", "z", 194.0, -6.0, 2.0, h=HD)
    wall(S, R, "w_d_right", "z", 206.0, -6.0, 2.0, [(-0.4, 0.6, 0.0, 2.2)], h=HD)
    for nm, b in [("glass_d1", [194.6, 0.85, 1.99, 198.6, 2.4, 2.01]), ("glass_d2", [199.4, 0.85, 1.99, 203.4, 2.4, 2.01])]:
        piece(nm, S, "out", "glass", b, "glass", ink=False)
    piece("diner_out_ground", S, "out", "outside", [188, -0.3, 2.0, 214, -0.2, 14], "street", ink=False)
    for i, (x0, x1, hh, c) in enumerate([(188, 196, 4.8, "#8a7a9a"), (197, 204, 5.4, "#9a8a7a"), (205, 213, 5.0, "#7a8a9a")]):
        piece(f"diner_across_{i}", S, "out", "outside", [x0, -0.2, 13.0, x1, hh, 14.0], c)
    # counter + stools + pass-through + menu board + sign
    piece("counter_base", S, R, "furn", [198.6, 0.0, -4.4, 205.2, 1.0, -3.8], "diner_red")
    piece("counter_top", S, R, "furn", [198.55, 1.0, -4.45, 205.25, 1.06, -3.7], "counter")
    piece("back_counter", S, R, "furn", [198.6, 0.0, -5.94, 204.2, 0.9, -5.4], "counter")
    piece("coffee_machine", S, R, "furn", [199.2, 0.9, -5.85, 199.75, 1.45, -5.5], "chrome")
    piece("pie_case", S, R, "furn", [202.2, 1.06, -4.3, 203.1, 1.42, -3.85], "#d8e8f0")
    for i, x in enumerate((199.4, 200.4, 201.4, 202.4, 203.4, 204.4)):
        piece(f"stool_{i}_post", S, R, "furn", [x - 0.04, 0.0, -3.34, x + 0.04, 0.68, -3.26], "chrome")
        piece(f"stool_{i}_seat", S, R, "furn", [x - 0.19, 0.68, -3.49, x + 0.19, 0.76, -3.11], "diner_red", shape="cyl", walkable=True)
    piece("menu_board", S, R, "sign", [199.6, 1.75, -5.99, 203.4, 2.75, -5.93], "#2a2a30")
    sign(PIECES[-1], "menu", "+z")
    piece("diner_sign", S, R, "sign", [196.0, 2.25, -5.99, 199.0, 2.85, -5.93], "diner_red")
    sign(PIECES[-1], "dinersign", "+z")
    # booths on the left: benches along x, the rear bench faces +z (toward the camera)
    for i, zc in enumerate((-2.7, 0.3)):
        piece(f"booth_{i}_table", S, R, "furn", [194.25, 0.72, zc - 0.38, 196.85, 0.77, zc + 0.38], "counter")
        piece(f"booth_{i}_leg", S, R, "furn", [195.5, 0.0, zc - 0.05, 195.6, 0.72, zc + 0.05], "chrome")
        for k, (z0, z1, back) in enumerate([(zc - 1.15, zc - 0.55, zc - 1.15), (zc + 0.55, zc + 1.15, zc + 1.15)]):
            piece(f"booth_{i}_seat{k}", S, R, "furn", [194.15, 0.0, z0, 196.95, 0.45, z1], "diner_teal", walkable=True)
            bz = (back - 0.12, back) if k == 0 else (back, back + 0.12)
            piece(f"booth_{i}_back{k}", S, R, "furn", [194.15, 0.45, bz[0], 196.95, 1.2, bz[1]], "diner_teal")
    for i in range(3):
        piece(f"panel_{i}", S, R, "glow", [196.0 + 3.6 * i, HD - 0.05, -3.4, 198.0 + 3.6 * i, HD, -1.4], "lamp", ink=False)
    for i, x in enumerate((200.0, 202.5)):
        piece(f"pendant_d{i}", S, R, "glow", [x - 0.2, 2.4, -4.3, x + 0.2, 2.6, -3.9], "lamp", shape="cyl", ink=False)
    light(S, R, "diner_panels", (197.0, HD - 0.1, -2.4), "#fff8ee", 220, 0.8, on={"diner": 1})
    light(S, R, "diner_panels_b", (202.0, HD - 0.1, -2.4), "#fff8ee", 220, 0.8, on={"diner": 1})
    light(S, R, "diner_panels_c", (204.5, HD - 0.1, -0.5), "#fff8ee", 160, 0.8, on={"diner": 1})
    prop(S, R, "mug_ben", (195.25, 0.77, -2.55), (0.09, 0.1, 0.09), col="#f4f0e8", shape="cyl", note="Ben's coffee (sc. 17)")
    prop(S, R, "pancakes", (195.95, 0.77, -2.6), (0.34, 0.16, 0.34), col="#e8b060", shape="cyl", note="Rosie's giant pancake stack (sc. 17)")
    mark(S, "diner.booth_jen", (194.75, 0.45, -3.4), 0, "sit", note="rear bench (faces the camera), left")
    mark(S, "diner.booth_rosie", (195.55, 0.45, -3.4), 0, "sit", note="rear bench, middle (lead adds a booster lift)")
    mark(S, "diner.booth_ben", (196.35, 0.45, -3.4), 0, "sit", note="rear bench, right")
    mark(S, "diner.booth_front", (195.5, 0.45, -1.85), 180, "sit", note="front bench (back to the camera)")
    mark(S, "diner.booth_stand", (197.4, 0.0, -2.6), -90, note="Gloria standing at the booth end")
    mark(S, "diner.counter_gloria", (201.4, 0.0, -4.9), 0, note="Gloria behind the counter")
    mark(S, "diner.extra_1", (199.4, 0.76, -3.3), 180, "sit", note="regular on a stool (back to the counter is fine: extras)")
    mark(S, "diner.extra_2", (200.4, 0.76, -3.3), 180, "sit")
    mark(S, "diner.extra_3", (203.6, 0.0, -2.6), 180, note="a regular standing near the counter")
    mark(S, "diner.door", (205.4, 0.0, 0.1), -90)
    cam(S, "diner.cam", (204.8, 1.6, 1.5), (197.5, 1.0, -4.5), 55, "main wide: booths, counter, menu")
    cam(S, "diner.cam_booth", (195.55, 1.45, -0.4), (195.55, 0.95, -3.4), 50, "frontal three-shot of the rear booth bench")
    cam(S, "diner.cam_counter", (196.9, 1.5, -2.2), (202.0, 1.3, -4.6), 50, "from the booth to the counter (Gloria)")
    cam(S, "diner.cam_rev", (201.5, 1.5, -5.0), (197.0, 1.1, 1.0), 55, "reverse from behind the counter to the windows")
    cam(S, "diner.cam_mug", (195.0, 1.12, -2.05), (195.25, 0.8, -2.55), 40, "insert: the coffee mug")
    cam(S, "diner.cam_pancakes", (196.15, 1.25, -2.0), (195.95, 0.85, -2.6), 42, "insert: the pancake stack")
    cam(S, "diner.cam_menu", (201.5, 1.9, -3.6), (201.5, 2.25, -5.95), 42, "insert: the menu board")


def build():
    PIECES.clear(); LIGHTS.clear(); DYNS.clear()
    for d in (MARKS, SPOTS):
        for v in d.values():
            v.clear()
    build_home()
    build_diner()


def sign_path(name):
    """our own sign / paper PNG (bl/signs.py), inside Remotion's publicDir so three.js loads the same file"""
    return os.path.join(ROOT, "models", "assets", SLUG, "signs", name + ".png")


def ground_tiles(step=0.25):
    """box-exact heightmap of the walkable tops (flat boxes): same format as build_world.bake_ground()"""
    tiles = []
    for p in PIECES:
        if not p["walkable"]:
            continue
        x0, y0, z0, x1, y1, z1 = p["box"]
        nx = int(math.ceil((x1 - x0) / step - 1e-9)) + 1
        nz = int(math.ceil((z1 - z0) / step - 1e-9)) + 1
        tiles.append(dict(name=p["name"], x0=x0, z0=z0, step=step, nx=nx, nz=nz, h=[round(y1, 4)] * (nx * nz)))
    return tiles


def check():
    """every non-cam mark inside a room box; every cam lens inside a room box or outside on purpose (driveway)"""
    bad = []
    for s, ms in MARKS.items():
        for k, m in ms.items():
            x, _, z = m["p"]
            if not any(a <= x <= c and b <= z <= d for a, b, c, d in ROOMS[s].values()):
                if k not in ("kitchen.back_door_out",):
                    bad.append(k)
    return bad


def write(ground=False):
    build()
    marks = {s: {"rooms": ROOMS[s], "marks": MARKS[s], "spots": SPOTS[s]} for s in ROOMS}
    json.dump(marks, open(os.path.join(SERIES, "marks.json"), "w"), indent=1)
    lay = {"H": H, "rooms": ROOMS, "pieces": PIECES, "lights": LIGHTS, "dyns": DYNS}
    json.dump(lay, open(os.path.join(SERIES, "world3", "layout.json"), "w"), separators=(",", ":"))
    if ground:
        json.dump({"tiles": ground_tiles()}, open(os.path.join(SERIES, "ground.json"), "w"))
    bad = check()
    print("layout:", len(PIECES), "pieces,", len(LIGHTS), "lights,", len(DYNS), "dyns,",
          sum(len(m) for m in MARKS.values()), "marks", ("OUTSIDE ROOMS: " + ", ".join(bad)) if bad else "")


if __name__ == "__main__":
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__); sys.exit(0)
    write(ground="--ground" in sys.argv)
