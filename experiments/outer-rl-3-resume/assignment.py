"""Estimate the direction of the PPO skip-logit update and same-state endpoint contrasts."""
from resume_job import *
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict,Counter
from math import sqrt
from fit3 import examples
import gzip,orjson
import numpy as np


def records(ref):
    raw=(ASSET/ref["path"]).read_bytes()
    assert sha256(raw).hexdigest()==ref["sha256"]
    w,=orjson.loads(gzip.decompress(raw))["worlds"]
    if not w["resolved"]:
        return []
    assert w["full"] and w["reward"]["replayed"]
    trans={t["step"]:t["G"] for t in w["reward"]["transitions"]}
    out=[]
    for m,d in zip(w["menus"],w["decisions"],strict=True):
        if d["reason"]!="sample" or d["kind"]!="card":
            continue
        opts=m["decision"]["candidates"]
        skip=[i for i,o in enumerate(opts) if "None" in o["action"]]
        if len(skip)!=1:
            continue
        j=skip[0]
        b=opts[j]["id"]==d["base"]
        treatment=d["choice"]==opts[j]["id"]
        assert treatment==(j==d["index"])
        p=d["probs"][j]
        g=trans[d["step"]]
        out.append([w["seed"],int(b),int(treatment),p,d["old_v"],g[1],g[0],w["metrics"]["clear2"]])
    return out


def describe(a):
    seeds,b,t,p,v,g,progress,win=np.array(a).T
    assert np.all((p>0)&(p<1))
    groups=np.unique(seeds,return_inverse=True)[1]
    ips=(t-p)/(p*(1-p))
    def summary(x):
        return [float(x.mean()),float(np.linalg.norm(np.bincount(groups,weights=x-x.mean()))/len(x))]
    return dict(n=len(a),ancestors=int(groups.max()+1),observed=int(t.sum()),expected=float(p.sum()),
        gradient=summary((t-p)*(g-v)),win=summary(ips*(win-.05)),weak=summary(ips*(g-v)),
        pure=summary(ips*(progress-v)),shaping=summary(ips*(g-progress)))


def main():
    idx=TWO/"external-index.json.gz"
    assert sha256(idx.read_bytes()).hexdigest()==read(TWO/"archive.json")["index_sha256"]
    old={r["path"]:r for r in read(idx)}
    results={}
    train=[]
    for n in ("train-B1","mask-2","mask-3"):
        old_job=HISTORY if n=="train-B1" else EARLY
        folder=old_job/f"panels/{n}"
        seeds=read(folder/"plan.json")["seeds"]
        refs=([old[(folder/f"{s}.json.gz").relative_to(ASSET).as_posix()] for s in seeds]
            if old_job==HISTORY else [read(folder/f"{s}.receipt.json")["file"] for s in seeds])
        hasher=sha256()
        for r in refs:
            hasher.update(bytes.fromhex(r["sha256"]))
        assert hasher.hexdigest()==read(EARLY/f"checkpoints/M{n[-1]}.json")["experience"]
        with ThreadPoolExecutor(2) as pool:
            data=[r for rows in pool.map(records,refs) for r in rows]
        train.extend(data)
        results[n]=dict(all=describe(data),take=describe([r for r in data if not r[1]]),
                       skip=describe([r for r in data if r[1]]))
        print(n,results[n]["all"]["n"],results[n]["all"]["gradient"],flush=True)
    results["pooled"]=dict(all=describe(train),take=describe([r for r in train if not r[1]]),
                           skip=describe([r for r in train if r[1]]))
    # Independent randomized historical panels. Same seed appears under several arms.
    names=read(FIRST/"holdout.json")["test"]
    sources=[(n,read(EARLY/f"samples/{n}.json.meta")["pin"]) for n in names]
    hold=[]
    for name,seed,k,ctx,items,i,b,p,z in examples(sources):
        if k=="card":
            j=items.index(None)
            hold.append([seed,int(b==j),int(i==j),p[j],0.,0.,0.,z[2]])
    assert not set(row[0] for row in train).intersection(r[0] for r in hold)
    def estimate(rows):
        stats=describe(rows)
        return {k:stats[k] for k in ("n","ancestors","observed","expected","win")}
    results["rep0"]=dict(all=estimate(hold),take=estimate([r for r in hold if not r[1]]),
                         skip=estimate([r for r in hold if r[1]]))
    fixed(JOB/"assignment.json",results)
    for label in ("pooled","rep0"):
        print(label,[(k,x["n"],[round(z,4) for z in x["win"]]) for k,x in results[label].items()],flush=True)


if __name__=="__main__":
    main()
