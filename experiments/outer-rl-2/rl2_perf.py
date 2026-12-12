"""Timing only. No changes to the research panels, optimizer or verdict."""
from rl2_env import JOB,HERE,END,active,save,read,pin,open_pin
from collections import Counter
from datetime import datetime
import os
import gzip
import orjson
import numpy as np
import cohort

ORDER=("reference12","reuse12","reuse16","repeat16","repeat12","last12")
N=384
FIRST=4310500000


def block(name,n=N):
    active()
    cohort.HERE=HERE/"timing"
    return cohort.supervise("perf-"+name,FIRST,n,"sample","A0")


def analyze(names,n=N,*,report=None,first=FIRST):
    snapshots={}
    reference={}
    for name in names:
        folder=JOB/"panels"/(name if name=="rep0-A0" else "perf-"+name)
        result=read(folder/"result.json")
        jobs=[read(p) for p in (folder/"jobs").glob("*.json")]
        assert len(jobs)==1
        job=jobs[0]
        assert job["exit"]==job["active_after"]==0 and result["full"]==n
        costs=Counter()
        walls=[]
        completed=[]
        fights=0
        for seed in range(first,first+n):
            item=read(folder/f"{seed}.receipt.json")
            path=open_pin(item["file"])
            w,=orjson.loads(gzip.decompress(path.read_bytes()))["worlds"]
            assert w["full"] and item["full"]
            facts={k:w[k] for k in ("status","tape","metrics","deck","relics","ordinary","choices","reward","decisions")}
            facts["short"]=w["verified"]["tapes"]
            facts["counts"]=w["verified"]["counts"]
            facts["rejected"]=w["verified"]["rejected"]
            for _,_,reject in facts["rejected"]:
                if "native_profile" in reject:
                    reject["native_profile"]={k:v for k,v in reject["native_profile"].items() if not k.endswith("_ns")}
            if seed not in reference:
                reference[seed]=facts
            for k,v in facts.items():
                assert v==reference[seed][k],(name,seed,k)
            costs.update(w["cost"])
            walls.append(item["wall_s"])
            completed.append(path.stat().st_mtime)
            fights+=w["fights"]
        t=sorted(completed)
        lo,hi=int(.1*n),int(.9*n)
        delta=job["stop"]-job["start"]
        snapshots[name]=dict(full=n,fights=fights,seconds=delta,job_rate=n/delta,cpu_world=job["cpu"]/n,
            warm_rate=(hi-lo)/(t[hi]-t[lo]),cpu_occupancy=job["cpu"]/delta,peak_mb=job["peak_mb"],
            quantiles=np.percentile(walls,[10,50,90,99]).tolist(),
            per_world={k:v/n for k,v in costs.items()},proof_s=result["proof_s"]/n,
            source=pin(folder/"result.json"),started=job["start"],stopped=job["stop"])
    save(JOB/(report or ("smoke-speed.json" if n!=N else "speed.json")),snapshots)
    return snapshots


if __name__=="__main__":
    import sys
    if "smoke" in sys.argv:
        groups=["reference-mini","reuse-mini"]
        for k in groups:
            block(k,24)
        print(analyze(groups,24))
    elif "verify-long" in sys.argv:
        analyze(["rep0-A0","reuse-long16"],1024,report="speed-long.json",first=4260200000)
    elif "detail" in sys.argv:
        groups=["mek12","rpc12","rpc-second12","mek-second12"]
        for k in groups:
            block(k)
        analyze(["reference12",*groups,"last12"],report="speed-factors.json")
        cohort.HERE=HERE/"timing"
        first=4260200000
        cohort.supervise("perf-reuse-long16",first,1024,"sample","A0")
        analyze(["rep0-A0","reuse-long16"],1024,report="speed-long.json",first=first)
    else:
        assert read(JOB/"smoke-speed.json")["reuse-mini"]["per_world"]["hits"]>0
        for i,k in enumerate(ORDER):
            if END.timestamp()-datetime.now().timestamp()<2100:
                break
            block(k)
            analyze(ORDER[:i+1])
