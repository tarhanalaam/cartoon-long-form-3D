"""Study a reference video (16:9 long-form): word-timed transcript, camera motion, dissolves and labelled frame sheets.

usage: py scripts/study_reference.py <ref.mp4> <out_dir> [--step 5] [--sheet-step 30] [--band 0.85,0.95] [--no-words]

Writes into out_dir:
  transcript.json    [{"word", "start", "end"}] (faster-whisper medium.en, pieces of <= 10 s cut at quiet frames)
  motion.csv         every --step frames: zoom %, dx, dy (px of a 192x108 copy), mean abs diff, mean RGB
  dissolves.csv      first/last frame of each dissolve or fade (a frame that is a blend of its neighbours)
  sheets/s_NNNNN.jpg a frame every --sheet-step (1 per second at 30 fps), 4x6 per sheet, labelled "f<frame> <t>"
The subtitle band (--band, fractions of the height) is masked out of the motion and dissolve maths.
The video is decoded once and streamed, so a 12-minute reference fits in memory. A 9:16 reference also works
(the sizes follow the video's shape); pass its caption band, e.g. --band 0.70,0.83.
Reference material is private study: keep the output in the video's tmp, never publish it.
"""
import argparse
import csv
import json
import subprocess
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from common import SR, frame_rms, read_audio, transcribe_pieces

LONG, SHORT = 192, 108  # motion / dissolve analysis size (long side, short side)
SHEET_LONG, SHEET_SHORT = 320, 180  # sheet tiles; also the size the video is decoded at
CAPTION_BAND = (0.85, 0.95)  # fraction of the height covered by burned-in subtitles
ZOOMS = [0.94, 0.96, 0.97, 0.98, 0.99, 0.995, 1.0, 1.005, 1.01, 1.02, 1.03, 1.04, 1.06]  # scales tried per step
DISSOLVE_K = 4  # compare a frame with the frames 4 before and 4 after


# ---------------------------------------------------------------- video

def probe(ref):
    """(width, height, fps) of the first video stream."""
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height,r_frame_rate", "-of", "json", ref],
                                     capture_output=True, check=True, text=True).stdout)["streams"][0]
    num, den = info["r_frame_rate"].split("/")
    return info["width"], info["height"], int(num) / int(den)


