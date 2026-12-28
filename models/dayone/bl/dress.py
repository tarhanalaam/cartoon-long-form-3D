"""Detail dressing of the Day One sets on top of the layout blocks (Blender only). Every prop is a clue to the
backstory at the start of ep. 1 (bible.md "Dressing state"): Frank's bottles and the hole in the wall, unopened mail,
dirty dishes, a cold neglected house; Rosie's room is the one warm, cared-for room. Nothing reads as blood (no red
stains or drips). Builders work in three.js coordinates like world.py; every builder's meshes are tagged with its room
(the bake groups atlases by room).
"""

import math

import bpy
import numpy as np

from . import toon
from . import world as W
from .geometry import mesh_obj

INK = W.INK_R


def B(name, b, col, coll, ink=True, parent=None, origin=(0, 0, 0), lines=None, rough=0.9):
    ob = W.box_mesh(name, b, W.paint(col, lines, rough), coll, origin=origin, parent=parent)
    if ink:
        toon.ink_edges(ob, INK, attach=True)
    return ob


def CY(name, b, col, coll, ink=True, parent=None, origin=(0, 0, 0), n=24, rough=0.9):
    ob = W.cyl_mesh(name, b, W.paint(col, rough=rough), coll, origin=origin, parent=parent, n=n)
    if ink:
        toon.ink_hull(ob, W.HULL_T * 0.6)
    return ob


def lathe(name, prof, c, col, coll, n=24, ink=True, parent=None, origin=(0, 0, 0)):
    """surface of revolution about the vertical axis through c=(x, z); prof = [(r, y), ...] bottom -> top"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = []
    for r, y in prof:
        for t in a:
            V.append((c[0] + r * math.cos(t) - origin[0], y - origin[1], c[1] + r * math.sin(t) - origin[2]))
    F = []
    for j in range(len(prof) - 1):
        for i in range(n):
            a0 = j * n + i; a1 = j * n + (i + 1) % n
            F.append([a0, a0 + n, a1 + n, a1])   # outward normals (ink_hull needs them)
    F.append(list(range(n)))                       # bottom cap, facing down
    U = [(0.0, 0.0)] * sum(len(f) for f in F)
    ob = mesh_obj(name, V, F, [W.paint(col)], U, smooth=True, collection=coll, parent=parent)
    if ink:
        toon.ink_hull(ob, W.HULL_T * 0.5)
    return ob


def tube(name, pts, r, col, coll, parent=None, origin=(0, 0, 0), ink=False, sides=8):
    """a round tube along a polyline (handles, chains, faucet necks)"""
    P = np.asarray(pts, float) - np.asarray(origin, float)
    V, F = [], []
    for k, p in enumerate(P):
        d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]); d /= np.linalg.norm(d) + 1e-12
        up = np.array([0, 1, 0]) if abs(d[1]) < 0.9 else np.array([1, 0, 0])
        u = np.cross(d, up); u /= np.linalg.norm(u); v = np.cross(d, u)
        for s in range(sides):
            t = 2 * np.pi * s / sides
            V.append(p + r * (math.cos(t) * u + math.sin(t) * v))
    for k in range(len(P) - 1):
        for s in range(sides):
            a, b = k * sides + s, k * sides + (s + 1) % sides
            F.append([a, b, b + sides, a + sides])
    U = [(0.0, 0.0)] * (len(F) * 4)
    ob = mesh_obj(name, V, F, [W.paint(col, rough=0.4)], U, smooth=True, collection=coll, parent=parent)
    if ink:
        toon.ink_hull(ob, 0.002)
    return ob


def obj(name):
    return bpy.data.objects.get(name)


def drop(o, keep_self=False):
    """delete an object's whole subtree (its ink children too); keep_self keeps o and drops only its children"""
    if o is None:
        return
    for ch in list(o.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    if not keep_self:
        bpy.data.objects.remove(o, do_unlink=True)



def R(ob, center, rot):
    """place an object built with origin=center at center, rotated (degrees, three.js axes, XYZ)"""
    ob.location = center
    ob.rotation_euler = tuple(math.radians(a) for a in rot)
    return ob


def Bt(name, b, col, coll, rot, ink=True, lines=None):
    """a box rotated about its own centre"""
    c = ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)
    ob = W.box_mesh(name, b, W.paint(col, lines), coll, origin=c)
    R(ob, c, rot)
    if ink:
        toon.ink_edges(ob, INK, attach=True)
    return ob


def CYt(name, b, col, coll, rot, ink=True, n=20):
    """a cylinder rotated about its own centre (lying bottles, wheels, rolled papers)"""
    c = ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)
    ob = W.cyl_mesh(name, b, W.paint(col), coll, origin=c, n=n)
    R(ob, c, rot)
    if ink:
        toon.ink_hull(ob, W.HULL_T * 0.5)
    return ob


def bottle(name, x, y, z, col, c, h=0.28, r=0.035):
    return lathe(name, [(r, y), (r * 1.05, y + 0.02), (r * 1.05, y + h * 0.62), (r * 0.45, y + h * 0.82), (r * 0.36, y + h),
                        (r * 0.4, y + h + 0.012)], (x, z), col, c, n=14)


def bottle_lying(name, x, y, z, col, c, yaw=0, h=0.28, r=0.035):
    ob = lathe(name, [(r, -h / 2), (r, h * 0.12), (r * 0.45, h * 0.32), (r * 0.36, h / 2)], (0, 0), col, c, n=12)
    return R(ob, (x, y + r, z), (90, yaw, 0))


def can(name, x, y, z, col, c, crushed=False):
    if crushed:
        return Bt(name, [x - 0.04, y, z - 0.035, x + 0.04, y + 0.05, z + 0.035], col, c, (0, 30, 12), ink=False)
    return CY(name, [x - 0.033, y, z - 0.033, x + 0.033, y + 0.12, z + 0.033], col, c, ink=False, n=14)


def paper(name, b, col, c, rot=(0, 0, 0)):
    return Bt(name, b, col, c, rot, ink=False)


def drawing_wall_x(name, x, y, z, w, h, c, kind, face=+1, tilt=0):
    """a child's crayon drawing taped on a wall of constant x (face = +1: faces +x)"""
    d = 0.004 * face
    paper(name, [x, y, z - w / 2, x + d, y + h, z + w / 2], "#fbf7ee", c, (tilt, 0, 0))
    x2 = x + d * 1.4
    m = lambda nm, y0, y1, z0, z1, col: paper(f"{name}_{nm}", [min(x, x2), y + y0 * h, z + z0 * w, max(x, x2) + 0.0005 * face, y + y1 * h, z + z1 * w], col, c, (tilt, 0, 0))
    if kind == "house":
        m("wall", 0.15, 0.55, -0.25, 0.2, "#e8a030"); m("roof", 0.55, 0.72, -0.32, 0.27, "#c84a3a")
        m("door", 0.15, 0.36, -0.06, 0.04, "#5a3a8a"); m("sun", 0.72, 0.9, 0.28, 0.42, "#f6c830")
        m("grass", 0.06, 0.12, -0.45, 0.45, "#4aa040")
    elif kind == "family":
        for i, (zz, hh, col) in enumerate([(-0.3, 0.75, "#3a6ac8"), (0.0, 0.7, "#c84a8a"), (0.28, 0.45, "#e8a030")]):
            m(f"body{i}", 0.12, 0.12 + hh * 0.6, zz - 0.02, zz + 0.02, col)
            m(f"head{i}", 0.12 + hh * 0.6, 0.12 + hh * 0.75, zz - 0.06, zz + 0.06, col)
        m("heart", 0.82, 0.92, -0.05, 0.05, "#e84a6a")
    else:   # truck
        m("cab", 0.2, 0.5, 0.12, 0.38, "#f0b030"); m("bed", 0.2, 0.36, -0.38, 0.12, "#f0b030")
        m("w1", 0.08, 0.2, -0.3, -0.16, "#2a2a30"); m("w2", 0.08, 0.2, 0.18, 0.32, "#2a2a30")
        m("hook", 0.36, 0.62, -0.36, -0.32, "#5a5a62")
    for k, (zz, yy) in enumerate([(-0.5, 0.95), (0.5, 0.95)]):
        paper(f"{name}_tape{k}", [min(x, x2), y + yy * h, z + zz * w - 0.02, max(x, x2) + 0.001 * face, y + yy * h + 0.04, z + zz * w + 0.02], "#f0e8c8", c, (tilt, 0, 0))


def frame_x(name, x, y, z, w, h, c, inner, face=+1, tilt=0, cols=()):
    """a picture frame on a wall of constant x; cols = coloured blobs [(y0,y1,z0,z1,col)] in 0..1 of the picture"""
    d = 0.025 * face
    Bt(name, [min(x, x + d), y, z - w / 2, max(x, x + d), y + h, z + w / 2], "#3a2a20", c, (tilt, 0, 0))
    xi = x + d + 0.001 * face
    Bt(name + "_pic", [min(x + d, xi), y + 0.04, z - w / 2 + 0.04, max(x + d, xi), y + h - 0.04, z + w / 2 - 0.04], inner, c, (tilt, 0, 0), ink=False)
    xb = xi + 0.001 * face
    for k, (a, b2, za, zb, col) in enumerate(cols):
        yy0 = y + 0.04 + a * (h - 0.08); yy1 = y + 0.04 + b2 * (h - 0.08)
        z0 = z - w / 2 + 0.04 + za * (w - 0.08); z1 = z - w / 2 + 0.04 + zb * (w - 0.08)
        Bt(f"{name}_b{k}", [min(xi, xb), yy0, z0, max(xi, xb), yy1, z1], col, c, (tilt, 0, 0), ink=False)


