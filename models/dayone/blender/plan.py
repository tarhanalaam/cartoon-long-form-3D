"""Day One floor plan (pure Python, no bpy): rooms, walls, openings. Three.js coordinates (metres, y up, +x east,
+z south = toward the street). Read by arch.py (Blender build) and marks.py (marks.json, ground.json, layout.json).

Plan of `home` (north up). Interior faces at the room boxes; walls are slabs outside them (0.07 m per side inside,
0.20 m on outside walls). House ceiling 2.7 m, garage 3.4 m.

 z=-11.0 +------ rosie_room ------+bathroom+------------- kitchen ---------------+------- garage -------+
         |  bed      nightstand   |  tub   |  fridge  counter  sink+window  B.door |  bench, tools, sign  |
         |W                closet]|  mirror|  cereal shelf    stove               |                      |
         |  rug, toy   chair      |  (N)   |      table + 3 chairs, pendant    S.door  tow truck (nose +z) |
 z=-6.14 +---D rosie_door---------+---D----+.........open plan...................+                      |
 z=-6.0  |  hall    (D bath_door) |        |      TV console (divider)            |                      |
         |W hole (x=0, z=-3.3)    ~ wide opening (z -5.0..-1.0) ~  living:         |                      |
         |  console, coats        |        |  armchair  rug  coffee table  lamp   |                      |
 z=0     +--D front door--[window]+--------+---- couch under the big window -----+=== roll-up door ====+
         x=0                     4.6     4.74                                    11.6 11.74            18.4
 (rosie_room spans x -2.6..2.4; the bathroom x 2.54..4.6, z -11..-6.14; hall x 0..4.6, z -6..0)
 Outside (z > 0): front lawn, a path to the front door, the driveway in front of the garage (Jen's car), the
 sidewalk (z 9..10.6), the curb, the street (z 10.6..18, Gloria's car at the curb), the street lamp, the far
 sidewalk and a row of pastel houses (z 21..30), trees, sky.
 The bathroom mirror is on the north wall (z = -11); a mirrored copy of the bathroom ("mirror box") sits behind
 it and is shown only for bathroom shots, so a mirrored card behind the glass reads as a reflection.

`diner` sits at x = 194..206 (origin x = 200): counter + menu board on the back wall (z = -6), booths along the
front windows (z = 2), the door on the east wall.
"""
H = 2.7
H_GARAGE = 3.4
H_DINER = 3.3
T_IN = 0.07
T_OUT = 0.20

ROOMS = {
    "home": {
        "hallway": [0.0, -6.0, 4.6, 0.0],
        "kitchen": [4.74, -11.0, 11.6, 0.0],
        "rosie_room": [-2.6, -11.0, 2.4, -6.14],
        "bathroom": [2.54, -11.0, 4.6, -6.14],
        "garage": [11.74, -9.0, 18.4, 0.0],
    },
    "diner": {"diner": [194.0, -6.0, 206.0, 2.0]},
}
# the driveway / street is outdoors: its "room box" is for roomAt and the marks, not walls
OUTDOOR = {"home": {"driveway": [-8.0, 0.2, 26.0, 19.0]}}

CEIL = {"garage": H_GARAGE, "diner": H_DINER}

