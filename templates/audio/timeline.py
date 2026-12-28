"""The picture timeline, as the sound sees it: shots, scenes, lines, phone overlays and the story's event times.

video_1 (long form): the shot plan comes from the story code: video_1/tmp/export/shots.json is written by
video_N/tmp/check/sound_index.ts (template: templates/audio/sound_index.ts) (re-run it after any story or timing change). Scenes, lines and overlays come from
voice/scenes.json, voice/lines.json and tmp/overlays.json, so every sound lands on its line, shot or phone.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)  # video_N/
EXPORT_INDEX = os.path.join(VIDEO, "tmp", "export", "shots.json")
WORDS = os.path.join(VIDEO, "voice", "words.json")
LINES_JSON = os.path.join(VIDEO, "voice", "lines.json")
SCENES_JSON = os.path.join(VIDEO, "voice", "scenes.json")
OVERLAYS_JSON = os.path.join(VIDEO, "tmp", "overlays.json")
INPUTS = [WORDS, LINES_JSON, SCENES_JSON, OVERLAYS_JSON]  # everything besides the index that times a sound (cache key)

FPS = 30
if not os.path.exists(EXPORT_INDEX):
    raise SystemExit(f"no shot index at {EXPORT_INDEX}: run video_N/tmp/check/sound_index.ts (template: templates/audio/sound_index.ts) first")
_index = json.load(open(EXPORT_INDEX, encoding="utf-8"))
TOTAL = int(_index["total"])  # frames
DUR = TOTAL / FPS  # seconds: the length of every stem and of the mix
SHOTS = {s["id"]: (s["a"], s["b"]) for s in _index["shots"]}  # id -> (first frame, end frame)
SHOT_INFO = {s["id"]: s for s in _index["shots"]}  # id -> {scene, t (kind), what (cam / who / room)}
LINES = {l["id"]: l for l in json.load(open(LINES_JSON, encoding="utf-8"))}
_sc = json.load(open(SCENES_JSON, encoding="utf-8"))
SCENES = _sc["scenes"]  # [{scene, start, end, place, time, ...}]
END_CARD = float(_sc["endCard"])
OVERLAYS = json.load(open(OVERLAYS_JSON, encoding="utf-8"))
XFADE = {s["id"]: s.get("xf", 0) for s in _index["shots"] if s.get("xf")}  # crossfade INTO a shot, frames
FLASHES = [f / FPS for f in _index.get("flash", [])]  # white-flash times (s)

# ---- story events: name -> time in seconds (or a list of times), e.g. {"impact": 12.40, "hits": [30.1, 30.6]}
EVENTS = {}


# ---- helpers for sfx.py / music.py


def line(lid):
    """(start, end) of a line in seconds"""
    return float(LINES[lid]["start"]), float(LINES[lid]["end"])


def scene(n):
    """(start, end) of scene n in seconds"""
    s = next(x for x in SCENES if x["scene"] == n)
    return float(s["start"]), float(s["end"])


def cam(name, n=None, k=0):
    """(start, end) of the k-th shot from cam/insert `name` (in scene n if given)"""
    hits = [i for i, s in SHOT_INFO.items() if s["what"] == name and (n is None or s["scene"] == n)]
    return shot_t(hits[k])


def phone(kind, k=0):
    """(start, end) of the k-th phone overlay of screen type `kind`"""
    hits = [o for o in OVERLAYS if o["kind"] == "phone" and o["screen"]["type"] == kind]
    return float(hits[k]["start"]), float(hits[k]["end"])


def fr(f):
    """frame -> seconds"""
    return f / FPS


def shot_t(shot_id):
    """(start, end) of a shot in seconds"""
    a, b = SHOTS[shot_id]
    return fr(a), fr(b)


def shot_at(t):
    """the shot on screen at time t (the last shot past the end)"""
    f = t * FPS
    for shot_id, (a, b) in SHOTS.items():
        if a <= f < b:
            return shot_id
    return list(SHOTS)[-1]


def cut_times():
    """start time of every shot after the first, with its crossfade length in seconds (0 = hard cut)"""
    ids = list(SHOTS)
    return [(fr(SHOTS[i][0]), XFADE.get(i, 0) / FPS) for i in ids[1:]]


def ease_out(u):
    """quartic ease-out of u in [0, 1] (fades, swells)"""
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 4


def interp(points, x):
    """piecewise-linear value of [(x, y), ...] at x (an automation curve)"""
    return float(np.interp(x, [p[0] for p in points], [p[1] for p in points]))


def words(path=WORDS):
    """the voice's words.json (scripts/word_times.py): [{"word", "start", "end", ...}]"""
    return json.load(open(path, encoding="utf-8"))