# =================================================================== hallway
def hallway(c):
    """The hallway at the start of ep. 1: the hole punched in the wall (broken plaster, lath, dust on the floor), unopened
    mail by the door, Frank's boots and jacket next to Rosie's small coat, a picture missing from its nail, a crooked
    family photo, a curtain half off its rod at the dark end window, scuffs, peeling paper."""
    rng = np.random.default_rng(11)
    # ---- the hole: broken plaster rim, cracks, lath strips, plaster crumbs on the floor
    z0, z1, y0, y1, xf = -4.48, -4.14, 0.98, 1.3, 0.06
    for k in range(14):
        t = k / 14
        if t < 0.25:
            zz = z0 + (z1 - z0) * t / 0.25; yy = y1; b = [xf, yy - rng.uniform(0.0, 0.03), zz - 0.03, xf + 0.008, yy + rng.uniform(0.01, 0.035), zz + 0.03]
        elif t < 0.5:
            yy = y1 - (y1 - y0) * (t - 0.25) / 0.25; b = [xf, yy - 0.03, z1 - rng.uniform(0.0, 0.03), xf + 0.008, yy + 0.03, z1 + rng.uniform(0.01, 0.035)]
        elif t < 0.75:
            zz = z1 - (z1 - z0) * (t - 0.5) / 0.25; b = [xf, y0 - rng.uniform(0.01, 0.035), zz - 0.03, xf + 0.012, y0 + rng.uniform(0.0, 0.03), zz + 0.03]
        else:
            yy = y0 + (y1 - y0) * (t - 0.75) / 0.25; b = [xf, yy - 0.03, z0 - rng.uniform(0.01, 0.035), xf + 0.008, yy + 0.03, z0 + rng.uniform(0.0, 0.03)]
        cy_, cz_ = (b[1] + b[4]) / 2, (b[2] + b[5]) / 2
        b = [b[0], cy_ - (cy_ - b[1]) * 0.45, cz_ - (cz_ - b[2]) * 0.45, b[3], cy_ + (b[4] - cy_) * 0.45, cz_ + (b[5] - cz_) * 0.45]
        Bt(f"hole_rim_{k}", b, "#b4b2bc", c, (rng.uniform(-25, 25), 0, 0), ink=False)
    for k, (ang, ln, zc, yc) in enumerate([(30, 0.22, z1 + 0.02, y1), (-40, 0.18, z0 - 0.02, y1), (75, 0.15, z1 + 0.03, y0 + 0.05),
                                          (-70, 0.2, z0 - 0.02, y0), (5, 0.16, (z0 + z1) / 2, y1 + 0.03), (-100, 0.14, z1, y0 - 0.02)]):
        a = math.radians(ang)
        cz, cy = zc + math.cos(a) * ln / 2, yc + math.sin(a) * ln / 2
        Bt(f"hole_crack_{k}", [xf, cy - 0.003, cz - ln / 2, xf + 0.004, cy + 0.003, cz + ln / 2], "#3a3040", c, (-ang, 0, 0), ink=False)
    for k, yy in enumerate((1.02, 1.11, 1.2)):
        za = z0 - 0.02 if k != 1 else z0 + 0.12
        B(f"hole_lath_{k}", [-0.02, yy, za, -0.006, yy + 0.035, z1 + 0.02], "#8a6a48", c, ink=False)
    B("hole_kitchen_side", [-0.062, y0 - 0.01, z0 - 0.01, -0.042, y1 + 0.01, z1 + 0.01], "#9aa884", c, ink=False)
    for k in range(16):
        x = rng.uniform(0.08, 0.42); z = rng.uniform(z0 - 0.15, z1 + 0.15); s = rng.uniform(0.012, 0.04)
        Bt(f"hole_crumb_{k}", [x - s, 0.0, z - s, x + s, s * 0.6, z + s], "#e6e0d2", c, (0, rng.uniform(0, 90), 0), ink=False)
    paper("hole_dust", [0.065, 0.0, z0 - 0.2, 0.4, 0.002, z1 + 0.2], "#c0b4a2", c)
    # ---- skirting boards (gaps at the openings)
    for k, (a, b) in enumerate([(-8.94, -3.26), (-1.14, 0.54)]):
        B(f"hall_skirt_l{k}", [0.06, 0.0, a, 0.075, 0.1, b], "#4e3424", c, ink=False)
    for k, (a, b) in enumerate([(-8.94, -6.26), (-5.34, -4.26), (-3.34, 0.54)]):
        B(f"hall_skirt_r{k}", [1.725, 0.0, a, 1.74, 0.1, b], "#4e3424", c, ink=False)
    for k, (zc, yc, w) in enumerate([(-7.2, 0.25, 0.3), (-2.7, 0.18, 0.22), (-6.9, 0.4, 0.12), (-1.9, 0.3, 0.18)]):
        paper(f"hall_scuff_{k}", [1.735, yc, zc - w / 2, 1.7395, yc + 0.04, zc + w / 2], "#5a6478", c, (rng.uniform(-8, 8), 0, 0))
    Bt("hall_peel", [0.076, 1.85, -5.25, 0.09, 2.35, -5.05], "#a4b0c4", c, (0, 0, -9), ink=False)
    Bt("hall_peel_back", [0.061, 1.85, -5.25, 0.064, 2.35, -5.05], "#cbc2ae", c, (0, 0, 0), ink=False)
    # ---- the right wall: a crooked family photo, a tow-truck photo, a pale patch where a frame used to hang
    frame_x("hall_photo_family", 1.74, 1.35, -2.4, 0.42, 0.34, c, "#d8c8b0", face=-1, tilt=-7,
            cols=[(0.0, 0.55, 0.12, 0.3, "#3a5a8a"), (0.55, 0.75, 0.15, 0.27, "#e0b090"), (0.0, 0.5, 0.42, 0.58, "#2a8a8a"),
                  (0.5, 0.68, 0.44, 0.56, "#e0b090"), (0.0, 0.3, 0.7, 0.82, "#e8a030"), (0.3, 0.45, 0.71, 0.81, "#e0b090")])
    frame_x("hall_photo_truck", 1.74, 1.4, -7.6, 0.5, 0.36, c, "#a8c4dc", face=-1,
            cols=[(0.15, 0.5, 0.2, 0.75, "#e0a028"), (0.0, 0.15, 0.25, 0.35, "#26242a"), (0.0, 0.15, 0.62, 0.72, "#26242a"), (0.0, 0.1, 0.0, 1.0, "#6a6a70")])
    paper("hall_pale_patch", [1.736, 1.3, -8.55, 1.7395, 1.7, -8.2], "#93a2bb", c)
    B("hall_nail", [1.71, 1.66, -8.39, 1.74, 1.67, -8.36], "#8a8a90", c, ink=False)
    # ---- coats: Frank's jacket, Jen's coat, Rosie's small yellow raincoat on a low hook
    B("coat_frank", [1.52, 0.72, -1.32, 1.7, 1.62, -1.02], "#5a3e2a", c)
    B("coat_frank_collar", [1.5, 1.5, -1.34, 1.7, 1.64, -1.0], "#4a3220", c, ink=False)
    B("coat_jen", [1.55, 0.82, -0.96, 1.7, 1.62, -0.72], "#2f7f82", c)
    B("coat_jen_lanyard", [1.545, 1.1, -0.86, 1.55, 1.42, -0.83], "#3a6ac8", c, ink=False)
    B("coat_jen_badge", [1.54, 1.04, -0.9, 1.548, 1.12, -0.8], "#f4f4f0", c, ink=False)
    B("hook_rosie", [1.7, 1.2, -0.52, 1.74, 1.24, -0.46], "#4e3424", c, ink=False)
    B("coat_rosie", [1.6, 0.72, -0.6, 1.7, 1.2, -0.38], "#f6c830", c)
    # ---- shoes: Frank's muddy boots kicked off, Rosie's pink sneakers paired neatly
    Bt("boot_frank_l", [0.16, 0.0, 0.24, 0.27, 0.16, 0.5], "#3a2a1e", c, (0, 14, 0))
    Bt("boot_frank_r", [0.36, 0.0, 0.12, 0.47, 0.06, 0.38], "#3a2a1e", c, (0, -38, 0))
    paper("boot_mud", [0.12, 0.0, 0.0, 0.55, 0.0015, 0.52], "#5a4a38", c)
    for k, z in enumerate((-1.25, -1.15)):
        B(f"sneaker_rosie_{k}", [1.45, 0.0, z, 1.63, 0.06, z + 0.07], "#f48ab0", c, ink=False)
        B(f"sneaker_rosie_sole_{k}", [1.45, 0.0, z, 1.63, 0.015, z + 0.07], "#f4f4f0", c, ink=False)
    # ---- unopened mail spilled under the door; more on the console with a dead plant
    for k in range(9):
        x = rng.uniform(0.55, 1.25); z = rng.uniform(0.05, 0.45)
        col = ["#f4f0e8", "#e8e0d0", "#f4f0e8", "#f2d0c8", "#d8e4f0"][k % 5]
        paper(f"hall_mail_floor_{k}", [x - 0.11, 0.001 + 0.002 * k, z - 0.06, x + 0.11, 0.003 + 0.002 * k, z + 0.06], col, c, (0, rng.uniform(-60, 60), 0))
        if k % 3 == 0:
            paper(f"hall_mail_stripe_{k}", [x - 0.11, 0.0035 + 0.002 * k, z - 0.06, x - 0.07, 0.0036 + 0.002 * k, z + 0.06], "#c84a3a", c, (0, 0, 0))
    for k in range(5):
        paper(f"hall_mail_console_{k}", [0.12, 0.78 + 0.004 * k, 0.03 + 0.006 * k, 0.32, 0.783 + 0.004 * k, 0.16 + 0.006 * k],
              ["#f4f0e8", "#e8e0d0", "#f2d0c8", "#f4f0e8", "#d8e4f0"][k], c, (0, rng.uniform(-12, 12), 0))
    lathe("hall_plant_pot", [(0.04, 0.78), (0.055, 0.88), (0.058, 0.9)], (0.22, -0.62), "#a85a3a", c, n=14)
    for k in range(4):
        a = k * 1.6
        tube(f"hall_plant_stalk_{k}", [(0.22, 0.89, -0.62), (0.22 + 0.03 * math.cos(a), 0.99, -0.62 + 0.03 * math.sin(a)),
                                       (0.22 + 0.09 * math.cos(a), 0.94, -0.62 + 0.09 * math.sin(a))], 0.004, "#8a7a3a", c)
    B("hall_console_drawer", [0.375, 0.6, -0.6, 0.385, 0.72, 0.1], "#5e3e28", c, ink=False)
    B("hall_console_knob", [0.385, 0.65, -0.27, 0.4, 0.67, -0.23], "#c8ccd4", c, ink=False)
    B("hall_switch", [0.06, 1.2, 0.3, 0.072, 1.3, 0.37], "#f0ece4", c, ink=False)
    B("hall_thermostat", [1.735, 1.45, -4.6, 1.74, 1.58, -4.48], "#e8e4dc", c, ink=False)
    # ---- the bulb's broken fitting: a bare socket plate (the shade is gone)
    CY("hall_bulb_plate", [0.82, 2.58, -3.08, 0.98, 2.6, -2.92], "#d8d0c0", c, ink=False)
    # ---- runner: a rucked fold near the hole, a frayed end
    Bt("hall_runner_fold", [0.5, 0.0, -4.0, 1.3, 0.035, -3.85], "#6a3a48", c, (0, 4, 0), ink=False)
    for k in range(9):
        B(f"hall_runner_fringe_{k}", [0.48 + 0.1 * k, 0.0, -0.4, 0.5 + 0.1 * k, 0.006, -0.32], "#d8c8b0", c, ink=False)
    # ---- the dark end window: a curtain half off its rod, a box of junk and a laundry heap in the corner
    tube("hall_curtain_rod", [(0.4, 2.18, -8.88), (1.4, 1.98, -8.88)], 0.012, "#4e3424", c, ink=True)
    Bt("hall_curtain", [0.42, 1.0, -8.9, 0.7, 2.16, -8.85], "#8a6a8a", c, (0, 0, 4))
    Bt("hall_curtain_fallen", [0.9, 0.0, -8.9, 1.45, 0.08, -8.55], "#8a6a8a", c, (0, 8, 0), ink=False)
    B("hall_box", [1.25, 0.0, -8.92, 1.72, 0.38, -8.5], "#b08a5a", c)
    Bt("hall_box_flap", [1.25, 0.38, -8.92, 1.48, 0.39, -8.5], "#a07a4a", c, (0, 0, 30), ink=False)
    bottle("hall_box_bottle", 1.4, 0.38, -8.7, "#3f7a4a", c)
    B("hall_laundry", [0.08, 0.0, -8.9, 0.5, 0.22, -8.45], "#6a6a78", c, ink=False)
    B("hall_laundry_2", [0.15, 0.18, -8.8, 0.4, 0.3, -8.55], "#8a3a3a", c, ink=False)


