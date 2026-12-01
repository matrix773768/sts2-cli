"""Donor-only enrichment of rare natural encounter strata on preassigned fresh worlds."""
from collections import defaultdict,Counter
import random
import shutil
import time
from roots import *
from diagnose import HIST

def main():
    started=time.perf_counter()
    out=WORK/"late-donor";out.mkdir(exist_ok=True)
    for n in ("capacity.bin","capacity.json"):shutil.copyfile(OUTSIDE/n,out/n)
    source=file_hash(out/"capacity.bin")
    roots=[]
    w=Workers(EXE,EXP.parent,out,6)
    try:
        w.publish()
        for first in range(2123000000,2123000000+8192,64):
            jobs=[dict(task="A",sample=True,seed=i,rng=i,temperature=1.5,prune=True,record_roots=True,eval=True) for i in range(first,first+64)]
            rows,_=run_jobs(w,jobs)
            for r in rows:
                if not r["valid"]:continue
                for e in r.get("entries",[]):
                    if e["act"]<3 or e["enc"]=="unknown":continue
                    core={k:e[k] for k in ("act","floor","enc","room","boss")}
                    roots.append(online_pool.identify(dict(core,seed=r["seed"],prefix=r["tape"][:e["pos"]]),source))
    finally:w.close()
    # The historical confirmation worlds are also excluded in their entirety from training.
    dev={r["seed"] for r in development()}
    historical=[r for r in read(HIST/"roots.json")["combat"] if r["act"]==3 and r["seed"] not in dev]
    rich=load(OUT/"confirm-roots.json.gz")+roots+historical
    dump(OUT/"panel.json.gz",rich)
    save(OUT/"late-donor.json",dict(worlds=8192,roots=len(roots),historical=len(historical),seconds=time.perf_counter()-started,
            strata=Counter((str(r["act"])+"/"+str(r["boss"])) for r in rich),worlds_panel=len({r["seed"] for r in rich})))
if __name__=="__main__":main()
