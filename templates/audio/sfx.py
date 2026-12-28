"""video_1 "Day One" ep. 1: every sound effect and room tone, timed to the picture, rendered into one SFX stem.

Interface used by mix.py:
  cues() -> [Cue]                 the cue list (deterministic: same seeds, same sounds)
  render(v_ref) -> (stem, cues)   every cue levelled against the voice, placed, plus a shared room reverb

Levels: each EVENT has a "naive" level (LU vs the voice stem, as its max momentary loudness) and sits SFX_DB under
it; BEDS (room tone per scene) are integrated loudness, not reduced. Every sound is synthesized here or in
sfx_gen.py. Times come from timeline.py: lines (T.line), insert shots (T.cam), phone overlays (T.phone), scenes.
Sparse and functional (SKILL.md "Sound"): room tone, doors, bottles, phones, engines, the sign, the toy, the zip.
"""
import numpy as np

import sfx_gen as G
import timeline as T
from dsp import (bp, colored, convolve_st, dbg, fades, hp, integrated, lp, make_ir, modal, momentary_max, ns, pan,
                 phase, place, rng, smooth_noise, st, tt, widen)

N = ns(T.DUR)
SFX_DB = -6.0
TAU = 2 * np.pi


class Cue:
    """One sound: gen() -> (samples, anchor s) is placed so its anchor lands on time t (see templates/audio/sfx.py)."""

    def __init__(self, t, name, desc, gen, naive, kind="event", p=0.0, extra=0.0, lpf=None, send=0.12, cut=None):
        self.t, self.name, self.desc, self.gen, self.naive = t, name, desc, gen, naive
        self.kind, self.p, self.extra, self.lpf, self.send, self.cut = kind, p, extra, lpf, send, cut
        self.applied = naive + (SFX_DB if kind == "event" else 0.0) + extra
        self.measured = None


