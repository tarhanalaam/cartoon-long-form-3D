"""video_1 "Day One" ep. 1: the score, composed in code and synthesized with instruments.py (no samples).

Interface used by mix.py:
  SECTIONS          [(name, start s, end s)]: one section per scene ("s1".."s18") plus the end card ("end")
  SILENT            sections with no music (none: the bed never stops)
  build() -> Band   every note placed on named tracks; Band.cues = [(time s, description)] for the cue sheet
  render(band, ref) the stereo music stem: per-track balance (TARGET), reverb sends, high-pass

The score (SKILL.md "Sound"): a pad under the whole film, never stopping; one cue per scene with its own key,
tempo and layers, following the time of day and the mood. Story turns:
- scene 1: a low drone, a heartbeat; the piano enters when the premise lands (line 1_14, "another man's body");
- scene 3: Rosie's music-box theme (the "fix it" theme) is planted; it comes back in scene 18 (the callback);
- scenes 7, 9, 14, 17: day/warm cues (pluck bass, glock, brushes);
- scene 11 (Ray) and 13 (Child Services): tension; a low sting under the letter;
- scene 16 (the payoff): a riser from the bookings to Jen's "Twelve hundred and seventy-one" and a sting on it;
- scene 18 to the end card: the theme on piano + music box, a last tonic chord rings out under the card.
"""
import numpy as np

import instruments as I
import timeline as T
from dsp import convolve_st, dbg, hp, integrated, make_ir, ns, pan, place, rng

N = ns(T.DUR)
F = I.m2f

MAJ = [0, 2, 4, 5, 7, 9, 11]
MIN = [0, 2, 3, 5, 7, 8, 10]

# the theme, in scale degrees over two 4-beat bars: (beat, beats long, degree); degree 7 = the octave
THEME = [(0, 1, 4), (1, 0.5, 5), (1.5, 0.5, 4), (2, 1, 2), (3, 1, 0), (4, 1.5, 1), (5.5, 0.5, 2), (6, 2, 0)]
# a falling sigh for the sad cues
SIGH = [(0, 1.5, 4), (1.5, 0.5, 3), (2, 2, 2), (4, 1.5, 1), (5.5, 0.5, 0), (6, 2, -1)]

# per scene: key (tonic midi, around C4 = 60), mode, bpm, progression (scale degrees, one chord per bar),
# layers, melody (motif, instrument, every N bars), optional extras. Layers:
#   drone  root + fifth, low, long      pad   the chord bed            bass  plucked roots
#   arp    piano broken chords          heart soft low timpani pulse   brush light brushes on 2 and 4
#   pluckc offbeat plucked chord tones  glock sparse glock on bar 1
CUES = {
    1: dict(key=50, mode=MIN, bpm=60, prog=[0, 0, 5, 4], layers=["drone", "heart"], mel=None,
            piano_from="1_14", piano=dict(prog=[0, 5, 2, 6], mel=(SIGH, "piano", 4))),
    2: dict(key=50, mode=MIN, bpm=64, prog=[0, 5, 2, 6], layers=["pad", "arp"], mel=(SIGH, "piano", 4)),
    3: dict(key=53, mode=MAJ, bpm=66, prog=[5, 3, 0, 4], layers=["pad", "arp"], mel=(THEME, "box", 4)),
    4: dict(key=50, mode=MIN, bpm=62, prog=[0, 5, 2, 6], layers=["pad", "heart"], mel=None,
            lift_from="4_6", lift=dict(key=53, mode=MAJ, prog=[0, 4, 5, 3], layers=["pad", "arp"])),
    5: dict(key=55, mode=MAJ, bpm=84, prog=[0, 4, 5, 3], layers=["pad", "bass", "pluckc"], mel=(THEME, "glock", 8)),
    6: dict(key=57, mode=MIN, bpm=80, prog=[0, 3, 5, 4], layers=["pad", "bass", "pluckc"], mel=None),
    7: dict(key=55, mode=MAJ, bpm=96, prog=[0, 3, 4, 0], layers=["pad", "bass", "pluckc", "brush"], mel=(THEME, "glock", 4)),
    8: dict(key=57, mode=MIN, bpm=100, prog=[0, 5, 3, 4], layers=["bass", "pluckc", "brush"], mel=None),
    9: dict(key=55, mode=MAJ, bpm=104, prog=[0, 4, 5, 3], layers=["pad", "bass", "pluckc", "brush", "glock"], mel=(THEME, "glock", 4)),
    10: dict(key=53, mode=MAJ, bpm=70, prog=[0, 5, 3, 4], layers=["pad", "arp"], mel=None),
    11: dict(key=48, mode=MIN, bpm=58, prog=[0, 0, 5, 4], layers=["drone", "heart"], mel=None),
    12: dict(key=50, mode=MIN, bpm=60, prog=[5, 2, 6, 0], layers=["pad", "arp"], mel=(SIGH, "piano", 4)),
    13: dict(key=47, mode=MIN, bpm=58, prog=[0, 5, 0, 4], layers=["drone", "heart"], mel=None),
    14: dict(key=55, mode=MAJ, bpm=92, prog=[0, 4, 3, 0], layers=["pad", "bass", "pluckc", "brush"], mel=(THEME, "glock", 8)),
    15: dict(key=53, mode=MAJ, bpm=66, prog=[3, 0, 4, 5], layers=["pad", "arp"], mel=(THEME, "piano", 8)),
    16: dict(key=55, mode=MAJ, bpm=96, prog=[0, 4, 5, 3], layers=["pad", "bass", "pluckc"], mel=None),
    17: dict(key=57, mode=MAJ, bpm=100, prog=[0, 3, 4, 3], layers=["pad", "bass", "pluckc", "brush", "glock"], mel=(THEME, "glock", 8)),
    18: dict(key=53, mode=MAJ, bpm=66, prog=[0, 4, 5, 3], layers=["pad", "arp"], mel=(THEME, "piano", 4),
            box_from="18_10"),
}

