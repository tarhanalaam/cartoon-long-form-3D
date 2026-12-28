"""Voice takes -> one clip per line -> the dialogue track and the real timeline (SKILL.md "Pipeline" step 5).

usage:
  py scripts/voice_takes.py fetch video_N status.json [status2.json ...]
      status.json = a saved creative_get_flow_run_status reply (the ElevenLabs connector). Each completed generation
      is matched to its block in voice/blocks.json by its prompt (or to a retake in voice/retakes.json) and
      downloaded to voice/<block>.mp3 (retakes: voice/retakes/<line id>.mp3). ElevenLabs' own word timings, when the
      reply carries them, go to tmp/voice/<name>.el.json. Records ids and credits in voice/takes.json.
  py scripts/voice_takes.py cut video_N [--speed 1.1] [--model medium.en]
      for every block take: faster-whisper in <= 10 s pieces cut at pauses (cached in tmp/voice/), aligned to the
      block's lines; cut points in the quietest spot between lines; silence trimmed by level; 10 ms fade in,
      40 ms out; sped up --speed with the pitch kept (atempo) -> voice/lines/<id>.wav (48 kHz mono).
      A retake (voice/retakes/<id>.mp3) replaces its line. Flags per line: missing (script words nothing was heard
      for), changed (heard differently: often just numbers or names), extra (heard words not in the script),
      pause (a silence > 1.2 s inside the line). Writes voice/clips.json.
  py scripts/voice_takes.py place video_N [--pauses video_N/voice/pauses.json]
      lays the clips on one track in script order (gaps 0.25 s same voice, 0.35 s new voice, 0.45 s after a
      question; scene head 1.8 s (the first scene 1.0 s, a quick cold open) so each establishing shot holds, tail 0.8 s; fades 0.5 s out + 0.3 s in; end card 3 s) and rewrites
      voice/lines.json, words.json and scenes.json (the formats of voice_lines.py synth) from the real times.
      Writes audio/dialogue.wav (48 kHz stereo).
  py scripts/voice_takes.py review video_N
      voice/review.html: every line in script order with its player, tag, the whisper transcript and its flags.
"""
import argparse
import difflib
import json
import re
import subprocess
import urllib.request
from pathlib import Path

import numpy as np

from common import ROOT, SR, frame_rms, read_audio, transcribe_pieces
from voice_lines import parse
from word_times import piece_cuts

OUT_SR = 48000
WIN = 160  # 10 ms frames at 16 kHz


# ---------------------------------------------------------------- numbers (whisper writes digits)

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
       "seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + num_words(n % 100))
    if n < 10000 and n % 1000 and n // 100 % 10:  # 4200 -> forty two hundred (how the scripts say it)
        return num_words(n // 100) + " hundred" + ("" if n % 100 == 0 else " " + num_words(n % 100))
    if n < 1000000:
        return num_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + num_words(n % 1000))
    return str(n)


def spell(tok):
    """A recognised token with digits -> words ("$11.40" -> eleven dollars and forty cents; "6:30" -> six thirty)."""
    t = tok.strip(".,!?;:\"'")
    m = re.fullmatch(r"\$([\d,]+)(?:\.(\d\d))?", t)
    if m:
        s = num_words(int(m.group(1).replace(",", ""))) + " dollars"
        if m.group(2) and int(m.group(2)):
            s += " and " + num_words(int(m.group(2))) + " cents"
        return s
    m = re.fullmatch(r"(\d{1,2}):(\d\d)", t)
    if m:
        return num_words(int(m.group(1))) + ("" if m.group(2) == "00" else " " + num_words(int(m.group(2))))
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)?", t.replace(",", ""))
    if m:
        return num_words(int(m.group(1)))
    return tok


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def subtokens(word):
    """Alignment tokens of one word: hyphenated words split ("Thirty-one" -> thirty, one)."""
    return [t for t in (norm(p) for p in re.split(r"[-\u2010-\u2014]", word)) if t]


# ---------------------------------------------------------------- fetch

