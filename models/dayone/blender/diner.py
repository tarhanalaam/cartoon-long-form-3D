"""The `diner` set (Gloria's Diner), origin x = 200, far from `home` so they never share a frame. Bright and clean
(the bible's "bright breath"): checker floor, mint wainscot, cream striped walls, coral vinyl booths under the four
front windows, a long counter with chrome stools, the back bar (coffee brewers, pie case, mugs), the kitchen
pass-through with heat lamps, GLORIA'S DINER over it and the menu board, a jukebox. Evening: the windows show a
dusky street with lit storefronts across the road and two street lamps.

Room box x 194..206, z -6..2, ceiling 3.3. Windows on the south wall (z = 2), the glazed door on the east wall
(z -1.5 .. -0.5), the pass-through on the north wall (x 198.8-201.2, y 1.15-2.0).

Lights (on in the `diner` rig only): L_diner_panels, L_diner_panels_b, L_diner_panels_c (ceiling light panels),
L_diner_pendants (globes over the booths), L_diner_kitchen (heat lamps), L_diner_street (the lamps outside),
L_diner_backbar (a warm strip under the back shelves). Dyns: mug_ben, pancakes, diner_door.
"""
import math

import bpy
import numpy as np

from . import arch, geo, ink, mats, props as Pp, vehicles as Vh
from .common import SIGNS, b as tob

R = np.random.default_rng(2026)
ON = dict(diner=1.0)
BOOTHS = [195.85, 198.85, 201.85, 204.5]        # table centres (x) under the windows
STOOLS = [196.4 + k for k in range(8)]
X0, X1, Z0, Z1, H = 194.0, 206.0, -6.0, 2.0, 3.3

MARKS = {
    "diner.booth_ben": dict(p=(BOOTHS[1] - 0.43, 0.0, 1.35), yaw=90, kind="sit", seat=0.46),
    "diner.booth_jen": dict(p=(BOOTHS[1] + 0.43, 0.0, 1.0), yaw=-90, kind="sit", seat=0.46),
    "diner.booth_rosie": dict(p=(BOOTHS[1] + 0.43, 0.0, 1.62), yaw=-90, kind="sit", seat=0.46),
    "diner.gloria_booth": dict(p=(BOOTHS[1], 0.0, 0.3), yaw=0, kind="stand"),
    "diner.counter_gloria": dict(p=(200.4, 0.0, -4.85), yaw=0, kind="stand"),
    "diner.extra_1": dict(p=(STOOLS[1], 0.0, -3.42), yaw=180, kind="sit", seat=0.76),
    "diner.extra_2": dict(p=(STOOLS[5], 0.0, -3.42), yaw=180, kind="sit", seat=0.76),
    "diner.extra_3": dict(p=(BOOTHS[3] - 0.43, 0.0, 1.3), yaw=90, kind="sit", seat=0.46),
    "diner.door": dict(p=(205.3, 0.0, -1.0), yaw=-90, kind="stand"),
}


def build(c):
    ca = geo.coll("diner.arch", c)
    arch.build_rooms("diner", ca)
    cd = geo.coll("diner.dress", c)
    with geo.room("diner", cd):
        booths()
        counter()
        back_bar()
        pass_through()
        walls_and_ceiling()
        corner_things()
    ce = geo.coll("diner.exterior", c)
    with geo.room("diner_street", ce):
        street()


# --------------------------------------------------------------------------------------------- booths
def _vinyl():
    return mats.textured("booth_vinyl", "vinyl", tile=(0.35, 0.35), tint="#d8806c", mottle=0.05, rough=0.32, spec=0.55, coat=0.35)


def bench(name, x_front, z0, z1, facing):
    """a booth bench: facing = +1 (sitter faces +x) / -1; the seat's front edge at x_front"""
    vin = _vinyl()
    pipe = mats.plastic("booth_piping", "#f2e8d4", 0.4)
    wood = mats.wood("booth_wood", "#8a5a3a", tile=0.6, rough=0.5, spec=0.35, coat=0.2)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    s = -facing                    # direction from the front edge toward the back
    xb = x_front + s * 0.55        # seat back line
    xo = x_front + s * 0.68        # outer face of the back panel
    g = Pp.grp(name, (0, 0, 0), 0)
    lo, hi = sorted((x_front, xb))
    Pp.B(g, name + ".base", [lo + 0.03, 0.0, z0 + 0.02, hi, 0.36, z1 - 0.02], wood, bevel=0.006)
    Pp.cushion(g, name + ".seat", [lo, 0.36, z0 + 0.03, hi, 0.47, z1 - 0.03], vin)
    Pp.B(g, name + ".pipe", [x_front - 0.012, 0.44, z0 + 0.04, x_front + 0.012, 0.46, z1 - 0.04], pipe, bevel=0.006)
    # the backrest: a tall cushion leaning back 8 degrees
    bk = Pp.grp(name + ".backg", (xb, 0.47, (z0 + z1) / 2), 0)
    bk.parent = g; bk.matrix_parent_inverse.identity()
    b0, b1 = sorted((0.0, -s * 0.14))
    Pp.cushion(bk, name + ".back", [b0, 0.0, -(z1 - z0) / 2 + 0.03, b1, 0.66, (z1 - z0) / 2 - 0.03], vin)
    bk.rotation_euler[1] = math.radians(s * 8)     # Blender y = three -z: tilt the top away from the table
    po, pi = sorted((xb, xo))
    Pp.B(g, name + ".panel", [po, 0.0, z0, pi, 1.2, z1], wood, bevel=0.008)
    Pp.B(g, name + ".cap", [po - 0.015, 1.2, z0 - 0.01, pi + 0.015, 1.24, z1 + 0.01], chrome, bevel=0.006)
    Pp.B(g, name + ".kick", [lo + 0.02, 0.0, z0 + 0.01, hi - 0.0, 0.08, z1 - 0.01], chrome, bevel=0.004, inked=False)
    return g


