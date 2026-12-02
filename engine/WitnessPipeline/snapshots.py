"""Matched native ablations. Persist every paired branch identity and logical digest."""
import collections
import hashlib
import json
import time

from archive import record
from benchmark import OUT, P0, plan
from build import EXE
from common import assets, pool, read
import common
from pipeline import batches, collect
from replay import script


def digest(row):
    return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def sweep(tasks,reuse,order=False):
    receipts = {}
    wall = prefix = hits = decisions = 0
    native = assets.sha(EXE)
    with pool("latest","snapshot-ablation",exe=EXE,n=8,work=OUT/"scratch") as workers:
        for lanes in batches(tasks,8):
            if order:lanes=[list(reversed(lane)) for lane in lanes]
            start=time.perf_counter()
            rows=list(collect(workers,lanes,reuse))
            wall+=time.perf_counter()-start
            for _,t,row,_ in rows:
                prefix+=row["prefix_transitions"]
                hits+=row["resident_hit"]
                decisions+=row["steps"]
                item=record(t["root"],"latest",t["source"],t["job"],row,native)
                receipts[item["episode"]["id"]]=digest(item)
    return dict(wall=wall,prefix=prefix,hits=hits,decisions=decisions),receipts


def check():
    out={}
    panel=read(P0/"panel.json.gz")
    strata=collections.defaultdict(list)
    for r in panel:strata[r["act"],r["room"]].append(r["id"])
    selected={rid for group in strata.values() for rid in group[:4]}
    for k in (2,4,8):
        tasks=[t for t in plan(k) if t["root"]["id"] in selected]
        runs=[]
        for repeat in range(3):
            pair={}
            for reuse in ((False,True) if repeat%2==0 else (True,False)):
                stats,receipts=sweep(tasks,reuse)
                pair["resident" if reuse else "replay"]=stats
                if not runs and len(pair)==1:control=receipts
                assert receipts==control
            runs.append(pair)
        out[str(k)]=dict(roots=len(selected),battles=len(tasks),attempts=control,trials=runs)
        (OUT/"snapshots.json").write_text(json.dumps(out))
        print(k,runs,flush=True)

    # Alternate HP and order. Two tasks per key should hit; a different HP must miss.
    boss_ids=[r["id"] for r in panel if r["room"]=="Boss"][:4]
    tasks=[t for t in plan() if t["root"]["id"] in boss_ids]
    cases=[]
    for t in tasks:
        j=t["job"]
        ref=next(e for e in read(P0/"d-refs.json.gz") if e["root"]==t["root"]["id"] and e["source"]=="reference")
        ep=read(P0/"D/episodes"/(ref["id"]+".json.gz"))
        first=ep["steps"][0]
        alternate=next((n for n in range(len(first["full_menu"])) if n!=first["native"]),first["native"])
        for h in (0,75,100):
            job=dict(j,pct=h)
            if not j["sample"] and h==0:job.update(script=[[first["key"],alternate]],prune=False)
            cases.append(dict(t,job=job))
    base,ref=sweep(cases,False)
    # Group by HP to exercise both cache hits and invalidation in a single lane.
    cases.sort(key=lambda t:t["job"]["pct"])
    forward,one=sweep(cases,True)
    reverse,two=sweep(cases,True,order=True)
    assert ref==one==two and forward["hits"]==reverse["hits"]==12
    out["isolation"]=dict(episodes=len(ref),replay=base,forward=forward,reverse=reverse)
    (OUT/"snapshots.json").write_text(json.dumps(out))


if __name__=="__main__":
    check()
