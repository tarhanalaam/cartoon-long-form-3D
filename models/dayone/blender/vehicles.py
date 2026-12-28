"""Vehicles for Day One, all modelled here (no downloads): Gloria's boxy sedan, Jen's small hatchback and Frank's
father's old tow truck (a wrecker with a boom). Three.js coordinates; every vehicle is a group at `loc` turned by
`yaw`, nose toward local +z (yaw 0 = nose toward +z / the street, 180 = nose toward the house).

Each has a real engine bay under a hood that is its own dyn group (<car>_hood): the pivot is the hood's REAR edge
(at the windscreen), the hood opens by rotating about its local x axis (axis 'x', open_sign -1: a job's rot 55 lifts the front edge).
Wheels have tyres, rims and hubcaps; the cabin has dark glass, pillars, seats, a dash and a steering wheel; plates are
made-up signs (signs.py). Headlights/taillights glow when the car's L_<car>_lights light is on (off in every rig;
the shot switches it).
"""
import math

from . import geo, ink, mats, props as Pp
from .common import b as tob

INK_HULL = 0.007


# ---------------------------------------------------------------------------------------------- small helpers
def _body(g, name, prof, x0, x1, mat, taper=None, side_mat=None, cap_mat=0, mats_=None, bevel=0.025, hull=INK_HULL):
    ob = geo.loft_x(name, prof, x0, x1, mats_ or [mat], side_mat=side_mat, cap_mat=cap_mat, taper=taper)
    geo.round_edges(ob, bevel, 3, 30, 55)
    return Pp.put(g, ob, inked=bool(hull), hull=hull or None)


def _rbox(g, name, bb, mat, r=0.02, hull=0.004):
    ob = geo.box(name, bb, mat)
    geo.round_edges(ob, r, 2, 30, 55)
    return Pp.put(g, ob, inked=bool(hull), hull=hull or None)


def _clip(poly, z, keep_greater):
    """clip a polygon [(z, y)] by the line z = const (Sutherland-Hodgman)"""
    out = []
    n = len(poly)
    for i in range(n):
        a, b_ = poly[i], poly[(i + 1) % n]
        ina = (a[0] >= z) if keep_greater else (a[0] <= z)
        inb = (b_[0] >= z) if keep_greater else (b_[0] <= z)
        if ina:
            out.append(a)
        if ina != inb:
            t = (z - a[0]) / (b_[0] - a[0])
            out.append((z, a[1] + (b_[1] - a[1]) * t))
    return out


def _side_panel(g, name, poly, xfun, mat, out=0.004):
    """a flat panel (window glass, decal) following the slanted side of a tapered loft on both sides:
    poly [(z, y)], xfun(y) -> the half-width of the side there"""
    for s in (1, -1):
        V = [(s * (xfun(y) + out), y, z) for z, y in poly]
        F = [list(range(len(V)))] if s > 0 else [list(range(len(V) - 1, -1, -1))]
        uv = [(V[k][2], V[k][1]) for k in F[0]]
        ob = geo.mesh(f"{name}{'R' if s > 0 else 'L'}", V, F, [mat], uv)
        Pp.put(g, ob, inked=False)


def _ink_strip(g, name, a, b_, r=0.0035):
    """a short ink line from a to b (local three coords), as a thin box"""
    dx, dy, dz = b_[0] - a[0], b_[1] - a[1], b_[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    ob = geo.box(name, [-r, -r, 0.0, r, r, L], ink.ink_mat())
    ob.visible_shadow = False
    # orient +z(three) of the box along (a -> b)
    from mathutils import Vector
    d = Vector(tob((dx, dy, dz))).normalized()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(d)   # three +z = Blender -y
    ob.location = tob(a)
    ob.parent = g
    ob.matrix_parent_inverse.identity()
    ob.visible_diffuse = False; ob.visible_glossy = False
    return ob


def wheel(g, name, c, R=0.31, w=0.2, rim="#b8bcc0", tyre="#2a2a2e", hub="#d8dce0", side=1, style="cap"):
    """a wheel centred at c (local), axis along x; side = +1 right (+x) / -1 left: the outer face"""
    rub = mats.flat("tyre_rubber", tyre, 0.92, 0.12)
    rm = mats.metal("rim_" + rim.strip("#"), rim, 0.3, 0.2, metal_k=0.8, scratch=False)
    hb = mats.metal("hub_" + hub.strip("#"), hub, 0.22, 0.1, metal_k=0.9, scratch=False)
    hw = w / 2
    prof = [(R * 0.62, -hw), (R * 0.9, -hw), (R * 0.98, -hw * 0.75), (R, -hw * 0.25), (R, hw * 0.25), (R * 0.98, hw * 0.75),
            (R * 0.9, hw), (R * 0.62, hw)]
    t = geo.lathe(name + ".tyre", prof, (0, 0, 0), rub, n=36, loc=c)
    geo.outward(t)
    t.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, t, inked=True, hull=0.006)
    # tread grooves: thin dark rings
    rimp = [(0.0, side * (hw - 0.01)), (R * 0.62, side * (hw - 0.01)), (R * 0.64, side * (hw - 0.03))] if side > 0 else \
        [(R * 0.64, side * (hw - 0.03)), (R * 0.62, side * (hw - 0.01)), (0.0, side * (hw - 0.01))]
    rr = geo.lathe(name + ".rim", rimp, (0, 0, 0), rm, n=32, loc=c)
    rr.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, rr, inked=False)
    if style == "cap":
        cp = [(0.0, side * (hw + 0.012)), (R * 0.5, side * (hw + 0.004)), (R * 0.56, side * (hw - 0.012))] if side > 0 else \
            [(R * 0.56, side * (hw - 0.012)), (R * 0.5, side * (hw + 0.004)), (0.0, side * (hw + 0.012))]
        hc = geo.lathe(name + ".cap", cp, (0, 0, 0), hb, n=32, loc=c)
    else:   # truck: a deep steel wheel with a hub and lug nuts
        cp = [(0.0, side * (hw - 0.02)), (R * 0.22, side * (hw - 0.02)), (R * 0.24, side * (hw + 0.03)), (R * 0.12, side * (hw + 0.05)),
              (0.0, side * (hw + 0.05))]
        if side < 0:
            cp = cp[::-1]
        hc = geo.lathe(name + ".cap", cp, (0, 0, 0), hb, n=24, loc=c)
    geo.outward(hc)
    hc.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, hc, inked=True, hull=0.003)


