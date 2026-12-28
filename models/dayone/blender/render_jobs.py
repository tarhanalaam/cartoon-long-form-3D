"""The Blender shot renderer: render a list of shot jobs to PNG frames, resumably.

usage: py models/dayone/blender/render_jobs.py <jobs dir | job.json ...> [--only id,..] [--plan] [--workers N]
                                               [--comp-only] [--force-comp] [--cpu]

  <jobs dir>     every *.json in it (video_1/tmp/jobs/); the job format is in jobs.py and world_to_lead.md
  --only         job ids to render (comma separated)
  --plan         check the jobs and print the plan (units, pieces, estimated GPU time), render nothing
  --workers N    composite processes (default 6)
  --comp-only    composite only from plates already on disk
  --force-comp   recomposite every frame (frames older than their plates, cards, job or LUTs are redone anyway)
  --cpu          render pieces on the CPU instead of the GPU (stable, ~25x slower)
  env SHOT_PAUSE GPU rest between pieces in s (default 0: a steady load faults less); SHOT_COOLDOWN pause after
                 3 faults in 3 min (default 0: the faults are not thermal)
  env SHOT_HEATER=0 no steady background load (heater.py; without it a fresh Blender faults ~60 % of the time)
  env SHOT_CPU_HELP=1 the CPU renders pieces alongside the GPU (only worth it when the GPU faults most of the time)
  env SHOT_STANDBY=0 no warm standby worker (default: one is kept loaded so a crash resumes at once)
  env SESSION    the session name written in gpu.lock (default world; the lead runs it with SESSION=lead)

How it works (see shot.py, den.py, comp.py): every distinct set state is a "unit", rendered once by Cycles as
8-sample pieces (GPU, chunks of <= 8.5 min holding video_1/tmp/coord/gpu.lock, a crashed chunk resumes in a fresh
Blender, a piece that faults 4 times in a row is rendered on the CPU), merged + denoised + bloomed on the CPU
(den.py), then each frame is composited with the cards (comp.py, parallel processes). Everything resumes from disk:
pieces, plates and frames that exist are skipped. Units live in video_1/tmp/frames/_units/<key>/ and are shared by
jobs; frames go to each job's "out" pattern; a QA log per job in video_1/tmp/frames/<id>/_qa.json; timings in
video_1/tmp/frames/_report.json.
"""
import atexit
import json
import os
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import jobs as J                                   # noqa: E402
from common import BLEND, BLENDER, EP, ROOT, write_json  # noqa: E402
from gpulock import SESSION, free, take             # noqa: E402