# ================================================================ generators (anchor = 0 unless said)
def _bed(kind, dur, seed):
    """room tone for a scene: interior night / morning, outdoor day / night / sunset, the diner"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        if kind in ("in_night", "in_morning"):
            hum = sum(np.sin(TAU * f * t + r.uniform(0, TAU)) / k for k, f in enumerate((60, 120, 180), 1))
            hum = lp(hum, 300, 2) * 0.05 * (0.8 + 0.2 * smooth_noise(n, r, 0.1))  # the fridge
            air = lp(colored(n, r, 1.0), 500, 2) * 0.5
            x = st(hum + air)
            if kind == "in_morning":
                x += pan(lp(G.bird_chirps(dur, r, 0.35, "sparrow"), 3500, 2) * 0.05, 0.6)
        elif kind in ("out_day", "out_sunset"):
            x = G.breeze(dur, r, 0.8, 0.15, 800)
            x += pan(G.bird_chirps(dur, r, 0.45 if kind == "out_day" else 0.2, "sparrow" if kind == "out_day" else "blackbird") * 0.07, 0.5)
            x += st(bp(colored(n, r, 0.8), 150, 1200, 1) * 0.2)  # distant traffic
            if kind == "out_sunset":
                x += pan(G.crickets(dur, r, 2) * 0.012 * np.clip(t / dur * 2, 0, 1), -0.4)
        elif kind == "out_night":
            x = G.breeze(dur, r, 0.4, 0.1, 600)
            x += pan(G.crickets(dur, r, 3) * 0.02, -0.3)
            x += st(bp(colored(n, r, 0.8), 120, 900, 1) * 0.12)
        elif kind == "diner":
            x = np.zeros((2, n))
            for i in range(7):  # far-off talkers, panned around the room
                x += pan(G.babble(dur, r, r.uniform(95, 230), r.uniform(0.95, 1.18), active=0.55) * 0.09, r.uniform(-0.8, 0.8))
            clinks = np.zeros(n)
            tm = r.uniform(0.5, 2.0)
            while tm < dur - 0.3:
                c = G.clink(r, r.uniform(1800, 3200), 0.2, 0.6) * r.uniform(0.2, 0.5)
                k = ns(tm)
                clinks[k:k + len(c)] += c[: n - k]
                tm += r.exponential(1.6) + 0.4
            x += st(lp(clinks, 6000, 1) * 0.3)
            x += st(lp(colored(n, r, 1.0), 600, 2) * 0.3)
        return fades(x, 0.6, 0.8), 0.0
    return gen


def _knock(seed, n_knocks=3):
    def gen():
        r = rng(seed)
        out = np.zeros(ns(1.2))
        for i in range(n_knocks):
            d = 0.25
            tl = tt(d)
            k = modal(d, [(r.uniform(150, 190), 1.0, 0.05), (r.uniform(330, 400), 0.7, 0.035), (r.uniform(700, 900), 0.35, 0.02)], r)
            k += bp(r.standard_normal(len(tl)), 300, 3000, 1) * np.exp(-tl / 0.004) * 0.6
            place_mono(out, k * (1.0 if i < n_knocks - 1 else 1.15), i * 0.24)
        return out, 0.0
    return gen


def _door_close(seed):
    def gen():
        r = rng(seed)
        d = 0.8
        tl = tt(d)
        thump = lp(r.standard_normal(len(tl)), 250, 2) * np.exp(-tl / 0.05) * 1.4
        body = modal(d, [(110, 1.0, 0.09), (240, 0.6, 0.06), (520, 0.3, 0.03)], r)
        latch = G.clink(r, 2600, 0.1, 0.8) * 0.5
        y = thump + body
        place_mono(y, latch, 0.03)
        return y, 0.0
    return gen


def _glass(seed, count=3, spread=0.35):
    """bottles knocking together"""
    def gen():
        r = rng(seed)
        y = np.zeros(ns(spread + 0.8))
        for i in range(count):
            f0 = r.uniform(900, 1700)
            d = 0.6
            c = modal(d, [(f0, 1.0, 0.18), (f0 * 2.32, 0.5, 0.08), (f0 * 4.1, 0.25, 0.04)], r)
            c += hp(r.standard_normal(len(c)), 3000) * np.exp(-tt(d) / 0.001) * 0.4
            place_mono(y, c * r.uniform(0.5, 1.0), r.uniform(0, spread) if i else 0.0)
        return y, 0.0
    return gen


def _pour(dur, seed):
    """liquid down a sink: a glugging bottle + splash wash + bubbles"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        env = np.clip(t / 0.15, 0, 1) * np.clip((dur - t) / 0.4, 0, 1)
        glug = 0.6 + 0.4 * np.sin(TAU * 6.5 * t + 2 * smooth_noise(n, r, 1.0)) ** 2
        wash = bp(colored(n, r, 0.6), 500, 5000, 1) * env * glug * 0.5
        bub = G.bubbles(dur, r, 60, 400, 2400, env=env) * 0.6
        return wash + bub, 0.0
    return gen


def _cloth(dur, seed):
    """a tarp pulled off: a long cloth swish"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.2 * (0.6 + 0.4 * smooth_noise(n, r, 8))
        y = bp(r.standard_normal(n), 600, 6000, 2) * e
        return widen(y, r, 10, 0.6), dur * 0.5
    return gen


def _rattle(dur, seed, heavy=True, density=40):
    def gen():
        r = rng(seed)
        e = np.exp(-np.linspace(0, 3, ns(dur)))
        return G.rattle(dur, r, density, e, heavy=heavy), 0.0
    return gen


def _roller_door(dur, seed):
    """a garage roll-up door: rumble + slat rattle"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        env = np.clip(t / 0.3, 0, 1) * np.clip((dur - t) / 0.3, 0, 1)
        rum = lp(colored(n, r, 1.0), 180, 2) * env * 1.5
        slats = G.rattle(dur, r, 55, env, heavy=True) * 0.6
        return st(rum + slats), 0.0
    return gen