def booth_table(name, xc):
    top = mats.textured("formica", "plaster", tile=(0.5, 0.5), tint="#f4ecdc", mottle=0.04, rough=0.3, spec=0.5, coat=0.4)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    g = Pp.grp(name, (xc, 0.0, 1.42), 0)
    Pp.B(g, name + ".top", [-0.38, 0.72, -0.57, 0.38, 0.755, 0.57], top, bevel=0.008)
    Pp.B(g, name + ".band", [-0.385, 0.715, -0.575, 0.385, 0.735, 0.575], chrome, bevel=0.003, inked=False)
    Pp.CY(g, name + ".post", (0, 0.0, -0.35), 0.04, 0.72, chrome, n=14, hull=0.003)
    Pp.CY(g, name + ".foot", (0, 0.0, -0.35), 0.22, 0.03, chrome, n=24, hull=0.003)
    Pp.B(g, name + ".cleat", [-0.2, 0.6, 0.52, 0.2, 0.72, 0.58], chrome, bevel=0.005)
    return g


def condiments(name, x, z, seed):
    r = np.random.default_rng(seed)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    g = Pp.grp(name, (x, 0.755, z), 0)
    Pp.B(g, name + ".napkins", [-0.06, 0.0, -0.04, 0.06, 0.13, 0.04], chrome, bevel=0.008)
    Pp.B(g, name + ".napk", [-0.05, 0.13, -0.03, 0.05, 0.145, 0.03], mats.flat("napkin", "#fbf8f0", 0.9), bevel=0.003, inked=False)
    glass = Pp.glass_mat("glass_clear", "#e8eef0", 0.05)
    for k, (dx, cap) in enumerate(((0.1, "#d8dce0"), (0.15, "#2a2a2e"))):
        Pp.CY(g, name + ".shaker", (dx, 0.0, 0.0), 0.02, 0.08, glass, n=12, hull=0.002)
        Pp.CY(g, name + ".shcap", (dx, 0.08, 0.0), 0.021, 0.02, chrome, n=12, hull=0.002)
    Pp.CY(g, name + ".syrup", (-0.12, 0.0, 0.01), 0.035, 0.12, Pp.glass_mat("glass_syrup", "#c88a3a", 0.05), n=14, hull=0.002)
    Pp.CY(g, name + ".syrcap", (-0.12, 0.12, 0.01), 0.036, 0.03, chrome, n=14, hull=0.002)
    Pp.CY(g, name + ".mustard", (-0.19, 0.0, -0.02), 0.025, 0.15, mats.plastic("mustard", "#e8c43a", 0.4), n=12, hull=0.002)
    for k in range(2):           # two folded standing menus
        q = geo.box(name + ".menu", [-0.11 + k * 0.012, 0.0, 0.06 + k * 0.01, 0.11 + k * 0.012, 0.28, 0.065 + k * 0.01],
                    mats.flat("menu_card", "#c43a3a" if k == 0 else "#f2e8d4", 0.6))
        q.rotation_euler[0] = math.radians(-6)
        Pp.put(g, q, inked=True, angle=40)


def booths():
    for k, xc in enumerate(BOOTHS):
        bench(f"din.bench{k}w", xc - 0.43, 0.7, Z1, 1)
        bench(f"din.bench{k}e", xc + 0.43, 0.7, Z1, -1)
        booth_table(f"din.table{k}", xc)
        condiments(f"din.cond{k}", xc, 1.82, k)
    # the family's booth: Ben's coffee (mug_ben), Jen's coffee, Rosie's giant pancake stack (pancakes), cutlery
    xc = BOOTHS[1]
    Pp.mug("mug_ben", (xc - 0.2, 0.755, 1.3), 100, col="#f2eee6", dyn="mug_ben")
    coffee(bpy.data.objects["dyn_mug_ben"])
    Pp.mug("din.mug_jen", (xc + 0.21, 0.755, 1.05), -80, col="#f2eee6")
    coffee(bpy.data.objects["din.mug_jen"])
    Pp.plate("din.plate_jen", (xc + 0.18, 0.755, 0.86), col="#f6f2ea", r=0.11)
    pancakes("pancakes", (xc + 0.15, 0.755, 1.58))
    for dx, dz in ((-0.22, 1.08), (0.24, 1.32)):
        Pp.B(Pp.grp("din.fork", (xc + dx, 0.756, dz), 0), "din.fork.b", [-0.008, 0.0, -0.09, 0.008, 0.004, 0.09],
             mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), bevel=0.002, inked=False)
    # booth 4: a regular's plate and mug
    Pp.mug("din.mug_reg", (BOOTHS[3] - 0.2, 0.755, 1.35), 80, col="#f2eee6")
    coffee(bpy.data.objects["din.mug_reg"])
    Pp.plate("din.plate_reg", (BOOTHS[3] - 0.15, 0.755, 1.0), col="#f6f2ea", r=0.12, dirty=True)


def coffee(mug_group):
    """dark coffee surface inside a props.mug (mug body r ~0.045, 0.1 tall)"""
    m = mats.flat("coffee", "#3a2418", 0.15, 0.6)
    d = geo.cyl(mug_group.name + ".coffee", (0, 0, 0), 0.04, 0.004, m, n=16, loc=(0.0, 0.082, 0.0))
    d.parent = mug_group; d.matrix_parent_inverse.identity()


def pancakes(name, loc):
    g = Pp.grp(name, loc, 0, dyn=name)
    plate = mats.flat("plate_white", "#f8f6f0", 0.35, 0.5)
    Pp.LA(g, name + ".plate", [(0.0, 0.0), (0.1, 0.0), (0.15, 0.012), (0.16, 0.02), (0.15, 0.022), (0.1, 0.01), (0.0, 0.01)], (0, 0, 0), plate, n=32, hull=0.002)
    cake = mats.textured("pancake", "plaster", tile=(0.2, 0.2), tint="#e0a45a", mottle=0.1, rough=0.7, spec=0.2, bump=0.05)
    y = 0.012
    for k in range(6):
        r = 0.115 + R.uniform(-0.006, 0.006)
        h = 0.022
        Pp.LA(g, f"{name}.cake{k}", [(0.0, 0.0), (r - 0.01, 0.0), (r, 0.006), (r, h - 0.006), (r - 0.012, h), (0.0, h)],
              (R.uniform(-0.006, 0.006), y, R.uniform(-0.006, 0.006)), cake, n=28, hull=0.002)
        y += h - 0.002
    butter = mats.flat("butter", "#fbe8a0", 0.4, 0.3)
    Pp.B(g, name + ".butter", [-0.025, y, -0.02, 0.025, y + 0.02, 0.02], butter, bevel=0.005)
    syrup = mats.glass("syrup_glaze", "#c87a2a", 0.3)
    Pp.LA(g, name + ".syrup", [(0.0, y - 0.001), (0.1, y - 0.001), (0.112, y - 0.03), (0.116, y - 0.06), (0.11, y - 0.06), (0.1, y + 0.002), (0.0, y + 0.003)],
          (0, 0, 0), mats.flat("syrup", "#b8702a", 0.15, 0.7), n=28, hull=0)
    return g