def fetch(video, status_files):
    vdir = ROOT / video
    blocks = json.loads((vdir / "voice" / "blocks.json").read_text(encoding="utf-8"))
    rt_path = vdir / "voice" / "retakes.json"
    retakes = json.loads(rt_path.read_text(encoding="utf-8")) if rt_path.exists() else []
    takes_path = vdir / "voice" / "takes.json"
    takes = json.loads(takes_path.read_text(encoding="utf-8")) if takes_path.exists() else {}
    (vdir / "tmp" / "voice").mkdir(parents=True, exist_ok=True)
    (vdir / "voice" / "retakes").mkdir(parents=True, exist_ok=True)
    key = lambda s: re.sub(r"\s+", " ", s.replace("\u2026", "...")).strip()[:150]
    for sf in status_files:
        d = json.loads(Path(sf).read_text(encoding="utf-8"))
        links = {g["generation_id"]: g for g in d.get("generation_links", [])}
        media = {m["generation_id"]: m for m in d.get("media", [])}
        for g in d.get("generations", []):
            if g.get("status") != "completed" or g["id"] not in links:
                continue
            p = key(g.get("prompt", ""))
            target = next((("block", b["name"]) for b in blocks if key(b["prompt"])[:len(p)] == p), None)
            if not target:
                target = next((("retake", r["id"]) for r in retakes if key(r["prompt"])[:len(p)] == p), None)
            if not target:
                print("  no block or retake for generation", g["id"], repr(p[:50]))
                continue
            kind, name = target
            dest = vdir / "voice" / (f"{name}.mp3" if kind == "block" else f"retakes/{name}.mp3")
            if takes.get(name, {}).get("generation_id") == g["id"] and dest.exists():
                continue
            for url in (links[g["id"]]["download_url"], links[g["id"]].get("fallback_download_url")):
                try:
                    urllib.request.urlretrieve(url, dest)
                    break
                except Exception as e:  # noqa: BLE001 (try the fallback host)
                    print("  download failed, trying the fallback:", e)
            words = media.get(g["id"], {}).get("words")
            if words:
                (vdir / "tmp" / "voice" / f"{name}.el.json").write_text(json.dumps(words), encoding="utf-8")
            takes[name] = {"kind": kind, "generation_id": g["id"], "model": g.get("model_id"),
                           "credits": round(g.get("price", {}).get("credits", 0)), "dur": g.get("duration_secs")}
            print(f"  {dest.relative_to(ROOT)}  {g.get('duration_secs')} s  {takes[name]['credits']} credits")
    takes_path.write_text(json.dumps(takes, indent=1), encoding="utf-8")
    missing = [b["name"] for b in blocks if not (vdir / "voice" / f"{b['name']}.mp3").exists()]
    print(f"{len(blocks) - len(missing)}/{len(blocks)} block takes present" + (f"; missing: {missing}" if missing else ""))


# ---------------------------------------------------------------- cut

def recognise(src, cache, model):
    if cache.exists() and cache.stat().st_mtime > src.stat().st_mtime:
        return json.loads(cache.read_text(encoding="utf-8"))
    audio = read_audio(str(src))
    raw = transcribe_pieces(audio, piece_cuts(audio), model, vad_filter=False)
    cache.write_text(json.dumps(raw), encoding="utf-8")
    return raw


