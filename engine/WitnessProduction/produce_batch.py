"""Publish one recoverable collection and its actual timing/resource receipt."""
import argparse
import shutil
import time
from contextlib import contextmanager
from config import *
from plans import tasks_for
import common

def production(name,tasks,design=None):
    if not (OUT/"labels.json").exists():raise ValueError("ordinary labels have not passed acceptance")
    dest=OUT/"collections"/name
    receipt=OUT/"receipts"/(name+".json")
    receipt.parent.mkdir(exist_ok=True)
    if dest.exists() and receipt.exists():return
    # Monitor live worker handles before the original context manager closes them.
    sys.path.append(str(HERE.parent/"WitnessProfile"))
    from machine import Monitor, snap
    original=common.pool
    captures=[]
    @contextmanager
    def measured(*args,**kwargs):
        with original(*args,**kwargs) as w:
            mon=Monitor(w)
            try:yield w
            finally:captures.append(mon.finish())
    common.pool=measured
    started=time.time()
    try:
        stats=produce(tasks,dest,n=4,arm="breadth" if design is None else "paired",
                      design=design,ordinary_labels=True,scratch=OUT/"scratch")
    finally:common.pool=original
    stats.update(start=started,finish=time.time(),capture_resources=captures,
                 python_ws_after_index=snap(-1)[3],disk_free=shutil.disk_usage(OUT).free,
                 bytes=sum(p.stat().st_size for p in dest.iterdir()),name=name)
    save_json(receipt,stats)
    print(name,stats["roots"],stats["decisions"],round(stats["wall"],2),flush=True)

if __name__=="__main__":
    name=sys.argv[1]
    if name.startswith("follow-"):
        plan=read(OUT/"follow-plans"/(name+".json.gz"))
        production(name,plan["tasks"],plan["design"])
    else:
        production(name,tasks_for(read(OUT/"plans"/(name+".json.gz"))))