CHUNK_S = 510
WATCHDOG_S = 150          # no worker output for this long = a hung GPU (seen: 100 % busy, no progress)
MAX_FAULTS = 4           # faults of one piece before it is rendered on the CPU
FRAMES = EP / "tmp" / "frames"
NEED_DATA = None          # unit keys that need the depth/index data pass (units used by a job with cards); None = all
REPORT = FRAMES / "_report.json"
POSTD = ROOT / "models" / "assets" / "dayone" / "blender" / "post"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------ status of a unit
def unit_status(key, st):
    d = J.units_root() / key
    n = max(1, st["spp"] // J.PIECE_SPP)
    done_plate = (d / "plate.npy").exists() and (d / "bloom.npy").exists()
    have = {int(p.stem[1:]) for p in (d / "pieces").glob("c[0-9][0-9][0-9].exr")} if (d / "pieces").exists() else set()
    pieces = [] if (d / "plate.npy").exists() else [k for k in range(n) if k not in have]
    need = NEED_DATA is None or key in NEED_DATA
    return {"data": need and not (d / "data.npz").exists(), "pieces": pieces, "plate": done_plate,
            "ready_den": (not (d / "plate.npy").exists() and not pieces and (d / "meta.json").exists())
                          or ((d / "plate.npy").exists() and not (d / "bloom.npy").exists())}


# ------------------------------------------------------------------ GPU / CPU workers
class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.piece_s = []; self.cpu_piece_s = []; self.data_s = []; self.faults = 0; self.chunks = 0; self.gpu_wall = 0.0
        self.den_s = []; self.comp = {}


_standby = {"p": None, "q": None, "n": 0}
atexit.register(lambda: kill_standby())


def _worker_cmd(q, cpu, standby=False):
    return [BLENDER, "-b", str(BLEND), "--gpu-backend", "opengl", "-P", str(HERE / "shot.py"), "--", str(q),
            "--deadline", str(CHUNK_S if not cpu else 3600), "--pause", os.environ.get("SHOT_PAUSE", "0")] \
        + (["--cpu"] if cpu else []) + (["--standby", "--parent", str(os.getpid()), "--hold"] if standby else [])


def spawn_standby():
    """a GPU worker that loads the world now (CPU only) and waits for its queue: a crashed chunk resumes at once"""
    _standby["n"] += 1
    q = FRAMES / "_units" / f"_queue_sb{_standby['n'] % 4}.json"
    q.unlink(missing_ok=True)
    q.parent.mkdir(parents=True, exist_ok=True)
    _standby["p"] = subprocess.Popen(_worker_cmd(q, False, True), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     cwd=str(ROOT), text=True, errors="replace")
    _standby["q"] = q


def kill_standby():
    p = _standby["p"]
    if p is not None and p.poll() is None:
        p.kill()
    _standby["p"] = None


_lock = {"line": None, "job": ""}
_heat = {"p": None}
HEAT_START, HEAT_RUN = "10,2", "1,4"       # heater strength for a fresh worker's first pieces / after them (heater.py)
HEAT_PIECES = 4


def heat_level(lv):
    p = _heat["p"]
    if p is not None and p.poll() is None:
        try:
            p.stdin.write(lv + "\n"); p.stdin.flush()
        except OSError:
            pass


def heater(on):
    """the light steady GPU load that keeps Cycles from faulting (heater.py); only while we hold the GPU lock"""
    p = _heat["p"]
    if on:
        if os.environ.get("SHOT_HEATER", "1") == "0" or (p is not None and p.poll() is None):
            return
        _heat["p"] = subprocess.Popen([sys.executable, str(HERE / "heater.py"), str(os.getpid())],
                                      stdin=subprocess.PIPE, text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        if _heat["p"].poll() is not None:
            log("  WARNING: heater.py did not start; expect more GPU faults")
    elif p is not None:
        if p.poll() is None:
            p.kill(); p.wait()
        _heat["p"] = None


def _handover(q):
    """the worker reached the end of its chunk and idles: offer the GPU lock to the other sessions for a moment; take it
    back and go on with the same (healthy) process, or stop the worker if somebody else took it"""
    heater(False)
    free(_lock["line"]); _lock["line"] = None
    time.sleep(6)                              # the others poll every 5 s
    _lock["line"] = take(SESSION, _lock["job"])
    if _lock["line"] is None:
        log("  another session took the GPU: my worker stops here and resumes later")
    if _lock["line"]:
        heater(True); heat_level(HEAT_RUN)             # a proven worker goes on
    q.with_suffix(".go" if _lock["line"] else ".stop").write_text("")


def run_worker(units, cpu, stats, faults):
    logf = FRAMES / "_units" / ("_worker_cpu.log" if cpu else "_worker.log")
    t0 = time.time()
    if cpu or os.environ.get("SHOT_STANDBY", "1") == "0":
        q = FRAMES / "_units" / ("_queue_cpu.json" if cpu else "_queue.json")
        write_json(q, {"units": units})
        p = subprocess.Popen(_worker_cmd(q, cpu), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=str(ROOT),
                             text=True, errors="replace")
    else:
        if _standby["p"] is None or _standby["p"].poll() is not None:
            spawn_standby()
        p, q = _standby["p"], _standby["q"]
        tmp = q.with_suffix(".tmp")
        write_json(tmp, {"units": units})
        for x in (".go", ".stop"):
            q.with_suffix(x).unlink(missing_ok=True)
        os.replace(tmp, q)                     # the standby starts the moment the file appears
        spawn_standby()                        # the next one loads while this one renders
    current = [None]; last = [time.time()]; npiece = 0
    if not cpu:
        heat_level(HEAT_START)
    stop = [False]

    def watchdog():
        while p.poll() is None and not stop[0]:
            if time.time() - last[0] > (WATCHDOG_S if not cpu else 1800):
                log("  watchdog: no progress, stopping my worker", p.pid)
                p.kill(); return
            time.sleep(5)
    threading.Thread(target=watchdog, daemon=True).start()
    fault = False
    with open(logf, "a", encoding="utf8") as lf:
        for ln in p.stdout:
            lf.write(ln); lf.flush()
            last[0] = time.time()
            w = ln.split()
            if ln.startswith("CHUNK_END") and not cpu:
                _handover(q)
            elif ln.startswith("START_PIECE"):
                current[0] = (w[1], int(w[2]))
            elif ln.startswith("START_DATA"):
                current[0] = (w[1], "data")
            elif ln.startswith("DONE_PIECE"):
                with stats.lock:
                    (stats.cpu_piece_s if cpu else stats.piece_s).append(float(w[3][:-1]))
                faults.pop((w[1], int(w[2])), None); current[0] = None
                npiece += 1
                if not cpu and npiece == HEAT_PIECES:
                    heat_level(HEAT_RUN)
            elif ln.startswith("DONE_DATA"):
                with stats.lock:
                    stats.data_s.append(float(w[2][:-1]))
                faults.pop((w[1], "data"), None); current[0] = None
            elif ln.startswith(("GPU_FAULT", "BAD_PIECE")) or "Illegal" in ln and "Error" in ln:
                fault = True
    rc = p.wait(); stop[0] = True
    if rc != 0 or fault:
        if current[0] is not None:
            faults[current[0]] = faults.get(current[0], 0) + 1
            tk = (current[0][0], "total")
            faults[tk] = faults.get(tk, 0) + 1
            save_faults(faults)
        with stats.lock:
            stats.faults += 1
    with stats.lock:
        stats.chunks += 1
        if not cpu:
            stats.gpu_wall += time.time() - t0
    return rc


def _faults_path():
    return J.units_root() / "_faults.json"


def load_faults():
    """fault counts survive a restart (keyed by unit key, so a changed state starts clean)"""
    try:
        d = json.loads(_faults_path().read_text())
    except (FileNotFoundError, ValueError):
        return {}
    out = {}
    for k, v in d.items():
        key, piece = k.split("|", 1)
        out[(key, int(piece) if piece.isdigit() else piece)] = v
    return out


def save_faults(faults):
    try:
        tmp = _faults_path().with_suffix(".tmp")
        tmp.write_text(json.dumps({f"{k}|{p}": v for (k, p), v in faults.items()}))
        os.replace(tmp, _faults_path())
    except OSError:
        pass


def keep_awake():
    """ask Windows not to idle-sleep while this process runs (no setting changes; ends with the process)"""
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)     # ES_CONTINUOUS | ES_SYSTEM_REQUIRED


def _claim_path(key, k):
    return J.units_root() / key / "pieces" / f"c{k:03d}.claim"


def _unclaim(claims):
    for key, k in claims:
        try:
            _claim_path(key, k).unlink()
        except FileNotFoundError:
            pass
    claims.clear()


def gpu_loop(units, stats, faults, cpu_only):
    """render data + pieces of every unit; returns when nothing is left.
    The CPU takes a piece (or data pass) that faulted MAX_FAULTS times on the GPU, one at a time; with SHOT_CPU_HELP=1
    also the next piece of the unit that faults most. It claims the piece (pieces/cNNN.claim) so the GPU
    skips it; one piece at a time keeps the GPU from waiting long on the CPU at the end."""
    cpu_thread = None
    claims = set()
    for c in J.units_root().glob("*/pieces/*.claim"):      # a previous run's claims
        c.unlink()
    fault_times = []
    while True:
        cpu_idle = cpu_thread is None or not cpu_thread.is_alive()
        if cpu_idle:
            _unclaim(claims)
        todo, cand, cpu_data = [], [], []
        for key, st in units.items():
            s = unit_status(key, st)
            pieces = [k for k in s["pieces"] if (key, k) not in claims]
            if not s["data"] and not pieces:
                continue
            ent = {"key": key, "state": st, "data": s["data"], "pieces": pieces,
                   "seeds": {str(k): faults[(key, k)] for k in pieces if faults.get((key, k))}}
            if s["data"] and faults.get((key, "data"), 0) >= MAX_FAULTS:
                cpu_data.append({"key": key, "state": st, "data": True, "pieces": []}); ent["data"] = False
            if not s["data"]:
                cand += [(faults.get((key, k), 0) >= MAX_FAULTS, faults.get((key, "total"), 0), key, k) for k in pieces]
            if ent["data"] or ent["pieces"]:
                todo.append(ent)
        # finish what is started: the unit with the fewest pieces left goes first, so plates come out even while the GPU
        # faults a lot; a unit whose current piece keeps faulting (a bad view) drops behind the others
        def order(u):
            stuck = max([faults.get((u["key"], k), 0) for k in u["pieces"]] + [faults.get((u["key"], "data"), 0) if u["data"] else 0])
            return (max(0, stuck - 1), len(u["pieces"]), faults.get((u["key"], "total"), 0))
        todo.sort(key=order)
        if cpu_only:
            cpu_data, todo = cpu_data + todo, []
            cand = []
        if cpu_idle and (cpu_data or cand):
            if cpu_data:
                job = cpu_data
                what = f"{len(cpu_data)} data passes"
            else:
                bad, _, key, k = max(cand, key=lambda c: (c[0], c[1], c[3]))
                if not bad and (len(cand) < 2 or os.environ.get("SHOT_CPU_HELP", "0") == "0"):
                    job = None                   # healthy GPU: the CPU helper would only slow it (scene sync, BVH)
                else:
                    _claim_path(key, k).parent.mkdir(parents=True, exist_ok=True)     # a unit nobody started yet
                    _claim_path(key, k).write_text(str(os.getpid())); claims.add((key, k))
                    job = [{"key": key, "state": units[key],
                            "data": False, "pieces": [k], "seeds": {str(k): faults.get((key, k), 0)}}]
                    for u in todo:
                        if u["key"] == key:
                            u["pieces"] = [x for x in u["pieces"] if x != k]
                    todo = [u for u in todo if u["data"] or u["pieces"]]
                    what = f"piece {key} {k}" + (" (faulted on the GPU)" if bad else "")
            if job:
                log(f"CPU: {what}")
                cpu_thread = threading.Thread(target=run_worker, args=(job, True, stats, {}), daemon=True)
                cpu_thread.start()
        if not todo:
            if cpu_thread is not None and cpu_thread.is_alive():
                time.sleep(5); continue
            _unclaim(claims)
            if any(unit_status(k, st)["pieces"] or unit_status(k, st)["data"] for k, st in units.items()):
                continue
            if any(unit_status(k, st)["ready_den"] for k, st in units.items()):
                time.sleep(5); continue          # den may still reject a piece (PIECE_OUTLIER) -> render it again
            kill_standby()
            return
        _lock["job"] = f"shot renderer ({len(todo)} units)"
        _lock["line"] = None
        while _lock["line"] is None:
            _lock["line"] = take(SESSION, _lock["job"])
            if _lock["line"] is None:
                time.sleep(20)
        heater(True)
        try:
            rc = run_worker(todo, False, stats, faults)
        finally:
            heater(False)
            if _lock["line"]:
                free(_lock["line"]); _lock["line"] = None
        if rc == 5:
            log("FATAL: rigdefs.py or world.blend changed during this run (STALE_STATE): run render_jobs again")
            kill_standby(); sys.stdout.flush(); os._exit(5)
        if rc == 4:
            log("FATAL: the world .blend has missing images (MISSING_IMAGES in _worker.log): rebuild it with build.py")
            kill_standby(); sys.stdout.flush(); os._exit(4)
        if rc != 0:
            fault_times.append(time.time())
            recent = [t for t in fault_times if time.time() - t < 180]
            cool = float(os.environ.get("SHOT_COOLDOWN", "0"))
            if len(recent) >= 3 and cool > 0:      # a pause after a fault cluster (the lock is free meanwhile)
                log(f"  {len(recent)} GPU faults in 3 min: cooling down {cool:.0f} s, then resuming")
                time.sleep(cool)
            else:
                log(f"  worker exit {rc} (GPU fault): resuming in a fresh Blender")
        time.sleep(2)


def den_loop(units, stats, done_flag):
    """merge + denoise + bloom finished units on the CPU, until the GPU loop is done and nothing is left"""
    while True:
        ready = [k for k, st in units.items() if unit_status(k, st)["ready_den"]]
        if not ready:
            if done_flag.is_set():
                ready = [k for k, st in units.items() if unit_status(k, st)["ready_den"]]
                if not ready:
                    return
            else:
                time.sleep(10); continue
        batch = ready[:12]
        t0 = time.time()
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(HERE / "den.py"), "--"] + batch,
                           capture_output=True, text=True, errors="replace", cwd=str(ROOT))
        for ln in r.stdout.splitlines():
            if ln.startswith(("DONE_PLATE", "DEN_", "NO_PIECES", "DONE_BLOOM", "PIECE_OUTLIER")):
                log("  " + ln)
                if ln.startswith("DONE_PLATE"):
                    with stats.lock:
                        stats.den_s.append(float(ln.split()[4][:-1]))
        if time.time() - t0 < 2 and not any(unit_status(k, units[k])["plate"] for k in batch) \
                and "PIECE_OUTLIER" not in r.stdout:
            log("  den.py made nothing:", r.stdout[-500:]); time.sleep(30)