def align_lines(lines, raw):
    """Map recognised words onto the lines' words. Returns per line: word times (script spelling), the heard
    words, and the missing / changed / extra counts."""
    a, a_owner = [], []  # script subtokens -> (line index, word index)
    for li, ln in enumerate(lines):
        for wi, w in enumerate(ln["text"].split()):
            for t in subtokens(w):
                a.append(t); a_owner.append((li, wi))
    # whisper splits numbers ("$2" ",900", "$11" ".40"): merge them back into one word first
    merged = []
    for r in raw:
        if merged and re.match(r"^[.,]\d", r["word"]) and re.search(r"\d$", merged[-1]["word"]):
            merged[-1] = {**merged[-1], "word": merged[-1]["word"] + r["word"], "end": r["end"]}
        else:
            merged.append(dict(r))
    raw = merged
    b, b_src = [], []  # heard subtokens -> raw word index
    for ri, r in enumerate(raw):
        for t in (norm(p) for p in re.split(r"[\s\-]+", spell(r["word"]))):
            if t:
                b.append(t); b_src.append(ri)
    ops = difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes()
    hit = [None] * len(a)  # raw index heard for each script subtoken
    res = [{"missing": [], "changed": [], "extra": [], "heard": []} for _ in lines]
    last_line = 0
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            for k in range(i2 - i1):
                hit[i1 + k] = b_src[j1 + k]
        elif tag == "replace":
            for k in range(i2 - i1):  # spread over the heard span
                hit[i1 + k] = b_src[j1 + min(k * (j2 - j1) // (i2 - i1), j2 - j1 - 1)]
            li = a_owner[i1][0]
            res[li]["changed"].append(" ".join(a[i1:i2]) + " -> " + " ".join(b[j1:j2]))
        elif tag == "delete":
            for k in range(i1, i2):
                res[a_owner[k][0]]["missing"].append(a[k])
        elif tag == "insert":
            li = a_owner[i1 - 1][0] if i1 > 0 else 0
            res[li]["extra"].append(" ".join(b[j1:j2]))
        if i2 > i1:
            last_line = a_owner[i2 - 1][0]
    # per word: (start, end) from the heard words of its subtokens
    times = [[None] * len(ln["text"].split()) for ln in lines]
    for k, (li, wi) in enumerate(a_owner):
        if hit[k] is None:
            continue
        r = raw[hit[k]]
        cur = times[li][wi]
        times[li][wi] = (r["start"], r["end"]) if cur is None else (min(cur[0], r["start"]), max(cur[1], r["end"]))
    for li in range(len(lines)):
        hs = sorted({hit[k] for k, (l2, _) in enumerate(a_owner) if l2 == li and hit[k] is not None})
        res[li]["heard"] = " ".join(raw[h]["word"] for h in hs)
    return times, res


def fill_times(times, lo, hi):
    """Interpolate unheard words of one line inside (lo, hi)."""
    n = len(times)
    known = [i for i, t in enumerate(times) if t]
    if not known:
        step = (hi - lo) / max(n, 1)
        return [(lo + i * step, lo + (i + 1) * step) for i in range(n)]
    out = list(times)
    for i in range(n):
        if out[i] is None:
            prv = max((out[k][1] for k in range(i) if out[k]), default=lo)
            nxt = min((times[k][0] for k in range(i + 1, n) if times[k]), default=hi)
            out[i] = (prv, max(prv + 0.05, min(nxt, prv + 0.3)))
    return out


def trim_bounds(audio, a, b):
    """Shrink [a, b] (s) to where the level is above the clip's own speech level - 32 dB, with 50 ms pads."""
    s0, s1 = int(a * SR), int(b * SR)
    seg = audio[s0:s1]
    if len(seg) < WIN * 3:
        return a, b
    db = 20 * np.log10(frame_rms(seg, WIN))
    thr = max(np.percentile(db, 90) - 32, -60)
    loud = np.where(db > thr)[0]
    if not len(loud):
        return a, b
    return max(a, a + loud[0] * WIN / SR - 0.05), min(b, a + (loud[-1] + 1) * WIN / SR + 0.05)


def quietest(audio, a, b):
    """The quietest 10 ms point between a and b (s); a when the span is empty."""
    if b - a < 0.03:
        return (a + b) / 2
    s0, s1 = int(a * SR), int(b * SR)
    rms = frame_rms(audio[s0:s1], WIN)
    if not len(rms):
        return (a + b) / 2
    return a + (int(np.argmin(rms)) + 0.5) * WIN / SR


def inner_pauses(audio, a, b):
    """Silences longer than 1.2 s inside [a, b] (s)."""
    rms = frame_rms(audio[int(a * SR):int(b * SR)], WIN)
    if not len(rms):
        return []
    db = 20 * np.log10(rms)
    quiet = db < max(np.percentile(db, 90) - 35, -60)
    out, run = [], None
    for i, q in enumerate(quiet):
        if q and run is None:
            run = i
        elif not q and run is not None:
            if (i - run) * WIN / SR > 1.2:
                out.append(round((i - run) * WIN / SR, 2))
            run = None
    return out


def write_clip(src, a, b, speed, dest):
    d = b - a
    fade_out = max(d - 0.04, 0)
    af = (f"atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
          f"afade=t=out:st={fade_out:.3f}:d=0.04" + (f",atempo={speed}" if speed != 1 else ""))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", str(OUT_SR), "-ac", "1",
                    str(dest)], check=True)