# openings: rooms (the slabs it cuts), side per room, along-wall range (x for n/s walls, z for e/w), y range, kind
# kind: door (a dyn door leaf), window, open (a cased opening), rollup, panel (a filled cut: the hole)
OPENINGS = [
    dict(name="front_door", kind="door", cut={"hallway": "s"}, a=0.70, b=1.66, y0=0.0, y1=2.12, hinge="a", swing="in"),
    dict(name="hall_window", kind="window", cut={"hallway": "s"}, a=2.45, b=3.75, y0=0.85, y1=2.15, panes=(2, 2)),
    dict(name="hall_living", kind="open", cut={"hallway": "e", "kitchen": "w"}, a=-5.0, b=-1.0, y0=0.0, y1=2.35),
    dict(name="rosie_door", kind="door", cut={"hallway": "n", "rosie_room": "s"}, a=0.45, b=1.33, y0=0.0, y1=2.08,
         hinge="a", swing="rosie_room"),
    dict(name="bath_door", kind="door", cut={"hallway": "n", "bathroom": "s"}, a=3.30, b=4.12, y0=0.0, y1=2.08,
         hinge="b", swing="bathroom"),
    dict(name="living_window", kind="window", cut={"kitchen": "s"}, a=6.1, b=10.3, y0=0.55, y1=2.3, panes=(4, 2), big=True),
    dict(name="kitchen_window", kind="window", cut={"kitchen": "n"}, a=6.7, b=8.3, y0=1.05, y1=2.15, panes=(2, 1)),
    dict(name="back_door", kind="door", cut={"kitchen": "n"}, a=10.35, b=11.25, y0=0.0, y1=2.12, hinge="b", swing="in",
         glazed=True),
    dict(name="side_door", kind="door", cut={"kitchen": "e", "garage": "w"}, a=-8.65, b=-7.8, y0=0.0, y1=2.06,
         hinge="a", swing="garage"),
    dict(name="rosie_window", kind="window", cut={"rosie_room": "w"}, a=-9.7, b=-8.1, y0=0.85, y1=2.1, panes=(2, 2)),
    dict(name="garage_door", kind="rollup", cut={"garage": "s"}, a=12.5, b=17.7, y0=0.0, y1=3.0),
    dict(name="garage_window", kind="window", cut={"garage": "e"}, a=-6.4, b=-4.6, y0=1.3, y1=2.3, panes=(3, 1)),
    dict(name="hole", kind="panel", cut={"hallway": "w"}, a=-3.55, b=-3.05, y0=0.95, y1=1.45),
    # the diner: four big front windows over the booths, the glazed door on the east wall, the kitchen pass-through
    dict(name="diner_win1", kind="window", cut={"diner": "s"}, a=194.55, b=197.15, y0=0.95, y1=2.45, panes=(2, 1), big=True),
    dict(name="diner_win2", kind="window", cut={"diner": "s"}, a=197.55, b=200.15, y0=0.95, y1=2.45, panes=(2, 1), big=True),
    dict(name="diner_win3", kind="window", cut={"diner": "s"}, a=200.55, b=203.15, y0=0.95, y1=2.45, panes=(2, 1), big=True),
    dict(name="diner_win4", kind="window", cut={"diner": "s"}, a=203.55, b=205.45, y0=0.95, y1=2.45, panes=(2, 1), big=True),
    dict(name="diner_door", kind="door", cut={"diner": "e"}, a=-1.5, b=-0.5, y0=0.0, y1=2.15, hinge="b", swing="in", glazed=True),
    dict(name="diner_pass", kind="panel", cut={"diner": "n"}, a=198.8, b=201.2, y0=1.15, y1=2.0),
]

THE_HOLE = dict(x=0.0, z=-3.3, y=1.18, w=0.23, h=0.21)


def set_of(room):
    """the set a room belongs to"""
    for st, rooms in ROOMS.items():
        if room in rooms:
            return st
    for st, rooms in OUTDOOR.items():
        if room in rooms:
            return st
    return None


def room_box(set_, room):
    return ROOMS.get(set_, {}).get(room) or OUTDOOR.get(set_, {}).get(room)


def room_at(set_, x, z):
    for r, (x0, z0, x1, z1) in ROOMS.get(set_, {}).items():
        if x0 - 1e-6 <= x <= x1 + 1e-6 and z0 - 1e-6 <= z <= z1 + 1e-6:
            return r
    for r, (x0, z0, x1, z1) in OUTDOOR.get(set_, {}).items():
        if x0 <= x <= x1 and z0 <= z <= z1:
            return r
    return None