# =================================================================== kitchen + living
def kitchen(c):
    """The kitchen/living room at the start of ep. 1: dishes piled in the sink and on the counter, takeout boxes, an
    overflowing bin with bottles, a pot of old food on the stove, Rosie's drawings on the fridge, Jen's folded scrubs
    and ER badge, a balled-up blanket and crushed cans at the couch, a broken blind, a stopped clock."""
    rng = np.random.default_rng(23)
    # ---- cabinet doors + handles (back counter, L-return), the stove front, the upper cabinet
    for k, (a, b) in enumerate([(-5.33, -4.92), (-4.9, -4.6), (-4.6, -4.3)]):
        B(f"k_cab_door_{k}", [a + 0.015, 0.1, -4.35, b - 0.015, 0.82, -4.335], "#4e6e5e", c)
        hx = b - 0.06 if k != 1 else a + 0.26
        tube(f"k_cab_handle_{k}", [(hx, 0.62, -4.335), (hx, 0.62, -4.315), (hx, 0.75, -4.315), (hx, 0.75, -4.335)], 0.006, "#c8ccd4", c)
    Bt("k_cab_door_ajar", [-5.34, 0.1, -3.25, -5.325, 0.82, -2.8], "#4e6e5e", c, (0, -18, 0))
    for k, (a, b) in enumerate([(-4.3, -3.85), (-3.8, -3.3)]):
        B(f"k_cabL_door_{k}", [-5.35, 0.1, a + 0.015, -5.335, 0.82, b - 0.015], "#4e6e5e", c)
        tube(f"k_cabL_handle_{k}", [(-5.335, 0.62, b - 0.06), (-5.315, 0.62, b - 0.06), (-5.315, 0.75, b - 0.06), (-5.335, 0.75, b - 0.06)], 0.006, "#c8ccd4", c)
    B("k_kick", [-5.33, 0.0, -4.35, -4.2, 0.1, -4.34], "#2a3a32", c, ink=False)
    B("k_upper_door", [-4.18, 1.48, -4.62, -3.7, 2.17, -4.605], "#4e6e5e", c)
    tube("k_upper_handle", [(-3.76, 1.52, -4.605), (-3.76, 1.52, -4.585), (-3.76, 1.64, -4.585), (-3.76, 1.64, -4.605)], 0.006, "#c8ccd4", c)
    B("k_oven_window", [-4.12, 0.25, -4.352, -3.78, 0.55, -4.345], "#1a1a20", c, ink=False)
    tube("k_oven_handle", [(-4.15, 0.66, -4.35), (-4.15, 0.66, -4.32), (-3.75, 0.66, -4.32), (-3.75, 0.66, -4.35)], 0.008, "#c8ccd4", c, ink=True)
    for k in range(4):
        x = -4.15 + 0.12 * k
        CYt(f"k_knob_{k}", [x - 0.018, 0.84, -4.36, x + 0.018, 0.88, -4.33], "#e8e8e8", c, (90, 0, 0), ink=False, n=12)
    for k, (x, z) in enumerate([(-4.08, -4.82), (-3.82, -4.82), (-4.08, -4.5), (-3.82, -4.5)]):
        CY(f"k_burner_{k}", [x - 0.08, 0.93, z - 0.08, x + 0.08, 0.94, z + 0.08], "#2a2a30", c, ink=False)
    # pot of old food on the stove (murky green-brown, never red), a greasy pan
    CY("k_pot", [-4.18, 0.94, -4.92, -3.96, 1.1, -4.7], "#6a6a74", c)
    CY("k_pot_food", [-4.16, 1.08, -4.9, -3.98, 1.095, -4.72], "#7a6a3a", c, ink=False)
    tube("k_pot_spoon", [(-4.07, 1.08, -4.81), (-4.02, 1.25, -4.78)], 0.007, "#c8ccd4", c)
    CY("k_pan", [-3.94, 0.94, -4.6, -3.72, 0.98, -4.38], "#3a3a42", c)
    tube("k_pan_handle", [(-3.83, 0.97, -4.39), (-3.83, 0.98, -4.2)], 0.01, "#2a2a30", c, ink=True)
    # ---- splashback tiles and the sink window (sill with a dead plant, a dish rag)
    tiles = [(1, 0.12, 0.006, 0.7), (0, 0.12, 0.006, 0.7)]
    for k, (a, b, y0, y1) in enumerate([(-5.97, -5.1, 0.92, 1.5), (-4.1, -4.2, 0.92, 1.45), (-5.1, -4.1, 0.92, 1.05)]):
        if b > a:
            B(f"k_splash_{k}", [a, y0, -4.94, b, y1, -4.93], "#e8e4d4", c, ink=False, lines=tiles)
    B("k_sill", [-5.12, 1.08, -4.96, -4.08, 1.11, -4.8], "#e8e0d0", c)
    lathe("k_plant_pot", [(0.05, 1.11), (0.065, 1.21), (0.07, 1.23)], (-4.3, -4.88), "#b8603a", c, n=14)
    for k in range(5):
        a = k * 1.25
        tube(f"k_plant_stalk_{k}", [(-4.3, 1.22, -4.88), (-4.3 + 0.03 * math.cos(a), 1.33, -4.88 + 0.03 * math.sin(a)),
                                    (-4.3 + 0.09 * math.cos(a), 1.27, -4.88 + 0.09 * math.sin(a))], 0.004, "#8a7a3a", c)
    Bt("k_rag", [-4.32, 0.86, -4.42, -4.1, 0.89, -4.33], "#b8b4a0", c, (0, 0, -40), ink=False)
    tube("k_faucet", [(-4.6, 0.925, -4.9), (-4.6, 1.1, -4.9), (-4.6, 1.14, -4.82), (-4.6, 1.08, -4.72)], 0.014, "#c8ccd4", c, ink=True)
    drop(obj("dishes_sink"))
    # ---- dishes: the sink is full, more piled to the left of it, takeout boxes, cans
    for k in range(6):
        CYt(f"k_sink_plate_{k}", [-4.82 + 0.03 * k, 0.94 + 0.018 * k, -4.78, -4.58 + 0.03 * k, 0.952 + 0.018 * k, -4.54],
            ["#e8e4f0", "#d8c8a8", "#e8e4f0", "#c8d8e8", "#e8e4f0", "#d8d0c0"][k], c, (0, 0, rng.uniform(-14, 14)), ink=k in (0, 5))
    for k, (x, z, col) in enumerate([(-4.45, -4.6, "#c87a5a"), (-4.4, -4.75, "#5a8ab8")]):
        lathe(f"k_sink_mug_{k}", [(0.04, 0.94), (0.042, 0.95), (0.044, 1.04)], (x, z), col, c, n=14)
    for k in range(7):
        CY(f"k_counter_plate_{k}", [-5.3 + 0.006 * k, 0.92 + 0.016 * k, -4.88, -5.06 + 0.006 * k, 0.934 + 0.016 * k, -4.64], "#e4e0d6", c, ink=k in (0, 6))
    lathe("k_counter_bowl", [(0.04, 1.04), (0.07, 1.08), (0.08, 1.1)], (-5.18, -4.76), "#c8d8e8", c, n=16)
    for k, (x, z, yaw) in enumerate([(-5.65, -4.75, 10), (-5.5, -4.55, -25)]):
        Bt(f"k_takeout_{k}", [x - 0.09, 0.92, z - 0.07, x + 0.09, 1.02, z + 0.07], "#f2ece0", c, (0, yaw, 0))
    B("k_pizza_counter", [-5.95, 0.92, -4.3, -5.55, 0.96, -3.9], "#c8a878", c)
    for k, (x, z) in enumerate([(-5.0, -4.42), (-4.95, -4.52)]):
        can(f"k_can_{k}", x, 0.92, z, "#b8c4cc", c)
    # ---- the overflowing bin by the back door: bags, bottles, a pizza box
    CY("k_bin", [-2.82, 0.0, -4.92, -2.42, 0.62, -4.52], "#7a7a82", c)
    for k in range(3):
        bottle(f"k_bin_bottle_{k}", -2.7 + 0.1 * k, 0.5, -4.74 + 0.05 * (k % 2), ["#3f7a4a", "#7a4a22", "#3f7a4a"][k], c)
    Bt("k_bin_pizza", [-2.86, 0.62, -4.9, -2.46, 0.66, -4.5], "#c8a878", c, (14, 20, 8))
    B("k_bin_bag", [-2.48, 0.0, -4.6, -2.2, 0.35, -4.3], "#2a2a32", c, ink=False)
    bottle_lying("k_floor_bottle", -2.4, 0.0, -4.15, "#7a4a22", c, yaw=40)
    # ---- the fridge: handles, magnets, Rosie's drawings taped low
    for k, (y0, y1) in enumerate([(0.55, 1.05), (1.3, 1.62)]):
        tube(f"k_fridge_handle_{k}", [(-2.95, y0, -4.28), (-2.95, y0, -4.24), (-2.95, y1, -4.24), (-2.95, y1, -4.28)], 0.012, "#b8bcc4", c, ink=True)
    for k, (x, y, col) in enumerate([(-3.5, 1.72, "#e84a6a"), (-3.0, 1.45, "#4a8ac8"), (-3.45, 1.1, "#f6c830")]):
        CYt(f"k_magnet_{k}", [x - 0.02, y - 0.02, -4.28, x + 0.02, y + 0.02, -4.265], col, c, (90, 0, 0), ink=False, n=12)
    for k, (x, kind, tilt) in enumerate([(-3.48, "house", 4), (-3.18, "family", -3)]):
        w, h = 0.24, 0.2
        paper(f"k_draw_{k}", [x - w / 2, 0.7, -4.278, x + w / 2, 0.7 + h, -4.274], "#fbf7ee", c, (0, 0, tilt))
        blobs = ([(0.15, 0.55, -0.25, 0.2, "#e8a030"), (0.55, 0.75, -0.3, 0.25, "#c84a3a"), (0.7, 0.9, 0.28, 0.42, "#f6c830"), (0.05, 0.12, -0.45, 0.45, "#4aa040")]
                 if kind == "house" else [(0.1, 0.6, -0.32, -0.26, "#3a6ac8"), (0.6, 0.75, -0.35, -0.23, "#3a6ac8"), (0.1, 0.55, -0.03, 0.03, "#c84a8a"),
                                          (0.55, 0.7, -0.06, 0.06, "#c84a8a"), (0.1, 0.38, 0.25, 0.31, "#e8a030"), (0.38, 0.5, 0.22, 0.34, "#e8a030")])
        for j, (a, b, za, zb, col) in enumerate(blobs):
            paper(f"k_draw_{k}_{j}", [x + za * w, 0.7 + a * h, -4.2738, x + zb * w, 0.7 + b * h, -4.2734], col, c, (0, 0, tilt))
    # ---- Jen's folded ER scrubs and badge on the L-counter corner
    B("k_scrubs", [-5.85, 0.92, -4.28, -5.48, 0.99, -3.98], "#2f8f92", c)
    B("k_scrubs_2", [-5.83, 0.99, -4.25, -5.5, 1.03, -4.0], "#3a9a9c", c, ink=False)
    paper("k_badge", [-5.62, 1.03, -4.15, -5.54, 1.034, -4.06], "#f4f4f0", c, (0, 12, 0))
    paper("k_badge_photo", [-5.6, 1.0345, -4.13, -5.575, 1.035, -4.1], "#3a6ac8", c, (0, 12, 0))
    # ---- the table: unopened bills, Rosie's cereal bowl and spoon, salt + pepper
    for k in range(4):
        paper(f"k_table_mail_{k}", [-4.78, 0.76 + 0.003 * k, -1.98 + 0.01 * k, -4.56, 0.762 + 0.003 * k, -1.84 + 0.01 * k],
              ["#f4f0e8", "#f2d0c8", "#e8e0d0", "#f4f0e8"][k], c, (0, rng.uniform(-15, 15), 0))
    lathe("k_rosie_bowl", [(0.035, 0.76), (0.06, 0.8), (0.065, 0.82)], (-3.72, -1.98), "#f6c830", c, n=16)
    tube("k_rosie_spoon", [(-3.74, 0.81, -1.98), (-3.62, 0.79, -1.88)], 0.005, "#c8ccd4", c)
    for k, (x, col) in enumerate([(-4.32, "#f4f4f0"), (-4.25, "#2a2a30")]):
        lathe(f"k_shaker_{k}", [(0.018, 0.76), (0.018, 0.82), (0.012, 0.84)], (x, -1.84), col, c, n=10, ink=False)
    # ---- living: balled-up blanket, a dented pillow, crushed cans, the remote, a pizza box, laundry
    Bt("k_blanket", [-2.4, 0.45, -0.3, -1.6, 0.62, 0.22], "#7a5a8a", c, (0, 8, 4))
    Bt("k_blanket_2", [-1.75, 0.45, -0.38, -1.3, 0.55, 0.0], "#7a5a8a", c, (0, -20, 0), ink=False)
    Bt("k_pillow", [-0.95, 0.45, -0.05, -0.62, 0.72, 0.25], "#c8a060", c, (0, 0, -22))
    B("k_ct_pizza", [-2.12, 0.42, -1.46, -1.75, 0.46, -1.1], "#c8a878", c)
    Bt("k_ct_pizza_lid", [-2.12, 0.46, -1.46, -1.75, 0.47, -1.1], "#d8b888", c, (0, 0, 35), ink=False)
    for k, (x, z, cr) in enumerate([(-1.3, -1.05, False), (-1.25, -1.35, True), (-1.62, -0.98, False)]):
        can(f"k_ct_can_{k}", x, 0.42, z, "#b8c4cc" if k != 1 else "#6a9a5a", c, crushed=cr)
    for k in range(6):
        can(f"k_floor_can_{k}", rng.uniform(-2.6, -0.8), 0.0, rng.uniform(-0.85, -0.5), ["#b8c4cc", "#6a9a5a"][k % 2], c, crushed=k % 3 != 0)
    Bt("k_remote", [-1.6, 0.42, -1.35, -1.42, 0.44, -1.3], "#2a2a30", c, (0, 25, 0), ink=False)
    B("k_laundry_basket", [-0.5, 0.0, -2.4, -0.1, 0.32, -1.9], "#d8d0c0", c)
    B("k_laundry", [-0.48, 0.3, -2.38, -0.12, 0.4, -1.92], "#7a8aa8", c, ink=False)
    # ---- TV: screen, bezel, a game console; an ashtray-free side table of mail
    B("k_tv_screen", [-0.92, 0.53, -4.751, -0.23, 0.92, -4.745], "#2a3040", c, ink=False)
    B("k_tv_shine", [-0.88, 0.8, -4.744, -0.7, 0.9, -4.743], "#4a5068", c, ink=False)
    B("k_tv_dvd", [-0.8, 0.3, -4.56, -0.4, 0.36, -4.54], "#1c1c24", c, ink=False)
    # ---- front windows: the broken blind behind the couch, a fallen curtain on the other one, a stopped clock
    for k in range(12):
        y = 0.95 + 0.095 * k
        if k in (5, 6):
            continue
        B(f"k_blind_{k}", [-2.68, y, 0.5, -0.82, y + 0.012, 0.53], "#e8e0cc", c, ink=False)
    Bt("k_blind_hanging", [-1.9, 1.32, 0.5, -1.0, 1.332, 0.53], "#e8e0cc", c, (0, 0, -24), ink=False)
    B("k_blind_rail", [-2.72, 2.08, 0.48, -0.78, 2.12, 0.54], "#d8d0bc", c)
    tube("k_curtain_rod", [(-5.3, 2.12, 0.5), (-4.1, 1.9, 0.5)], 0.012, "#4e3424", c, ink=True)
    Bt("k_curtain_l", [-5.32, 0.95, 0.47, -5.05, 2.1, 0.52], "#a86a4a", c, (0, 0, 3))
    Bt("k_curtain_fallen", [-4.8, 0.0, 0.1, -4.1, 0.08, 0.5], "#a86a4a", c, (0, -6, 0), ink=False)
    CYt("k_clock", [-5.94, 1.85, -0.75, -5.9, 2.15, -0.45], "#f4f0e8", c, (0, 0, 90), n=24)
    for k, (ang, ln) in enumerate([(90, 0.1), (200, 0.07)]):
        a = math.radians(ang)
        Bt(f"k_clock_hand_{k}", [-5.899, 2.0 + math.sin(a) * ln / 2 - 0.004, -0.6 + math.cos(a) * ln / 2 - ln / 2, -5.897,
                                  2.0 + math.sin(a) * ln / 2 + 0.004, -0.6 + math.cos(a) * ln / 2 + ln / 2], "#2a2a30", c, (-ang, 0, 0), ink=False)
    B("k_switch", [-0.072, 1.2, -1.1, -0.06, 1.3, -1.03], "#f0ece4", c, ink=False)
    B("k_socket", [-1.5, 0.3, -4.94, -1.42, 0.38, -4.93], "#f0ece4", c, ink=False)
    for k in range(3):   # skirting
        a, b = [(-5.94, -2.46), (-1.44, -0.06), (-5.33, -4.25)][k] if k < 2 else (0, 0)
        if b > a:
            B(f"k_skirt_front_{k}", [a, 0.0, 0.525, b, 0.1, 0.54], "#4e3424", c, ink=False)


