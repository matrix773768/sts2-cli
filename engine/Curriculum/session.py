from pathlib import Path
from collections import Counter
import copy
import gzip
import json
import os
import sys
import time
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/"Cuda"))
from paths import WORK, EXP, NATIVE, prior
from hybrid import export, configure, network, Workers
import numpy as np
import torch
NATIVE = NATIVE.with_name("rep4a.exe")
RESULT = REPO/"experiments/m1-rep-4a"
BANK = RESULT/"roots.json.gz"
DEV = tuple(range(84700000,84700096))
REWARD = "fw-early/nonfinal-v1"
START = 95000000

def read(path):
    return json.loads(path.read_bytes())

def save(path, obj):
    temp = path.with_name(path.name+".writing")
    temp.write_text(json.dumps(obj,separators=(",",":"),allow_nan=False),encoding="utf8")
    os.replace(temp,path)

def boot(mode):
    configure()
    db = read(WORK/"dataset.json")
    del db["records"]
    net = network(mode, db, "cuda")
    return db, net, copy.deepcopy(net).cpu(), torch.optim.Adam(net.parameters(),lr=.002)

def run_jobs(workers, jobs):
    rows = []
    shards = workers.collect(jobs)
    for shard in shards:
        rows.extend(read(shard/"episodes.json"))
    if [(r["seed"],r["rng"],r["task"]) for r in rows] != [(j["seed"],j["rng"],j["task"]) for j in jobs]:
        raise RuntimeError("worker response identity")
    return rows, shards

def develop(workers):
    jobs = [dict(task="A",seed=s,rng=s,sample=False,reward=REWARD) for s in DEV]
    rows, _ = run_jobs(workers,jobs)
    counts = Counter(r["status"] for r in rows)
    seen = [sum(i in r["boss"] for r in rows) for i in range(1,5)]
    passed = [sum(i in r["pass"] for r in rows) for i in range(1,5)]
    return dict(n=len(rows),status=counts,wins=counts["Victory"],mean_floor=float(np.mean([r["floor"] for r in rows])),
        reach=[sum(r["act"]>=i for r in rows) for i in (1,2,3)],boss_seen=seen,boss_pass=passed,
        episodes=[[r[k] for k in ("seed","status","floor","act","boss","pass","steps","actions_hash")] for r in rows])

def bank():
    with gzip.open(BANK,"rt") as f:
        return json.load(f)["roots"]

def admitted(shards,mask):
    pool = {k:[] for k in "ABC"}
    for shard in shards:
        reader = prior.Reader(shard/"rollout.bin")
        for r in read(shard/"episodes.json"):
            if not r["valid"]:
                continue
            ep = [reader.frame(mask) for _ in range(r["steps"])]
            tail = nxt = 0.
            for d in reversed(ep):
                tail = d[7]+nxt-d[6]+.97*tail
                d[8],nxt = tail,d[6]
            if r["task"] != "C":
                prior.outside_gae(ep)
            elif any(d[0][0]!=prior.COMBAT for d in ep) or any(d[7]!=0 for d in ep[:-1]):
                raise RuntimeError("specialist terminal boundary")
            assert len(ep)==len(r["acts"]) and abs(sum(d[7] for d in ep)-r["reward"])<1e-4
            for d,act in zip(ep,r["acts"]):
                d.extend((r["task"],act))
            pool[r["task"]].extend(ep)
        assert reader.pos == len(reader.data)
    return pool

if __name__=="__main__":
    # Each supplied root must independently replay with exactly matching physical bindings.
    roots = bank()
    out = REPO.parent/"rep4a-build/preflight"
    out.mkdir(exist_ok=True,parents=True)
    db,net,shadow,_ = boot("B2")
    export(net,shadow,out,db)
    workers = Workers(NATIVE,EXP.parent,out,4)
    try:
        workers.publish()
        counts = Counter()
        for off in range(0,len(roots),32):
            jobs=[dict(**r,task="C",rng=i,sample=False) for i,r in enumerate(roots[off:off+32],off)]
            rows,_=run_jobs(workers,jobs)
            counts.update(r["status"] for r in rows)
        save(RESULT/"root-audit.json",dict(roots=len(roots),status=counts,sha256=prior.digest(BANK),
            by_act=Counter(r["act"] for r in roots),by_room=Counter(r["room"] for r in roots)))
    finally:
        workers.close()
