"""The labelled script -> line list, timing and words.json (SKILL.md "Pipeline" step 4).

usage:
  py scripts/voice_lines.py parse video_N
      writes video_N/voice/lines.json: every script line in order
      [{id "<scene>_<n>", scene, n, speaker, kind said|thought|sung, text, tagged}]
      text = what is heard and subtitled (audio tags like [crying] removed); tagged = the line as written, for voice
  py scripts/voice_lines.py blocks video_N [--max 2500]
      builds the ElevenLabs generation prompts (SKILL.md "Voice blocks"): one block per character and kind (said /
      thought / sung) in episode order, split at scene boundaries to <= --max characters; writes
      video_N/voice/blocks.json and the "## Voice blocks" section of script.md, then CHECKS them and exits 1 on any
      issue (nothing may be generated until it passes): a tag on every line, balanced brackets, no names / headers
      inside, no run of 4+ same-tag lines by one character, block sizes, every script line in exactly one block.
      Warnings (shown, not blocking): digits (read exactly as written), tags that look like stage directions.
  py scripts/voice_lines.py synth video_N [--pauses video_N/voice/pauses.json]
      no voice yet: estimates each line's duration from its words (a silent cut, or timing before the takes exist)
      and writes the film timeline:
        video_N/voice/lines.json   + start, end (s) per line
        video_N/voice/words.json   [{word, start, end, line, i, speaker, kind, scene}] (contracts.md section 8)
        video_N/voice/scenes.json  [{scene, place, time, goal, start, end, fadeIn, fadeOut}] (s), plus TOTAL
      pauses.json (optional, hand-written action beats): {"<line id>": {"before": s, "after": s},
      "scene <n>": {"head": s, "tail": s}}. head = silence before a scene's first line, tail = after its last.

Timing model (synth), tuned to the reference's ~150 words/min including silences:
  word  = scale * (0.10 + 0.042 * letters) s; scale 0.95 said, 1.05 thought, x1.1 for a child (SLOW)
  inside a line: +0.15 s after a comma, +0.30 after . ! ? and +0.45 after an ellipsis or a dash
  a line lasts at least 0.6 s; between lines: 0.40 s (0.30 same speaker, 0.50 after a question)
  scene: head 1.2 s, tail 1.0 s; fades through black 0.5 s out + 0.3 s in at every scene boundary
  end card: 3 s after the last scene.
The real mode (align takes, cut one clip per line, place them) is added when the takes exist.
"""
import argparse
import json
import re
from pathlib import Path

from common import ROOT

LINE = re.compile(r"^([A-Z][A-Z .']*?)(?: \((thinks|sings)\))?: (.+)$")
HEAD = re.compile(r"^# (\d+) ([^,]+), ([^:]+): (.+)$")
KIND = {None: "said", "thinks": "thought", "sings": "sung"}
MIN_LINE = 0.6  # s: the shortest line ("Oh.", "Mom.")
SLOW = ("rosie", "ruby")  # children speak a little slower
TAG = re.compile(r"\[[^\[\]]*\]")
STAGE = re.compile(r"\b(pacing|standing|sitting|walking|grinning|smiling|nodding|pointing|looks?|turns?|music)\b", re.I)


def untag(s):
    """The heard / subtitled text: audio tags removed, spaces tidied."""
    return re.sub(r"\s+", " ", TAG.sub(" ", s)).replace(" ,", ",").replace(" .", ".").strip()


def script_block(text):
    """The script section after '## Script' (up to the next '## '): its first ``` block if it has one, else all of it."""
    sec = re.split(r"^## ", text.split("## Script", 1)[1], maxsplit=1, flags=re.M)[0]
    sec = re.sub(r"<!--.*?-->", "", sec, flags=re.S)
    return sec.split("```", 2)[1] if sec.count("```") >= 2 else sec


def parse(video):
    """script.md -> (scenes, lines). The script follows '## Script' (in a ``` block or bare)."""
    text = (ROOT / video / "script.md").read_text(encoding="utf-8")
    block = script_block(text)
    scenes, lines, cur, n = [], [], None, 0
    for raw in block.splitlines():
        s = raw.strip()
        if not s:
            continue
        m = HEAD.match(s)
        if m:
            cur = int(m.group(1)); n = 0
            scenes.append({"scene": cur, "place": m.group(2).strip(), "time": m.group(3).strip(), "goal": m.group(4).strip()})
            continue
        m = LINE.match(s)
        if not m:
            raise SystemExit(f"unparsed script line: {s!r}")
        if cur is None:
            raise SystemExit("a line before the first scene header")
        n += 1
        tagged = m.group(3).strip()
        if not untag(tagged):
            raise SystemExit(f"a line with tags but no words: {s!r}")
        lines.append({"id": f"{cur}_{n}", "scene": cur, "n": n, "speaker": m.group(1).strip().lower(),
                      "kind": KIND[m.group(2)], "text": untag(tagged), "tagged": tagged})
    return scenes, lines