SECTIONS = [(f"s{sc['scene']}", float(sc["start"]) if i else 0.0, float(sc["end"])) for i, sc in enumerate(T.SCENES)] \
    + [("end", T.END_CARD, T.DUR)]
SILENT = set()

R = rng(11)


def _r():
    return rng(int(R.integers(1 << 30)))


def note(key, mode, deg, octave=0):
    """midi of scale degree `deg` (may be negative or past 7) in key/mode, shifted by octaves"""
    o, d = divmod(deg, 7)
    return key + 12 * (o + octave) + mode[d]


def chord(key, mode, deg):
    """(bass midi, pad midis) of the triad on degree `deg`, voiced around midi 55-67"""
    root = note(key, mode, deg)
    tones = [root, note(key, mode, deg + 2), note(key, mode, deg + 4)]
    tones = [m - 12 if m > 67 else m for m in tones]
    tones = [m + 12 if m < 52 else m for m in tones]
    bass = root - 24 if root - 24 >= 36 else root - 12
    return bass, sorted(tones)


class Band:
    """Named stereo tracks of the whole film, each with a reverb send, plus the cue list."""

    def __init__(self):
        self.tr = {}
        self.send = {}
        self.cues = []

    def track(self, name, send):
        if name not in self.tr:
            self.tr[name] = np.zeros((2, N))
            self.send[name] = send
        return self.tr[name]

    def add(self, name, x, t, p=0.0, g=1.0, send=0.15):
        if t >= T.DUR:
            return
        buf = self.track(name, send)
        place(buf, pan(x, p) if np.ndim(x) == 1 else x, t, g)


def play_motif(b, motif, inst, key, mode, t0, q, vel=0.5, octave=1):
    """a two-bar motif from time t0 at q seconds a beat"""
    for beat, length, deg in motif:
        m = note(key, mode, deg, octave)
        dur = max(0.4, length * q * 1.6)
        t = t0 + beat * q
        if inst == "piano":
            b.add("piano", I.piano(F(m), vel, _r(), dur=dur + 1.2), t, 0.1)
        elif inst == "box":
            b.add("box", I.musicbox(F(m + 12), vel, _r(), dur=dur + 0.8), t, 0.2)
        else:
            b.add("glock", I.glock(F(m + 12), vel * 0.8, _r(), dur=dur + 0.6), t, 0.25)