# --------------------------------------------------------------------------------------------- counter
def counter():
    front = mats.textured("counter_front", "plaster", tile=(0.6, 0.6), tint="#a8d8c8", mottle=0.04, rough=0.4, spec=0.4, coat=0.3)
    top = mats.textured("counter_top", "plaster", tile=(0.5, 0.5), tint="#f2e6d0", mottle=0.04, rough=0.25, spec=0.5, coat=0.45)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    xa, xb, zf, zb = 195.0, 204.4, -3.8, -4.4
    g = Pp.grp("din.counter", (0, 0, 0), 0)
    Pp.B(g, "din.counter.body", [xa, 0.0, zb, xb, 1.0, zf], front, bevel=0.006)
    for x in np.arange(xa + 0.3, xb, 0.6):        # vertical chrome strips on the front
        Pp.B(g, "din.counter.strip", [x - 0.012, 0.1, zf, x + 0.012, 0.95, zf + 0.006], chrome, bevel=0, inked=False)
    Pp.B(g, "din.counter.kick", [xa, 0.0, zf - 0.02, xb, 0.1, zf + 0.005], chrome, bevel=0.003, inked=False)
    Pp.B(g, "din.counter.top", [xa - 0.05, 1.0, zb - 0.05, xb + 0.05, 1.05, zf + 0.15], top, bevel=0.008)
    Pp.B(g, "din.counter.band", [xa - 0.055, 0.985, zf + 0.14, xb + 0.055, 1.045, zf + 0.16], chrome, bevel=0.004, inked=False)
    rail = geo.cyl("din.counter.rail", (0, 0, 0), 0.022, xb - xa - 0.2, chrome, n=12, loc=(xa + 0.1, 0.22, zf + 0.22))
    rail.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, rail, inked=True, hull=0.003)
    for x in (xa + 0.3, (xa + xb) / 2, xb - 0.3):
        Pp.B(g, "din.counter.railpost", [x - 0.015, 0.1, zf, x + 0.015, 0.24, zf + 0.23], chrome, bevel=0.004)
    # stools: chrome post, coral vinyl seat
    vin = _vinyl()
    for k, x in enumerate(STOOLS):
        sg = Pp.grp(f"din.stool{k}", (x, 0.0, -3.25), 0)
        Pp.CY(sg, "din.stool.foot", (0, 0.0, 0), 0.2, 0.03, chrome, n=20, hull=0.003)
        Pp.CY(sg, "din.stool.post", (0, 0.0, 0), 0.035, 0.68, chrome, n=12, hull=0.003)
        Pp.CY(sg, "din.stool.ring", (0, 0.68, 0), 0.19, 0.03, chrome, n=24, hull=0.002)
        Pp.LA(sg, "din.stool.seat", [(0.0, 0.7), (0.18, 0.7), (0.195, 0.72), (0.19, 0.75), (0.16, 0.765), (0.0, 0.77)], (0, 0, 0), vin, n=28, hull=0.004)
    # on the counter: a pie under a glass dome, napkin holders, sugar pourers, the register, a tip jar, a call bell,
    # the regulars' coffee and toast
    pie_dome("din.piedome", (197.0, 1.05, -4.1))
    for x in (198.4, 201.0, 203.2):
        condiments(f"din.ccond{int(x)}", x, -4.05, int(x))
    register("din.register", (204.0, 1.05, -4.15))
    Pp.CY(Pp.grp("din.tipjar", (203.45, 1.05, -4.2), 0), "din.tipjar.g", (0, 0, 0), 0.05, 0.14, Pp.glass_mat("glass_clear", "#e8eef0", 0.05), n=16, hull=0.002)
    Pp.mug("din.mug_x1", (STOOLS[1] + 0.05, 1.05, -3.98), 160, col="#f2eee6")
    coffee(bpy.data.objects["din.mug_x1"])
    Pp.plate("din.plate_x2", (STOOLS[5], 1.05, -4.02), col="#f6f2ea", r=0.11)
    toast = mats.flat("toast", "#d8a058", 0.8)
    for k in range(2):
        t = geo.box("din.toast", [-0.045, 0.0, -0.045, 0.045, 0.012, 0.045], toast)
        t.location = tob((STOOLS[5] + (k - 0.5) * 0.05, 1.062 + k * 0.006, -4.02)); t.rotation_euler[2] = math.radians(20 + 30 * k)
        Pp.put(Pp.grp("din.toastg", (0, 0, 0), 0), t, inked=True, angle=40)


def pie_dome(name, loc):
    g = Pp.grp(name, loc, 0)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    Pp.LA(g, name + ".stand", [(0.0, 0.0), (0.06, 0.0), (0.03, 0.02), (0.025, 0.08), (0.16, 0.085), (0.16, 0.095), (0.0, 0.095)], (0, 0, 0), chrome, n=28, hull=0.002)
    crust = mats.flat("pie_crust", "#e0a860", 0.7)
    Pp.LA(g, name + ".pie", [(0.0, 0.095), (0.13, 0.095), (0.14, 0.12), (0.12, 0.135), (0.0, 0.14)], (0, 0, 0), crust, n=28, hull=0.002)
    for k in range(6):          # lattice strips
        a = k * math.pi / 6
        Pp.B(g, name + ".lattice", [-0.12, 0.135, -0.008, 0.12, 0.142, 0.008], crust, bevel=0, inked=False).rotation_euler[2] = a
    dome = mats.glass("glass_dome", "#e8f0f4", 0.12)
    Pp.LA(g, name + ".dome", [(0.165, 0.095), (0.165, 0.2), (0.14, 0.28), (0.08, 0.32), (0.0, 0.33)], (0, 0, 0), dome, n=32, hull=0)
    Pp.LA(g, name + ".knob", [(0.0, 0.33), (0.02, 0.33), (0.02, 0.36), (0.0, 0.365)], (0, 0, 0), chrome, n=12, hull=0.002)