def word_dur(w, kind, speaker):
    letters = len(re.sub(r"[^A-Za-z0-9]", "", w))
    scale = 0.95 if kind == "said" else 1.05
    if speaker in SLOW:
        scale *= 1.1
    return scale * (0.10 + 0.042 * max(letters, 1))


def after_word(w):
    if w.endswith("…") or w.endswith("...") or w.endswith("—") or w.endswith("-"):
        return 0.45
    if re.search(r"[.!?][\"”']?$", w):
        return 0.30
    if re.search(r"[,;:][\"”']?$", w):
        return 0.15
    return 0.0


def synth(video, pauses_path):
    scenes, lines = parse(video)
    pauses = json.loads(Path(pauses_path).read_text(encoding="utf-8")) if pauses_path and Path(pauses_path).exists() else {}
    FADE_OUT, FADE_IN = 0.5, 0.3
    t, words, prev = 0.0, [], None
    by_scene = {s["scene"]: s for s in scenes}
    for sc in scenes:
        sp = pauses.get(f"scene {sc['scene']}", {})
        sc["start"] = round(t, 3)
        sc["fadeIn"] = 0.47 if sc["scene"] == scenes[0]["scene"] else FADE_IN  # the episode fades in over ~14 f
        t += sp.get("head", 1.2)
        prev = None
        for ln in (l for l in lines if l["scene"] == sc["scene"]):
            p = pauses.get(ln["id"], {})
            if prev is not None:
                gap = 0.30 if prev["speaker"] == ln["speaker"] and prev["kind"] == ln["kind"] else 0.40
                if prev["text"].rstrip().endswith("?"):
                    gap = 0.50
                t += gap
            t += p.get("before", 0.0)
            ln["start"] = round(t, 3)
            toks = ln["text"].split()
            for i, w in enumerate(toks):
                d = word_dur(w, ln["kind"], ln["speaker"])
                words.append({"word": w, "start": round(t, 3), "end": round(t + d, 3), "line": ln["id"], "i": i,
                              "speaker": ln["speaker"], "kind": ln["kind"], "scene": ln["scene"]})
                t += d
                if i < len(toks) - 1:
                    t += after_word(w)
            if t - ln["start"] < MIN_LINE:  # a one-word line still needs time to be read and heard
                words[-1]["end"] = round(words[-1]["end"] + MIN_LINE - (t - ln["start"]), 3)
                t = ln["start"] + MIN_LINE
            ln["end"] = round(t, 3)
            t += p.get("after", 0.0)
            prev = ln
        t += sp.get("tail", 1.0)
        sc["end"] = round(t + FADE_OUT, 3)
        sc["fadeOut"] = FADE_OUT
        t += FADE_OUT
    total = round(t + 3.0, 3)  # + the end card
    out = ROOT / video / "voice"
    out.mkdir(parents=True, exist_ok=True)
    (out / "lines.json").write_text(json.dumps(lines, indent=1), encoding="utf-8")
    (out / "words.json").write_text(json.dumps(words, indent=0), encoding="utf-8")
    (out / "scenes.json").write_text(json.dumps({"total": total, "endCard": round(t, 3), "scenes": scenes}, indent=1), encoding="utf-8")
    nw = len(words)
    print(f"{len(scenes)} scenes, {len(lines)} lines, {nw} words; film {total:.1f} s = {int(total // 60)}:{total % 60:04.1f} "
          f"({nw / (total / 60):.0f} words/min)")
    for sc in scenes:
        print(f"  scene {sc['scene']:2d}  {sc['start']:7.1f} - {sc['end']:7.1f}  ({sc['end'] - sc['start']:5.1f} s, "
              f"{100 * sc['start'] / total:4.1f} %)  {sc['place']}, {sc['time']}")


def build_blocks(lines, maxc):
    """One block per (speaker, kind) in episode order, split at scene boundaries (or, if one scene is too big, at a
    line boundary) so no block passes maxc characters. Lines inside a block are separated by a blank line."""
    groups = {}
    for ln in lines:
        groups.setdefault((ln["speaker"], ln["kind"]), []).append(ln)
    blocks = []
    for (sp, kind), lns in groups.items():
        cur, size, part = [], 0, 1
        for i, ln in enumerate(lns):
            add = len(ln["tagged"]) + (2 if cur else 0)
            new_scene = cur and ln["scene"] != cur[-1]["scene"]
            if cur and size + add > maxc:
                # cut at the last scene boundary inside cur if there is one, else here
                cut = max((j for j in range(1, len(cur)) if cur[j]["scene"] != cur[j - 1]["scene"]), default=len(cur))
                blocks.append((sp, kind, part, cur[:cut])); part += 1
                cur = cur[cut:]; size = sum(len(x["tagged"]) for x in cur) + 2 * max(len(cur) - 1, 0)
                add = len(ln["tagged"]) + (2 if cur else 0)
            cur.append(ln); size += add
        if cur:
            blocks.append((sp, kind, part, cur))
    out = []
    for sp, kind, part, lns in blocks:
        prompt = "\n\n".join(l["tagged"] for l in lns)
        out.append({"name": f"{sp}_{ {'said': 'said', 'thought': 'thoughts', 'sung': 'sung'}[kind]}_{part}",
                    "speaker": sp, "kind": kind, "lines": [l["id"] for l in lns], "prompt": prompt, "chars": len(prompt)})
    return out