def wall_thickness(set_, room, side):
    """0.07 where another room is right behind the wall, else 0.20 (an outside wall)"""
    x0, z0, x1, z1 = ROOMS[set_][room]
    probe = {"n": [((x0 + x1) / 2, z0 - 0.14)], "s": [((x0 + x1) / 2, z1 + 0.14)],
             "w": [(x0 - 0.14, (z0 + z1) / 2)], "e": [(x1 + 0.14, (z0 + z1) / 2)]}[side]
    for (px, pz) in probe:
        r = room_at(set_, px, pz)
        if r and r != room and r in ROOMS[set_]:
            return T_IN
    if shared_span(set_, room, side):
        return T_IN
    return T_OUT


def shared_span(set_, room, side):
    """a wall whose middle is outside but which runs behind another room for a part: that part's along-wall range,
    else None (rosie_room south: the hallway covers x >= 0). wall_segments builds the rest thick, with siding."""
    x0, z0, x1, z1 = ROOMS[set_][room]
    ns = side in ("n", "s")
    off = {"n": z0 - 0.14, "s": z1 + 0.14, "w": x0 - 0.14, "e": x1 + 0.14}[side]
    lo, hi = (x0, x1) if ns else (z0, z1)
    at = lambda u: room_at(set_, u, off) if ns else room_at(set_, off, u)
    ok = lambda u: at(u) not in (None, room) and at(u) in ROOMS[set_]
    if ok((lo + hi) / 2):
        return None
    us = [lo + (hi - lo) * i / 200 for i in range(201)]
    got = [u for u in us if ok(u)]
    if len(got) < 20:                 # only a corner touches: an outside wall
        return None
    r = ROOMS[set_][at(got[len(got) // 2])]
    return (r[0], r[2]) if ns else (r[1], r[3])


def openings_for(room, side):
    return [o for o in OPENINGS if o["cut"].get(room) == side]


def wall_segments(set_, room, side):
    """the wall slab of (room, side) as boxes [x0,y0,z0,x1,y1,z1], with the openings cut out; plus its interior
    face plane: returns (boxes, info) with info = dict(axis, coord, inward normal, along range, thickness)."""
    x0, z0, x1, z1 = ROOMS[set_][room]
    h = CEIL.get(room, H)
    t = wall_thickness(set_, room, side)
    if side in ("n", "s"):
        zz = (z0 - t, z0) if side == "n" else (z1, z1 + t)
        lo, hi = x0 - t, x1 + t   # n/s slabs run past the corners
        mk = lambda a, b_, ya, yb: [a, ya, zz[0], b_, yb, zz[1]]
    else:
        xx = (x0 - t, x0) if side == "w" else (x1, x1 + t)
        lo, hi = z0, z1
        mk = lambda a, b_, ya, yb: [xx[0], ya, a, xx[1], yb, b_]
    ops = sorted(openings_for(room, side), key=lambda o: o["a"])
    boxes = []
    cur = lo
    for o in ops:
        a, b_ = o["a"], o["b"]
        if a > cur:
            boxes.append(mk(cur, a, 0.0, h))
        if o["y0"] > 0:
            boxes.append(mk(a, b_, 0.0, o["y0"]))
        if o["y1"] < h:
            boxes.append(mk(a, b_, o["y1"], h))
        cur = b_
    if cur < hi:
        boxes.append(mk(cur, hi, 0.0, h))
    sp = shared_span(set_, room, side)
    if sp and side in ("n", "s"):     # the part past the other room: an outside wall again
        cut = sp[0] - T_IN if sp[0] > x0 else sp[1] + T_IN
        out = []
        for b in boxes:
            for a_, c_ in ((b[0], min(b[3], cut)), (max(b[0], cut), b[3])):
                if c_ - a_ < 1e-4:
                    continue
                b2 = [a_, b[1], b[2], c_, b[4], b[5]]
                mid = (a_ + c_) / 2
                if not sp[0] - T_IN <= mid <= sp[1] + T_IN:
                    if side == "s":
                        b2[5] = z1 + T_OUT
                    else:
                        b2[2] = z0 - T_OUT
                    if a_ <= x0 - t + 1e-6:
                        b2[0] = x0 - T_OUT      # past the corner of the thick side wall
                out.append(b2)
        boxes = out
    info = dict(side=side, t=t, h=h)
    return boxes, info