def register(name, loc):
    g = Pp.grp(name, loc, 180)
    body = mats.metal("register", "#d8c8a0", 0.35, 0.3, metal_k=0.4)
    Pp.B(g, name + ".base", [-0.2, 0.0, -0.2, 0.2, 0.12, 0.2], body, bevel=0.01)
    k = geo.box(name + ".keys", [-0.18, 0.0, -0.12, 0.18, 0.04, 0.12], mats.flat("register_keys", "#3a3a3e", 0.6))
    k.location = tob((0, 0.12, 0.05)); k.rotation_euler[0] = math.radians(20)
    Pp.put(g, k, inked=True, angle=40)
    Pp.B(g, name + ".top", [-0.15, 0.12, -0.2, 0.15, 0.3, -0.05], body, bevel=0.01)
    Pp.B(g, name + ".display", [-0.1, 0.22, -0.051, 0.1, 0.28, -0.045], mats.glow("register_display", "#9ae8a0", 1.5, base="#3a5a3a"), bevel=0, inked=False)


# --------------------------------------------------------------------------------------------- back bar
def back_bar():
    steel = mats.metal("steel_bar", "#c8ccd0", 0.3, 0.2, metal_k=0.85, scratch=True)
    cab = mats.textured("backbar_cab", "plaster", tile=(0.6, 0.6), tint="#a8d8c8", mottle=0.04, rough=0.45, spec=0.35)
    g = Pp.grp("din.backbar", (0, 0, 0), 0)
    xa, xb = 194.6, 205.4
    Pp.B(g, "din.backbar.cab", [xa, 0.0, Z0, xb, 0.9, Z0 + 0.55], cab, bevel=0.006)
    for x in np.arange(xa + 0.45, xb, 0.9):
        Pp.B(g, "din.backbar.door", [x - 0.4, 0.12, Z0 + 0.55, x + 0.4, 0.82, Z0 + 0.56], cab, bevel=0.004)
        Pp.B(g, "din.backbar.pull", [x - 0.06, 0.72, Z0 + 0.56, x + 0.06, 0.74, Z0 + 0.575], steel, bevel=0.002, inked=False)
    Pp.B(g, "din.backbar.top", [xa - 0.02, 0.9, Z0, xb + 0.02, 0.94, Z0 + 0.58], steel, bevel=0.004)
    # coffee brewers with glass pots on warmers (the warmers glow orange)
    for k, x in enumerate((195.4, 196.3)):
        bg = Pp.grp(f"din.brewer{k}", (x, 0.94, Z0 + 0.28), 0)
        Pp.B(bg, "din.brewer.body", [-0.2, 0.0, -0.22, 0.2, 0.55, 0.0], steel, bevel=0.01)
        Pp.B(bg, "din.brewer.hood", [-0.2, 0.42, 0.0, 0.2, 0.55, 0.2], steel, bevel=0.01)
        Pp.B(bg, "din.brewer.base", [-0.2, 0.0, 0.0, 0.2, 0.05, 0.22], steel, bevel=0.006)
        Pp.CY(bg, "din.brewer.warmer", (0, 0.05, 0.1), 0.08, 0.008, mats.glow("warmer", "#ff9a4a", 1.2, base="#4a3a34"), n=16, hull=0)
        pot = Pp.LA(bg, "din.brewer.pot", [(0.0, 0.058), (0.06, 0.06), (0.085, 0.1), (0.075, 0.16), (0.045, 0.2), (0.05, 0.22), (0.0, 0.22)],
                    (0, 0, 0.1), Pp.glass_mat("glass_pot", "#4a2a1a" if k == 0 else "#e8eef0", 0.05), n=20, hull=0.002)
    # mixer, toaster, stacked cups, a pie case
    mx = Pp.grp("din.mixer", (197.3, 0.94, Z0 + 0.28), 0)
    Pp.B(mx, "din.mixer.base", [-0.09, 0.0, -0.12, 0.09, 0.08, 0.06], mats.plastic("mixer", "#9ac8d8", 0.35), bevel=0.02)
    Pp.B(mx, "din.mixer.col", [-0.05, 0.08, -0.12, 0.05, 0.45, -0.04], mats.plastic("mixer", "#9ac8d8", 0.35), bevel=0.02)
    Pp.LA(mx, "din.mixer.cup", [(0.0, 0.06), (0.045, 0.06), (0.055, 0.25), (0.0, 0.25)], (0, 0, 0.02), steel, n=16, hull=0.002)
    tg = Pp.grp("din.toaster", (198.1, 0.94, Z0 + 0.3), 0)
    Pp.B(tg, "din.toaster.b", [-0.16, 0.0, -0.1, 0.16, 0.2, 0.1], steel, bevel=0.03)
    for k in range(4):
        Pp.B(tg, "din.toaster.slot", [-0.13 + k * 0.07, 0.2, -0.06, -0.1 + k * 0.07, 0.202, 0.06], mats.flat("bay_black", "#24242a", 0.7, 0.3), bevel=0, inked=False)
    cup = mats.flat("diner_mug", "#f2eee6", 0.35, 0.45)
    for s_ in range(3):
        for k in range(4):
            Pp.LA(Pp.grp("din.cupstack", (201.6 + s_ * 0.13, 0.94 + k * 0.08, Z0 + 0.3), 0), "din.cup",
                  [(0.0, 0.0), (0.035, 0.0), (0.045, 0.085), (0.04, 0.085), (0.03, 0.006), (0.0, 0.006)], (0, 0, 0), cup, n=16, hull=0.002)
    pie_case("din.piecase", (203.4, 0.94, Z0 + 0.3))