def cut(video, speed, model):
    vdir = ROOT / video
    scenes, lines = parse(video)
    by_id = {l["id"]: l for l in lines}
    blocks = json.loads((vdir / "voice" / "blocks.json").read_text(encoding="utf-8"))
    (vdir / "voice" / "lines").mkdir(parents=True, exist_ok=True)
    (vdir / "tmp" / "voice").mkdir(parents=True, exist_ok=True)
    clips = {}
    for blk in blocks:
        src = vdir / "voice" / f"{blk['name']}.mp3"
        if not src.exists():
            print(f"  {blk['name']}: no take yet")
            continue
        audio = read_audio(str(src))
        dur = len(audio) / SR
        raw = recognise(src, vdir / "tmp" / "voice" / f"{blk['name']}.whisper.json", model)
        lns = [by_id[i] for i in blk["lines"]]
        times, res = align_lines(lns, raw)
        # rough span of every line from its heard words
        spans = []
        for li, t in enumerate(times):
            got = [x for x in t if x]
            spans.append((got[0][0], got[-1][1]) if got else None)
        # lines nothing was heard for sit between their neighbours
        for li in range(len(spans)):
            if spans[li] is None:
                lo = next((spans[k][1] for k in range(li - 1, -1, -1) if spans[k]), 0.0)
                hi = next((spans[k][0] for k in range(li + 1, len(spans)) if spans[k]), dur)
                spans[li] = (lo, hi)
        # cut points: the quietest spot between neighbouring lines
        cuts = [0.0] + [quietest(audio, spans[i][1], max(spans[i][1], spans[i + 1][0])) for i in range(len(spans) - 1)] + [dur]
        for li, ln in enumerate(lns):
            a, b = trim_bounds(audio, cuts[li], cuts[li + 1])
            wt = fill_times(times[li], a, b)
            flags = []
            if res[li]["missing"]:
                flags.append("missing: " + " ".join(res[li]["missing"]))
            if res[li]["extra"]:
                flags.append("extra: " + " | ".join(res[li]["extra"]))
            pauses = inner_pauses(audio, a, b)
            if pauses:
                flags.append("pause: " + ", ".join(f"{p} s" for p in pauses))
            clips[ln["id"]] = {"id": ln["id"], "block": blk["name"], "src": f"{blk['name']}.mp3",
                               "a": round(a, 3), "b": round(b, 3),
                               "words": [[round((s - a) / speed, 3), round((e - a) / speed, 3)] for s, e in wt],
                               "heard": res[li]["heard"], "changed": res[li]["changed"], "flags": flags}
    # retakes replace their lines
    for rt in sorted((vdir / "voice" / "retakes").glob("*.mp3")) if (vdir / "voice" / "retakes").exists() else []:
        lid = rt.stem
        if lid not in by_id:
            continue
        audio = read_audio(str(rt))
        raw = recognise(rt, vdir / "tmp" / "voice" / f"retake_{lid}.whisper.json", model)
        times, res = align_lines([by_id[lid]], raw)
        a, b = trim_bounds(audio, 0.0, len(audio) / SR)
        wt = fill_times(times[0], a, b)
        flags = (["missing: " + " ".join(res[0]["missing"])] if res[0]["missing"] else []) + \
                (["extra: " + " | ".join(res[0]["extra"])] if res[0]["extra"] else [])
        clips[lid] = {"id": lid, "block": "retake", "src": f"retakes/{rt.name}", "a": round(a, 3), "b": round(b, 3),
                      "words": [[round((s - a) / speed, 3), round((e - a) / speed, 3)] for s, e in wt],
                      "heard": res[0]["heard"], "changed": res[0]["changed"], "flags": flags}
    for lid, c in clips.items():
        dest = vdir / "voice" / "lines" / f"{lid}.wav"
        write_clip(vdir / "voice" / c["src"], c["a"], c["b"], speed, dest)
        c["dur"] = round((c["b"] - c["a"]) / speed, 3)
    ordered = [clips[l["id"]] for l in lines if l["id"] in clips]
    (vdir / "voice" / "clips.json").write_text(json.dumps({"speed": speed, "clips": ordered}, indent=1), encoding="utf-8")
    nflag = sum(1 for c in ordered if c["flags"])
    print(f"{len(ordered)}/{len(lines)} lines cut, {nflag} flagged")
    for c in ordered:
        if c["flags"]:
            print(f"  {c['id']:6s} {'; '.join(c['flags'])}   heard: {c['heard'][:70]}")


LEVEL_KEEP = 0.3     # share of a line's level deviation kept after levelling
THOUGHT_DB = 1.5     # thoughts sit this far under said lines
LEVEL_MAX = 12.0     # largest levelling gain either way (dB)