def _plate(g, name, png, c, facing):
    """a plate on a little dark bracket, c = centre, facing +1 (+z, the front) / -1 (rear)"""
    m = mats.sign("sign_" + png, png + ".png", rough=0.5)
    zz = c[2] + facing * 0.004
    P_ = [(c[0] - 0.15 * facing, c[1] - 0.075, zz), (c[0] + 0.15 * facing, c[1] - 0.075, zz),
          (c[0] + 0.15 * facing, c[1] + 0.075, zz), (c[0] - 0.15 * facing, c[1] + 0.075, zz)]
    q = geo.quad(name, P_, m)
    Pp.put(g, q, inked=False)
    br = mats.flat("plate_bracket", "#2a2a2e", 0.7)
    Pp.B(g, name + ".br", [c[0] - 0.165, c[1] - 0.09, min(c[2], zz) - 0.002 if facing > 0 else c[2] - 0.0,
                          c[0] + 0.165, c[1] + 0.09, c[2] + (0.0 if facing > 0 else 0.002)], br, bevel=0.003, inked=True)


def _lamp(g, name, bb, col, light, k=5.0, base="#e8e4dc"):
    gl = mats.glow(f"lamp_{light}_{col.strip('#')}", col, k, light=light, base=base, off=0.0)
    ob = Pp.B(g, name, bb, gl, bevel=0.006, inked=True)
    ob.visible_shadow = False
    return ob


def _engine(g, name, c, w, l, hmax, big=False):
    """an engine bay's contents centred at c (local, floor of the bay), w = width across, l = length along; nothing
    rises above hmax (the clearance under the closed hood)"""
    blk = mats.metal("engine_block", "#4a4e54", 0.5, 0.4, metal_k=0.5)
    vc = mats.metal("valve_cover", "#3a5a8a" if big else "#2e3036", 0.35, 0.3, metal_k=0.6)
    blk2 = mats.flat("bay_black", "#24242a", 0.7, 0.3)
    hose = mats.flat("hose", "#1e1e22", 0.6, 0.35)
    cx, cy, cz = c
    ew, eh, el = w * 0.45, (hmax * 0.5 if not big else hmax * 0.47), l * 0.5
    k = hmax / 0.36
    _rbox(g, name + ".block", [cx - ew / 2, cy, cz - el / 2, cx + ew / 2, cy + eh, cz + el / 2], blk, 0.02)
    if big:          # a V: two valve covers leaning out
        for s in (1, -1):
            o = _rbox(g, name + ".vcover", [-0.09, -0.05, -el * 0.45, 0.09, 0.05, el * 0.45], vc, 0.03)
            o.location = tob((cx + s * ew * 0.3, cy + eh + 0.03, cz))
            o.rotation_euler[1] = math.radians(-s * 30)
        ac = Pp.LA(g, name + ".aircleaner", [(0.0, 0.0), (0.26, 0.0), (0.27, 0.03), (0.27, 0.1), (0.26, 0.12), (0.0, 0.13)],
                   (cx, cy + eh + 0.08, cz), mats.metal("air_cleaner", "#2a2c30", 0.3, 0.2), n=32, hull=0.004)
        Pp.CY(g, name + ".wingnut", (cx, cy + eh + 0.21, cz), 0.03, 0.03, mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False), n=10, hull=0.002)
    else:
        _rbox(g, name + ".vcover", [cx - ew * 0.4, cy + eh, cz - el * 0.42, cx + ew * 0.4, cy + eh + 0.07, cz + el * 0.42], vc, 0.025)
        Pp.CY(g, name + ".oilcap", (cx + ew * 0.2, cy + eh + 0.07, cz + el * 0.25), 0.03, 0.025, mats.plastic("cap_yellow", "#e8c43a"), n=12, hull=0.002)
        # air box + intake tube
        _rbox(g, name + ".airbox", [cx - w * 0.45, cy + 0.1 * k, cz - l * 0.05, cx - w * 0.22, cy + 0.3 * k, cz + l * 0.3], blk2, 0.03)
    # radiator at the front, fan shroud
    _rbox(g, name + ".radiator", [cx - w * 0.42, cy - 0.02, cz + l * 0.42, cx + w * 0.42, cy + hmax - 0.03, cz + l * 0.47], blk2, 0.01)
    rad = mats.metal("radiator_fins", "#5a5e64", 0.5, 0.2, metal_k=0.6)
    for kk in range(9):
        yy = cy + 0.02 + kk * (hmax - 0.08) / 9
        Pp.B(g, name + ".fin", [cx - w * 0.4, yy, cz + l * 0.415, cx + w * 0.4, yy + 0.012, cz + l * 0.42], rad, bevel=0, inked=False)
    # battery (black case, grey caps), coolant + washer reservoirs (translucent white), dipstick ring (yellow)
    bx, bz = cx + w * 0.3, cz + l * 0.18
    _rbox(g, name + ".battery", [bx - 0.1, cy + 0.1 * k, bz - 0.13, bx + 0.1, cy + 0.3 * k, bz + 0.13], mats.flat("battery", "#2a2a30", 0.6), 0.012)
    for dz, colr in ((-0.08, "#d8d8d8"), (0.08, "#e88a3a")):
        Pp.CY(g, name + ".term", (bx, cy + 0.3 * k, bz + dz), 0.018, 0.03, mats.flat("term_" + colr.strip("#"), colr, 0.5), n=10, hull=0.002)
    res = mats.plastic("reservoir", "#e8e4d4", 0.5, 0.3)
    _rbox(g, name + ".coolant", [cx - w * 0.44, cy + 0.13 * k, cz - l * 0.38, cx - w * 0.3, cy + 0.3 * k, cz - l * 0.18], res, 0.02)
    Pp.CY(g, name + ".coolcap", (cx - w * 0.37, cy + 0.3 * k, cz - l * 0.28), 0.03, 0.025, mats.plastic("cap_yellow", "#e8c43a"), n=12, hull=0.002)
    _rbox(g, name + ".washer", [cx + w * 0.3, cy + 0.1 * k, cz - l * 0.4, cx + w * 0.44, cy + 0.27 * k, cz - l * 0.22], mats.plastic("washer_blue", "#7ab0d8", 0.5), 0.02)
    Pp.LA(g, name + ".dip", [(0.018, 0.0), (0.03, 0.005), (0.03, 0.012), (0.018, 0.017)], (cx - ew * 0.55, cy + eh + 0.02, cz - el * 0.1),
          mats.plastic("cap_yellow", "#e8c43a"), n=12, hull=0.002)
    # hoses: upper radiator hose, heater hoses
    for (a, b_) in (((cx, cy + eh * 0.8, cz + el * 0.5), (cx + w * 0.1, cy + hmax - 0.08, cz + l * 0.42)),
                    ((cx - ew * 0.5, cy + eh * 0.6, cz - el * 0.3), (cx - w * 0.3, cy + eh * 0.7, cz - l * 0.45))):
        dx, dy, dz = b_[0] - a[0], b_[1] - a[1], b_[2] - a[2]
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        h = geo.cyl(name + ".hose", (0, 0, 0), 0.025, L, hose, n=10, loc=a)
        from mathutils import Vector
        h.rotation_mode = 'QUATERNION'
        h.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(tob((dx, dy, dz))).normalized())
        Pp.put(g, h, inked=True, hull=0.003)


