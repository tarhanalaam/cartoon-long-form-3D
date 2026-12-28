"""Measure stills against the look targets (SKILL.md "Lighting and colour"): mean luma (Rec.709 on 0..1 sRGB values),
mean RGB (0..255) and mean HSV saturation, as in the reference study. System Python (numpy + Pillow).

usage: py models/dayone/bl/measure.py img.png [img2.jpg ...] [--crop x0,y0,x1,y1]   (crop in 0..1 of the frame)
"""
import sys

import numpy as np
from PIL import Image


def measure(path, crop=None):
    a = np.asarray(Image.open(path).convert("RGB"), np.float64) / 255.0
    if crop:
        h, w = a.shape[:2]
        x0, y0, x1, y1 = crop
        a = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    luma = (a @ [0.2126, 0.7152, 0.0722]).mean()
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0).mean()
    rgb = (a.reshape(-1, 3).mean(0) * 255).round().astype(int)
    return dict(luma=round(float(luma), 3), rgb=tuple(int(v) for v in rgb), sat=round(float(sat), 3))


if __name__ == "__main__":
    if len(sys.argv) < 2 or "-h" in sys.argv:
        print(__doc__); sys.exit(0)
    crop = None
    args = sys.argv[1:]
    if "--crop" in args:
        i = args.index("--crop"); crop = [float(v) for v in args[i + 1].split(",")]; del args[i:i + 2]
    for p in args:
        print(p, measure(p, crop))