def stream_frames(ref, width, height):
    """Yield every frame as uint8 (height, width, 3), one at a time."""
    cmd = ["ffmpeg", "-v", "error", "-i", ref, "-an", "-vf", f"scale={width}:{height}:flags=area",
           "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    size = width * height * 3
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while len(raw := proc.stdout.read(size)) == size:
            yield np.frombuffer(raw, np.uint8).reshape(height, width, 3)
    if proc.returncode:
        raise SystemExit(f"ffmpeg failed on {ref} (exit {proc.returncode})")


# ---------------------------------------------------------------- transcript

def transcript(ref, out):
    """Write transcript.json: pieces of <= 10 s, each cut at the quietest 25 ms between +6 s and +10 s."""
    audio = read_audio(ref)
    win = 400
    rms = frame_rms(audio, win)
    cuts = [0]
    while len(audio) - cuts[-1] > 10 * SR:
        s = cuts[-1] // win + int(6 * SR / win)
        e = cuts[-1] // win + int(10 * SR / win)
        cuts.append((s + int(np.argmin(rms[s:e]))) * win)
    cuts.append(len(audio))
    words = [{k: w[k] for k in ("word", "start", "end")} for w in transcribe_pieces(audio, cuts)]
    (out / "transcript.json").write_text(json.dumps(words, indent=0))
    print("transcript:", len(words), "words")


# ---------------------------------------------------------------- motion and dissolves

def caption_mask(w, h, band):
    mask = np.ones((h, w), bool)
    mask[int(band[0] * h):int(band[1] * h)] = False
    return mask


def estimate_motion(x, y, err):
    """Best (error, zoom, dx, dy) that maps frame x onto frame y: each zoom tried, shift by phase correlation."""
    h, w = x.shape
    best = (1e9, 1, 0, 0)
    for s in ZOOMS:
        z = ndimage.affine_transform(x, np.eye(2) / s, offset=(np.array(x.shape) / 2) * (1 - 1 / s),
                                     order=1, mode="nearest")
        cross = np.fft.fft2(z - z.mean()).conj() * np.fft.fft2(y - y.mean())
        cross /= np.abs(cross) + 1e-6
        corr = np.real(np.fft.ifft2(cross))
        dy, dx = np.unravel_index(np.argmax(corr), corr.shape)
        dy -= h if dy > h // 2 else 0  # wrap to signed shifts
        dx -= w if dx > w // 2 else 0
        e = err(ndimage.shift(z, (dy, dx), order=1, mode="nearest"), y)
        if e < best[0]:
            best = (e, s, dx, dy)
    return best


def is_blend(a, b, c, mask, err):
    """is b a mix of the frames K before (a) and K after (c)?"""
    # best blend weight t for b = a + (c - a) * t (least squares), clamped to 0..1
    t = np.clip(((b - a) * (c - a))[mask].sum() / max(((c - a) ** 2)[mask].sum(), 1e-6), 0, 1)
    return err(a, c) > 10 and err(a + (c - a) * t, b) < 0.6 * min(err(a, b), err(c, b))


# ---------------------------------------------------------------- sheets

class Sheets:
    """Collects tiles and writes a sheet each time the grid is full."""

    def __init__(self, out, tw, th, fps):
        self.out, self.tw, self.th, self.fps = out, tw, th, fps
        self.cols, self.rows = (4, 6) if tw > th else (6, 4)
        self.tiles, self.written = [], 0
        try:
            self.font = ImageFont.truetype("arialbd.ttf", 18)
        except OSError:
            self.font = ImageFont.load_default()

    def add(self, f, frame):
        self.tiles.append((f, frame))
        if len(self.tiles) == self.cols * self.rows:
            self.flush()

    def flush(self):
        if not self.tiles:
            return
        sheet = Image.new("RGB", (self.tw * self.cols, self.th * self.rows), "black")
        draw = ImageDraw.Draw(sheet)
        for j, (f, frame) in enumerate(self.tiles):
            x, y = (j % self.cols) * self.tw, (j // self.cols) * self.th
            sheet.paste(Image.fromarray(frame), (x, y))
            draw.rectangle([x, y, x + 132, y + 22], fill=(0, 0, 0))
            draw.text((x + 3, y + 1), f"f{f} {f / self.fps:.2f}", fill=(255, 255, 0), font=self.font)
        sheet.save(self.out / "sheets" / f"s_{self.tiles[0][0]:05d}.jpg", quality=85)
        self.tiles, self.written = [], self.written + 1


# ---------------------------------------------------------------- one pass over the video

def picture(ref, out, step, sheet_step, band):
    """motion.csv, dissolves.csv and the frame sheets from a single streamed decode."""
    vw, vh, fps = probe(ref)
    wide = vw >= vh
    w, h = (LONG, SHORT) if wide else (SHORT, LONG)
    tw, th = (SHEET_LONG, SHEET_SHORT) if wide else (SHEET_SHORT, SHEET_LONG)
    mask = caption_mask(w, h, band)
    err = lambda x, y: np.abs(x - y)[mask].mean()

    sheets = Sheets(out, tw, th, fps)
    window = deque(maxlen=2 * DISSOLVE_K + 1)  # grey frames around the one tested for a dissolve
    last_sample = None  # (frame, grey, mean colour) of the previous motion sample
    runs, cur, n = [], None, 0

    with open(out / "motion.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["frame", "t", "zoom_pct", "dx", "dy", "diff", "R", "G", "B"])
        for i, frame in enumerate(stream_frames(ref, tw, th)):
            n = i + 1
            small = Image.fromarray(frame)
            grey = np.asarray(small.convert("L").resize((w, h), Image.BOX), np.float32)
            if i % sheet_step == 0:
                sheets.add(i, frame.copy())
            if i % step == 0:
                if last_sample is not None:
                    f0, g0, colour = last_sample
                    _, s, dx, dy = estimate_motion(g0, grey, err)
                    wr.writerow([f0, round(f0 / fps, 2), round((s - 1) * 100, 1), dx, dy,
                                 round(err(g0, grey), 1), *[int(v) for v in colour]])
                last_sample = (i, grey, frame.reshape(-1, 3).mean(0))
            window.append(grey)
            if len(window) == window.maxlen:
                mid = i - DISSOLVE_K
                if is_blend(window[0], window[DISSOLVE_K], window[-1], mask, err):
                    cur = mid if cur is None else cur
                elif cur is not None:
                    if mid - cur >= 2:
                        runs.append((cur, mid - 1))
                    cur = None
    sheets.flush()
    if cur is not None and n - DISSOLVE_K - cur >= 2:  # still dissolving at the end of the clip
        runs.append((cur, n - DISSOLVE_K - 1))

    with open(out / "dissolves.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["first", "last", "t0", "t1"])
        for f0, f1 in runs:
            wr.writerow([f0, f1, round(f0 / fps, 2), round(f1 / fps, 2)])
    print(f"picture: {n} frames at {fps:g} fps, {len(runs)} dissolves, {sheets.written} sheets")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ref")
    ap.add_argument("out")
    ap.add_argument("--step", type=int, default=5, help="frames between motion samples")
    ap.add_argument("--sheet-step", type=int, default=30, help="frames between sheet frames")
    ap.add_argument("--band", default=",".join(map(str, CAPTION_BAND)), help="subtitle band to ignore: top,bottom")
    ap.add_argument("--no-words", action="store_true", help="skip the transcript")
    args = ap.parse_args()
    out = Path(args.out)
    (out / "sheets").mkdir(parents=True, exist_ok=True)

    if not args.no_words:
        transcript(args.ref, out)
    picture(args.ref, out, args.step, args.sheet_step, tuple(float(v) for v in args.band.split(",")))


if __name__ == "__main__":
    main()