def bars(b, cue, a, e, first_bar_mel=True):
    """lay one cue's layers bar by bar over [a, e)"""
    q = 60.0 / cue["bpm"]
    bar_len = 4 * q
    key, mode, prog = cue["key"], cue["mode"], cue["prog"]
    nb = max(1, int(np.ceil((e - a) / bar_len)))
    layers = cue["layers"]
    for k in range(nb):
        t = a + k * bar_len
        if t >= e:
            break
        last = min(bar_len, e - t)
        bass, tones = chord(key, mode, prog[k % len(prog)])
        if "pad" in layers:
            b.add("pad", I.pad([F(m) for m in tones], last + 0.15, 0.42, _r(), att=0.7, rel=1.2, warm=800), t)
        if "drone" in layers and k % 2 == 0:
            root = key - 12 if key - 12 >= 38 else key
            b.add("pad", I.pad([F(root), F(root + 7), F(root + 12)], min(2 * bar_len, e - t) + 0.15, 0.5, _r(),
                               att=1.6, rel=2.0, warm=450, detune=9), t)
        if "heart" in layers:
            for beat in (0, 0.45):  # lub-dub, once a bar
                b.add("heart", I.timpani(F(key - 12), 0.35 if beat else 0.5, _r(), dur=1.2),
                      t + beat * q, 0.0)
        if "bass" in layers:
            for beat in (0, 2):
                if beat * q < last:
                    b.add("bass", I.pluck(F(bass + (0 if beat == 0 else 7)), 0.7, _r(), dur=q * 1.6, bright=0.3), t + beat * q, -0.1)
        if "pluckc" in layers:
            for i, beat in enumerate((0.5, 1.5, 2.5, 3.5)):
                if beat * q < last:
                    b.add("pluckc", I.pluck(F(tones[i % 3] + 12), 0.45, _r(), dur=q * 0.9, bright=0.6), t + beat * q, 0.3 if i % 2 else -0.3)
        if "arp" in layers:
            for i, beat in enumerate((0, 1, 2, 3)):
                if beat * q < last:
                    m = [bass + 12, tones[0], tones[1], tones[2]][i]
                    b.add("piano", I.piano(F(m), 0.4 if i else 0.5, _r(), dur=2.4), t + beat * q, -0.15 + 0.1 * i)
        if "brush" in layers:
            for beat in (1, 3):
                if beat * q < last:
                    b.add("brush", I.brush(0.4, _r()), t + beat * q, 0.1)
        if "glock" in layers and k % 4 == 0:
            b.add("glock", I.glock(F(note(key, mode, 4, 2)), 0.35, _r()), t, 0.3)
        mel = cue.get("mel")
        if mel and (k % mel[2] == (1 if first_bar_mel else 0)) and t + 2 * bar_len <= e + 0.5:
            play_motif(b, mel[0], mel[1], key, mode, t, q, vel=0.45)
    return a + nb * bar_len