def _interior(g, name, z_dash, z_seat, z_rear, hw, floor, belt, wheel_x=0.36, bench=True, col="#5a4a3a"):
    seat = mats.fabric("seat_" + col.strip("#"), col, tile=0.05, rough=0.95, sheen=0.3)
    dash = mats.flat("dash", "#2e2a2a", 0.7, 0.2)
    _rbox(g, name + ".dash", [-hw + 0.08, belt - 0.2, z_dash - 0.25, hw - 0.08, belt + 0.06, z_dash + 0.05], dash, 0.03, hull=0)
    for s in (1, -1):
        x = s * hw * 0.48
        _rbox(g, name + ".seat", [x - 0.24, floor + 0.25, z_seat - 0.28, x + 0.24, floor + 0.38, z_seat + 0.22], seat, 0.04, hull=0)
        bk = _rbox(g, name + ".back", [x - 0.23, 0.0, -0.06, x + 0.23, 0.62, 0.06], seat, 0.04, hull=0)
        bk.location = tob((0, floor + 0.36, z_seat - 0.3)); bk.rotation_euler[0] = math.radians(-12)
        _rbox(g, name + ".headrest", [x - 0.12, floor + 1.0, z_seat - 0.46, x + 0.12, floor + 1.16, z_seat - 0.38], seat, 0.03, hull=0)
    if bench:
        _rbox(g, name + ".bench", [-hw + 0.12, floor + 0.22, z_rear - 0.25, hw - 0.12, floor + 0.36, z_rear + 0.25], seat, 0.04, hull=0)
        _rbox(g, name + ".benchback", [-hw + 0.12, floor + 0.3, z_rear - 0.4, hw - 0.12, floor + 0.9, z_rear - 0.25], seat, 0.04, hull=0)
    sw = geo.lathe(name + ".wheel", [(0.17, -0.015), (0.19, 0.0), (0.17, 0.015), (0.15, 0.0)], (0, 0, 0), dash, n=24,
                   loc=(wheel_x, belt - 0.02, z_dash - 0.32))
    sw.rotation_euler = (math.radians(90 - 25), 0, 0)
    Pp.put(g, sw, inked=False)


# --------------------------------------------------------------------------------------------------- cars
CARS = {
    # Gloria's boxy 80s sedan
    "sedan": dict(L=4.6, W=1.74, zf=2.3, zr=-2.3, af=1.42, ar=-1.28, R=0.31, arch=0.39, bottom=0.2, hood=(0.93, 0.84),
                  trunk=0.94, zc=0.78, cab=[(-1.28, 0.94), (-0.86, 1.39), (0.22, 1.41), (0.86, 0.95)], zb=-0.22,
                  rearglass=True),
    # Jen's small, tired hatchback
    "hatch": dict(L=3.9, W=1.66, zf=1.95, zr=-1.95, af=1.25, ar=-1.18, R=0.29, arch=0.37, bottom=0.19, hood=(0.88, 0.8),
                  trunk=0.96, zc=0.68, cab=[(-1.92, 0.96), (-1.72, 1.43), (0.12, 1.45), (0.8, 0.9)], zb=-0.42,
                  rearglass=True),
}


