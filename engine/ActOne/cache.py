"""Prepare reproducible world-balanced state reservoirs. Preserve complete raw trajectories."""
import argparse
import collections
import concurrent.futures as ft
import os
import pickle
import random
import time
from features import Family
from produce import DATA,LOG,START,zipped
CACHE=LOG/"encoded-dag-v2"
def label(r):
    return {"Boss1Clear":1,"Death":0}.get(r["status"])
def encode(path):
    dst=CACHE/(path.stem+".pkl")
    if dst.exists():return
    result=[]
    groups=collections.defaultdict(list)
    for r in zipped(path)["rows"]:groups[r["world"]].append(r)
    for world,rows in groups.items():
        r,*forks=rows
        assert r["fork"] is None and len({x["split"] for x in rows})==1
        if not r["rows"]:continue
        family=Family(r["cards"],r["maps"])
        rng=random.Random(world+8751)
        raw=[s for row in r["rows"] for s in (row["pre"],row.get("post")) if s]
        raw=rng.sample(raw,min(24,len(raw)))
        projected=[v["opts"][v["action"]] for v in r["rows"] if v["opts"]]
        nat=[family.state(s) for s in raw];chosen=[family.state(s) for s in projected]
        cf=[];base=None;site=None
        if forks:
            site=forks[0]["fork"][0];menu=next(x for x in r["rows"] if x["step"]==site)
            base=menu["action"];forks.sort(key=lambda x:x["fork"][1])
            assert [x["fork"][1] for x in forks]==list(range(len(menu["opts"])))
            assert all(x["fork"][0]==site and x["fork"][2]["base"]==base for x in forks)
            ref=forks[base]
            assert (ref["status"],ref["end"],site+ref["steps"])==(r["status"],r["end"],r["steps"])
            cf=[(family.state(s),label(tr)) for s,tr in zip(menu["opts"],forks,strict=True)]
        family.finish()
        result.append((world,r["split"],r["boss"],family,label(r),nat,chosen,cf,base,site))
    CACHE.mkdir(exist_ok=True,parents=True);temp=dst.with_suffix(".tmp")
    with temp.open("wb") as f:pickle.dump(result,f,protocol=5)
    os.replace(temp,dst)
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--follow-until",type=float,default=0,help="Unix deadline for following new shards. Default processes available shards once.")
    follow_until=parser.parse_args().follow_until
    with ft.ProcessPoolExecutor(3) as pool:
        while True:
            paths=[p for p in sorted((DATA/"natural").glob("*.gz")) if not (CACHE/(p.stem+".pkl")).exists()]
            for _ in pool.map(encode,paths,chunksize=4):pass
            n=len(list(CACHE.glob("*.pkl")));print("encoded",n,flush=True)
            if n>=1024 or time.time()>=follow_until:break
            time.sleep(3)
