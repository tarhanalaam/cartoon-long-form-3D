"""The shared GPU lock (video_1/tmp/coord/gpu.lock): one line "<session> | <job> | <ISO start time>", taken with an
exclusive create, deleted only if it still holds our line. Plain Python (no bpy).
The job text ends with "pid N": a lock left by a crashed run of the SAME session (its process is gone) is cleared;
another session's lock is never touched. The session is env SESSION (default "world"; the lead sets SESSION=lead).

    with gpu("world", "style test"): ...      # waits (polling) until the lock is free, up to max_wait seconds
"""
import contextlib
import datetime
import os
import time

from common import LOCK

SESSION = os.environ.get("SESSION", "world")


def _alive(pid):
    """is process pid running (Windows API; os.kill(pid, 0) would terminate it on Windows)"""
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return bool(ok) and code.value == 259          # STILL_ACTIVE


def _clear_own_stale(session):
    try:
        cur = LOCK.read_text().strip()
    except FileNotFoundError:
        return
    parts = [x.strip() for x in cur.split("|")]
    if len(parts) != 3 or parts[0] != session or " pid " not in f" {parts[1]}":
        return
    try:
        pid = int(parts[1].rsplit("pid", 1)[1].split()[0])
    except (ValueError, IndexError):
        return
    if pid != os.getpid() and not _alive(pid) and LOCK.read_text().strip() == cur:
        LOCK.unlink()
        print("cleared our own stale GPU lock:", cur, flush=True)


def take(session, job):
    job = f"{job} pid {os.getpid()}"
    line = f"{session} | {job} | {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}"
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    _clear_own_stale(session)
    try:
        fd = os.open(str(LOCK), os.O_WRONLY | os.O_CREAT | os.O_EXCL)
    except FileExistsError:
        return None
    with os.fdopen(fd, "w") as f:
        f.write(line + "\n")
    time.sleep(0.2)
    try:
        if LOCK.read_text().strip() != line:
            return None
    except FileNotFoundError:
        return None
    return line


def free(line):
    try:
        if LOCK.read_text().strip() == line:
            LOCK.unlink()
    except FileNotFoundError:
        pass


@contextlib.contextmanager
def gpu(session, job, max_wait=4 * 3600, poll=15):
    t0 = time.time()
    line = take(session, job)
    told = False
    while line is None:
        if not told:
            try:
                print("GPU lock busy:", LOCK.read_text().strip(), "- waiting", flush=True)
            except FileNotFoundError:
                pass
            told = True
        if time.time() - t0 > max_wait:
            raise TimeoutError("GPU lock still busy after %d s" % max_wait)
        time.sleep(poll)
        line = take(session, job)
    try:
        yield line
    finally:
        free(line)