def _phone_buzz(seed, pulses=2):
    def gen():
        r = rng(seed)
        y = np.zeros(ns(pulses * 0.55 + 0.2))
        for i in range(pulses):
            d = 0.38
            tl = tt(d)
            bz = np.sign(np.sin(TAU * 172 * tl)) * 0.5 + np.sin(TAU * 344 * tl) * 0.3
            bz = lp(bz, 2200, 2) * np.clip(tl / 0.01, 0, 1) * np.clip((d - tl) / 0.02, 0, 1)
            bz += hp(r.standard_normal(len(tl)), 1500) * 0.08 * (np.sin(TAU * 172 * tl) > 0.9)  # the table rattle
            place_mono(y, bz, i * 0.55)
        return y, 0.0
    return gen


def _ping(seed, f=1568.0, two=True):
    """a phone notification: two soft sine tones"""
    def gen():
        d = 0.7
        tl = tt(d)
        y = np.sin(TAU * f * tl) * np.exp(-tl / 0.18)
        if two:
            t2 = np.clip(tl - 0.09, 0, None)
            y += (tl > 0.09) * np.sin(TAU * f * 1.5 * t2) * np.exp(-t2 / 0.22)
        return fades(y * 0.6, 0.002, 0.05), 0.0
    return gen


def _flood(dur, seed, count=12):
    """a notification flood: many pings, quickening"""
    def gen():
        r = rng(seed)
        y = np.zeros(ns(dur + 0.8))
        times = np.sort(dur * (1 - np.sqrt(r.uniform(0, 1, count))))  # denser towards the start
        times[0] = 0.0
        for k, tm in enumerate(times):
            x, _ = _ping(seed + 10 + k, r.choice([1397.0, 1568.0, 1760.0]), r.uniform() < 0.6)()
            place_mono(y, x * r.uniform(0.5, 1.0), tm)
        return y, 0.0
    return gen


def _cash(seed):
    """a bank-app credit chime: three rising tones"""
    def gen():
        y = np.zeros(ns(1.2))
        for k, f in enumerate((1047.0, 1319.0, 1568.0)):
            d = 0.8
            tl = tt(d)
            place_mono(y, np.sin(TAU * f * tl) * np.exp(-tl / 0.25) * 0.5, k * 0.08)
        return fades(y, 0.002, 0.05), 0.0
    return gen


def _starter(dur, seed, catch=False):
    """a starter motor cranking (whine with compression dips); with catch=True the engine fires and idles"""
    def gen():
        r = rng(seed)
        n = ns(dur + (2.5 if catch else 0.0))
        t = np.arange(n) / SR
        crank = np.zeros(n)
        nc = ns(dur)
        tc = t[:nc]
        rate = 5.5 + 0.8 * tc / dur
        dips = 0.55 + 0.45 * np.sin(phase(rate)) ** 2
        whine = np.sin(phase(np.full(nc, 210.0) * dips)) * 0.4 + np.sign(np.sin(phase(np.full(nc, 105.0) * dips))) * 0.15
        crank[:nc] = lp(whine * dips, 2500, 2) * np.clip(tc / 0.05, 0, 1) * np.clip((dur - tc) / 0.05 + (1 if catch else 0), 0, 1)
        y = crank
        if catch:
            ti = np.clip(t - dur, 0, None)
            on = (t >= dur).astype(float)
            fire = 22 + 18 * np.exp(-ti / 0.4)  # revs up, settles to idle
            ph = phase(fire)
            idle = sum(np.sin(k * ph + r.uniform(0, TAU)) / k ** 0.8 for k in range(1, 14))
            idle = lp(idle, 900, 2) * (0.7 + 0.3 * smooth_noise(n, r, 3))
            y = y + idle * on * np.clip(ti / 0.05, 0, 1) * 0.6
        return fades(y, 0.005, 0.3), 0.0
    return gen


