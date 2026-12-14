"""Isolated, append-only research assets. No historical task entry points."""
import os
import sys
import shutil
import time
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("outer-rl-1")))
import orl_job
from orl_job import ASSET, POLICY, pin, open_pin, read, save, verify_backend
from tp8_build import ROOT as TP8, compile_native, once
from monitoring import SystemMonitor

BASE = "6f3361ca9a188fe18dd8bf17892def19073cac2b"
RUN = os.environ.get("OS0_RUN", "study01")
if not __debug__ or not RUN.isalnum():
    raise RuntimeError("require assertions and an alphanumeric study id")
ROOT = ASSET/"experiment-logs/outer-search-0"/RUN
LEGACY = ASSET/"experiment-logs/outer-rl-3/20261214-1657/panels/repeat-legacy"
FLOOR = 150_000_000_000
WARNING = 180_000_000_000
TZ = timezone(timedelta(hours=8))
DOSES = [4, 8, 16, 32, 64]
MODELS = {"q": "native-q8-final", "s": "verifier-s8-final"}


def fixed(path, value):
    import orjson
    value = orjson.loads(orjson.dumps(value))
    if not path.exists():
        save(path, value)
    assert read(path) == value, path


def safe():
    if (ROOT/"stop.json").exists() or (ROOT/"closed.json").exists():
        raise RuntimeError("closed research directory")
    monitor = SystemMonitor()
    try:
        sample = monitor.sample()
    finally:
        monitor.close()
    if sample["free_bytes"] <= FLOOR or sample["power"]["ac"] != 1:
        fixed(ROOT/"stop.json", sample)
        raise RuntimeError("supply or free-space guard")
    if sample["free_bytes"] < WARNING and not (ROOT/"warning.json").exists():
        save(ROOT/"warning.json", sample)
        print("180 GB warning", sample["free_bytes"], flush=True)
    return sample


def start():
    import subprocess
    assert __debug__ and subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip()==BASE
    assert ROOT.parent.name=="outer-search-0" and ROOT.name.isalnum()
    verify_backend()
    ROOT.mkdir(exist_ok=False, parents=True)
    s = safe()
    for folder in MODELS.values():
        artifact = read(TP8/folder/"artifact.json")
        for ref in [artifact["binary"], *artifact["source"]]:
            open_pin(ref)
    fixed(ROOT/"start.json",dict(base=BASE, start=datetime.now(TZ).isoformat(), sample=s,
        policy=sha256(POLICY.read_bytes()).hexdigest(), backends=orl_job.BACKEND,
        contract=sha256((REPO/"docs/outer-search-0-contract.md").read_bytes()).hexdigest()))
    print(ROOT, s["free_bytes"], s["power"])


def job(module, argv, minutes=60):
    import guard
    safe()
    out = ROOT/"jobs"/(module+"-"+str(time.time_ns()))
    scratch = out/"temp"
    scratch.mkdir(parents=True)
    os.environ.update(TMP=str(scratch), TEMP=str(scratch), OS0_TASK=str(out),
        FAST1_DEADLINE=(datetime.now(TZ)+timedelta(minutes=minutes)).isoformat())
    guard.HERE, guard.OUT, guard.RAW = HERE, out, out
    live = SystemMonitor()
    def sample(path, gpu=False):
        s = live.sample()
        if (s["free_bytes"]<=FLOOR or s["power"]["ac"]!=1) and not (ROOT/"stop.json").exists():
            save(ROOT/"stop.json",s)
        if s["free_bytes"]<WARNING and not (ROOT/"warning.json").exists():
            save(ROOT/"warning.json",s)
        return s
    guard.win.resources = sample
    try:
        status = guard.supervise(module,argv)
    finally:
        live.close()
    if not status:
        print(next(out.glob("*.log")).read_text("utf8",errors="replace")[-1700:])
    return status


if __name__=="__main__":
    if sys.argv[1]=="init":
        start()
    else:
        raise SystemExit(job(sys.argv[1],sys.argv[2:]))