# ------------------------------------------------------------------ compositing
_jcache = {}


def _mt(p):
    try:
        return p.stat().st_mtime
    except (FileNotFoundError, OSError):
        return 0.0


def frame_stale(j, frf, f, out):
    """a frame is redone when any input is newer: its plates/blooms, the job file, its cards, the rig's LUTs"""
    t = _mt(out)
    if t == 0.0:
        return True
    ur = J.units_root()
    src = [Path(j["_path"]), POSTD / f"lut1_{j['rig']}.npy", POSTD / f"lut2_{j['rig']}.npy"]
    for k, _ in frf["units"]:
        src += [ur / k / "plate.npy", ur / k / "bloom.npy"]
    for c in j.get("cards", []):
        if c.get("seq"):
            try:
                src.append(ROOT / (c["seq"] % f))
            except TypeError:
                pass
        if c.get("img"):
            src.append(ROOT / c["img"])
    return any(_mt(x) > t for x in src)


def comp_frames(job_path, frames, force):
    from comp import FrameMaker, save_png
    if job_path not in _jcache:
        j = J.load_job(job_path)
        fr, _ = J.plan(j)
        _jcache[job_path] = (j, fr, FrameMaker(j, J.units_root()))
    j, fr, fm = _jcache[job_path]
    qa, n, t0 = {}, 0, time.time()
    for f in frames:
        out = J.out_path(j, f)
        if not force and not frame_stale(j, fr[f], f, out):
            continue
        img, q = fm.frame(fr[f])
        save_png(img, out)
        n += 1
        if q:
            qa[f] = q
    return j["id"], n, time.time() - t0, qa


