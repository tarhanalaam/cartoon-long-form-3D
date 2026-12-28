"""Shared constants and helpers for the Day One Blender world (no bpy: imported by Blender scripts and plain Python).

Coordinates: every json the lead reads (marks, ground, layout, jobs) is in the contracts' convention: metres, y up,
+x = east, +z = south (toward the street), yaw in degrees about +y, 0 = facing +z. Blender is z up. One conversion,
applied when geometry is created (no rotated root empty):
    three (x, y, z)  ->  Blender (x, -z, y)
    yaw about three +y  ==  rotation about Blender +z by the same angle.
"""
import json
import math
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent                 # models/dayone/blender
SERIES = HERE.parent                                   # models/dayone
ROOT = SERIES.parent.parent                            # project root
ASSETS = ROOT / "models" / "assets" / "dayone" / "blender"
TEX = ASSETS / "tex"
SIGNS = ASSETS / "signs"
BLEND = ASSETS / "world.blend"
EP = ROOT / "video_1"
TMP = EP / "tmp" / "world"
LOCK = EP / "tmp" / "coord" / "gpu.lock"

BLENDER = os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")

FRAME = json.loads((ROOT / "models" / "frame.json").read_text())   # {"w", "h", "fps"}
RIGS = ("night", "morning", "day", "sunset", "diner")
SETS = ("home", "diner")
DINER_X = 200.0


def b(p):
    """three (x, y, z) -> Blender (x, y, z)"""
    return (p[0], -p[2], p[1])


def t(p):
    """Blender (x, y, z) -> three (x, y, z)"""
    return (p[0], p[2], -p[1])


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexrgb(h):
    """'#rrggbb' -> sRGB floats 0..1"""
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hexcol(h, a=1.0):
    """'#rrggbb' (sRGB) -> linear RGBA (what Blender colour sockets want)"""
    if not isinstance(h, str):
        return tuple(h) + ((a,) if len(h) == 3 else ())
    r, g, bb = hexrgb(h)
    return (srgb2lin(r), srgb2lin(g), srgb2lin(bb), a)


def fov_to_lens(fov_deg, sensor_h=24.0):
    """vertical fov (degrees) -> focal length (mm) on a vertical-fit sensor of height sensor_h"""
    return (sensor_h / 2) / math.tan(math.radians(fov_deg) / 2)


def write_json(path, obj, indent=1):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=indent))
    os.replace(tmp, path)
