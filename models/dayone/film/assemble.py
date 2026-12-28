"""Frames -> the finished film: fades, dim + blur behind the phones, end-card dim, overlay, sound, in one encode.

usage: py models/dayone/film/assemble.py <film dir> <overlay.mov> <mix.wav> <out.mp4> [--from F] [--to F] [--check]
  --check   only report missing or unreadable frames
"""
import argparse, json, subprocess, sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

FPS = 30
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("film"); ap.add_argument("overlay"); ap.add_argument("mix"); ap.add_argument("out")
ap.add_argument("--from", dest="a", type=int, default=0); ap.add_argument("--to", dest="b", type=int, default=None); ap.add_argument("--check", action="store_true")
A = ap.parse_args()
film = Path(A.film); shots = json.loads((film / "shots.json").read_text())
sc = json.loads(Path("series/dayone/ep1/voice/scenes.json").read_text()); ov = json.loads(Path("series/dayone/ep1/overlays.json").read_text())
TOTAL = shots[-1]["b"]; END = round(sc["endCard"] * FPS); B = TOTAL if A.b is None else A.b
FADE_INTO = {1, 4, 5, 7, 10, 11, 12, 13, 14, 15, 16, 17, 18}     # story/timeline.ts
paths = {}
for s in shots:
    for f in range(s["a"], s["b"]):
        paths[f] = film / "frames" / s["id"] / f"{f * s.get('slow', 1):05d}.png"
miss = [f for f in range(A.a, B) if f not in paths or not paths[f].exists() or paths[f].stat().st_size < 20000]
if miss:
    print(f"{len(miss)} frames missing or tiny, first: {miss[:12]}")
if A.check or miss:
    sys.exit(1 if miss else 0)


def black(f):
    t = min(f, END - 1) / FPS; S = sc["scenes"]
    for i, s in enumerate(S):
        if s["scene"] in FADE_INTO and s["start"] <= t < s["start"] + s["fadeIn"]:
            return 1 - (t - s["start"]) / s["fadeIn"]
        if i + 1 < len(S) and S[i + 1]["scene"] in FADE_INTO and s["end"] - s["fadeOut"] <= t < s["end"]:
            return (t - (s["end"] - s["fadeOut"])) / s["fadeOut"]
    return 0.0


def phone(f):
    t = f / FPS
    for o in ov:
        if o["kind"] == "phone" and o["start"] - 0.2 <= t < o["end"] + 0.2:
            return min(1.0, (t - o["start"] + 0.2) / 0.2, (o["end"] + 0.2 - t) / 0.2)
    return 0.0


def frame(f):
    im = Image.open(paths[f]).convert("RGB")
    k = phone(f)
    if k > 0:
        im = im.filter(ImageFilter.GaussianBlur(7 * k))
    m = (1 - 0.5 * k) * (1 - black(f)) * (1 - (0 if f < END else min(1, (f - END) / 15) * 0.55))
    a = np.asarray(im)
    return (a * m + 0.5).astype(np.uint8).tobytes() if m < 0.999 else a.tobytes()


ss = ["-ss", f"{A.a / FPS:.4f}"] if A.a else []
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-", *ss, "-i", A.overlay, *ss, "-i", A.mix,
       "-filter_complex", "[0:v][1:v]overlay=format=auto:eof_action=pass,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]", "-map", "[v]", "-map", "2:a",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
       "-c:a", "aac", "-b:a", "192k", "-t", f"{(B - A.a) / FPS:.4f}", "-movflags", "+faststart", A.out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
with ThreadPoolExecutor(8) as ex:
    q, nxt = deque(), A.a
    for f in range(A.a, B):
        while nxt < B and len(q) < 24:
            q.append(ex.submit(frame, nxt)); nxt += 1
        p.stdin.write(q.popleft().result())
        if f % 3000 == 0:
            print(f, flush=True)
p.stdin.close(); sys.exit(p.wait())