def _clicks(seed, count=3):
    """a dead battery: the starter solenoid clicks and nothing turns over"""
    def gen():
        r = rng(seed)
        y = np.zeros(ns(count * 0.5 + 0.3))
        for i in range(count):
            c = G.clink(r, r.uniform(1100, 1400), 0.08, 0.5)
            k = min(len(c), ns(0.08))
            c[:k] += (lp(r.standard_normal(ns(0.08)), 600) * np.exp(-tt(0.08) / 0.01) * 0.5)[:k]
            place_mono(y, c, i * r.uniform(0.42, 0.55))
        return y, 0.0
    return gen


def _sputter(seed):
    """an engine dying: uneven firing slowing to a stop"""
    def gen():
        r = rng(seed)
        d = 2.0
        n = ns(d)
        t = np.arange(n) / SR
        fire = 24 * np.exp(-t / 0.9) + 2
        ph = phase(fire)
        miss = (smooth_noise(n, r, 6) > -0.4).astype(float)
        y = sum(np.sin(k * ph) / k ** 0.8 for k in range(1, 12)) * miss
        y = lp(y, 800, 2) * np.clip((d - t) / 0.6, 0, 1)
        return y * 0.7, 0.0
    return gen


def _idle(dur, seed):
    """an engine idling (a bed for a car that runs)"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        ph = phase(np.full(n, 23.0) * (1 + 0.02 * smooth_noise(n, r, 1.5)))
        y = sum(np.sin(k * ph + r.uniform(0, TAU)) / k ** 0.8 for k in range(1, 14))
        y = lp(y, 800, 2) * (0.8 + 0.2 * smooth_noise(n, r, 4))
        return fades(st(y), 0.4, 0.6), 0.0
    return gen


def _wrench(seed, count=3, spread=1.6):
    def gen():
        r = rng(seed)
        y = np.zeros(ns(spread + 0.5))
        for i in range(count):
            c = G.clink(r, r.uniform(2200, 3600), 0.25, 1.0)
            c[: ns(0.2)] += G.clink(r, r.uniform(900, 1300), 0.2, 0.5)[: ns(0.2)] * 0.5
            place_mono(y, c * r.uniform(0.6, 1.0), i * spread / max(1, count - 1) + r.uniform(-0.1, 0.1) if i else 0.0)
        return y, 0.0
    return gen


def _scrape(dur, seed):
    """a putty knife spreading plaster: rough scraping strokes"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        strokes = np.clip(np.sin(TAU * 1.3 * t) * 1.4, 0, 1) ** 0.7
        y = bp(r.standard_normal(n) * (0.6 + 0.4 * smooth_noise(n, r, 40)), 1200, 6000, 2) * strokes
        return y * 0.6, 0.0
    return gen


def _paper(dur, seed):
    def gen():
        r = rng(seed)
        n = ns(dur)
        crk = (r.uniform(0, 1, n) > 0.9985).astype(float) * r.uniform(0.3, 1, n)
        y = bp(np.convolve(crk, np.exp(-np.arange(200) / 30.0), "same") + 0.05 * r.standard_normal(n), 1500, 8000, 2)
        y *= np.sin(np.pi * np.clip(np.arange(n) / n, 0, 1))
        return y, 0.0
    return gen


def _mug(seed):
    def gen():
        r = rng(seed)
        d = 0.6
        y = modal(d, [(2150, 1.0, 0.09), (4900, 0.4, 0.04), (820, 0.6, 0.05)], r)
        y += lp(r.standard_normal(len(y)), 1200) * np.exp(-tt(d) / 0.006) * 0.6
        return y, 0.0
    return gen


def _plate(seed):
    def gen():
        r = rng(seed)
        d = 0.7
        y = modal(d, [(1450, 1.0, 0.12), (3300, 0.5, 0.06), (520, 0.8, 0.05)], r)
        y += lp(r.standard_normal(len(y)), 900) * np.exp(-tt(d) / 0.01) * 0.9
        return y, 0.0
    return gen


