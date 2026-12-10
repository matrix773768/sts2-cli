"""Freeze the run identity and write small atomic progress receipts."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.with_name(n)) for n in ("throughput-1.2", "throughput-1.1")]
from stability_entry import ASSET, POLICY, open_pin, pin, read, save, sha

ROOT = ASSET / "experiment-logs/throughput-4"
BASE = "a39367f699ed15c5e99f5261c15ddec1b6a5ae79"
START = datetime.fromisoformat("2026-12-11T00:00:51+08:00")
DEADLINE = START + timedelta(hours=8)
WORK_END = DEADLINE - timedelta(minutes=30)
CAP = 5_000_000_000
FLOOR = 150_000_000_000
WARNING = 180_000_000_000


def now():
    return datetime.now(timezone(timedelta(hours=8)))


def initialize():
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == BASE
    assert not ROOT.exists(), "existing study; inspect its receipts and resume by unique job ID"
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR + CAP
    tp3 = ROOT.with_name("throughput-3")
    config = read(tp3 / "production-d-first/result.json")["configuration"]
    artifact = ROOT.with_name("throughput-2") / "build-v3b/artifact.json"
    assert read(artifact)["binary"] == config["binary"]
    for ref in config.values():
        open_pin(ref)
    projector = tp3 / "projector-v3/artifact.json"
    open_pin(read(projector)["binary"])
    ROOT.mkdir()
    save(ROOT / "study.json", dict(base=BASE, start=START.isoformat(), deadline=DEADLINE.isoformat(),
        work_end=WORK_END.isoformat(), start_free=free, floor=FLOOR, warning=WARNING, cap=CAP,
        policy=sha(POLICY), assets=config, ek_manifest=pin(artifact), d_manifest=pin(projector),
        initial=dict(phase="lifecycle-and-baseline", candidate="EK+S+D", jobs=["fixed-baseline"], accepted=[],
                     remaining=["native pool", "FP32 service", "holdout", "capacity", "archive"])))


def receipt(name, **record):
    path = ROOT / (name + ".json")
    assert not path.exists(), path
    save(path, dict(time=now().isoformat(), **record))


if __name__ == "__main__":
    initialize()