def check_blocks(blocks, lines, maxc):
    issues, warns = [], []
    seen = [i for b in blocks for i in b["lines"]]
    if sorted(seen) != sorted(l["id"] for l in lines) or len(seen) != len(set(seen)):
        issues.append(f"lines in blocks ({len(seen)}) don't match the script ({len(lines)})")
    by_id = {l["id"]: l for l in lines}
    for b in blocks:
        if b["chars"] > maxc:
            issues.append(f"{b['name']}: {b['chars']} characters > {maxc}")
        run_tag, run = None, 0
        for lid in b["lines"]:
            t = by_id[lid]["tagged"]
            first = re.match(r"\[([^\[\]]+)\]", t)
            if not first:
                issues.append(f"{lid} ({b['name']}): no opening audio tag: {t[:60]!r}")
            if t.count("[") != t.count("]"):
                issues.append(f"{lid}: unbalanced brackets: {t[:60]!r}")
            if re.search(r"\b[A-Z]{2,}(?: \((?:thinks|sings)\))?:", t) or t.lstrip().startswith("#"):
                issues.append(f"{lid}: a name or header inside the line: {t[:60]!r}")
            if re.search(r"\d", untag(t)):
                warns.append(f"{lid}: digits are read exactly as written: {untag(t)[:60]!r}")
            for tag in TAG.findall(t):
                if STAGE.search(tag):
                    warns.append(f"{lid}: {tag} looks like a stage direction (not performed)")
            key = first.group(1).strip().lower() if first else None
            run = run + 1 if key and key == run_tag else 1
            run_tag = key
            if run == 4:
                issues.append(f"{b['name']}: 4+ lines in a row tagged [{key}] (flat delivery), ending at {lid}")
    return issues, warns


def write_blocks_md(video, blocks, total):
    path = ROOT / video / "script.md"
    text = path.read_text(encoding="utf-8")
    parts = [f"<!-- Written by `py scripts/voice_lines.py blocks {video}`; do not edit by hand (edit the script and rerun). -->"]
    for b in blocks:
        parts.append(f"### {b['speaker'].upper()} ({b['kind']}) → voice/{b['name']}.mp3  ({b['chars']} characters, "
                     f"lines {b['lines'][0]} … {b['lines'][-1]})\n```\n{b['prompt']}\n```")
    parts.append(f"**Checklist:** {len(blocks)} blocks, {total} characters in all. Files: "
                 + ", ".join(f"`{b['name']}.mp3`" for b in blocks) + ".")
    section = "## Voice blocks\n" + "\n\n".join(parts) + "\n\n"
    if "## Voice blocks" in text:
        head, rest = text.split("## Voice blocks", 1)
        tail = re.split(r"^(?=## )", rest, maxsplit=1, flags=re.M)
        text = head + section + (tail[1] if len(tail) > 1 else "")
    else:
        text = text.rstrip() + "\n\n" + section
    path.write_text(text, encoding="utf-8")


def blocks_cmd(video, maxc):
    scenes, lines = parse(video)
    blocks = build_blocks(lines, maxc)
    issues, warns = check_blocks(blocks, lines, maxc)
    total = sum(b["chars"] for b in blocks)
    out = ROOT / video / "voice"; out.mkdir(parents=True, exist_ok=True)
    (out / "blocks.json").write_text(json.dumps(blocks, indent=1, ensure_ascii=False), encoding="utf-8")
    write_blocks_md(video, blocks, total)
    for b in blocks:
        print(f"  {b['name']:22s} {len(b['lines']):3d} lines {b['chars']:6d} chars")
    print(f"{len(blocks)} blocks, {len(lines)} lines, {total} characters")
    for w in warns:
        print("  warning:", w)
    for i in issues:
        print("  ISSUE:", i)
    if issues:
        raise SystemExit(f"{len(issues)} issue(s): fix the script and rerun; nothing may be generated yet")
    print("check passed: 0 issues")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["parse", "synth", "blocks"])
    ap.add_argument("video", help="video_N")
    ap.add_argument("--pauses", help="pauses.json (default video_N/voice/pauses.json when present)")
    ap.add_argument("--max", type=int, default=2500, help="blocks: most characters per block (default 2500)")
    a = ap.parse_args()
    if a.cmd == "parse":
        scenes, lines = parse(a.video)
        out = ROOT / a.video / "voice"; out.mkdir(parents=True, exist_ok=True)
        (out / "lines.json").write_text(json.dumps(lines, indent=1), encoding="utf-8")
        print(f"{len(scenes)} scenes, {len(lines)} lines")
    elif a.cmd == "blocks":
        blocks_cmd(a.video, a.max)
    else:
        synth(a.video, a.pauses or str(ROOT / a.video / "voice" / "pauses.json"))


if __name__ == "__main__":
    main()