def _bell(seed):
    """the diner door bell"""
    def gen():
        r = rng(seed)
        y = np.zeros(ns(1.6))
        for i, f in enumerate((2637.0, 2793.0, 2637.0)):
            d = 1.2
            b = modal(d, [(f, 1.0, 0.5), (f * 2.76, 0.3, 0.15), (f * 5.4, 0.1, 0.05)], r)
            place_mono(y, b * (0.9 - 0.25 * i), i * 0.11)
        return y, 0.0
    return gen


def _neon(dur, seed):
    """the sign switching on: flicker clicks, then a steady 120 Hz buzz"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        flick = np.zeros(n)
        for tm in (0.0, 0.12, 0.2, 0.45):
            flick[ns(tm):ns(tm + 0.06)] = 1.0
        on = np.maximum(flick, (t > 0.6).astype(float))
        hum = sum(np.sin(TAU * 120 * k * t) / k ** 1.5 for k in range(1, 12))
        hum = hp(lp(hum, 3000, 2), 100, 2) * on * np.clip((dur - t) / 0.8, 0, 1)
        clicks = np.zeros(n)
        for tm in (0.0, 0.12, 0.2, 0.45, 0.6):
            place_mono(clicks, G.clink(r, r.uniform(2500, 4000), 0.05, 0.6), tm)
        return hum * 0.25 + clicks * 0.6, 0.0
    return gen


def _toy_roll(dur, seed):
    """a little plastic truck rolling across the driveway"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        env = np.clip(t / 0.05, 0, 1) * np.exp(-t / (dur * 0.8))
        rum = bp(colored(n, r, 0.5), 300, 2500, 2) * (0.7 + 0.3 * np.sin(TAU * 14 * t) ** 2) * env
        tick = G.rattle(dur, r, 18, env, heavy=False) * 0.3
        return rum * 0.6 + tick, 0.0
    return gen


def _zip(dur, seed):
    """a suitcase zip pulled shut"""
    def gen():
        r = rng(seed)
        n = ns(dur)
        t = np.arange(n) / SR
        rate = 260 + 120 * np.sin(np.pi * np.clip(t / dur, 0, 1))
        teeth = (np.sin(phase(rate)) > 0.85).astype(float)
        y = bp(teeth * (0.5 + 0.5 * r.uniform(0, 1, n)) + 0.1 * r.standard_normal(n), 1500, 9000, 2)
        return y * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.5, 0.0
    return gen


def _creak(seed, lo=110, hi=170, dur=0.9):
    def gen():
        return G.creak(dur, rng(seed), lo, hi, G.WOOD, rough=0.1, noise=0.04), 0.0
    return gen


SR = 48000


def place_mono(buf, x, t):
    k = int(round(t * SR))
    if k >= len(buf):
        return
    m = min(len(x), len(buf) - k)
    buf[k:k + m] += x[:m]


# ================================================================ the cue list
BEDS = {  # scene -> room tone kind, naive LU (integrated) vs the voice
    1: ("in_night", -34), 2: ("in_night", -34), 3: ("in_night", -36), 4: ("in_night", -34), 5: ("in_morning", -32),
    6: ("in_morning", -32), 7: ("out_day", -31), 8: ("out_day", -29), 9: ("out_day", -29), 10: ("in_night", -34),
    11: ("out_night", -32), 12: ("in_night", -35), 13: ("in_morning", -32), 14: ("out_day", -30), 15: ("out_night", -31),
    16: ("in_morning", -32), 17: ("diner", -26), 18: ("out_sunset", -31),
}


