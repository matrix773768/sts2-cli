"""Bound a measurement and every descendant to a Windows Job and the original deadline."""
import ctypes as ct
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes as wt
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = REPO / "experiments/m1-infra-fast-0"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(REPO / "tools"))
from training_manager import windows as win

def job_cpu():
    stats = win.JobAccounting()
    win.checked(win.query_job(None, 1, ct.byref(stats), ct.sizeof(stats), None))
    return sum(stats.times[:2]) / 1e7

def host(name):
    deadline = datetime.fromisoformat(os.environ.get("INFRA_FAST_DEADLINE","2026-12-04T14:24:51+08:00")).timestamp()
    start = time.time()
    assert start < deadline
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONUTF8="1")
    env.pop("REP12B_QUIET", None)
    samples = []
    with win.process_tree() as job, (OUT/(name+"-worker.log")).open("ab",buffering=0) as stream:
        proc = subprocess.Popen([sys.executable, "-u", str(HERE / (name + ".py"))], env=env, stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW | 4)
        try:
            win.attach(job,proc.pid)
            assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle))) == 0
            while proc.poll() is None and time.time() < deadline-20:
                samples.append(dict(epoch=time.time(), **win.resources(REPO, gpu=True)))
                try: proc.wait(timeout=min(3,max(.1,deadline-20-time.time())))
                except subprocess.TimeoutExpired: pass
        finally:
            win.drain(job)
            proc.wait()
    (OUT / (name+"-host.json")).write_text(json.dumps(dict(start=start,end=time.time(),exit=proc.returncode,samples=samples,drained=True)))
    sys.exit(proc.returncode)
if __name__ == "__main__": host(sys.argv[1])