def build():
    global R
    R = rng(11)
    b = Band()
    for name, send in [("pad", 0.3), ("bass", 0.08), ("pluckc", 0.15), ("piano", 0.28), ("box", 0.3), ("glock", 0.25),
                       ("brush", 0.1), ("heart", 0.12), ("riser", 0.2), ("sting", 0.3)]:
        b.track(name, send)
    for sc in T.SCENES:
        n = sc["scene"]
        cue = dict(CUES[n])
        a, e = float(sc["start"]), float(sc["end"])
        if n == 18:
            e = T.DUR - 0.2  # the finale runs under the end card
        split = None
        if cue.get("piano_from"):
            split = (T.line(cue["piano_from"])[0] - 0.3, {**cue, **cue["piano"], "layers": ["drone", "arp"]})
        if cue.get("lift_from"):
            split = (T.line(cue["lift_from"])[0] - 0.5, {**cue, **cue["lift"], "mel": None})
        if split:
            mid, cue2 = split
            bars(b, cue, a, mid)
            bars(b, cue2, mid, e, first_bar_mel=False)
            b.cues.append((a, f"scene {n}: {_desc(cue)}"))
            b.cues.append((mid, f"scene {n} turn: {_desc(cue2)}"))
        else:
            bars(b, cue, a, e)
            b.cues.append((a, f"scene {n}: {_desc(cue)}"))
        if cue.get("box_from"):
            t0 = T.line(cue["box_from"])[0]
            q = 60.0 / cue["bpm"]
            play_motif(b, THEME, "box", cue["key"], cue["mode"], t0, q, vel=0.55)
            b.cues.append((t0, "the music-box theme returns (the callback, 'He fixes things now')"))
    # scene 13: a low sting under the Child Services letter
    t_letter = T.cam("kitchen.cam_letter", 13)[0]
    b.add("sting", I.timpani(F(38), 0.9, _r(), dur=3.0), t_letter, 0.0)
    b.add("sting", I.pad([F(47), F(50), F(53)], 2.5, 0.6, _r(), att=0.05, rel=2.0, warm=600), t_letter)
    b.cues.append((t_letter, "sting: the Child Services letter (timpani + a diminished chord)"))
    # scene 16: riser from the bookings to Jen's line on the balance, a sting on it
    r0, r1 = T.line("16_4")[0], T.line("16_6")[0]
    for ts, v in I.snare_roll(0.0, r1 - r0 - 0.05, 0.04, 0.45, _r(), rate=22.0):
        b.add("riser", I.snare(v, _r(), dur=0.18, snappy=0.6), r0 + ts, 0.05)
    b.add("riser", I.cymbal(0.25, _r(), dur=r1 - r0 + 0.3)[::-1], r0, 0.0)  # a reversed cymbal swells into the sting
    b.add("sting", I.cymbal(0.7, _r(), dur=3.0), r1, 0.0)
    for m in (55, 59, 62, 67, 71):
        b.add("sting", I.glock(F(m + 12), 0.6, _r(), dur=2.4), r1, 0.2)
        b.add("sting", I.piano(F(m), 0.6, _r(), dur=3.0), r1, -0.1)
    b.cues.append((r0, "riser: snare roll + reversed cymbal under the bookings"))
    b.cues.append((r1, "sting: $1,271.40 (cymbal, glock + piano G major)"))
    # the last tonic chord under the end card
    key = CUES[18]["key"]
    b.add("pad", I.pad([F(key), F(key + 4), F(key + 7), F(key + 12)], T.DUR - T.END_CARD - 0.4, 0.45, _r(), att=0.4, rel=0.4), T.END_CARD)
    b.add("piano", I.piano(F(key - 12), 0.5, _r(), dur=3.0), T.END_CARD, -0.2)
    b.add("box", I.musicbox(F(key + 24), 0.5, _r(), dur=2.6), T.END_CARD + 0.3, 0.2)
    b.cues.append((T.END_CARD, "end card: the tonic chord rings out"))
    return b


def _desc(cue):
    names = "C C# D Eb E F F# G Ab A Bb B".split()
    return f"{names[cue['key'] % 12]} {'major' if cue['mode'] is MAJ else 'minor'}, {cue['bpm']} bpm, " + "+".join(cue["layers"]) \
        + (f", {cue['mel'][1]} motif" if cue.get("mel") else "")


TARGET = {  # balance inside the band, LU relative to `ref`
    "pad": -3.0, "bass": -7.0, "pluckc": -8.0, "piano": -4.0, "box": -6.0, "glock": -9.0,
    "brush": -15.0, "heart": -9.0, "riser": -10.0, "sting": -6.0,
}


def render(b, ref=-20.0):
    hall = make_ir(2.0, 7, pre=0.02, hf=1.3)
    dry = np.zeros((2, N))
    wet = np.zeros((2, N))
    levels = {}
    for name, x in b.tr.items():
        if not np.any(x):
            continue
        loud = integrated(x)
        target = ref + TARGET.get(name, -6)
        x = x * dbg(target - loud)
        levels[name] = (round(loud, 1), round(target, 1))
        dry += x
        wet += b.send[name] * x
    out = dry + 0.7 * convolve_st(wet.mean(0), hall)
    return hp(out, 30, 2), levels
