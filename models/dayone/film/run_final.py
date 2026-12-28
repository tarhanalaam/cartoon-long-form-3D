"""Draw the character images, then render the whole film, keeping Windows awake for as long as this runs (nothing in the
power settings is changed). Resumable: run it again after an interruption.
usage: SESSION=lead py models/dayone/film/run_final.py video_1/tmp/film"""
import ctypes, json, subprocess, sys
from pathlib import Path
film = Path(sys.argv[1])
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x1)      # continuous + system required
r = subprocess.run(["node", "models/dayone/film/render_cards.mjs", str(film).replace("\\", "/"), "6"])
want = [json.loads(l)["file"] for l in open(film / "cards.jsonl", encoding="utf8")]
miss = [f for f in want if not Path(f).exists() or Path(f).stat().st_size < 200]
print(f"character images: {len(want) - len(miss)}/{len(want)}", flush=True)
if r.returncode or miss:
    sys.exit(f"STOP: images missing, first {miss[:3]}")
sys.exit(subprocess.run([sys.executable, "models/dayone/blender/render_jobs.py", str(film / "jobs").replace("\\", "/")]).returncode)