def cues():
    C = []
    for sc in T.SCENES:
        n = sc["scene"]
        a, e = float(sc["start"]), float(sc["end"])
        if n == 18:
            e = T.DUR
        kind, lvl = BEDS[n]
        C.append(Cue(a, f"bed{n}", f"room tone: {kind}", _bed(kind, e - a, 1000 + n), lvl, "bed", send=0.0))
    s0 = lambda n: T.scene(n)[0]
    L0 = lambda lid: T.line(lid)[0]
    L1 = lambda lid: T.line(lid)[1]
    K = lambda name, n=None, k=0: T.cam(name, n, k)[0]
    ev = [
        # 1-2 the night of the hole
        (K("hallway.cam_bottle", 1) + 0.3, "bottle", "the empty bottle rolls against the wall", _glass(1, 1), -14, 0.3),
        (K("kitchen.cam_cereal", 2) + 0.4, "bottles", "bottles behind the cereal knock together", _glass(2, 3), -13, -0.2),
        (K("kitchen.cam_notice", 2) + 0.2, "notice", "the bank letter rustles", _paper(0.9, 3), -18, 0.1),
        # 3 Rosie's room
        (K("rosie_room.cam_suitcase", 3), "closet", "the closet door creaks open", _creak(4), -16, 0.3),
        (T.phone("dana_text")[0] - 0.3, "buzz_dana", "Jen's phone buzzes: Dana", _phone_buzz(5, 2), -14, 0.2),
        (K("hallway.cam_keys", 3) + 0.4, "keys", "keys and wallet set down outside the door", _rattle(0.5, 6, False, 50), -14, -0.2),
        # 5-6 day one, morning
        (K("kitchen.cam_sink", 5), "clink5", "bottle against the sink", _glass(7, 1), -12, 0.0),
        (K("kitchen.cam_sink", 5) + 0.15, "pour", "bottle poured down the sink", _pour(2.2, 8), -15, 0.0),
        (T.phone("clinic_appt")[0] - 0.2, "ping_clinic", "the clinic confirms", _ping(9), -15, 0.0),
        (T.phone("bank_balance")[0], "ping_bank", "the bank app opens", _ping(10, 1319.0, False), -17, 0.0),
        # 7 the garage
        (s0(7) + 0.2, "door7", "the garage roll-up door", _roller_door(1.5, 11), -16, 0.0),
        (T.shot_t(next(i for i, s in T.SHOT_INFO.items() if s["scene"] == 7 and s["t"] == "W"))[0] - 0.4, "tarp",
         "the tarp pulled off the tow truck", _cloth(1.2, 12), -12, 0.0),
        (K("garage.cam_tools", 7) + 0.3, "tools", "his father's tools in the box", _rattle(0.8, 13, True, 35), -15, 0.2),
        # 8-9 Gloria's car
        (L0("8_3") - 0.2, "sputter", "Gloria's car sputters and dies", _sputter(14), -14, 0.4),
        (L1("8_4") + 0.05, "clicks", "the starter clicks, won't turn over", _clicks(15, 3), -15, 0.4),
        (K("driveway.cam_car_engine", 9) + 0.4, "wrench", "the wrench on the battery terminal", _wrench(16, 3, 1.8), -14, 0.0),
        (L0("9_4") - 1.9, "start9", "the engine cranks and catches", _starter(1.0, 17, True), -12, 0.3),
        (L0("9_4") + 1.6, "idle9", "Gloria's car idling", _idle(T.scene(9)[1] - L0("9_4") - 1.6, 18), -24, 0.3),
        # 10 Jen home
        (s0(10) + 0.6, "door10", "the front door closes behind Jen", _door_close(19), -17, -0.5),
        # 11 Ray
        (L0("11_1") - 1.5, "knock", "Ray knocks at the back door", _knock(20), -12, 0.4),
        (L0("11_3") + 0.2, "cans", "the six-pack clinks", _glass(21, 2, 0.2), -16, 0.4),
        (L1("11_8") + 0.15, "door11", "Ben shuts the back door", _door_close(22), -11, 0.2),
        # 12 the patch
        (K("hallway.cam_hole", 12), "scrape", "the putty knife on the patch", _scrape(1.6, 23), -17, 0.0),
        (L0("12_10") + 0.3, "scrape2", "he keeps patching", _scrape(3.0, 24), -22, 0.0),
        # 13 Child Services
        (K("kitchen.cam_letter", 13), "letter", "the letter unfolds", _paper(1.0, 25), -16, 0.0),
        # 14 Gloria pays
        (T.phone("balance_roll", 0)[0] + 0.5, "cash14", "Gloria's $60 lands", _cash(26), -14, 0.0),
        # 15 Jen's car runs
        (s0(15) + 0.5, "idle15", "Jen's car idling in the driveway", _idle(T.scene(15)[1] - s0(15) - 0.8, 27), -25, 0.3),
        # 16 the payoff
        (s0(16) + 0.4, "buzz16a", "the phone keeps buzzing", _phone_buzz(28, 2), -13, 0.0),
        (L1("16_1") + 0.1, "buzz16b", "and again", _phone_buzz(29, 2), -14, 0.0),
        (T.phone("bookings")[0] + 0.2, "flood", "the bookings flood in", _flood(T.phone("bookings")[1] - T.phone("bookings")[0] - 1.0, 30, 12), -14, 0.0),
        (T.phone("balance_roll", 1)[0] + 0.6, "cash16", "the balance rolls to $1,271.40", _cash(31), -13, 0.0),
        # 17 the diner
        (s0(17) + 0.3, "bell", "the diner door bell", _bell(32), -15, -0.4),
        (K("diner.cam_mug", 17) + 0.4, "mug", "coffee mug set down", _mug(33), -14, 0.0),
        (K("diner.cam_pancakes", 17) + 0.15, "plate", "the giant pancake plate lands", _plate(34), -13, 0.0),
        # 18 sunset
        (K("driveway.cam_sign_lit", 18) + 0.15, "neon", "the HALE AUTO sign buzzes on", _neon(L0("18_5") - K("driveway.cam_sign_lit", 18) - 0.2, 35), -15, 0.2),
        (T.shot_t(next(i for i, s in T.SHOT_INFO.items() if s["scene"] == 18 and s["t"] == "I"))[0], "toy",
         "the toy truck rolls on its new wheel", _toy_roll(1.4, 36), -14, 0.0),
        (K("driveway.cam_jen_engine", 18), "idle18", "Jen's car runs", _idle(T.cam("driveway.cam_jen_engine", 18)[1] - K("driveway.cam_jen_engine", 18), 37), -22, 0.0),
        (K("rosie_room.cam_suitcase", 18), "closet18", "the closet opens: the suitcase", _creak(38), -17, 0.3),
        (L0("18_8") + 0.4, "zip", "Jen zips the suitcase shut", _zip(1.1, 39), -15, 0.2),
        (L0("18_9") + 0.1, "closet18b", "the closet door closes", _door_close(40), -20, 0.3),
    ]
    for t, name, desc, gen, naive, p in ev:
        C.append(Cue(t, name, desc, gen, naive, p=p))
    return C


