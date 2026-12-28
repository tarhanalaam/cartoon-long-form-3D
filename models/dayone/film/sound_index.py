"""film/shots.json -> video_1/tmp/export/shots.json, the picture index audio/timeline.py reads (old camera names kept).
usage: py models/dayone/film/sound_index.py video_1/tmp/film"""
import json, sys
from pathlib import Path
S = json.loads((Path(sys.argv[1]) / "shots.json").read_text())
out, sc7 = [], False
for i, s in enumerate(S, 1):
    sp, t, n = s["spec"], s["spec"]["t"], s["scene"]
    what = sp.get("cam") or sp.get("who") or ""
    if t == "I":
        what = {"bottle_6": "hallway.cam_bottle"}.get(sp["at"] if isinstance(sp["at"], str) else "", "hallway.cam_keys" if n == 3 else "")
    if n == 7 and t == "K" and s["id"] != "07_01":
        t = "W"                                   # the reveal: the tarp comes off
    if n == 18 and t == "K" and sp["p"][0] > 18:
        what = "driveway.cam_jen_engine"          # Jen's car runs
    out.append({"id": i, "a": s["a"], "b": s["b"], "scene": n, "t": t, "what": what})
Path("video_1/tmp/export/shots.json").write_text(json.dumps({"total": S[-1]["b"], "shots": out}, indent=1))
print(len(out), "shots,", S[-1]["b"], "frames")