def pie_case(name, loc):
    g = Pp.grp(name, loc, 0)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    gl = mats.glass("glass_case", "#e8f0f4", 0.1)
    w, d, h = 0.45, 0.25, 0.7
    Pp.B(g, name + ".base", [-w, 0.0, -d, w, 0.06, d], chrome, bevel=0.006)
    Pp.B(g, name + ".top", [-w, h, -d, w, h + 0.04, d], chrome, bevel=0.006)
    for x in (-w, w):
        for z in (-d, d):
            Pp.B(g, name + ".post", [x - 0.012, 0.06, z - 0.012, x + 0.012, h, z + 0.012], chrome, bevel=0, inked=True)
    for bb in ([-w, 0.06, d - 0.003, w, h, d], [-w, 0.06, -d, -w + 0.003, h, d], [w - 0.003, 0.06, -d, w, h, d]):
        q = geo.box(name + ".glass", bb, gl)
        q["kind"] = "glass"
        Pp.put(g, q, inked=False)
    crusts = [("#e0a860", "#f2d0a0"), ("#d89a50", "#c8606a"), ("#e8b870", "#f6ead0")]     # crust, filling (berry pie is purple-pink)
    for j, y in enumerate((0.06, 0.3, 0.54)):
        if j:
            Pp.B(g, name + ".shelf", [-w + 0.01, y - 0.01, -d + 0.01, w - 0.01, y, d - 0.01], gl, bevel=0, inked=True)
        for k, x in enumerate((-0.22, 0.22)):
            cr, fill = crusts[(j + k) % 3]
            p = Pp.LA(g, name + ".pie", [(0.0, y), (0.14, y), (0.15, y + 0.04), (0.0, y + 0.045)], (x, 0, 0), mats.flat("pie_crust_" + cr.strip("#"), cr, 0.7), n=24, hull=0.002)
            # a cut slice shows the filling
            Pp.B(g, name + ".slice", [x - 0.005, y + 0.002, 0.0, x + 0.12, y + 0.042, 0.02], mats.flat("pie_fill_" + fill.strip("#"), fill, 0.6), bevel=0.004)


def pass_through():
    """the cut in the back wall (x 198.8-201.2, y 1.15-2.0) into a small kitchen behind, under heat lamps"""
    steel = mats.metal("steel_bar", "#c8ccd0", 0.3, 0.2, metal_k=0.85, scratch=True)
    g = Pp.grp("din.pass", (0, 0, 0), 0)
    for bb in ([198.75, 1.1, Z0 - 0.22, 201.25, 1.15, Z0 + 0.12], [198.75, 2.0, Z0 - 0.22, 201.25, 2.05, Z0 + 0.02],
               [198.75, 1.1, Z0 - 0.22, 198.8, 2.05, Z0 + 0.02], [201.2, 1.1, Z0 - 0.22, 201.25, 2.05, Z0 + 0.02]):
        Pp.B(g, "din.pass.frame", bb, steel, bevel=0.004)
    # the kitchen box behind the wall
    kx0, kx1, kz0, kz1 = 197.9, 202.1, -8.6, Z0 - 0.2
    tile = mats.textured("kitchen_tile", "tile_kitchen", tile=(0.6, 0.6), tint="#f2f2ec", mottle=0.03, rough=0.3, spec=0.5)
    flo = mats.textured("tile_diner_floor", "tile_diner_floor", tile=(1.8, 1.8), mottle=0.04, rough=0.35, spec=0.45)
    k = Pp.grp("din.kitchen", (0, 0, 0), 0)
    Pp.B(k, "din.kitchen.back", [kx0, 0.0, kz0 - 0.1, kx1, 3.0, kz0], tile, bevel=0, inked=False)
    Pp.B(k, "din.kitchen.w", [kx0 - 0.1, 0.0, kz0, kx0, 3.0, kz1], tile, bevel=0, inked=False)
    Pp.B(k, "din.kitchen.e", [kx1, 0.0, kz0, kx1 + 0.1, 3.0, kz1], tile, bevel=0, inked=False)
    Pp.B(k, "din.kitchen.floor", [kx0, -0.05, kz0, kx1, 0.0, kz1], flo, bevel=0, inked=False)
    Pp.B(k, "din.kitchen.ceil", [kx0, 2.8, kz0, kx1, 2.9, kz1], mats.paint("ceil_kitchen_d", "#f2f0ea"), bevel=0, inked=False)
    # the range + hood, a shelf of plates, the order wheel with tickets
    Pp.B(k, "din.kitchen.range", [198.3, 0.0, kz0, 201.7, 0.92, kz0 + 0.8], steel, bevel=0.01)
    Pp.B(k, "din.kitchen.griddle", [198.5, 0.92, kz0 + 0.1, 200.6, 0.95, kz0 + 0.7], mats.metal("griddle", "#3a3c40", 0.4, 0.3), bevel=0.004)
    for x in (201.0, 201.4):
        Pp.CY(k, "din.kitchen.burner", (x, 0.92, kz0 + 0.4), 0.12, 0.02, mats.flat("bay_black", "#24242a", 0.7, 0.3), n=16, hull=0.002)
    Pp.B(k, "din.kitchen.hood", [198.2, 2.0, kz0, 201.8, 2.6, kz0 + 0.9], steel, bevel=0.02)
    Pp.B(k, "din.kitchen.shelf", [198.3, 1.7, kz0, 201.7, 1.73, kz0 + 0.3], steel, bevel=0.003)
    for i in range(8):
        Pp.CY(k, "din.kitchen.plate", (198.5 + i * 0.12, 1.73, kz0 + 0.15), 0.11, 0.01 + 0.02 * (i % 3), mats.flat("plate_white", "#f8f6f0", 0.35, 0.5), n=20, hull=0.002)
    Pp.CY(k, "din.kitchen.wheel", (200.0, 2.03, Z0 - 0.1), 0.18, 0.03, steel, n=24, hull=0.003)
    tk = mats.flat("ticket", "#fbf6e6", 0.9)
    for i in range(7):
        a = i * 2 * math.pi / 7
        Pp.B(k, "din.kitchen.ticket", [200.0 + 0.17 * math.cos(a) - 0.03, 1.88, Z0 - 0.1 + 0.17 * math.sin(a) - 0.002,
                                         200.0 + 0.17 * math.cos(a) + 0.03, 2.03, Z0 - 0.1 + 0.17 * math.sin(a) + 0.002], tk, bevel=0, inked=True)
    # heat lamps over the pass shelf (glow + L_diner_kitchen), a plate of food waiting
    hl = mats.glow("heat_lamp", "#ffb870", 6.0, light="diner_kitchen", base="#d8a070")
    for x in (199.4, 200.6):
        Pp.LA(k, "din.kitchen.heatlamp", [(0.0, 0.0), (0.09, 0.0), (0.1, 0.06), (0.0, 0.08)], (x, 1.88, Z0 - 0.05), steel, n=16, hull=0.003)
        b = Pp.CY(k, "din.kitchen.heatbulb", (x, 1.87, Z0 - 0.05), 0.07, 0.012, hl, n=16, hull=0)
        b.visible_shadow = False
    Pp.light("diner_kitchen", (200.0, 1.8, Z0 - 0.05), 60, "#ffb870", 0.1, on=ON)
    Pp.light("diner_kitchen", (200.0, 2.5, kz0 + 1.0), 120, "#fff0dc", 0.3, on=ON)
    Pp.plate("din.pass_plate", (199.7, 1.15, Z0 + 0.05), col="#f6f2ea", r=0.12)


