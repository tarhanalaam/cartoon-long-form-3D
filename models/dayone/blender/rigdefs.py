"""The time-of-day rig numbers (no bpy, so jobs.py can hash them into the plate keys).

lightK: per-rig multipliers on practical lights' power (balance rooms per rig without rebuilding the world).
PLATE_KEYS: the values that change a Cycles plate; exposure / look_sat / bloom act only after it (LUTs, den bloom).
"""
import hashlib
import json

RIGS = {
    "night": dict(sun=(0.35, 0.55, 0.76), sunCol="#a48cff", sunI=0.35, sunAngle=2.0,
                  sky=["#3a2450", "#33205a", "#2a1e58", "#1e1846", "#140f30"], skyE=[0, 4, 10, 22, 50], env=0.35,
                  cloud=("#5a3a76", "#30245a"), amb="#a070c4", ambK=0.22, exposure=0.15, envTint="#c8a0ff", look_sat=1.0,
                  bloom=0.6),
    "morning": dict(sun=(0.62, 0.34, 0.71), sunCol="#ffb978", sunI=4.2, sunAngle=1.0,
                    sky=["#ffe0bc", "#f8d2bc", "#dcd0e6", "#b4cdee", "#90b6e8"], skyE=[0, 4, 10, 22, 50], env=1.4,
                    cloud=("#fff4e6", "#e0c0cc"), amb="#f6d2b4", ambK=0.32, exposure=1.0, envTint="#ffd4b0", look_sat=0.95, bloom=0.35),
    "day": dict(sun=(-0.48, 0.48, 0.73), sunCol="#ffe2b8", sunI=4.0, sunAngle=1.0,
                sky=["#d8e8f4", "#bcd6f0", "#94bce8", "#74a6e0", "#5a92d8"], skyE=[0, 4, 10, 22, 50], env=1.6,
                cloud=("#ffffff", "#ccd4ea"), amb="#f0dcc8", ambK=0.36, exposure=1.3, envTint="#ffe2c4", look_sat=0.95, bloom=0.3),
    "sunset": dict(sun=(-0.72, 0.14, 0.68), sunCol="#ff7a42", sunI=4.5, sunAngle=1.5,
                   sky=["#ffb27a", "#f48c7c", "#d8708e", "#8a5a92", "#4a3a6e"], skyE=[0, 5, 12, 25, 50], env=0.6,
                   cloud=("#ffc4a0", "#a87ab8"), amb="#c07aa8", ambK=0.26, exposure=0.5, envTint="#ffb0a0", look_sat=1.0, bloom=0.6),
    "diner": dict(sun=(0.3, 0.12, 0.95), sunCol="#ff9a6a", sunI=0.6, sunAngle=2.0,
                  sky=["#f0a88a", "#c88aa0", "#8a7aa8", "#5a5a8a", "#34345e"], skyE=[0, 4, 10, 22, 50], env=0.35,
                  cloud=("#e8a898", "#6a5a88"), amb="#f0e8dc", ambK=0.30, exposure=0.5, envTint="#fff0e0", look_sat=0.85, bloom=0.3),
}


# calibrated 2026-12-23: light-group solve against the reference's luma per room (video_1/tmp/world/cal_solve.py);
# look_sat set by eye between the solve (reference saturation) and the cartoon palette (the full solve dulled sunset)
CAL = {
    'night': {"ambK": 0.14, "sunI": 0.401, "exposure": 0.117, "look_sat": 0.72, "lightK": {"bath_mirror": 0.15, "fridge_glow": 1.075, "garage_lamp": 1.642, "hall_bulb": 0.485, "kitchen_pendant": 2.47, "living_lamp": 0.373, "porch_light": 0.841, "rosie_nightlight": 1.453, "street_lamp": 0.974}},
    'morning': {"ambK": 0.416, "sunI": 5.816, "exposure": 0.573, "look_sat": 0.85, "lightK": {"bath_mirror": 0.298, "fridge_glow": 1.027, "garage_lamp": 0.818, "garage_tubes": 0.381}},
    'day': {"ambK": 0.457, "sunI": 2.002, "exposure": 0.366, "look_sat": 0.9, "lightK": {"garage_lamp": 0.889, "garage_tubes": 0.414}},
    'sunset': {"ambK": 0.32, "sunI": 2.252, "exposure": 0.126, "look_sat": 0.8, "lightK": {"bath_mirror": 0.15, "fridge_glow": 1.12, "garage_lamp": 1.65, "hall_bulb": 0.757, "kitchen_pendant": 3.0, "living_lamp": 0.576, "porch_light": 0.953, "rosie_nightlight": 1.127, "street_lamp": 0.372}},
    'diner': {"ambK": 0.137, "sunI": 0.6, "exposure": -0.509, "look_sat": 0.8, "lightK": {"diner_backbar": 0.908, "diner_kitchen": 0.803, "diner_panels": 0.377, "diner_panels_b": 0.341, "diner_panels_c": 0.406, "diner_pendants": 0.655, "diner_street": 0.944}},
}
for _r, _c in CAL.items():
    RIGS[_r].update(_c)


PLATE_KEYS = ("sun", "sunCol", "sunI", "sunAngle", "sky", "skyE", "env", "cloud", "amb", "ambK", "envTint", "lightK")


def light_k(rig, name):
    return float(RIGS[rig].get("lightK", {}).get(name, 1.0))


def rig_stamp(rig):
    r = RIGS[rig]
    return hashlib.sha1(json.dumps({k: r.get(k) for k in PLATE_KEYS}, sort_keys=True).encode()).hexdigest()[:10]