# =================================================================== bathroom
def bathroom(c):
    """A small, worn bathroom: a mirror with a bulb over the basin (sc. 4), toothbrushes (one pink and small), towels,
    a half-drawn shower curtain, a rubber duck, a hamper with clothes spilling out."""
    tube("ba_faucet", [(3.88, 0.88, -3.02), (3.8, 0.98, -3.02), (3.74, 0.95, -3.02)], 0.012, "#c8ccd4", c, ink=True)
    lathe("ba_cup", [(0.03, 0.88), (0.034, 0.98)], (3.82, -3.24), "#8ac8e8", c, n=12)
    for k, (dx, col, top) in enumerate([(-0.01, "#3a6ac8", 1.08), (0.01, "#2f8f92", 1.08), (0.0, "#f48ab0", 1.03)]):
        tube(f"ba_toothbrush_{k}", [(3.82 + dx, 0.95, -3.24 + 0.01 * k), (3.82 + dx * 2, top, -3.24 + 0.012 * k)], 0.005, col, c)
    B("ba_soap", [3.56, 0.88, -2.86, 3.64, 0.905, -2.8], "#f4d8a0", c, ink=False)
    B("ba_brush", [3.58, 0.88, -3.18, 3.62, 0.9, -3.02], "#5a3a5a", c, ink=False)
    for k, (z0, z1) in enumerate([(-3.48, -3.04), (-3.0, -2.57)]):
        B(f"ba_vanity_door_{k}", [3.43, 0.08, z0, 3.44, 0.78, z1], "#dcdcd2", c)
        B(f"ba_vanity_knob_{k}", [3.42, 0.6, (z0 + z1) / 2 - 0.015, 3.43, 0.63, (z0 + z1) / 2 + 0.015], "#c8ccd4", c, ink=False)
    for k, b in enumerate([[3.88, 1.08, -3.42, 3.9, 1.12, -2.63], [3.88, 1.83, -3.42, 3.9, 1.87, -2.63],
                           [3.88, 1.08, -3.42, 3.9, 1.87, -3.38], [3.88, 1.08, -2.67, 3.9, 1.87, -2.63]]):
        B(f"ba_mirror_frame_{k}", b, "#c8ccd4", c, ink=False)
    # tub: faucet, ledge bottles, duck, curtain rod and a half-drawn curtain
    tube("ba_tub_faucet", [(3.94, 0.75, -4.2), (3.86, 0.75, -4.2), (3.84, 0.7, -4.2)], 0.014, "#c8ccd4", c, ink=True)
    for k, (z, col, h) in enumerate([(-4.48, "#e86aa8", 0.18), (-4.4, "#3a8ac8", 0.22), (-4.32, "#f4f0e8", 0.15)]):
        lathe(f"ba_shampoo_{k}", [(0.03, 0.55), (0.03, 0.55 + h), (0.012, 0.58 + h)], (3.87, z), col, c, n=12)
    lathe("ba_duck", [(0.035, 0.55), (0.045, 0.58), (0.04, 0.61), (0.022, 0.64), (0.026, 0.67), (0.0, 0.69)], (2.78, -3.9), "#f6c830", c, n=12)
    B("ba_duck_beak", [2.8, 0.655, -3.91, 2.83, 0.665, -3.89], "#e88a2a", c, ink=False)
    tube("ba_curtain_rod", [(2.66, 2.0, -3.88), (3.94, 2.0, -3.88)], 0.01, "#c8ccd4", c, ink=True)
    for k in range(5):
        B(f"ba_curtain_{k}", [2.68 + 0.08 * k, 0.6, -3.9 - 0.012 * (k % 2), 2.75 + 0.08 * k, 1.98, -3.86 - 0.012 * (k % 2)], "#9ac8e0" if k % 2 else "#aad4ea", c, ink=k in (0, 4))
    # toilet tank and lid, paper roll, towels on a rail, bath mat, hamper
    B("ba_tank", [1.98, 0.42, -2.48, 2.37, 0.8, -2.27], "#f0f0ea", c)
    B("ba_tank_lid", [1.96, 0.8, -2.5, 2.39, 0.83, -2.26], "#e8e8e2", c)
    B("ba_seat", [1.97, 0.42, -2.73, 2.38, 0.45, -2.35], "#e8e8e2", c)
    CYt("ba_paper", [1.87, 0.6, -3.0, 1.97, 0.7, -2.9], "#fbfbf6", c, (90, 0, 0), ink=False, n=14)
    tube("ba_towel_rail", [(3.3, 1.35, -2.26), (3.3, 1.35, -2.31), (3.88, 1.35, -2.31), (3.88, 1.35, -2.26)], 0.008, "#c8ccd4", c, ink=True)
    B("ba_towel_big", [3.34, 0.85, -2.33, 3.62, 1.37, -2.29], "#8a8a98", c)
    B("ba_towel_small", [3.64, 1.05, -2.33, 3.84, 1.37, -2.29], "#f48ab0", c)
    B("ba_mat", [2.75, 0.0, -3.82, 3.4, 0.01, -3.45], "#3a8a8a", c, ink=False)
    B("ba_hamper", [1.9, 0.0, -3.3, 2.25, 0.55, -2.95], "#b8a888", c)
    Bt("ba_hamper_shirt", [1.95, 0.5, -3.28, 2.3, 0.6, -3.0], "#5a5a6a", c, (0, 20, -12), ink=False)
    B("ba_floor_sock", [2.3, 0.0, -3.2, 2.42, 0.02, -3.12], "#f4f4f0", c, ink=False)
    B("ba_window_frost", [2.6, 1.3, -2.25, 3.2, 1.9, -2.23], "#d8e4ec", c, ink=False)