# --------------------------------------------------------------------------------------------- walls, ceiling, lights
def walls_and_ceiling():
    # GLORIA'S DINER over the pass-through, the menu board to the right, shelves with mugs to the left, a clock
    ds = mats.sign("sign_dinersign", "dinersign.png", rough=0.5, emit=0.25)
    q = geo.quad("din.dinersign", [(198.5, 2.45, Z0 + 0.04), (201.5, 2.45, Z0 + 0.04), (201.5, 3.05, Z0 + 0.04), (198.5, 3.05, Z0 + 0.04)], ds)
    g = Pp.grp("din.signs", (0, 0, 0), 0)
    Pp.put(g, q, inked=False)
    Pp.B(g, "din.dinersign.frame", [198.45, 2.4, Z0, 201.55, 3.1, Z0 + 0.035], mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), bevel=0.006)
    mm = mats.sign("sign_menu", "menu.png", rough=0.8)
    q = geo.quad("din.menu", [(201.9, 1.75, Z0 + 0.03), (205.7, 1.75, Z0 + 0.03), (205.7, 2.75, Z0 + 0.03), (201.9, 2.75, Z0 + 0.03)], mm)
    Pp.put(g, q, inked=False)
    Pp.B(g, "din.menu.frame", [201.85, 1.7, Z0, 205.75, 2.8, Z0 + 0.025], mats.wood("menu_frame", "#8a5a3a", 0.5, 0.6), bevel=0.006)
    wood = mats.wood("shelf_wood", "#a87a50", 0.6, 0.5)
    cup = mats.flat("diner_mug", "#f2eee6", 0.35, 0.45)
    for y in (1.55, 2.05):
        Pp.B(g, "din.shelf", [194.4, y - 0.03, Z0, 198.2, y, Z0 + 0.25], wood, bevel=0.004)
        for k in range(14):
            x = 194.6 + k * 0.26
            if y > 2.0 and k % 3 == 2:
                Pp.CY(g, "din.shelfplate", (x, y, Z0 + 0.12), 0.1, 0.06, mats.flat("plate_white", "#f8f6f0", 0.35, 0.5), n=20, hull=0.002)
                continue
            Pp.LA(Pp.grp("din.shelfcup", (x, y, Z0 + 0.12), 0), "din.cup", [(0.0, 0.0), (0.035, 0.0), (0.045, 0.085), (0.04, 0.085), (0.03, 0.006), (0.0, 0.006)],
                  (0, 0, 0), cup, n=16, hull=0.002)
    # a warm strip light under the lower shelf (L_diner_backbar)
    Pp.light("diner_backbar", (196.3, 1.505, Z0 + 0.12), 60, "#ffe0b0", kind='AREA', size=(3.6, 0.1), on=ON)  # above the brewers' tops (1.49)
    clock("din.clock", (196.3, 2.6, Z0 + 0.02))
    # ceiling: three light panels (L_diner_panels, _b, _c) + four globe pendants over the booths
    pan = mats.glow("diner_panel", "#fff8ec", 4.0, light="diner_panels", base="#f6f2ea")
    hous = mats.metal("panel_frame", "#e8e4dc", 0.4, 0.2, metal_k=0.3)
    for k, x in enumerate((196.6, 200.0, 203.4)):
        nm = "diner_panels" + ("" if k == 0 else "_b" if k == 1 else "_c")
        for z in (-3.6, -0.6):
            Pp.B(g, "din.panel.frame", [x - 0.65, H - 0.04, z - 0.35, x + 0.65, H, z + 0.35], hous, bevel=0.004)
            p = Pp.B(g, "din.panel.glow", [x - 0.6, H - 0.045, z - 0.3, x + 0.6, H - 0.04, z + 0.3], pan, bevel=0, inked=False)
            p.visible_shadow = False
            Pp.light(nm, (x, H - 0.06, z), 260, "#fff4e4", kind='AREA', size=(1.2, 0.6), on=ON)
    glb = mats.glow("diner_globe", "#fff0d8", 5.0, light="diner_pendants", base="#f6ecd8")
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    for x in BOOTHS:
        pg = Pp.grp("din.pendant", (x, 2.25, 1.35), 0)
        Pp.CY(pg, "din.pendant.rod", (0, 0.18, 0), 0.006, H - 2.25 - 0.18, chrome, n=8, hull=0)
        Pp.LA(pg, "din.pendant.cap", [(0.0, 0.22), (0.06, 0.2), (0.08, 0.17), (0.0, 0.17)], (0, 0, 0), chrome, n=16, hull=0.002)
        b = Pp.LA(pg, "din.pendant.globe", [(0.0, -0.0), (0.08, 0.01), (0.12, 0.06), (0.12, 0.11), (0.08, 0.16), (0.04, 0.175), (0.0, 0.175)],
                  (0, 0, 0), glb, n=24, hull=0.003)
        b.visible_shadow = False
        Pp.light("diner_pendants", (x, 2.33, 1.35), 45, "#ffe8c8", 0.08, on=ON)
    # framed photos on the west wall, a coat rack by the door, a bell over it
    for k, (z, tex) in enumerate(((-2.4, "art_landscape"), (-1.5, "art_boat"))):
        Pp.picture(f"din.pic{k}", (X0 + 0.02, 1.8, z), 90, 0.55, 0.42, tex, frame="#8a5a3a")
    bell = mats.metal("brass", "#d8b050", 0.25, 0.2, metal_k=0.9, scratch=False)
    bg = Pp.grp("din.bell", (X1 - 0.12, 2.3, -1.3), 0)
    Pp.B(bg, "din.bell.arm", [0.0, 0.0, -0.01, 0.12, 0.02, 0.01], bell, bevel=0.003)
    Pp.LA(bg, "din.bell.b", [(0.0, -0.08), (0.04, -0.08), (0.035, -0.05), (0.02, -0.01), (0.0, 0.0)], (0, 0, 0), bell, n=16, hull=0.002)