def render(v_ref, on_event=None):
    C = cues()
    out = np.zeros((2, N))
    send = np.zeros(N)
    for c in C:
        x, anchor = c.gen()
        x = np.asarray(x, float)
        x = pan(x, c.p) if x.ndim == 1 else x
        if c.cut is not None:
            k = ns(c.cut - (c.t - anchor))
            if 0 < k < x.shape[1]:
                x = fades(x[:, :k], 0.0, 0.02)
        target = v_ref + c.applied
        loud = momentary_max(x) if c.kind == "event" else integrated(x)
        if np.isfinite(loud):
            x = x * dbg(target - loud)
        if c.lpf:
            x = lp(x, c.lpf, 1)
        c.measured = (momentary_max(x) if c.kind == "event" else integrated(x)) - v_ref
        t0 = c.t - anchor
        place(out, x, t0)
        if on_event:
            on_event(c, x, t0)
        if c.send > 0:
            mono = np.zeros((2, N))
            place(mono, c.send * x, t0)
            send += mono.mean(0)
    room = make_ir(0.7, 77, pre=0.008, hf=1.8, early=[(0.05, 0.4, -0.5), (0.09, 0.3, 0.6)])
    out += 0.45 * convolve_st(send, room)
    out = hp(out, 25, 2)
    end = ns(T.DUR - 0.5)
    out[:, end:] *= np.linspace(1, 0, N - end)[None, :] ** 2
    return out, C
