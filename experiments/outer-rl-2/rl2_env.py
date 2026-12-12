"""Isolate the new panels while reusing the sealed Windows guard and verifier."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
ONE = HERE.with_name("outer-rl-1")
sys.path.insert(0, str(ONE))
import orl_job as infra
from orl_job import OLD, POLICY, ASSET, read, save, pin, open_pin, exclusive, BACKEND, verify_backend

BASE = "6baeba2a276ab1891ab04c57867ea7c61344dc60"
START = infra.START = datetime.fromisoformat("2026-12-13T00:01:36+08:00")
END = infra.END = datetime.fromisoformat("2026-12-13T08:01:30+08:00")
PREV = infra.JOB
JOB = infra.JOB = ASSET/"experiment-logs/outer-rl-2/20261213-0001"
infra.HERE = HERE
os.environ.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")


def active():
    assert datetime.now(END.tzinfo)<END and not (JOB/"halt.json").exists()
    assert shutil.disk_usage(ASSET).free>150_000_000_000


def launch():
    from monitoring import SystemMonitor
    active()
    verify_backend()
    monitor = SystemMonitor()
    try:
        sample = monitor.sample()
        print(sample["power"], sample["free_bytes"])
        assert sample["power"]["ac"]==1
    finally:
        monitor.close()
    JOB.mkdir(parents=True,exist_ok=False)
    save(JOB/"start.json",dict(start=START.isoformat(),deadline=END.isoformat(),base=BASE,
        official_sha256=sha256(POLICY.read_bytes()).hexdigest(),backend=BACKEND,
        free_bytes=shutil.disk_usage(ASSET).free,pid=os.getpid()))
    init=read(OLD/"checkpoints.json")["P1"]["parent"]
    open_pin(init)
    for arm in "AB":
        save(JOB/f"models/{arm}0.json",dict(checkpoint=init,alpha=.8 if arm=="A" else .3))
    camp=read(ONE/"models.json")["matched-camp"]["file"]
    target=JOB/"models/matched-camp.json"
    shutil.copyfile(open_pin(camp),target)
    assert pin(target)["sha256"]==camp["sha256"]


if __name__=="__main__":
    if sys.argv[-1]=="watch":
        from telemetry import main
        with exclusive("telemetry"):
            main()
    else:
        launch()