def clock(name, loc):
    g = Pp.grp(name, loc, 0)
    face = mats.flat("clock_face", "#fbf6ea", 0.5)
    rim = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    c = geo.cyl(name + ".rim", (0, 0, 0), 0.22, 0.05, rim, n=32, loc=(0, 0, 0))
    c.rotation_euler[0] = math.radians(90)
    Pp.put(g, c, inked=True, hull=0.003)
    f = geo.cyl(name + ".face", (0, 0, 0), 0.2, 0.052, face, n=32, loc=(0, 0, 0))
    f.rotation_euler[0] = math.radians(90)
    Pp.put(g, f, inked=False)
    hand = mats.flat("car_trim", "#2a2a2e", 0.6, 0.3)
    for k in range(12):
        a = k * math.pi / 6
        Pp.B(g, name + ".tick", [0.17 * math.cos(a) - 0.006, 0.17 * math.sin(a) - 0.006, 0.052, 0.17 * math.cos(a) + 0.006, 0.17 * math.sin(a) + 0.006, 0.056], hand, bevel=0, inked=False)
    for L_, a, w in ((0.1, math.radians(60), 0.01), (0.15, math.radians(-30), 0.006)):    # ~ ten past seven
        h = geo.box(name + ".hand", [-w, 0.0, 0.055, w, L_, 0.058], hand)
        h.rotation_euler[1] = a
        Pp.put(g, h, inked=False)


def corner_things():
    # the jukebox against the west wall
    jg = Pp.grp("din.jukebox", (X0 + 0.38, 0.0, -0.4), 90)
    wood = mats.wood("juke_wood", "#7a4a2e", 0.5, 0.4, coat=0.4)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    prof = [(-0.3, 0.0), (0.3, 0.0), (0.3, 1.2)] + [(0.3 * math.cos(t), 1.2 + 0.3 * math.sin(t)) for t in [k * math.pi / 12 for k in range(1, 12)]] + [(-0.3, 1.2)]
    body = geo.loft_x("din.jukebox.body", [(z, y) for z, y in prof], -0.3, 0.3, [wood])
    body.rotation_euler[2] = math.radians(90)       # profile drawn in zy: turn so its face looks along +z of the group
    geo.round_edges(body, 0.02, 2, 30, 55)
    Pp.put(jg, body, inked=True, hull=0.005)
    jx = mats.sign("sign_jukebox", "jukebox.png", rough=0.4, emit=0.6)
    q = geo.quad("din.jukebox.titles", [(-0.24, 0.9, 0.31), (0.24, 0.9, 0.31), (0.24, 1.14, 0.31), (-0.24, 1.14, 0.31)], jx)
    Pp.put(jg, q, inked=False)
    for k, colr in enumerate(("#ffb040", "#7ad8e8")):
        gl = mats.glow("juke_glow_" + colr.strip("#"), colr, 3.0, base=colr)
        for s in (1, -1):
            Pp.B(jg, "din.jukebox.tube", [s * 0.27 - 0.025, 0.15 + k * 0.05, 0.28, s * 0.27 + 0.025, 1.15, 0.33], gl, bevel=0.01, inked=False)
    Pp.B(jg, "din.jukebox.grille", [-0.2, 0.15, 0.3, 0.2, 0.6, 0.315], mats.flat("radio_grill", "#5a4a3a", 0.8), bevel=0.004)
    for k in range(5):
        Pp.B(jg, "din.jukebox.bar", [-0.2, 0.18 + k * 0.09, 0.315, 0.2, 0.195 + k * 0.09, 0.322], chrome, bevel=0, inked=False)
    # two-top tables in the aisle with chairs
    for k, (x, z) in enumerate(((196.6, -1.15), (202.8, -1.15))):
        Pp.table_rect(f"din.twotop{k}", (x, 0.0, z), 0, 0.7, 0.7, 0.75, top="#f4ecdc", legs="#c8ccd0", r=0.02, apron=False)
        for s in (1, -1):
            Pp.chair(f"din.twochair{k}{s}", (x, 0.0, z + s * 0.55), 180 if s > 0 else 0, col="#d8806c")
        condiments(f"din.tcond{k}", x, z, 10 + k)
    # a plant in the south-west corner, a gumball machine by the door, a newspaper rack
    Pp.plant("din.plant", (X0 + 0.35, 0.0, 1.6), 0, pot="#e8dcc8", leaf="#5a9a5a", h=1.2, seed=8)
    gg = Pp.grp("din.gumball", (X1 - 0.35, 0.0, 0.5), 0)
    Pp.CY(gg, "din.gum.post", (0, 0.0, 0), 0.03, 0.8, chrome, n=10, hull=0.002)
    Pp.B(gg, "din.gum.base", [-0.1, 0.8, -0.1, 0.1, 0.95, 0.1], mats.plastic("gum_red", "#d84a4a", 0.35), bevel=0.02)
    Pp.LA(gg, "din.gum.globe", [(0.0, 0.95), (0.08, 0.96), (0.13, 1.05), (0.12, 1.14), (0.06, 1.2), (0.0, 1.21)], (0, 0, 0),
          mats.glass("glass_dome", "#e8f0f4", 0.12), n=24, hull=0)
    gum = ["#f2c43a", "#5ab8e8", "#e86ab0", "#8ad86a", "#f6f2ea"]
    for k in range(30):
        a, r_, y = R.uniform(0, 6.28), R.uniform(0, 0.1), R.uniform(0.97, 1.1)
        Pp.CY(gg, "din.gum.ball", (r_ * math.cos(a), y, r_ * math.sin(a)), 0.016, 0.03, mats.plastic("gum_" + gum[k % 5].strip("#"), gum[k % 5], 0.3), n=8, hull=0)


