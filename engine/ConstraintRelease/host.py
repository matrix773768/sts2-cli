"""Absolute wall-clock guard for all REP-12E workers and their descendants."""

import os
import subprocess
import sys
import time
from ctypes import windll, wintypes

from contract import END, HERE, OUT, RAW, REPO, RESERVE, write

sys.path.insert(0, str(REPO / "tools"))
from training_manager import windows as win
from ctypes import byref, sizeof


def cpu_seconds(job=None):
    data = win.JobAccounting()
    win.checked(win.query_job(job, 1, byref(data), sizeof(data), None))
    return sum(data.times[:2]) / 1e7


def run(name, args):
    if name not in {"build", "evaluate", "report"}:
        raise ValueError(f"Unknown REP-12E phase {name}")
    begin = time.time()
    deadline = END - 60 if name == "report" else RESERVE
    if begin >= deadline:
        raise RuntimeError("Phase deadline reached")
    RAW.mkdir(parents=True, exist_ok=True)
    log = RAW / f"{name}-{int(begin)}.log"
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONUTF8="1")
    env.pop('REP12B_QUIET',None)
    sensors = []
    with win.process_tree() as job, log.open("wb", buffering=0) as output:
        child = subprocess.Popen([sys.executable, "-u", HERE / (name + ".py"), *args], cwd=REPO, env=env,
                                 stdout=output, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW | 4)
        try:
            win.attach(job, child.pid)
            assert windll.ntdll.NtResumeProcess(wintypes.HANDLE(int(child._handle))) == 0
            while child.poll() is None and time.time() < deadline:
                sensors.append(dict(at=time.time(), **win.resources(REPO, gpu=True)))
                try:
                    child.wait(timeout=max(.1, min(20, deadline - time.time())))
                except subprocess.TimeoutExpired:
                    pass
        finally:
            cpu = cpu_seconds(job)
            forced = child.poll() is None
            win.drain(job)
            child.wait()
    write(OUT / f"job-{name}-{int(begin)}.json", dict(begin=begin, end=time.time(), deadline=deadline, pid=child.pid,
          cpu=cpu, exit=child.returncode, forced=forced, drained=True, log=log.name, sensors=sensors, args=args))
    if child.returncode:
        raise SystemExit(1)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2:])