def car(name, loc, yaw, style="sedan", col="#8fb4c8", plate="plate_gloria", seat="#5a4a3a", dyn=None):
    """a car as dyn_<name> (dyn = name by default) with its hood dyn_<name>_hood and light L_<name>_lights"""
    S = CARS[style]
    dyn = dyn or name
    g = Pp.grp(name, loc, yaw, dyn=dyn)
    paint = mats.carpaint("carpaint_" + col.strip("#"), col)
    trim = mats.flat("car_trim", "#2a2a2e", 0.6, 0.3)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    bay = mats.flat("engine_bay", "#2c2c30", 0.8, 0.2)
    gls = mats.glass("car_glass", "#9fb0bc", refl=0.14, dark=0.45)
    hw = S["W"] / 2
    zf, zr, zc, bot = S["zf"], S["zr"], S["zc"], S["bottom"]
    belt, hood_f = S["hood"]
    trunk = S["trunk"]
    ar_r, R = S["arch"], S["R"]
    acy = R
    light = name + "_lights"

    def arch(cz):
        pts = [(cz - ar_r, bot), (cz - ar_r, acy)]
        for k in range(1, 12):
            t = math.pi - math.pi * k / 12
            pts.append((cz + ar_r * math.cos(t), acy + ar_r * math.sin(t)))
        pts += [(cz + ar_r, acy), (cz + ar_r, bot)]
        return pts

    # rear lower body: cowl -> tail, with the rear arch
    prof = [(zc, bot), (zc, belt), (zr + 0.1, trunk), (zr, trunk - 0.07), (zr, bot + 0.12), (zr + 0.12, bot)]
    prof += arch(S["ar"])
    _body(g, name + ".body_rear", prof, -hw, hw, paint)
    # front: two fender walls (with the front arch), the bay box, the grille wall, the hood (dyn)
    # order: cowl -> hood line -> nose -> bottom, then the arch from front to back
    a_pts = arch(S["af"])[::-1]
    fprof = [(zc, bot), (zc, belt), (zf - 0.06, hood_f), (zf, hood_f - 0.06), (zf, bot + 0.12), (zf - 0.12, bot)] + a_pts
    for s in (1, -1):
        x0, x1 = (hw - 0.05, hw) if s > 0 else (-hw, -hw + 0.05)
        _body(g, f"{name}.fender{'R' if s > 0 else 'L'}", fprof, x0, x1, paint, bevel=0.012)
    bay_y = belt - 0.55
    inner = hw - 0.27
    Pp.B(g, name + ".bayfloor", [-hw + 0.05, bot + 0.05, zc, hw - 0.05, bay_y, zf - 0.07], bay, bevel=0.01, inked=False)
    for s in (1, -1):   # inner fender liners (dark), between the bay floor and the hood line
        Pp.B(g, name + ".liner", [s * inner - 0.02 if s > 0 else -hw + 0.05, bay_y, zc, hw - 0.05 if s > 0 else -inner + 0.02, belt - 0.03, zf - 0.07],
             bay, bevel=0.005, inked=False)
    # grille wall + grille + bumpers
    _rbox(g, name + ".nose", [-hw + 0.04, bot + 0.1, zf - 0.07, hw - 0.04, hood_f - 0.03, zf], paint, 0.015)
    gr = _rbox(g, name + ".grille", [-hw * 0.5, bot + 0.38, zf - 0.01, hw * 0.5, hood_f - 0.1, zf + 0.012], trim, 0.008, hull=0.003)
    for k in range(4):
        yy = bot + 0.41 + k * (hood_f - 0.1 - bot - 0.41) / 4
        Pp.B(g, name + ".gbar", [-hw * 0.48, yy, zf + 0.01, hw * 0.48, yy + 0.012, zf + 0.016], chrome, bevel=0, inked=False)
    _rbox(g, name + ".bumper_f", [-hw - 0.02, bot + 0.1, zf - 0.02, hw + 0.02, bot + 0.26, zf + 0.09], trim if style == "hatch" else chrome, 0.03)
    _rbox(g, name + ".bumper_r", [-hw - 0.02, bot + 0.12, zr - 0.09, hw + 0.02, bot + 0.28, zr + 0.02], trim if style == "hatch" else chrome, 0.03)
    # head + tail lights
    for s in (1, -1):
        xa, xb = (hw * 0.56, hw - 0.06) if s > 0 else (-hw + 0.06, -hw * 0.56)
        _lamp(g, name + ".head", [xa, hood_f - 0.2, zf - 0.01, xb, hood_f - 0.07, zf + 0.012], "#fff4d8", light, 8.0, "#e4e8ec")
        _lamp(g, name + ".blinker", [xa, bot + 0.3, zf + 0.0, xb, bot + 0.36, zf + 0.012], "#ffb040", light, 2.0, "#e8a040")
        _lamp(g, name + ".tail", [xa, trunk - 0.24, zr - 0.012, xb, trunk - 0.1, zr + 0.01], "#e8502a", light, 3.0, "#b8402a")
    # cabin (tapered), glass in front and back, pillars = the body colour around inset side windows
    cab = S["cab"]
    taper = (belt, cab[2][1], 0.86)
    nseg = len(cab)
    side_mat = [1 if S["rearglass"] else 0, 0, 1, 0][:nseg]
    _body(g, name + ".cabin", cab, -hw + 0.02, hw - 0.02, paint, taper=taper, side_mat=side_mat, cap_mat=0,
          mats_=[paint, gls], bevel=0.02)

    def xfun(y):
        t = min(1, max(0, (y - taper[0]) / (taper[1] - taper[0])))
        return (hw - 0.02) * (1 + (taper[2] - 1) * t)
    win = geo.inset_poly([(c_[0], c_[1]) for c_ in cab], 0.06)
    win = [(z, max(y, belt + 0.05)) for z, y in win]
    for part, keep in (("f", True), ("r", False)):
        poly = _clip(win, S["zb"] + (0.045 if keep else -0.045), keep)
        if len(poly) >= 3:
            _side_panel(g, f"{name}.win_{part}", poly, xfun, gls)
    # interior seen through the glass
    _interior(g, name + ".in", cab[-1][0] - 0.1, S["zb"] + 0.15, S["zb"] - 0.75, hw - 0.05, bot + 0.1, belt, wheel_x=hw * 0.48,
              bench=True, col=seat)
    # mirrors, door handles, door seams, a rub strip
    for s in (1, -1):
        x = s * (hw + 0.07)
        _rbox(g, name + ".mirror", [x - 0.05, belt + 0.06, cab[-1][0] - 0.22, x + 0.05, belt + 0.16, cab[-1][0] - 0.12], trim, 0.02, hull=0.003)
        Pp.B(g, name + ".mirror_arm", [min(s * hw, x) - 0.0, belt + 0.09, cab[-1][0] - 0.19, max(s * hw, x), belt + 0.12, cab[-1][0] - 0.16], trim, bevel=0.005)
        for zz in ((S["zb"] - 0.25,) if style == "hatch" else (S["zb"] - 0.3, S["zb"] + 0.55)):
            Pp.B(g, name + ".handle", [s * hw - 0.01, belt - 0.12, zz - 0.07, s * hw + 0.012, belt - 0.09, zz + 0.07], trim if style == "hatch" else chrome, bevel=0.004)
        seams = [cab[-1][0] - 0.02, S["zb"]] + ([] if style == "hatch" else [S["ar"] + ar_r + 0.12])
        for zz in seams:
            _ink_strip(g, name + ".seam", (s * (hw + 0.002), bot + 0.12, zz), (s * (hw + 0.002), belt, zz))
        Pp.B(g, name + ".rub", [s * hw - 0.01 if s > 0 else -hw - 0.012, bot + 0.3, S["ar"] + ar_r + 0.05,
                                s * hw + 0.012 if s > 0 else -hw + 0.01, bot + 0.36, S["af"] - ar_r - 0.05], trim, bevel=0.004)
    # wheels
    for z_ in (S["af"], S["ar"]):
        for s in (1, -1):
            wheel(g, f"{name}.wheel", (s * (hw - 0.13), R, z_), R, 0.19, rim="#9a9ea4", hub="#c8ccd0" if style == "sedan" else "#9aa0a8", side=s)
    # plates
    _plate(g, name + ".plate_f", plate, (0, bot + 0.18, zf + 0.09), 1)
    _plate(g, name + ".plate_r", plate, (0, trunk - 0.34, zr - 0.012), -1)
    # engine + hood (dyn): pivot at the hood's rear edge
    _engine(g, name + ".eng", (0, bay_y, (zc + zf) / 2 - 0.05), 2 * inner, zf - zc - 0.15, hood_f - 0.1 - bay_y)
    hg = Pp.grp(name + "_hood", (0, belt + 0.004, zc + 0.01), 0, dyn=name + "_hood")
    hg.parent = g; hg.matrix_parent_inverse.identity()
    Lh = zf - zc - 0.04
    hp = [(0.0, 0.0), (Lh - 0.06, hood_f - belt), (Lh, hood_f - belt - 0.035), (Lh, hood_f - belt - 0.06), (0.0, -0.03)]
    _body(hg, name + ".hood", hp, -hw + 0.01, hw - 0.01, paint, bevel=0.012)
    hg["axis"] = "x"; hg["open_sign"] = -1.0; hg["open_max"] = 60.0
    # headlight beams (off in every rig; the shot turns them on)
    for s in (1, -1):
        L_ = Pp.light(light, (s * hw * 0.75, hood_f - 0.14, zf + 0.05), 60, "#fff0d0", 0.05, kind='SPOT', spot=(60, 0.4),
                      on=dict(night=0.0, morning=0.0, day=0.0, sunset=0.0), rot=(math.radians(-95), 0, 0))
        L_.name = f"L_{light}" if s > 0 else f"L_{light}.b"
        L_.parent = g; L_.matrix_parent_inverse.identity(); L_.location = tob((s * hw * 0.75, hood_f - 0.14, zf + 0.05))
    return g