# =================================================================== Rosie's room
def rosie_room(c):
    """The one warm, cared-for room: plush toys, fairy lights, glow stars, drawings taped up, a little table with
    crayons, books on the toy shelf, small dresses in the closet, a growth chart, bunting over the window."""
    rng = np.random.default_rng(37)
    # ---- bed: teddy bear and bunny on the pillow, a folded quilt at the foot
    CY("r_bear_body", [2.2, 0.6, -8.72, 2.42, 0.82, -8.52], "#c8905a", c)
    CY("r_bear_head", [2.24, 0.82, -8.7, 2.38, 0.96, -8.56], "#c8905a", c)
    for k, dx in enumerate((-0.06, 0.06)):
        CY(f"r_bear_ear_{k}", [2.31 + dx - 0.03, 0.94, -8.66, 2.31 + dx + 0.03, 0.99, -8.6], "#a8703a", c, ink=False)
    B("r_bear_snout", [2.28, 0.86, -8.57, 2.34, 0.9, -8.54], "#e8c8a0", c, ink=False)
    CY("r_bunny_body", [2.5, 0.6, -8.74, 2.68, 0.78, -8.56], "#f4f0f4", c)
    CY("r_bunny_head", [2.53, 0.78, -8.72, 2.65, 0.9, -8.6], "#f4f0f4", c)
    for k, dx in enumerate((-0.03, 0.03)):
        B(f"r_bunny_ear_{k}", [2.585 + dx - 0.015, 0.89, -8.68, 2.585 + dx + 0.015, 1.02, -8.64], "#f8c8d8", c, ink=False)
    B("r_quilt", [1.95, 0.53, -7.75, 2.85, 0.6, -7.36], "#f6d26a", c, lines=[(0, 0.15, 0.03, 0.85), (1, 0.15, 0.03, 0.85)])
    # ---- fairy lights along the back wall, glow stars on the ceiling
    pts = [(1.9 + 0.1 * k, 2.32 - 0.05 * math.sin(math.pi * (k % 8) / 8), -8.92) for k in range(17)]
    tube("r_fairy_wire", pts, 0.003, "#4a6a3a", c)
    for k, (x, y, z) in enumerate(pts[::2]):
        W.box_mesh(f"nightlight_bead_{k}", [x - 0.012, y - 0.03, z - 0.012, x + 0.012, y - 0.005, z + 0.012],
                   W.glow_mat("rosie_nightlight", col=["#ffd080", "#ffb0c0", "#b0e0ff"][k % 3], k=5.0), c).visible_shadow = False
    for k in range(18):
        x = rng.uniform(2.0, 5.4); z = rng.uniform(-8.8, -4.8); s = rng.uniform(0.03, 0.05)
        Bt(f"r_star_{k}", [x - s, 2.598, z - s, x + s, 2.6, z + s], "#f6e9a0", c, (0, 45, 0), ink=False)
    # ---- drawings above the bed (hallway wall, faces +x) and beside the window
    drawing_wall_x("r_draw_a", 1.86, 1.15, -8.3, 0.34, 0.26, c, "house", tilt=3)
    drawing_wall_x("r_draw_b", 1.86, 1.25, -7.75, 0.3, 0.24, c, "family", tilt=-4)
    drawing_wall_x("r_draw_c", 1.86, 1.05, -7.25, 0.32, 0.24, c, "truck", tilt=2)
    # ---- window: yellow curtains with tie-backs, a living plant, bunting
    for k, (a, b) in enumerate([(3.4, 3.62), (4.58, 4.8)]):
        B(f"r_curtain_{k}", [a, 0.9, -8.93, b, 2.2, -8.88], "#f6e08a", c)
        B(f"r_tieback_{k}", [a - 0.01, 1.2, -8.94, b + 0.01, 1.25, -8.87], "#f48ab0", c, ink=False)
    tube("r_curtain_rod", [(3.35, 2.22, -8.9), (4.85, 2.22, -8.9)], 0.01, "#f4f0ea", c, ink=True)
    B("r_sill", [3.55, 0.92, -8.95, 4.65, 0.95, -8.8], "#f4f0ea", c)
    lathe("r_plant_pot", [(0.04, 0.95), (0.055, 1.05), (0.058, 1.07)], (4.4, -8.87), "#f0a0a0", c, n=14)
    for k in range(6):
        a = k * 1.05
        CY(f"r_plant_leaf_{k}", [4.4 + 0.04 * math.cos(a) - 0.035, 1.06 + 0.02 * k, -8.87 + 0.04 * math.sin(a) - 0.035,
                                 4.4 + 0.04 * math.cos(a) + 0.035, 1.08 + 0.02 * k, -8.87 + 0.04 * math.sin(a) + 0.035], "#4aa040", c, ink=False, n=10)
    for k in range(9):
        x = 3.45 + 0.17 * k; y = 2.12 - 0.08 * math.sin(math.pi * k / 8)
        Bt(f"r_bunting_{k}", [x - 0.045, y - 0.045, -8.9, x + 0.045, y + 0.045, -8.89], ["#f48ab0", "#f6c830", "#8ac8e8", "#a0d890"][k % 4], c, (0, 0, 45), ink=False)
    # ---- toy shelf: books, blocks, a crayon jar, a doll
    x = 2.24
    for k in range(10):
        w = rng.uniform(0.03, 0.06); h = rng.uniform(0.18, 0.26)
        B(f"r_book_{k}", [x, 0.47, -4.94, x + w, 0.47 + h, -4.75], ["#e84a6a", "#3a6ac8", "#f6c830", "#4aa040", "#a06ac8"][k % 5], c, ink=False)
        x += w + 0.004
    B("r_shelf_mid", [2.2, 0.45, -4.95, 3.6, 0.47, -4.66], "#f0c8a0", c)
    for k, (xx, yy, col) in enumerate([(2.95, 0.47, "#e84a6a"), (3.06, 0.47, "#3a6ac8"), (3.0, 0.56, "#f6c830"), (3.2, 0.47, "#4aa040")]):
        B(f"r_block_{k}", [xx, yy, -4.86, xx + 0.09, yy + 0.09, -4.77], col, c, ink=False)
    lathe("r_crayon_jar", [(0.04, 0.9), (0.042, 1.0)], (2.4, -4.8), "#d8e8f0", c, n=12)
    for k in range(6):
        a = k * 1.05
        tube(f"r_crayon_{k}", [(2.4 + 0.015 * math.cos(a), 0.95, -4.8 + 0.015 * math.sin(a)), (2.4 + 0.03 * math.cos(a), 1.06, -4.8 + 0.03 * math.sin(a))],
             0.006, ["#e84a6a", "#3a6ac8", "#f6c830", "#4aa040", "#a06ac8", "#e88a2a"][k], c)
    CY("r_doll_body", [3.3, 0.9, -4.85, 3.4, 1.06, -4.75], "#a06ac8", c)
    CY("r_doll_head", [3.31, 1.06, -4.84, 3.39, 1.14, -4.76], "#e8c8a0", c)
    B("r_doll_hair", [3.3, 1.11, -4.85, 3.4, 1.16, -4.75], "#c8603a", c, ink=False)
    # ---- the little table at Rosie's chair: paper, crayons
    CY("r_table_top", [4.0, 0.48, -6.05, 4.6, 0.52, -5.45], "#f8c8d8", c)
    CY("r_table_leg", [4.27, 0.0, -5.78, 4.33, 0.48, -5.72], "#f4f0ea", c, ink=False)
    paper("r_table_paper", [4.15, 0.52, -5.9, 4.4, 0.523, -5.6], "#fbf7ee", c, (0, 10, 0))
    paper("r_table_paper_draw", [4.2, 0.5232, -5.85, 4.34, 0.5235, -5.7], "#f0b030", c, (0, 10, 0))
    for k in range(4):
        Bt(f"r_table_crayon_{k}", [4.45, 0.52, -5.8 + 0.03 * k, 4.53, 0.532, -5.79 + 0.03 * k], ["#e84a6a", "#3a6ac8", "#f6c830", "#4aa040"][k], c, (0, 15 * k, 0), ink=False)
    # ---- backpack, slippers, growth chart, closet dresses and boxes
    B("r_backpack", [3.55, 0.0, -8.9, 3.85, 0.38, -8.72], "#8ac8e8", c)
    B("r_backpack_pocket", [3.6, 0.06, -8.72, 3.8, 0.2, -8.68], "#f48ab0", c, ink=False)
    for k, x in enumerate((2.95, 3.05)):
        B(f"r_slipper_{k}", [x, 0.0, -7.25, x + 0.07, 0.04, -7.08], "#f8c8d8", c, ink=False)
    B("r_growth_chart", [5.535, 0.3, -5.3, 5.54, 1.5, -5.15], "#f4f0e0", c, ink=False)
    for k, y in enumerate((0.75, 0.86, 0.95, 1.02)):
        B(f"r_growth_mark_{k}", [5.533, y, -5.3, 5.535, y + 0.008, -5.2], "#3a6ac8", c, ink=False)
    for k in range(5):
        z = -7.45 + 0.17 * k
        B(f"r_dress_{k}", [5.22, 0.95, z, 5.42, 1.5, z + 0.12], ["#f48ab0", "#8ac8e8", "#f6c830", "#a0d890", "#f8c8d8"][k], c, ink=False)
    for k, (z0, z1, col) in enumerate([(-7.5, -7.15, "#f0d8b0"), (-7.1, -6.7, "#c8e0f0")]):
        B(f"r_closet_box_{k}", [5.1, 1.63, z0, 5.5, 1.9, z1], col, c)