def speech_db(a, sr=48000):
    """gated speech level of a clip in dB: mean power of the 400 ms blocks (100 ms hop) within 20 dB of its loudest"""
    win, hop = int(0.4 * sr), int(0.1 * sr)
    if len(a) < win:
        p = np.array([np.mean(a.astype(np.float64) ** 2)])
    else:
        p = np.array([np.mean(a[i:i + win].astype(np.float64) ** 2) for i in range(0, len(a) - win + 1, hop)])
    p = p[p > 0]
    if not len(p):
        return float("-inf")
    p = p[p > p.max() * 0.01]
    return float(10 * np.log10(p.mean()))


# ---------------------------------------------------------------- place

def place(video, pauses_path):
    vdir = ROOT / video
    scenes, lines = parse(video)
    cj = json.loads((vdir / "voice" / "clips.json").read_text(encoding="utf-8"))
    clips = {c["id"]: c for c in cj["clips"]}
    missing = [l["id"] for l in lines if l["id"] not in clips]
    if missing:
        raise SystemExit(f"no clip for {len(missing)} line(s): {missing[:8]}: run cut first")
    pauses = json.loads(Path(pauses_path).read_text(encoding="utf-8")) if pauses_path and Path(pauses_path).exists() else {}
    FADE_OUT, FADE_IN = 0.5, 0.3
    t, words, placed = 0.0, [], []
    for sc in scenes:
        sp = pauses.get(f"scene {sc['scene']}", {})
        sc["start"] = round(t, 3)
        sc["fadeIn"] = 0.47 if sc["scene"] == scenes[0]["scene"] else FADE_IN
        t += sp.get("head", 1.0 if sc["scene"] == scenes[0]["scene"] else 1.8)
        prev = None
        for ln in (l for l in lines if l["scene"] == sc["scene"]):
            p, c = pauses.get(ln["id"], {}), clips[ln["id"]]
            if prev is not None:
                gap = 0.25 if prev["speaker"] == ln["speaker"] and prev["kind"] == ln["kind"] else 0.35
                if prev["text"].rstrip().endswith("?"):
                    gap = 0.45
                t += gap
            t += p.get("before", 0.0)
            ln["start"] = round(t, 3)
            for i, (w, (ws, we)) in enumerate(zip(ln["text"].split(), c["words"])):
                words.append({"word": w, "start": round(t + max(ws, 0), 3), "end": round(t + min(max(we, ws + 0.05), c["dur"]), 3),
                              "line": ln["id"], "i": i, "speaker": ln["speaker"], "kind": ln["kind"], "scene": ln["scene"]})
            placed.append((t, vdir / "voice" / "lines" / f"{ln['id']}.wav"))
            t += c["dur"]
            ln["end"] = round(t, 3)
            t += p.get("after", 0.0)
            prev = ln
        t += sp.get("tail", 0.8)
        sc["end"] = round(t + FADE_OUT, 3)
        sc["fadeOut"] = FADE_OUT
        t += FADE_OUT
    total = round(t + 3.0, 3)
    # words must not run backwards or overlap across lines
    for k in range(1, len(words)):
        if words[k]["start"] < words[k - 1]["start"]:
            words[k]["start"] = words[k - 1]["start"]
        words[k]["end"] = max(words[k]["end"], words[k]["start"] + 0.02)
    out = vdir / "voice"
    (out / "lines.json").write_text(json.dumps(lines, indent=1), encoding="utf-8")
    (out / "words.json").write_text(json.dumps(words, indent=0), encoding="utf-8")
    (out / "scenes.json").write_text(json.dumps({"total": total, "endCard": round(t, 3), "scenes": scenes}, indent=1), encoding="utf-8")
    # the dialogue track
    # each clip is levelled toward the median line level (LEVEL_KEEP of its own deviation kept, so a whisper stays
    # softer than a shout but no scene drops 10 LU under another); thoughts sit THOUGHT_DB under the said lines
    kind = {l["id"]: l["kind"] for l in lines}
    clips_a = [(start, wav, read_audio(str(wav), OUT_SR)) for start, wav in placed]
    lev = [speech_db(a) for _, _, a in clips_a]
    ref = float(np.median([x for x in lev if np.isfinite(x)]))
    track = np.zeros(int(total * OUT_SR) + OUT_SR, np.float32)
    gains = []
    for (start, wav, a), L in zip(clips_a, lev):
        g = 0.0 if not np.isfinite(L) else (ref - L) * (1 - LEVEL_KEEP)
        if kind.get(Path(wav).stem) == "thought":
            g -= THOUGHT_DB
        g = float(np.clip(g, -LEVEL_MAX, LEVEL_MAX))
        gains.append(g)
        s = int(start * OUT_SR)
        track[s:s + len(a)] += a * 10 ** (g / 20)
    print(f"levelling: median line {ref:.1f} dB; gains {min(gains):+.1f} .. {max(gains):+.1f} dB")
    (vdir / "audio").mkdir(parents=True, exist_ok=True)
    pcm = np.clip(track[:int(total * OUT_SR)], -1, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(OUT_SR), "-ac", "1", "-i", "-",
                    "-ac", "2", "-c:a", "pcm_s16le", str(vdir / "audio" / "dialogue.wav")], input=pcm.tobytes(), check=True)
    nw = len(words)
    print(f"{len(scenes)} scenes, {len(lines)} lines, {nw} words; film {total:.1f} s = {int(total // 60)}:{total % 60:04.1f} "
          f"({nw / (total / 60):.0f} words/min); audio/dialogue.wav written")
    for sc in scenes:
        print(f"  scene {sc['scene']:2d}  {sc['start']:7.1f} - {sc['end']:7.1f}  ({sc['end'] - sc['start']:5.1f} s, "
              f"{100 * sc['start'] / total:4.1f} %)  {sc['place']}, {sc['time']}")