# --------------------------------------------------------------------------------------------------- the tow truck
def tow_truck(name, loc, yaw, col="#c99a3a", dyn="truck"):
    """the old wrecker (6.0 m): long hood with a V8 under the hood dyn (<dyn>_hood), a cab with the HALE AUTO door
    decal, a flat deck with toolboxes, the boom with winch cable and hook, dual rear wheels. Origin: the ground under
    the middle; nose +z."""
    g = Pp.grp(name, loc, yaw, dyn=dyn)
    paint = mats.carpaint("truckpaint_" + col.strip("#"), col, rough=0.45)
    white = mats.carpaint("truckpaint_roof", "#ece6d6", rough=0.45)
    dark = mats.metal("truck_dark", "#34363a", 0.5, 0.45, metal_k=0.6)
    chrome = mats.metal("chrome", "#d8dce0", 0.15, 0.05, 0.95, False)
    trim = mats.flat("car_trim", "#2a2a2e", 0.6, 0.3)
    bay = mats.flat("engine_bay", "#2c2c30", 0.8, 0.2)
    gls = mats.glass("car_glass", "#9fb0bc", refl=0.14, dark=0.45)
    deckm = mats.metal("deck_plate", "#6a6c70", 0.45, 0.5, metal_k=0.7)
    hw = 1.05
    zf, zc = 2.95, 0.95
    belt, hood_f = 1.42, 1.36
    R, ar_r, acy = 0.46, 0.56, 0.46
    light = dyn + "_lights"

    def arch(cz, r=ar_r, base=0.55):
        pts = [(cz - r, base), (cz - r, acy)]
        for k in range(1, 14):
            t = math.pi - math.pi * k / 14
            pts.append((cz + r * math.cos(t), acy + r * math.sin(t)))
        return pts + [(cz + r, acy), (cz + r, base)]
    # frame rails
    for s in (1, -1):
        Pp.B(g, name + ".rail", [s * 0.45 - 0.07, 0.55, -3.0, s * 0.45 + 0.07, 0.8, 2.8], dark, bevel=0.01)
    # front fenders (walls with the arch) + bay + nose
    fprof = [(zc, 0.55), (zc, belt), (zf - 0.08, hood_f), (zf, hood_f - 0.1), (zf, 0.62), (zf - 0.15, 0.55)] + arch(2.05)[::-1]
    for s in (1, -1):
        x0, x1 = (hw - 0.07, hw) if s > 0 else (-hw, -hw + 0.07)
        _body(g, f"{name}.fender{'R' if s > 0 else 'L'}", fprof, x0, x1, paint, bevel=0.02, hull=0.008)
    bay_y = 0.62
    Pp.B(g, name + ".bayfloor", [-hw + 0.07, 0.6, zc, hw - 0.07, bay_y, zf - 0.1], bay, bevel=0.01, inked=False)
    for s in (1, -1):
        Pp.B(g, name + ".liner", [hw - 0.3 if s > 0 else -hw + 0.07, bay_y, zc, hw - 0.07 if s > 0 else -hw + 0.3, belt - 0.04, zf - 0.1],
             bay, bevel=0.005, inked=False)
    _rbox(g, name + ".nose", [-hw + 0.06, 0.6, zf - 0.1, hw - 0.06, hood_f - 0.04, zf], paint, 0.02, hull=0.006)
    _rbox(g, name + ".grille_s", [-0.52, 0.66, zf - 0.02, 0.52, 1.3, zf + 0.03], chrome, 0.02, hull=0.004)
    Pp.B(g, name + ".grille", [-0.46, 0.71, zf + 0.0, 0.46, 1.25, zf + 0.035], trim, bevel=0.004)
    for k in range(7):
        x = -0.4 + k * 0.8 / 6
        Pp.B(g, name + ".gbar", [x - 0.012, 0.73, zf + 0.03, x + 0.012, 1.23, zf + 0.045], chrome, bevel=0, inked=False)
    _rbox(g, name + ".bumper_f", [-hw - 0.08, 0.5, zf + 0.0, hw + 0.08, 0.72, zf + 0.15], chrome, 0.03, hull=0.005)
    for s in (1, -1):        # round headlights with chrome bezels on the fender fronts
        x = s * 0.8
        bz = Pp.LA(g, name + ".bezel", [(0.0, 0.0), (0.13, 0.0), (0.14, 0.03), (0.11, 0.05)], (0, 0, 0), chrome, n=28, hull=0.003)
        bz.location = tob((x, 1.02, zf - 0.01)); bz.rotation_euler = (math.radians(90), 0, 0)
        gl = mats.glow("lamp_" + light + "_head", "#fff4d8", 8.0, light=light, base="#e8ecf0", off=0.0)
        hl = Pp.LA(g, name + ".headlamp", [(0.0, 0.055), (0.1, 0.045), (0.11, 0.03)], (0, 0, 0), gl, n=28, hull=0)
        hl.location = tob((x, 1.02, zf - 0.01)); hl.rotation_euler = (math.radians(90), 0, 0); hl.visible_shadow = False
        Pp.B(g, name + ".blinker", [x - 0.07, 0.8, zf - 0.005, x + 0.07, 0.86, zf + 0.02],
             mats.glow("lamp_" + light + "_amber", "#ffb040", 2.0, light=light, base="#e0a040"), bevel=0.005)
    # cab
    cab = [(-0.75, 0.62), (-0.75, 2.22), (-0.66, 2.3), (0.52, 2.3), (0.92, belt + 0.03), (0.92, 0.62)]
    taper = (1.45, 2.3, 0.94)
    _body(g, name + ".cab", cab, -hw, hw, paint, taper=taper, side_mat=[0, 0, 0, 1, 0, 0], mats_=[paint, gls], bevel=0.03, hull=0.008)
    _body(g, name + ".roof", [(-0.7, 2.2), (-0.62, 2.33), (0.48, 2.33), (0.52, 2.27)], -hw + 0.06, hw - 0.06, white, bevel=0.02, hull=0.005)

    def xfun(y):
        t = min(1, max(0, (y - taper[0]) / (taper[1] - taper[0])))
        return hw * (1 + (taper[2] - 1) * t)
    win = geo.inset_poly([(-0.75, 1.5), (-0.75, 2.22), (0.52, 2.22), (0.86, 1.5)], 0.07)
    for part, keep, zz in (("f", True, -0.05), ("r", False, -0.12)):
        poly = _clip(win, zz, keep)
        if len(poly) >= 3:
            _side_panel(g, f"{name}.win_{part}", poly, xfun, gls)
    m_rw = geo.quad(name + ".rearwin", [(0.7, 1.6, -0.754), (-0.7, 1.6, -0.754), (-0.7, 2.1, -0.754), (0.7, 2.1, -0.754)], gls)
    Pp.put(g, m_rw, inked=False)
    from .common import SIGNS
    door = mats.decal("decal_truck_door", "truck_door.png", folder=SIGNS, alpha=True, rough=0.5)
    for s in (1, -1):
        x = s * (hw + 0.004)
        P_ = [(x, 0.86, 0.5 if s > 0 else -0.35), (x, 0.86, -0.35 if s > 0 else 0.5), (x, 1.3, -0.35 if s > 0 else 0.5), (x, 1.3, 0.5 if s > 0 else -0.35)]
        q = geo.quad(name + ".doordecal", P_, door)
        Pp.put(g, q, inked=False)
        _ink_strip(g, name + ".seam", (s * (hw + 0.003), 0.66, 0.88), (s * (hw + 0.003), 1.45, 0.88))
        _ink_strip(g, name + ".seam", (s * (hw + 0.003), 0.66, -0.62), (s * (hw + 0.003), 1.45, -0.62))
        Pp.B(g, name + ".handle", [s * hw - 0.01, 1.36, -0.5, s * hw + 0.015, 1.39, -0.36], chrome, bevel=0.004)
        Pp.B(g, name + ".step", [s * hw - 0.02 if s > 0 else -hw - 0.14, 0.55, -0.7, s * hw + 0.14 if s > 0 else -hw + 0.02, 0.6, 0.85], deckm, bevel=0.008)
        # west-coast mirror on two rods
        mx = s * (hw + 0.22)
        _rbox(g, name + ".mirror", [mx - 0.04, 1.55, 0.55, mx + 0.04, 1.95, 0.65], trim, 0.02, hull=0.003)
        for yy in (1.6, 1.9):
            Pp.B(g, name + ".mrod", [min(s * hw, mx), yy, 0.58, max(s * hw, mx), yy + 0.018, 0.6], chrome, bevel=0, inked=False)
    # roof light bar (amber domes)
    Pp.B(g, name + ".lightbar", [-0.6, 2.33, -0.2, 0.6, 2.4, 0.0], dark, bevel=0.01)
    amb = mats.glow("truck_beacon", "#ffaa30", 3.0, light="truck_beacon", base="#e89a30", off=0.0)
    for x in (-0.45, 0.45):
        dm = Pp.LA(g, name + ".beacon", [(0.0, 0.0), (0.09, 0.0), (0.09, 0.08), (0.06, 0.13), (0.0, 0.14)], (x, 2.4, -0.1), amb, n=16, hull=0.003)
        dm.visible_shadow = False
    # interior (seen through the windscreen and side glass)
    _interior(g, name + ".in", 0.82, 0.1, 0.0, hw - 0.08, 0.62, belt, wheel_x=0.42, bench=False, col="#6a4a32")
    # deck
    Pp.B(g, name + ".deck", [-hw, 0.95, -3.0, hw, 1.05, -0.8], deckm, bevel=0.01)
    for s in (1, -1):
        Pp.B(g, name + ".siderail", [s * hw - 0.05 if s > 0 else -hw, 1.05, -3.0, s * hw if s > 0 else -hw + 0.05, 1.3, -0.85], paint, bevel=0.01)
        tb = [0.72, 0.58, -1.05, hw, 0.94, -0.85] if s > 0 else [-hw, 0.58, -1.05, -0.72, 0.94, -0.85]
        Pp.B(g, name + ".toolbox", tb, deckm, bevel=0.01)
        tb2 = [0.6, 0.6, -2.95, hw, 0.94, -2.3] if s > 0 else [-hw, 0.6, -2.95, -0.6, 0.94, -2.3]
        Pp.B(g, name + ".toolbox2", tb2, deckm, bevel=0.01)
        _ink_strip(g, name + ".tbseam", (s * (hw + 0.002), 0.62, -2.62), (s * (hw + 0.002), 0.9, -2.62))
    Pp.B(g, name + ".headboard", [-hw + 0.02, 1.05, -0.82, hw - 0.02, 1.95, -0.77], dark, bevel=0.01)
    for x in (-0.9, -0.3, 0.3, 0.9):
        Pp.B(g, name + ".hb_slot", [x - 0.18, 1.2, -0.84, x + 0.18, 1.8, -0.82], trim, bevel=0, inked=False)
    # boom: turret, arm, lift cylinder, winch drum, cable, hook
    Pp.B(g, name + ".turret", [-0.3, 1.05, -1.45, 0.3, 1.5, -1.0], paint, bevel=0.02)
    piv = (0.0, 1.45, -1.25)
    tip = (0.0, 2.55, -3.1)
    dy, dz = tip[1] - piv[1], tip[2] - piv[2]
    Lb = math.hypot(dy, dz)
    arm = geo.box(name + ".boom", [-0.1, -0.12, 0.0, 0.1, 0.12, Lb], paint)
    geo.round_edges(arm, 0.015, 2, 30, 55)
    from mathutils import Vector
    arm.rotation_mode = 'QUATERNION'
    arm.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(Vector(tob((0.0, dy, dz))).normalized())
    Pp.put(g, arm, inked=True, hull=0.006)
    arm.location = tob(piv)
    _cyl_between(g, name + ".liftcyl", (0.0, 1.05, -2.2), (0.0, 2.0, -2.2 + 0.0), 0.06, dark)
    _cyl_between(g, name + ".liftrod", (0.0, 1.6, -2.2), (0.0, 2.05, -2.25), 0.035, chrome)
    wd = geo.cyl(name + ".winch", (0, 0, 0), 0.14, 0.4, dark, n=20, loc=(-0.2, 1.62, -1.25))
    wd.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, wd, inked=True, hull=0.004)
    cable = mats.metal("cable", "#4a4c50", 0.5, 0.3)
    _cyl_between(g, name + ".cable", (0.0, 1.7, -1.3), (0.0, 2.55, -3.1), 0.01, cable, hull=0)
    _cyl_between(g, name + ".cable2", (0.0, 2.52, -3.14), (0.0, 1.35, -3.14), 0.01, cable, hull=0)
    Pp.B(g, name + ".sheave", [-0.06, 2.45, -3.22, 0.06, 2.62, -3.02], dark, bevel=0.02)
    hk = geo.lathe(name + ".hook", [(0.05, -0.02), (0.075, 0.0), (0.05, 0.02), (0.035, 0.0)], (0, 0, 0), chrome, n=20, loc=(0.0, 1.26, -3.14))
    hk.rotation_euler = (0, math.radians(90), 0)
    Pp.put(g, hk, inked=True, hull=0.003)
    Pp.B(g, name + ".hookblock", [-0.04, 1.32, -3.18, 0.04, 1.42, -3.1], dark, bevel=0.01)
    # rear: crossbar with tail lights, folded wheel-lift
    Pp.B(g, name + ".rearbar", [-hw, 0.7, -3.08, hw, 0.92, -2.98], dark, bevel=0.01)
    for s in (1, -1):
        _lamp(g, name + ".tail", [s * 0.8 - 0.12, 0.76, -3.09, s * 0.8 + 0.12, 0.86, -3.07], "#e8502a", light, 3.0, "#b8402a")
    Pp.B(g, name + ".lift", [-0.6, 0.5, -3.3, 0.6, 0.62, -3.0], dark, bevel=0.01)
    _plate(g, name + ".plate_r", "plate_truck", (0, 0.81, -3.09), -1)
    # wheels (singles front, duals rear) + rear fenders
    for s in (1, -1):
        wheel(g, name + ".wheel", (s * (hw - 0.2), R, 2.05), R, 0.26, rim="#d8d4cc", hub="#c8ccd0", side=s, style="truck")
        for x_ in (hw - 0.17, hw - 0.43):
            wheel(g, name + ".wheel", (s * x_, R, -1.75), R, 0.24, rim="#d8d4cc", hub="#c8ccd0", side=s if x_ > 0.7 else -s, style="truck")
        Pp.B(g, name + ".rfender", [hw - 0.55, 0.95, -2.35, hw + 0.04, 1.0, -1.15] if s > 0 else [-hw - 0.04, 0.95, -2.35, -hw + 0.55, 1.0, -1.15],
             deckm, bevel=0.008)
    # engine + hood
    _engine(g, name + ".eng", (0, bay_y, (zc + zf) / 2 - 0.05), 2 * (hw - 0.3), zf - zc - 0.2, hood_f - 0.1 - bay_y, big=True)
    hg = Pp.grp(dyn + "_hood", (0, belt + 0.004, zc + 0.01), 0, dyn=dyn + "_hood")
    hg.parent = g; hg.matrix_parent_inverse.identity()
    Lh = zf - zc - 0.06
    hp = [(0.0, 0.0), (Lh - 0.08, hood_f - belt), (Lh, hood_f - belt - 0.04), (Lh, hood_f - belt - 0.07), (0.0, -0.035)]
    _body(hg, name + ".hood", hp, -hw + 0.02, hw - 0.02, paint, bevel=0.015, hull=0.007)
    hg["axis"] = "x"; hg["open_sign"] = -1.0; hg["open_max"] = 60.0
    for s in (1, -1):
        L_ = Pp.light(light, (s * 0.8, 1.02, zf + 0.08), 90, "#fff0d0", 0.06, kind='SPOT', spot=(60, 0.4),
                      on=dict(night=0.0, morning=0.0, day=0.0, sunset=0.0), rot=(math.radians(-95), 0, 0))
        L_.name = f"L_{light}" if s > 0 else f"L_{light}.b"
        L_.parent = g; L_.matrix_parent_inverse.identity(); L_.location = tob((s * 0.8, 1.02, zf + 0.08))
    return g


def _cyl_between(g, name, a, b_, r, mat, hull=0.003):
    from mathutils import Vector
    dx, dy, dz = b_[0] - a[0], b_[1] - a[1], b_[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    h = geo.cyl(name, (0, 0, 0), r, L, mat, n=12, loc=a)
    h.rotation_mode = 'QUATERNION'
    h.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(tob((dx, dy, dz))).normalized())
    return Pp.put(g, h, inked=bool(hull), hull=hull or None)