# --------------------------------------------------------------------------------------------- the street outside
def street():
    from .exterior import asphalt, street_lamp, tree
    conc = mats.textured("sidewalk", "tile_kitchen", tile=(3.0, 3.0), tint="#d0ccc4", mottle=0.06, rough=0.85)
    curb = mats.paint("curb", "#b8b4ac", plaster=0.3)
    geo.box("dst.sidewalk", [170.0, -0.06, Z1 + 0.2, 230.0, 0.0, 5.0], conc)["walkable"] = True
    cb = geo.box("dst.curb", [170.0, -0.2, 5.0, 230.0, 0.0, 5.15], curb); ink.edges(cb, angle=40)
    geo.box("dst.street", [170.0, -0.22, 5.15, 230.0, -0.15, 12.5], asphalt())
    lm = mats.flat("lane_paint", "#e8d890", 0.8)
    for x in range(172, 230, 6):
        geo.box("dst.lane", [x, -0.149, 8.77, x + 3.0, -0.148, 8.88], lm)
    cb2 = geo.box("dst.curb2", [170.0, -0.2, 12.5, 230.0, 0.0, 12.65], curb); ink.edges(cb2, angle=40)
    geo.box("dst.sidewalk2", [170.0, -0.06, 12.65, 230.0, 0.0, 15.0], conc)
    geo.box("dst.ground", [150.0, -0.1, -30.0, 250.0, -0.08, 60.0], mats.flat("dusk_ground", "#5a6a4a", 0.9))
    # the diner's own front: an awning over the windows
    aw = mats.textured("awning", "weave", tile=(0.05, 0.05), tint="#e8a090", mottle=0.05, rough=0.8, sheen=0.3)
    g = Pp.grp("dst.awning", (0, 0, 0), 0)
    V = [(194.2, 2.75, 2.2), (205.8, 2.75, 2.2), (205.8, 2.35, 3.1), (194.2, 2.35, 3.1)]
    a = geo.mesh("dst.awning.s", V, [[0, 1, 2, 3]], [aw], [(0, 0), (11.6, 0), (11.6, 1), (0, 1)])
    a.modifiers.new("t", 'SOLIDIFY').thickness = 0.02
    Pp.put(g, a, inked=True, angle=30)
    # storefronts across the street (facing the diner), lit windows, awnings, fascia signs
    shops = [(191.0, "#c8b8a0", "shop_hardware"), (197.5, "#e8c8b0", "shop_bakery"), (204.0, "#b8c0d0", "shop_books"),
             (210.5, "#d8c8a8", None), (184.5, "#b8a898", None)]
    for k, (x, col, sign) in enumerate(shops):
        storefront(f"dst.shop{k}", x, 15.2, 6.2, col, sign, k)
    for x in (196.0, 204.5):
        street_lamp(f"dst.lamp{int(x)}", (x, 0.0, 4.7), light_name="diner_street")
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.get("light") == "diner_street":
            for r in ("night", "morning", "day", "sunset"):
                o["on_" + r] = 0.0
            o["on_diner"] = 1.0
    for k, x in enumerate((186.0, 213.5, 220.0)):
        tree(f"dst.tree{k}", (x, 0, 14.0), h=5.0, r=1.6, col="#4f6f45", seed=40 + k)
    # parked cars at the curb
    Vh.car("dst.car_a", (198.0, -0.15, 6.15), 90, "sedan", col="#a8c8a0", plate="plate_jen", dyn="diner_car_a")
    Vh.car("dst.car_b", (203.3, -0.15, 6.1), 90, "hatch", col="#e8c87a", plate="plate_gloria", dyn="diner_car_b")


def storefront(name, x, z, w, col, sign, seed):
    sid = mats.textured("shop_" + col.strip("#"), "brick" if seed % 2 == 0 else "siding", tile=(1.2, 1.2), tint=col if seed % 2 else "#f2e6dc",
                        mottle=0.07, rough=0.85)
    trim = mats.wood("trim_f0ebe0", "#f0ebe0", tile=1.2, rough=0.45)
    g = Pp.grp(name, (x, 0.0, z), 0)
    Pp.B(g, name + ".facade", [-w / 2, 0.0, 0.0, w / 2, 5.2, 4.0], sid, bevel=0.0, inked=False)
    Pp.B(g, name + ".cornice", [-w / 2 - 0.1, 5.2, -0.15, w / 2 + 0.1, 5.45, 4.0], trim, bevel=0.01)
    lit = mats.glow(f"shopwin_{seed}", ["#ffd8a0", "#ffe6c0", "#ffcf90"][seed % 3], 1.6, base="#c8b090")
    Pp.B(g, name + ".window", [-w / 2 + 0.5, 0.5, -0.02, w / 2 - 1.6, 2.6, 0.0], lit, bevel=0.0, inked=True)
    Pp.B(g, name + ".door", [w / 2 - 1.3, 0.0, -0.02, w / 2 - 0.5, 2.3, 0.0], mats.flat("shop_door", "#4a3a3a", 0.6), bevel=0.0, inked=True)
    for k in range(2):        # upstairs windows (some lit)
        m = lit if (seed + k) % 2 else mats.glass("glass_window_dark", "#8a9ab0", 0.2, dark=0.6)
        Pp.B(g, name + ".upwin", [-w / 2 + 0.8 + k * 2.6, 3.2, -0.02, -w / 2 + 2.2 + k * 2.6, 4.6, 0.0], m, bevel=0.0, inked=True)
    if sign:
        sm = mats.sign("sign_" + sign, sign + ".png", rough=0.6, emit=0.3)
        q = geo.quad(name + ".sign", [(w / 2 - 0.3, 2.75, -0.03), (-w / 2 + 0.3, 2.75, -0.03), (-w / 2 + 0.3, 3.05 + 0.0, -0.03), (w / 2 - 0.3, 3.05, -0.03)], sm)
        Pp.put(g, q, inked=False)
    aw = mats.flat(f"shop_awning_{seed}", ["#3a6a5a", "#c86a5a", "#3a4a7a", "#d8a040", "#6a5a8a"][seed % 5], 0.8)
    V = [(-w / 2 + 0.3, 2.65, 0.0), (w / 2 - 0.3, 2.65, 0.0), (w / 2 - 0.3, 2.25, -1.0), (-w / 2 + 0.3, 2.25, -1.0)]
    a = geo.mesh(name + ".awning", V, [[0, 1, 2, 3]], [aw], [(0, 0), (1, 0), (1, 1), (0, 1)])
    a.modifiers.new("t", 'SOLIDIFY').thickness = 0.02
    Pp.put(g, a, inked=True, angle=30)