def job_ready(j, units_of_job, units):
    return all(unit_status(k, units[k])["plate"] and not unit_status(k, units[k])["data"] for k in units_of_job)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); return 0
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 6
    paths = []
    skip = {"--only", "--workers"}
    i = 0
    while i < len(args):
        a = args[i]
        if a in skip:
            i += 2; continue
        if a.startswith("--"):
            i += 1; continue
        p = Path(a)
        paths += sorted(p.glob("*.json")) if p.is_dir() else [p]
        i += 1
    jobs, errs = [], []
    for p in paths:
        j = J.load_job(p)
        if only and j["id"] not in only:
            continue
        e = J.validate(j)
        if e:
            errs += [f"{p.name}: {x}" for x in e]
        jobs.append(j)
    if errs:
        print("job errors:\n  " + "\n  ".join(errs)); return 2
    units, job_units, nframes = {}, {}, 0
    for j in jobs:
        fr, un = J.plan(j)
        units.update(un)
        job_units[j["id"]] = set(un)
        nframes += len(fr)
    global NEED_DATA
    NEED_DATA = set()
    for j in jobs:
        if j.get("cards"):
            NEED_DATA |= job_units[j["id"]]
        else:                            # keys of a warped camera move need their depth to be reprojected
            for f in J.plan(j)[0].values():
                if f.get("warp"):
                    NEED_DATA |= {f["warp"]["a"], f["warp"]["b"]}
    pend = {k: unit_status(k, st) for k, st in units.items()}
    npieces = sum(len(s["pieces"]) for s in pend.values())
    ndata = sum(s["data"] for s in pend.values())
    est = npieces * 6.8 + ndata * 5 + sum(1 for s in pend.values() if s["data"]) * 8     # measured 2026-12-24, crashes included
    log(f"{len(jobs)} jobs, {nframes} frames, {len(units)} units ({sum(s['plate'] for s in pend.values())} done), "
        f"{npieces} pieces + {ndata} data passes to render; GPU estimate ~{est / 3600:.1f} h, compositing ~{nframes * 0.7 / 3600:.1f} h (overlaps)")
    if "--plan" in args:
        for j in jobs:
            fr, un = J.plan(j)
            print(f"  {j['id']}: {len(fr)} frames, {len(un)} units, static camera={J.camera_static(j)}")
        return 0
    stats = Stats()
    faults = load_faults()
    done = threading.Event()
    crashed = []
    keep_awake()
    t_start = time.time()
    if "--comp-only" not in args:
        den_t = threading.Thread(target=den_loop, args=(units, stats, done), daemon=True); den_t.start()
        def gpu_main():
            try:
                gpu_loop(units, stats, faults, "--cpu" in args)
            except BaseException:
                crashed.append(traceback.format_exc()); log("GPU loop crashed:\n" + crashed[-1]); kill_standby()
            finally:
                done.set()                       # never leave the main loop waiting for plates that will not come
        gpu_t = threading.Thread(target=gpu_main, daemon=True)
        gpu_t.start()
    else:
        done.set(); den_t = gpu_t = None
    # composite each job as soon as all its units are done
    force = "--force-comp" in args
    left = {j["id"]: j for j in jobs}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        while left:
            ready = [jid for jid, j in left.items() if job_ready(j, job_units[jid], units)]
            if not ready:
                if done.is_set() and (den_t is None or not den_t.is_alive()):
                    log("units still missing for:", ", ".join(left)); break
                time.sleep(10); continue
            for jid in ready:
                j = left.pop(jid)
                f0, f1 = j["frames"]
                fl = list(range(f0, f1 + 1))
                step = max(8, len(fl) // workers + 1)
                futs = [ex.submit(comp_frames, j["_path"], fl[a:a + step], force) for a in range(0, len(fl), step)]
                qa, n, tsum = {}, 0, 0.0
                for fu in as_completed(futs):
                    _, nn, tt, q = fu.result()
                    n += nn; tsum += tt; qa.update(q)
                write_json(FRAMES / jid / "_qa.json", qa)
                stats.comp[jid] = {"frames": n, "cpu_s_per_frame": round(tsum / max(1, n), 3), "warnings": len(qa)}
                log(f"job {jid}: {n} frames composited ({tsum / max(1, n):.2f} CPU s/frame), {len(qa)} frames with QA notes")
    if gpu_t:
        gpu_t.join()
    if den_t:
        den_t.join()
    rep = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    rep[time.strftime("%Y-%m-%dT%H:%M:%S")] = {
        "jobs": [j["id"] for j in jobs], "frames": nframes, "units": len(units), "pieces_rendered": len(stats.piece_s), "cpu_pieces": len(stats.cpu_piece_s),
        "piece_s_mean": round(sum(stats.piece_s) / max(1, len(stats.piece_s)), 2), "data_passes": len(stats.data_s),
        "gpu_faults": stats.faults, "chunks": stats.chunks, "gpu_wall_s": round(stats.gpu_wall, 1),
        "den_s_mean": round(sum(stats.den_s) / max(1, len(stats.den_s)), 2), "comp": stats.comp,
        "wall_s": round(time.time() - t_start, 1)}
    write_json(REPORT, rep)
    log("done:", json.dumps(rep[max(rep)]))
    return 1 if crashed or left else 0


if __name__ == "__main__":
    sys.exit(main())
