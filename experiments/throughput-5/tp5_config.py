"""Frozen upstream inputs and absolute execution budget for the scheduling study."""
from datetime import datetime, timedelta
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-4")))
from state import ASSET, FLOOR, POLICY, ROOT as PREVIOUS, WARNING, now, open_pin, pin, read, save, sha

ROOT=PREVIOUS.with_name("throughput-5")
BASE="816b8e80714a3c710f334726bfb8017d52b57edb"
START=datetime.fromisoformat("2026-12-11T10:46:35+08:00")
END=START+timedelta(minutes=120)
WORK_END=END-timedelta(minutes=15)
CAP=3_000_000_000


def initialize():
    from monitoring import SystemMonitor
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==BASE
    assert now()<WORK_END
    parent=read(PREVIOUS/"study.json")
    assert parent["policy"]==sha(POLICY)
    frozen=read(PREVIOUS/"production-plan.json")
    assert frozen["direct"] and frozen["blocking"]
    refs=dict(ek=parent["ek_manifest"],proof=parent["assets"]["proof"],s=parent["assets"]["candidate"],
              d=parent["d_manifest"],pool=frozen["candidate"],selection=pin(PREVIOUS/"production-plan.json"))
    for ref in refs.values():
        open_pin(ref)
    for key in ("ek","d","pool"):
        open_pin(read(open_pin(refs[key]))["binary"])
    manifest=read(HERE.with_name("throughput-4.1")/"archive.json")
    assert manifest["index"]==sha(HERE.with_name("throughput-4.1")/"external-index.json.gz")
    free=shutil.disk_usage(ASSET).free
    assert free>=FLOOR+CAP
    monitor=SystemMonitor()
    try:
        environment=monitor.inventory()
        sample=monitor.sample()
    finally:
        monitor.close()
    ROOT.mkdir(exist_ok=False)
    save(ROOT/"study.json",dict(base=BASE,started=START.isoformat(),deadline=END.isoformat(),
         dispatch_deadline=WORK_END.isoformat(),free=free,floor=FLOOR,warning=WARNING,cap=CAP,
         policy=sha(POLICY),upstream=refs,environment=environment,sample=sample))


def receipt(name, **fields):
    path=ROOT/(name+".json")
    assert not path.exists(),path
    save(path,dict(time=now().isoformat(),**fields))