# =================================================================== garage
def garage(c):
    """Frank's dusty garage: the tow truck under a draped tarp, a pegboard with one outline empty, empty bottles on the
    bench, Frank's HALE AUTO coveralls on a hook, a stack of tyres, oil stains, a creeper, a broom."""
    rng = np.random.default_rng(41)
    # ---- the tarp: a draped heightfield over the truck (replaces the layout box, keeps the dyn parent)
    tp = obj("dyn_tarp")
    if tp:
        drop(obj("dyn_tarp_mesh"))
        o = tuple(tp.location)
        TX0, TX1 = -11.3, -9.1
        TC = (TX0 + TX1) / 2
        parts = [(TX0, TX1, -6.6, -3.3, 0.98), (TX0, TX1, -3.2, -1.9, 2.27), (TX0, TX1, -1.9, -0.85, 1.27), (TX0, TX1, -0.85, -0.7, 0.7),
                 (TC - 0.15, TC + 0.15, -6.25, -5.55, 2.44), (TC - 0.1, TC + 0.1, -6.3, -4.0, 2.33)]
        nx, nz = 40, 80
        X = np.linspace(TX0 - 0.42, TX1 + 0.42, nx); Z = np.linspace(-6.8, -0.5, nz)
        V = []
        for x in X:
            for z in Z:
                y = 0.02
                for (a, b, za, zb, h) in parts:
                    dx = max(a - x, 0, x - b); dz = max(za - z, 0, z - zb)
                    d = math.hypot(dx, dz)
                    y = max(y, h - 6.0 * d - 12.0 * d * d)
                y += 0.018 * math.sin(7.3 * x + 3.1 * z) * math.sin(5.1 * z) + 0.01 * math.sin(13 * z + 2 * x)
                V.append((x - o[0], max(y, 0.01) - o[1], z - o[2]))
        F = [[i * nz + j, i * nz + j + 1, (i + 1) * nz + j + 1, (i + 1) * nz + j] for i in range(nx - 1) for j in range(nz - 1)]
        U = []
        for f in F:
            for k in f:
                U.append((V[k][0], V[k][2]))
        ob = mesh_obj("dyn_tarp_drape", V, F, [W.paint("#4e5c46", [(0, 0.9, 0.02, 0.88), (1, 0.9, 0.02, 0.88)])], U, smooth=True, collection=c, parent=tp)
        toon.ink_hull(ob, W.HULL_T * 0.6)
        for k in range(7):   # dust on the top
            x = rng.uniform(TX0 + 0.2, TX1 - 0.2); z = rng.uniform(-6.0, -2.2)
            top = 2.29 if -3.2 < z < -1.9 else 1.0
            d = Bt(f"tarp_dust_{k}", [x - 0.25, top, z - 0.2, x + 0.25, top + 0.006, z + 0.2], "#8a9478", c, (0, rng.uniform(0, 90), 0), ink=False)
            d.parent = tp; d.location = (d.location[0] - o[0], d.location[1] - o[1], d.location[2] - o[2])
        for k, z in enumerate((-5.0, -2.6)):   # ropes
            top = 2.3 if k else 1.01
            r = tube(f"tarp_rope_{k}", [(TX0 - 0.43, 0.05, z), (TX0 - 0.1, top - 0.1, z), (TX1 + 0.1, top - 0.1, z), (TX1 + 0.43, 0.05, z)], 0.012, "#c8b080", c)
            r.parent = tp; r.location = (-o[0], -o[1], -o[2])
    # ---- pegboard: tools and outlines, one outline empty (Rosie has the purple wrench)
    tools = [(-8.75, 1.3, 0.03, 0.42, "#c8ccd4", "#2a2a30"), (-8.6, 1.35, 0.025, 0.34, "#c8ccd4", "#2a2a30"), (-8.48, 1.4, 0.022, 0.28, "#c8ccd4", "#2a2a30"),
             (-8.2, 1.25, 0.06, 0.35, "#5a3a28", "#2a2a30"), (-7.95, 1.3, 0.02, 0.3, "#e8a030", "#2a2a30"), (-7.82, 1.3, 0.02, 0.3, "#3a6ac8", "#2a2a30"),
             (-7.55, 1.3, 0.035, 0.3, None, "#2a2a30"), (-7.2, 1.2, 0.18, 0.45, "#9aa0a8", "#2a2a30"), (-6.75, 1.3, 0.05, 0.38, "#c84a3a", "#2a2a30")]
    for k, (x, y, w, h, col, ln) in enumerate(tools):
        paper(f"peg_outline_{k}", [x - w / 2 - 0.012, y - 0.012, -7.2995, x + w / 2 + 0.012, y + h + 0.012, -7.299], ln, c)
        if col:
            B(f"peg_tool_{k}", [x - w / 2, y, -7.299, x + w / 2, y + h, -7.28], col, c, ink=False)
    B("peg_hook_row", [-8.9, 1.88, -7.3, -6.3, 1.9, -7.27], "#8a8a90", c, ink=False)
    for k in range(4):
        CYt(f"peg_tape_{k}", [-8.6 + 0.25 * k, 1.68, -7.3, -8.48 + 0.25 * k, 1.8, -7.25], ["#c8ccd4", "#e8c830", "#2a2a30", "#3a6ac8"][k], c, (90, 0, 0), ink=False, n=14)
    # ---- the bench: a vice, a coffee can of screws, a rag, an old radio, empty bottles, a dusty framed photo
    B("bench_vise", [-6.6, 0.92, -6.95, -6.3, 1.08, -6.75], "#3a5a8a", c)
    B("bench_vise_jaw", [-6.62, 1.08, -6.9, -6.28, 1.12, -6.8], "#5a5a62", c, ink=False)
    lathe("bench_can", [(0.06, 0.92), (0.06, 1.06)], (-7.9, -6.95), "#8a8a90", c, n=14)
    B("bench_rag", [-7.2, 0.92, -6.8, -6.95, 0.94, -6.65], "#6a6a5a", c, ink=False)
    B("bench_radio", [-8.1, 0.92, -7.25, -7.75, 1.12, -7.1], "#7a5a3a", c)
    CYt("bench_radio_dial", [-7.84, 1.0, -7.1, -7.78, 1.06, -7.09], "#e8e0d0", c, (90, 0, 0), ink=False, n=12)
    for k, (x, z) in enumerate([(-6.9, -7.15), (-6.78, -7.2)]):
        bottle(f"bench_bottle_{k}", x, 0.92, z, "#3f7a4a", c)
    bottle_lying("bench_bottle_lying", -7.6, 0.92, -6.72, "#7a4a22", c, yaw=70)
    Bt("bench_photo", [-8.0, 0.92, -7.28, -7.82, 1.15, -7.24], "#3a2a20", c, (-12, 0, 0))
    Bt("bench_photo_pic", [-7.98, 0.95, -7.24, -7.84, 1.12, -7.235], "#e0a028", c, (-12, 0, 0), ink=False)
    paper("bench_dust", [-9.0, 0.921, -7.3, -6.2, 0.922, -6.6], "#a8a090", c)
    # ---- left-wall shelf: paint cans, oil quarts, boxes, coiled rope
    for k, y in enumerate((0.45, 0.95, 1.45, 1.95)):
        B(f"shelf_board_{k}", [-12.14, y - 0.03, -6.0, -11.8, y, -3.6], "#6a6a70", c, ink=False)
    for k in range(6):
        lathe(f"shelf_paint_{k}", [(0.08, 0.45), (0.08, 0.62)], (-11.97, -5.8 + 0.2 * k), ["#c8c0b0", "#8ab0c8", "#c8c0b0", "#5a7a5a", "#e8e0d0", "#a8a8b0"][k], c, n=14)
    for k in range(8):
        B(f"shelf_oil_{k}", [-12.08, 0.95, -5.9 + 0.12 * k, -11.98, 1.18, -5.82 + 0.12 * k], "#e8b830" if k % 3 else "#3a6ac8", c, ink=False)
    for k, (z0, z1, col) in enumerate([(-5.95, -5.2, "#b08a5a"), (-5.1, -4.4, "#a07a4a"), (-4.3, -3.65, "#b89a6a")]):
        B(f"shelf_box_{k}", [-12.12, 1.45, z0, -11.82, 1.75, z1], col, c)
    CYt("shelf_rope", [-12.1, 1.95, -4.6, -11.85, 2.02, -4.1], "#c8b080", c, (0, 0, 0), n=16)
    # ---- floor: tyre stack, jerry can, creeper, oil stains, broom, rolling tool chest, coveralls on a hook
    for k in range(3):
        CY(f"tyre_{k}", [-6.85, 0.24 * k, -5.85, -6.2, 0.24 * k + 0.23, -5.2], "#26242a", c)
        CY(f"tyre_rim_{k}", [-6.68, 0.24 * k + 0.231, -5.68, -6.37, 0.24 * k + 0.232, -5.37], "#5a5a62", c, ink=False)
    B("jerry_can", [-6.5, 0.0, -6.5, -6.2, 0.42, -6.3], "#4a7a3a", c)
    B("creeper", [-8.65, 0.06, -3.0, -8.2, 0.1, -2.1], "#3a5a8a", c)
    for k, (x, z) in enumerate([(-8.6, -2.95), (-8.25, -2.95), (-8.6, -2.15), (-8.25, -2.15)]):
        CY(f"creeper_wheel_{k}", [x - 0.025, 0.0, z - 0.025, x + 0.025, 0.06, z + 0.025], "#2a2a30", c, ink=False, n=10)
    for k, (x, z, r) in enumerate([(-8.0, -1.4, 0.35), (-7.0, -3.5, 0.22), (-10.3, 0.0, 0.45), (-7.6, -5.6, 0.18)]):
        CY(f"oil_stain_{k}", [x - r, 0.0005, z - r * 0.7, x + r, 0.0015, z + r * 0.7], "#5e5c56", c, ink=False)
    tube("broom_handle", [(-6.12, 0.15, -7.0), (-6.1, 1.45, -7.25)], 0.014, "#a87b52", c, ink=True)
    Bt("broom_head", [-6.25, 0.0, -7.05, -6.0, 0.18, -6.9], "#c8a050", c, (0, 0, 10))
    B("tool_chest", [-6.6, 0.0, -3.9, -6.12, 1.0, -3.3], "#2a4a7a", c)
    for k in range(5):
        B(f"tool_chest_drawer_{k}", [-6.61, 0.15 + 0.17 * k, -3.86, -6.6, 0.28 + 0.17 * k, -3.34], "#3a5a8a", c, ink=False)
        B(f"tool_chest_pull_{k}", [-6.62, 0.25 + 0.17 * k, -3.7, -6.61, 0.27 + 0.17 * k, -3.5], "#c8ccd4", c, ink=False)
    B("coverall_hook", [-6.1, 1.7, -4.95, -6.06, 1.74, -4.85], "#4e3424", c, ink=False)
    B("coveralls", [-6.2, 0.55, -5.15, -6.07, 1.72, -4.65], "#2a3a6a", c)
    B("coveralls_patch", [-6.205, 1.42, -5.05, -6.2, 1.5, -4.9], "#f4f4f0", c, ink=False)
    B("coveralls_patch_red", [-6.206, 1.44, -5.03, -6.205, 1.48, -4.98], "#c84a3a", c, ink=False)
    # the face-down sign: a dusty back with two battens
    sf = obj("dyn_sign_floor")
    if sf:
        o = tuple(sf.location)
        for k, dx in enumerate((-0.7, 0.7)):
            B(f"sign_floor_batten_{k}", [-7.6 + dx - 0.04, 0.06, -4.6, -7.6 + dx + 0.04, 0.09, -4.2], "#6a5a48", c, parent=sf, origin=o, ink=False)
        B("sign_floor_dust", [-8.6, 0.0605, -4.55, -6.6, 0.0615, -4.25], "#5a5e7a", c, parent=sf, origin=o, ink=False)
    B("g_switch", [-6.075, 1.2, -1.2, -6.06, 1.3, -1.13], "#f0ece4", c, ink=False)


def car_details(nm, body, cab, nose, c, parent=None):
    """headlights, grille, bumpers, tail lights, plates, windows, a door line and mirrors on a box car.
    body/cab = layout boxes; nose = "-z" (front at body z0) or "+x" (front at body x1)"""
    x0, y0, z0, x1, y1, z1 = body
    yb = y0 - 0.3
    if nose == "-z":
        L, Wd, vc = z1 - z0, x1 - x0, (x0 + x1) / 2
        mp = lambda u, v: (vc + v, z0 + u)
        cu0, cu1, cw = cab[2] - z0, cab[5] - z0, (cab[3] - cab[0]) / 2
    else:
        L, Wd, vc = x1 - x0, z1 - z0, (z0 + z1) / 2
        mp = lambda u, v: (x1 - u, vc + v)
        cu0, cu1, cw = x1 - cab[3], x1 - cab[0], (cab[5] - cab[2]) / 2
    cy0, cy1 = cab[1], cab[4]
    o = tuple(parent.location) if parent is not None else (0, 0, 0)

    def bx(name, u0, u1, v0, v1, ya, yb_, col, ink=False):
        (ax, az), (bx_, bz) = mp(u0, v0), mp(u1, v1)
        B(f"{nm}_{name}", [min(ax, bx_), ya, min(az, bz), max(ax, bx_), yb_, max(az, bz)], col, c, ink=ink, parent=parent, origin=o)

    hw = Wd / 2
    for s_, k in ((1, "r"), (-1, "l")):
        bx(f"headlight_{k}", -0.012, 0.01, s_ * (hw - 0.12), s_ * (hw - 0.42), yb + 0.62, yb + 0.76, "#f6f0c8")
        bx(f"taillight_{k}", L - 0.01, L + 0.012, s_ * (hw - 0.1), s_ * (hw - 0.36), yb + 0.66, yb + 0.8, "#c8603a")
        bx(f"window_side_{k}", cu0 + 0.12, cu1 - 0.12, s_ * (cw - 0.02), s_ * (cw + 0.006), cy0 + 0.06, cy1 - 0.06, "#2a3550")
        bx(f"doorline_{k}", (cu0 + cu1) / 2 - 0.006, (cu0 + cu1) / 2 + 0.006, s_ * (hw - 0.01), s_ * (hw + 0.004), yb + 0.36, y1 - 0.04, "#2a2a30")
        bx(f"mirror_{k}", cu0 + 0.02, cu0 + 0.12, s_ * hw, s_ * (hw + 0.12), cy0 + 0.02, cy0 + 0.12, "#2a2a30", ink=True)
        bx(f"arch_f_{k}", 0.5, 1.2, s_ * (hw - 0.01), s_ * (hw + 0.006), yb + 0.3, yb + 0.68, "#1c1c22")
        bx(f"arch_r_{k}", L - 1.2, L - 0.5, s_ * (hw - 0.01), s_ * (hw + 0.006), yb + 0.3, yb + 0.68, "#1c1c22")
    bx("grille", -0.01, 0.006, -0.32, 0.32, yb + 0.46, yb + 0.62, "#2a2a30")
    bx("bumper_f", -0.07, 0.12, -hw - 0.02, hw + 0.02, yb + 0.26, yb + 0.44, "#3a3a40", ink=True)
    bx("bumper_r", L - 0.12, L + 0.07, -hw - 0.02, hw + 0.02, yb + 0.26, yb + 0.44, "#3a3a40", ink=True)
    bx("plate_f", -0.08, -0.07, -0.16, 0.16, yb + 0.3, yb + 0.4, "#f4f0e8")
    bx("plate_r", L + 0.07, L + 0.08, -0.16, 0.16, yb + 0.3, yb + 0.4, "#f4f0e8")
    bx("windshield", cu0 - 0.006, cu0 + 0.02, -(cw - 0.08), cw - 0.08, cy0 + 0.05, cy1 - 0.05, "#2a3550")
    bx("window_rear", cu1 - 0.02, cu1 + 0.006, -(cw - 0.08), cw - 0.08, cy0 + 0.06, cy1 - 0.06, "#2a3550")