# ---------------------------------------------------------------- review page

COLOURS = {"ben": "#d9772b", "jen": "#2a9d8f", "rosie": "#e9c46a", "gloria": "#d64545", "ray": "#8a9a4b"}


def review(video):
    import html
    vdir = ROOT / video
    scenes, lines = parse(video)
    cj = json.loads((vdir / "voice" / "clips.json").read_text(encoding="utf-8"))
    clips = {c["id"]: c for c in cj["clips"]}
    esc = html.escape
    tagged = lambda s: re.sub(r"(\[[^\]]*\])", r'<span class="tag">\1</span>', esc(s))
    rows = []
    for sc in scenes:
        rows.append(f'<tr class="sc"><td colspan="5"># {sc["scene"]} {esc(sc["place"])}, {esc(sc["time"])}: {esc(sc["goal"])}</td></tr>')
        for ln in (l for l in lines if l["scene"] == sc["scene"]):
            c = clips.get(ln["id"])
            col = COLOURS.get(ln["speaker"], "#aaa")
            flag = "".join(f'<div class="fl">{esc(f)}</div>' for f in (c["flags"] if c else ["no clip"]))
            chg = "".join(f'<div class="ch">{esc(x)}</div>' for x in (c["changed"] if c else []))
            player = f'<audio controls preload="none" src="lines/{ln["id"]}.wav"></audio>' if c else ""
            kind = {"said": "says", "thought": "thinks", "sung": "sings"}[ln["kind"]]
            rows.append(f'''<tr class="ln{' flagged' if c and c['flags'] else ''}" data-id="{ln['id']}"><td class="id">{ln['id']}</td>
<td><b style="color:{col}">{esc(ln['speaker'].upper())}</b> <span class="k">{kind}</span><div class="tx{' th' if ln['kind'] == 'thought' else ''}">{tagged(ln['tagged'])}</div>
<div class="hd">heard: {esc(c['heard']) if c else ''}</div>{chg}</td>
<td>{player}<div class="du">{f"{c['dur']:.2f} s" if c else ''} · {esc(c['block']) if c else ''}</div></td><td>{flag}</td>
<td><label><input type="checkbox" class="rt"> retake</label><input class="nt" placeholder="note"></td></tr>''')
    nflag = sum(1 for c in clips.values() if c["flags"])
    total = sum(c["dur"] for c in clips.values())
    page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{video} · voice review</title><style>