# =================================================================== driveway + facade
def driveway(c):
    """Outside: a pitched roof, shutters (one hanging), a sagging gutter, the recycling bin full of bottles, bagged
    newspapers on the path, an overgrown lawn, Rosie's bike and chalk hopscotch, lit windows across the street at night."""
    rng = np.random.default_rng(53)
    # ---- roofs: pitched over kitchen + hallway, flat over the bathroom / Rosie wing and the garage
    ang = 24
    run = 3.0 / math.cos(math.radians(ang))
    for k, (zc, sgn) in enumerate([(-0.75, 1), (-3.65, -1)]):
        b = [-6.35, 3.25 - 0.06, zc - run / 2, 2.05, 3.25 + 0.06, zc + run / 2]
        Bt(f"roof_main_{k}", b, "#4a3f4a", c, (ang * sgn, 0, 0))
    B("roof_ridge", [-6.35, 3.86, -2.3, 2.05, 3.92, -2.1], "#3a2f3a", c)
    B("roof_wing", [1.75, 2.7, -9.25, 5.85, 2.86, -2.0], "#4a3f4a", c)
    B("roof_garage", [-12.3, 3.4, -7.5, -5.95, 3.5, 0.5], "#4a4a52", c)
    # gutter along the front eave with a broken, hanging end
    tube("gutter_front", [(-6.3, 2.62, 0.95), (-1.0, 2.62, 0.95)], 0.05, "#d8d0c0", c, ink=True)
    tube("gutter_broken", [(-1.0, 2.62, 0.95), (0.4, 2.0, 0.98)], 0.05, "#d8d0c0", c, ink=True)
    tube("downpipe", [(-5.9, 2.6, 0.72), (-5.9, 0.0, 0.72)], 0.035, "#d8d0c0", c, ink=True)
    # ---- shutters on the kitchen front windows (one hanging), a window box of dead flowers, the porch
    for k, (a, b, rot) in enumerate([(-5.55, -5.25, 0), (-4.15, -3.85, 0), (-3.05, -2.75, 0), (-0.75, -0.45, -14)]):
        y0, y1 = (1.0, 2.0) if k < 2 else (0.85, 2.1)
        Bt(f"shutter_{k}", [a, y0, 0.66, b, y1, 0.7], "#3a4a6a", c, (0, 0, rot), lines=[(1, 0.1, 0.012, 0.75)])
    B("window_box", [-2.75, 0.68, 0.66, -0.75, 0.84, 0.86], "#8a6a4a", c)
    for k in range(10):
        x = -2.65 + 0.2 * k
        tube(f"window_box_dead_{k}", [(x, 0.83, 0.76), (x + 0.03, 0.95, 0.77), (x + 0.08, 0.9, 0.8)], 0.005, "#8a7a3a", c)
    B("doormat", [0.5, -0.015, 0.66, 1.3, -0.005, 1.15], "#6a5a4a", c, ink=False)
    B("door_frame_out", [0.37, 0.0, 0.66, 1.43, 2.2, 0.68], "#e8e0d0", c, ink=False)
    for k in range(3):
        CYt(f"newspaper_{k}", [0.62 + 0.18 * k, -0.02, 1.4 + 0.25 * k, 0.72 + 0.18 * k, 0.07, 1.7 + 0.25 * k], ["#d8e0e8", "#e8e0c8", "#d8e0e8"][k], c, (90, 0, 30 * k - 20), n=12)
    # ---- the cars: Jen's (nose to the house) and Gloria's (at the curb, nose +x, moves with dyn_gloria_car)
    car_details("jen_car", [-14.6, 0.3, 2.0, -12.8, 0.95, 6.4], [-14.5, 0.95, 3.4, -12.9, 1.5, 5.4], "-z", c)
    gc = obj("dyn_gloria_car")
    if gc:
        car_details("gloria_car", [-11.5, 0.14, 9.85, -7.3, 0.8, 11.55], [-10.7, 0.8, 9.95, -8.6, 1.32, 11.45], "+x", c, parent=gc)
    # ---- the recycling bin by the kitchen corner: lid propped open by bottles
    B("recycle_bin", [-5.85, -0.02, 0.8, -5.25, 0.95, 1.4], "#2a5a8a", c)
    Bt("recycle_lid", [-5.88, 0.95, 0.75, -5.22, 0.99, 1.45], "#2a5a8a", c, (-35, 0, 0))
    for k in range(6):
        bottle(f"recycle_bottle_{k}", -5.75 + 0.1 * (k % 4), 0.72 + 0.04 * (k // 4), 1.0 + 0.15 * (k % 2), ["#3f7a4a", "#7a4a22"][k % 2], c)
    bottle_lying("recycle_bottle_ground", -5.1, -0.02, 1.6, "#3f7a4a", c, yaw=25)
    # ---- overgrown lawn: tufts and weeds; Rosie's bike on its side; chalk hopscotch on the apron; an oil stain
    for k in range(70):
        x = rng.uniform(-5.8, 9.5); z = rng.uniform(0.9, 7.7)
        if 0.3 < x < 1.5 or (-6.0 < x < -5.0 and z < 1.7):
            continue
        s = rng.uniform(0.06, 0.16)
        CY(f"tuft_{k}", [x - s, -0.07, z - s, x + s, -0.07 + rng.uniform(0.1, 0.25), z + s], ["#3e5e32", "#4e7040", "#5a7a3a"][k % 3], c, ink=False, n=8)
    for k in range(8):
        x = rng.uniform(-5.5, 9.0); z = rng.uniform(1.0, 7.5)
        if 0.3 < x < 1.5:
            continue
        CY(f"dandelion_{k}", [x - 0.03, 0.08, z - 0.03, x + 0.03, 0.12, z + 0.03], "#f6d84a", c, ink=False, n=8)
    bx, bz = -2.6, 3.6
    for k, dz in enumerate((-0.38, 0.38)):
        CY(f"bike_wheel_{k}", [bx - 0.22, -0.06, bz + dz - 0.22, bx + 0.22, -0.03, bz + dz + 0.22], "#2a2a30", c, n=20)
        CY(f"bike_hub_{k}", [bx - 0.05, -0.03, bz + dz - 0.05, bx + 0.05, -0.02, bz + dz + 0.05], "#c8ccd4", c, ink=False, n=10)
    tube("bike_frame", [(bx, -0.0, bz - 0.38), (bx + 0.05, 0.02, bz - 0.05), (bx, 0.0, bz + 0.38)], 0.022, "#f48ab0", c, ink=True)
    tube("bike_bar", [(bx + 0.05, 0.02, bz - 0.05), (bx + 0.03, 0.03, bz + 0.25)], 0.02, "#f48ab0", c, ink=True)
    tube("bike_handle", [(bx - 0.22, 0.02, bz - 0.36), (bx + 0.22, 0.02, bz - 0.34)], 0.015, "#f4f4f0", c, ink=True)
    for k, dx in enumerate((-0.28, 0.28)):
        CY(f"bike_training_{k}", [bx + dx - 0.07, -0.04, bz + 0.5, bx + dx + 0.07, -0.03, bz + 0.64], "#f4f4f0", c, ink=False, n=12)
    cols = ["#f8c8d8", "#c8e8f8", "#f8f0b0", "#c8f0c8"]
    hx, hz = -7.4, 3.0
    for k, (dx, dz) in enumerate([(0, 0), (0, 0.5), (-0.25, 1.0), (0.25, 1.0), (0, 1.5), (-0.25, 2.0), (0.25, 2.0), (0, 2.5)]):
        x0, z0 = hx + dx - 0.22, hz + dz
        for j, b in enumerate([[x0, -0.019, z0, x0 + 0.44, -0.018, z0 + 0.025], [x0, -0.019, z0 + 0.455, x0 + 0.44, -0.018, z0 + 0.48],
                               [x0, -0.019, z0, x0 + 0.025, -0.018, z0 + 0.48], [x0 + 0.415, -0.019, z0, x0 + 0.44, -0.018, z0 + 0.48]]):
            B(f"chalk_{k}_{j}", b, cols[k % 4], c, ink=False)
    CY("chalk_sun", [-9.3, -0.019, 5.6, -8.7, -0.018, 6.2], "#f8f0b0", c, ink=False)
    CY("drive_oil", [-9.6, -0.0195, 3.2, -8.6, -0.0185, 4.0], "#6a6862", c, ink=False)
    # ---- mailbox flag, street centre line, a storm drain, power poles and sagging wires
    B("mailbox_flag", [1.83, 1.1, 7.55, 1.86, 1.32, 7.6], "#e88a2a", c, ink=False)
    for k in range(12):
        x = -21 + 2.7 * k
        B(f"street_dash_{k}", [x, -0.159, 12.7, x + 1.4, -0.158, 12.85], "#e8d890", c, ink=False)
    B("storm_drain", [-4.0, -0.155, 9.4, -3.2, -0.15, 9.6], "#2a2a30", c, ink=False)
    for k, x in enumerate((-19.0, 7.0)):
        CY(f"power_pole_{k}", [x - 0.12, -0.16, 9.0 - 0.12, x + 0.12, 7.2, 9.0 + 0.12], "#5a4a3a", c, n=12)
        B(f"power_bar_{k}", [x - 0.7, 6.8, 8.95, x + 0.7, 6.9, 9.05], "#5a4a3a", c)
    for k, dx in enumerate((-0.6, 0.6)):
        pts = [(-19.0 + dx + 26.0 * t, 6.88 - 0.7 * math.sin(math.pi * t), 9.0) for t in np.linspace(0, 1, 14)]
        tube(f"power_wire_{k}", pts, 0.008, "#2a2a30", c)
    # ---- the houses across the street: doors and windows (lit at night: they glow with the street lamp)
    for i, (x0, x1, hh) in enumerate([(-24, -17, 5.6), (-16, -9, 6.0), (-8, -1, 5.4), (0, 7, 5.8), (8, 15, 5.5)]):
        B(f"nb_door_{i}", [x0 + 3.0, -0.16, 18.95, x0 + 4.0, 2.1, 19.0], "#5a3a3a", c)
        for j, (a, y0) in enumerate([(x0 + 0.8, 1.0), (x0 + 5.2, 1.0), (x0 + 0.8, 3.4), (x0 + 3.0, 3.4), (x0 + 5.2, 3.4)]):
            lit = rng.random() < 0.55
            b = [a, y0, 18.94, a + 1.0, y0 + 1.2, 18.99]
            if lit:
                W.box_mesh(f"street_lamp_head_nbwin_{i}_{j}", b, W.glow_mat("street_lamp", col="#ffd89a", k=2.5), c).visible_shadow = False
            else:
                B(f"nb_win_{i}_{j}", b, "#2a3550", c, ink=False)
            B(f"nb_win_frame_{i}_{j}", [a - 0.06, y0 - 0.08, 18.97, a + 1.06, y0 - 0.02, 19.0], "#e8e0d0", c, ink=False)


# =================================================================== diner
def diner(c):
    """Gloria's diner (sc. 17), warm and busy: condiments on every table, a register and tip jar on the counter, pies in
    the case, coffee pots, stacked mugs, a jukebox, framed photos, a clock, blinds and plants in the windows."""
    rng = np.random.default_rng(61)

    def condiments(name, x, z, y):
        lathe(f"{name}_ketchup", [(0.025, y), (0.025, y + 0.14), (0.01, y + 0.17)], (x, z), "#c84a3a", c, n=12, ink=False)
        lathe(f"{name}_mustard", [(0.025, y), (0.025, y + 0.14), (0.01, y + 0.17)], (x + 0.07, z), "#e8c030", c, n=12, ink=False)
        lathe(f"{name}_salt", [(0.018, y), (0.018, y + 0.07), (0.012, y + 0.085)], (x + 0.13, z), "#f4f4f0", c, n=10, ink=False)
        lathe(f"{name}_pepper", [(0.018, y), (0.018, y + 0.07), (0.012, y + 0.085)], (x + 0.17, z), "#5a5a62", c, n=10, ink=False)
        B(f"{name}_napkins", [x + 0.22, y, z - 0.05, x + 0.32, y + 0.12, z + 0.05], "#c8ccd4", c, ink=False)
        lathe(f"{name}_sugar", [(0.03, y), (0.03, y + 0.1), (0.015, y + 0.13)], (x + 0.37, z), "#e8f0f4", c, n=12, ink=False)

    for i, zc in enumerate((-2.7, 0.3)):
        condiments(f"d_booth{i}", 194.35, zc, 0.77)
        B(f"d_booth{i}_menu", [194.3, 0.77, zc + 0.12, 194.6, 0.79, zc + 0.32], "#c43a3a", c, ink=False)
        B(f"d_booth{i}_lamp_arm", [194.06, 1.6, zc - 0.03, 194.25, 1.63, zc + 0.03], "#c8ccd4", c, ink=False)
        W.cyl_mesh(f"pendant_d_booth{i}", [194.15, 1.42, zc - 0.1, 194.35, 1.6, zc + 0.1], W.glow_mat("diner_panels", k=3.0), c).visible_shadow = False
    lathe("d_booth1_cup", [(0.035, 0.77), (0.04, 0.86)], (195.9, 0.4), "#f4f0e8", c, n=12)
    CY("d_booth1_plate", [195.3, 0.77, 0.1, 195.6, 0.785, 0.4], "#f4f0e8", c, ink=False)
    # counter: register, tip jar, napkin dispensers, mugs, a cake stand, the pies in the case
    B("d_register", [204.55, 1.06, -4.35, 205.05, 1.3, -3.9], "#3a3a42", c)
    Bt("d_register_screen", [204.6, 1.3, -4.3, 205.0, 1.42, -4.2], "#2a3a4a", c, (-20, 0, 0))
    lathe("d_tip_jar", [(0.05, 1.06), (0.05, 1.2), (0.04, 1.22)], (204.3, -3.85), "#d8e8f0", c, n=14)
    for k, x in enumerate((199.2, 201.0, 203.6)):
        condiments(f"d_counter{k}", x, -4.05, 1.06)
    CY("d_cake_stand", [200.3, 1.06, -4.3, 200.7, 1.22, -3.9], "#d8e8f0", c)
    CY("d_cake", [200.35, 1.22, -4.25, 200.65, 1.36, -3.95], "#f4e0c8", c)
    CY("d_cake_top", [200.35, 1.36, -4.25, 200.65, 1.38, -3.95], "#f8c8d8", c, ink=False)
    for k, x in enumerate((202.42, 202.88)):
        CY(f"d_pie_{k}", [x - 0.18, 1.1, -4.25, x + 0.18, 1.16, -3.9], "#e8b060", c, ink=False)
        CY(f"d_pie_top_{k}", [x - 0.16, 1.16, -4.23, x + 0.16, 1.165, -3.92], "#a0d890" if k else "#f0c040", c, ink=False)
    for k in range(5):
        lathe(f"d_counter_mug_{k}", [(0.035, 1.06), (0.04, 1.15)], (199.0 + 0.95 * k, -3.8), "#f4f0e8", c, n=12, ink=False)
    # back counter: coffee pots, stacked mugs and plates, a milkshake mixer, a radio
    for k, (x, lid) in enumerate([(199.35, "#2a2a30"), (199.6, "#e88a2a")]):
        lathe(f"d_coffee_pot_{k}", [(0.05, 0.9), (0.07, 0.96), (0.065, 1.05), (0.04, 1.1)], (x, -5.62), "#d8e8f0", c, n=14)
        lathe(f"d_coffee_{k}", [(0.06, 0.91), (0.065, 0.98)], (x, -5.62), "#4a2a1a", c, n=14, ink=False)
        CY(f"d_coffee_lid_{k}", [x - 0.045, 1.1, -5.665, x + 0.045, 1.13, -5.575], lid, c, ink=False)
    for k in range(3):
        for j in range(4):
            lathe(f"d_mug_stack_{k}_{j}", [(0.04, 0.9 + 0.09 * j), (0.035, 0.99 + 0.09 * j)], (200.3 + 0.12 * k, -5.7), "#f4f0e8", c, n=12, ink=False)
    for k in range(8):
        CY(f"d_plate_stack_{k}", [201.0, 0.9 + 0.015 * k, -5.85, 201.28, 0.912 + 0.015 * k, -5.57], "#f4f0e8", c, ink=k in (0, 7))
    B("d_mixer", [201.7, 0.9, -5.8, 201.9, 1.3, -5.6], "#6ac8c8", c)
    lathe("d_mixer_cup", [(0.04, 0.95), (0.05, 1.15)], (201.8, -5.55), "#c8ccd4", c, n=12, ink=False)
    B("d_radio", [203.2, 0.9, -5.85, 203.6, 1.1, -5.65], "#c43a3a", c)
    # walls: framed photos, a clock over the kitchen door, the kitchen door's porthole, the order wheel
    for k, (z, cols) in enumerate([(-4.8, "#e0a028"), (-3.4, "#6ac8c8"), (-2.0, "#f48ab0"), (-0.6, "#a0d890")]):
        B(f"d_photo_{k}", [194.06, 1.5, z - 0.25, 194.09, 1.9, z + 0.25], "#3a2a20", c)
        B(f"d_photo_{k}_pic", [194.09, 1.54, z - 0.21, 194.095, 1.86, z + 0.21], cols, c, ink=False)
    CYt("d_clock", [204.65, 2.4, -5.95, 205.15, 2.9, -5.91], "#f4f0e8", c, (90, 0, 0), n=24)
    CYt("d_clock_rim", [204.62, 2.37, -5.96, 205.18, 2.93, -5.94], "#c43a3a", c, (90, 0, 0), ink=False, n=24)
    CYt("d_porthole", [204.75, 1.4, -5.95, 205.05, 1.7, -5.93], "#d8e8f0", c, (90, 0, 0), n=20)
    tube("d_order_rail", [(198.7, 1.8, -5.9), (199.5, 1.8, -5.9)], 0.008, "#c8ccd4", c, ink=True)
    for k in range(4):
        B(f"d_order_ticket_{k}", [198.75 + 0.18 * k, 1.62, -5.89, 198.85 + 0.18 * k, 1.79, -5.885], "#f4f0e8", c, ink=False)
    # jukebox on the right wall, a coat rack by the door, a cactus and blinds in the windows
    B("d_jukebox", [205.4, 0.0, -2.6, 205.94, 1.4, -1.8], "#c43a3a", c)
    W.box_mesh("pendant_d_jukebox", [205.38, 0.8, -2.5, 205.4, 1.3, -1.9], W.glow_mat("diner_panels", col="#ffd080", k=3.0), c).visible_shadow = False
    B("d_jukebox_grille", [205.385, 0.15, -2.45, 205.4, 0.7, -1.95], "#e8c030", c, ink=False)
    tube("d_coat_rack", [(205.6, 0.0, 1.5), (205.6, 1.8, 1.5)], 0.025, "#5a3a28", c, ink=True)
    for k in range(3):
        a = k * 2.1
        tube(f"d_coat_hook_{k}", [(205.6, 1.7, 1.5), (205.6 + 0.15 * math.cos(a), 1.78, 1.5 + 0.15 * math.sin(a))], 0.012, "#5a3a28", c)
    B("d_coat", [205.65, 1.0, 1.4, 205.8, 1.7, 1.62], "#3a6a8a", c)
    for k, (a, b) in enumerate([(194.6, 198.6), (199.4, 203.4)]):
        B(f"d_ledge_{k}", [a - 0.05, 0.82, 1.78, b + 0.05, 0.85, 1.94], "#e8e2d4", c)
        for j in range(6):
            y = 2.36 - 0.05 * j
            B(f"d_blind_{k}_{j}", [a, y, 1.9, b, y + 0.012, 1.93], "#f4f0e8", c, ink=False)
    lathe("d_cactus_pot", [(0.06, 0.85), (0.075, 0.97)], (196.6, 1.86), "#c8603a", c, n=14)
    lathe("d_cactus", [(0.04, 0.97), (0.05, 1.05), (0.045, 1.2), (0.0, 1.26)], (196.6, 1.86), "#4aa040", c, n=12)
    W.box_mesh("pendant_d_open", [200.9, 1.6, 1.9, 201.9, 1.9, 1.93], W.glow_mat("diner_panels", col="#ff9a6a", k=4.0), c).visible_shadow = False
    B("d_open_frame", [200.86, 1.56, 1.93, 201.94, 1.94, 1.95], "#2a2a30", c, ink=False)
    for k in range(2):   # chrome strips along the counter
        B(f"d_counter_chrome_{k}", [198.55, 0.1 + 0.8 * k, -3.71, 205.25, 0.13 + 0.8 * k, -3.69], "#c8ccd4", c, ink=False)


def tagged(fn, c, room):
    """run a dressing builder and tag every mesh it made with its room (the bake groups atlases by room)"""
    before = set(bpy.data.objects.keys())
    fn(c)
    for n in set(bpy.data.objects.keys()) - before:
        o = bpy.data.objects[n]
        if o.type == 'MESH' and "room" not in o:
            par = o.parent
            while par is not None and "room" not in par:
                par = par.parent
            o["room"] = par["room"] if par is not None and par.get("room") in (room,) else room


def build(sets):
    for fn, room in ((hallway, "hallway"), (kitchen, "kitchen"), (bathroom, "bathroom"), (rosie_room, "rosie_room"),
                     (garage, "garage"), (driveway, "driveway")):
        tagged(fn, sets["home"], room)
    tagged(diner, sets["diner"], "diner")