:root{{--bg:#14161a;--pn:#1d2026;--ln:#2c3039;--tx:#e8e6e1;--mu:#9aa0a8}}
body{{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 "Segoe UI",system-ui,sans-serif}}
main{{max-width:1280px;margin:0 auto;padding:28px 22px 90px}}h1{{margin:0 0 4px;font-size:26px}}.sub{{color:var(--mu);margin:0 0 18px}}
.bar{{display:flex;gap:12px;margin-bottom:16px;align-items:center}}.bar div{{background:var(--pn);border:1px solid var(--ln);border-radius:10px;padding:10px 14px}}
.bar b{{font-size:20px;display:block}}.bar span{{color:var(--mu);font-size:12px}}
table{{width:100%;border-collapse:collapse;background:var(--pn);border-radius:12px;overflow:hidden}}
td{{padding:8px 10px;border-top:1px solid var(--ln);vertical-align:top}}tr.sc td{{background:#23262e;color:#c9ccd2;font-weight:600}}
tr.flagged td{{background:#2a2020}}.id{{color:var(--mu);font:12px monospace;width:46px}}.k{{color:var(--mu);font-size:12px}}
.tx{{margin-top:2px;font-size:15px}}.th{{font-style:italic}}.tag{{color:#8fa8ff;font-style:normal;font-weight:600}}
.hd{{color:var(--mu);font-size:12px;margin-top:3px}}.ch{{color:#c7a96b;font-size:12px}}.fl{{color:#ff9b9b;font-size:12px}}
audio{{width:250px;height:32px}}.du{{color:var(--mu);font-size:12px}}.nt{{width:140px;background:#171a1f;border:1px solid var(--ln);color:var(--tx);border-radius:6px;padding:4px 6px;margin-top:4px}}
#out{{position:fixed;left:0;right:0;bottom:0;background:#0f1114ee;border-top:1px solid var(--ln);padding:10px 22px;display:flex;gap:12px;align-items:center}}
#out textarea{{flex:1;height:38px;background:#171a1f;color:var(--tx);border:1px solid var(--ln);border-radius:6px;font:12px monospace}}
button{{background:#6c8cff;color:#fff;border:0;border-radius:6px;padding:8px 12px;cursor:pointer}}
</style></head><body><main><h1>{video} · voice review</h1>
<p class="sub">Every line in script order: its tag, what whisper heard, and any flag. Clips are trimmed and sped up {cj['speed']}× (pitch kept).
Tick "retake" on any line to redo; the box at the bottom collects them.</p>
<div class="bar"><div><b>{len(clips)}/{len(lines)}</b><span>lines cut</span></div><div><b>{nflag}</b><span>flagged by the check</span></div>
<div><b>{total / 60:.1f} min</b><span>of speech after the speed-up</span></div>
<div><label><input type="checkbox" id="only"> show flagged only</label></div><div><button id="all">play from the top</button></div></div>
<table>{"".join(rows)}</table></main>
<div id="out"><span style="color:#9aa0a8">Retakes:</span><textarea id="res" readonly></textarea><button id="cp">Copy</button></div>
<script>
const rows=[...document.querySelectorAll('tr.ln')];
function upd(){{document.getElementById('res').value=rows.filter(r=>r.querySelector('.rt').checked).map(r=>r.dataset.id+(r.querySelector('.nt').value?' ('+r.querySelector('.nt').value+')':'')).join('; ');}}
document.querySelectorAll('input').forEach(i=>i.oninput=upd);
document.getElementById('only').onchange=e=>rows.forEach(r=>r.style.display=e.target.checked&&!r.classList.contains('flagged')?'none':'');
document.getElementById('cp').onclick=()=>navigator.clipboard.writeText(document.getElementById('res').value);
const auds=[...document.querySelectorAll('audio')];
auds.forEach((a,i)=>a.onended=()=>{{if(window.chain&&auds[i+1]){{auds[i+1].scrollIntoView({{block:'center'}});auds[i+1].play();}}}});
document.getElementById('all').onclick=()=>{{window.chain=true;auds[0].play();}};
</script></body></html>'''
    (vdir / "voice" / "review.html").write_text(page, encoding="utf-8")
    print("wrote", (vdir / "voice" / "review.html").relative_to(ROOT), f"({nflag} flagged)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["fetch", "cut", "place", "review"])
    ap.add_argument("video", help="video_N")
    ap.add_argument("status", nargs="*", help="fetch: saved run-status replies")
    ap.add_argument("--speed", type=float, default=1.1, help="cut: speed-up, pitch kept (default 1.1)")
    ap.add_argument("--model", default="medium.en", help="cut: faster-whisper model")
    ap.add_argument("--pauses", help="place: pauses.json (default video_N/voice/pauses.json when present)")
    a = ap.parse_args()
    if a.cmd == "fetch":
        fetch(a.video, a.status)
    elif a.cmd == "cut":
        cut(a.video, a.speed, a.model)
    elif a.cmd == "place":
        place(a.video, a.pauses or str(ROOT / a.video / "voice" / "pauses.json"))
    else:
        review(a.video)


if __name__ == "__main__":
    main()
