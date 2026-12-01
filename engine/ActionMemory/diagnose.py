"""Frozen identical-entry, identical-decision and on-policy return diagnostics."""
import argparse
from collections import defaultdict
import gzip
import json
import numpy as np
from deploy import *
from learning import prior,credit
from train_support import ledger
HIST=HERE.parents[1]/"experiments/m1-rep-4c"
def compact(path,rows):
    with gzip.open(path,"wt",encoding="utf8") as f:json.dump(rows,f,separators=(",",":"),allow_nan=False)
def manual():
    result=[]
    for f in sorted((HIST/"homogeneous").glob("*.gz")):
        for line in gzip.open(f,"rb"):
            r=json.loads(line)
            if r["arm"]!="BB" or r["sample"] or r["seed"] not in (84700000,84700012):continue
            tape=[t[0] for t in r["trace"]]
            for pos,act,enc,tier,boss,hp,end,win,length in r["fights"]:
                if enc not in ("RUBY_RAIDERS_NORMAL","SPINY_TOAD_NORMAL"):continue
                base=dict(seed=r["seed"],enc=enc,act=act,room=tier,boss=boss)
                result.append((dict(**base,prefix=tape[:pos]),tape[pos:pos+length]))
    if len(result)!=2:raise ValueError("historical cases")
    return result
def combat(workers,roots,label,detail=False):
    rows=[]
    for i in range(0,len(roots),32 if not detail else 4):
        chunk=roots[i:i+(32 if not detail else 4)]
        jobs=[{**r,"task":"C","rng":r["seed"],"sample":False,"eval":True,"detail":detail,
               "prune":label!="REP4B","temperature":1. if label=="REP4B" else 1.5} for r in chunk]
        part,_=run_jobs(workers,jobs)
        for r,o in zip(chunk,part):
            rows.append(dict(root=r.get("id"),enc=r["enc"],act=r["act"],seed=r["seed"],steps=o["steps"],
                entry_hp=o["entry_hp"],final_hp=0 if o["status"]=="Death" else o["final_hp"],
                status=o["status"],potions=o["potions_used"],hash=o["actions_hash"],**({"detail":o["detail"]} if detail else {})))
    return rows
def calibration(w,db,label):
    data=[]
    mask=np.asarray([r[1] for r in db["rows"]])
    for i in range(0,64,8):
        jobs=[dict(task="A",seed=s,rng=s*11,sample=True,prune=True,temperature=1.5,audit_menu=True) for s in range(825601100+i,825601108+i)]
        _,shards=run_jobs(w,jobs)
        for d in shards:
            reader=prior.Reader(d/"rollout.bin")
            for r in read(d/"episodes.json"):
                if not r["valid"]:continue
                ep=[reader.frame(mask) for _ in r["menus"]]
                credit(ep,r)
                returns=np.cumsum([z[7] for z in ep][::-1])[::-1]
                for z,y,m0 in zip(ep,returns,r["menus"]):
                    probs=np.array(m0[1]); logp=np.log(np.maximum(probs,1.e-30))
                    inside=z[0][0]==prior.COMBAT
                    short=np.array(m0[4])[:5*len(probs),0].reshape(-1,5)[z[4]] if inside else None
                    data.append([r["seed"],bool(inside),z[6],float(y),float(-probs@logp),
                                 short.tolist() if inside else None,z[11][2:].tolist() if inside else None])
    return data
def diagnose(label):
    dest=WORK/"diagnose"/label
    dest.mkdir(parents=True,exist_ok=True)
    db,_=setup(label,dest)
    w=Workers(EXE,EXP.parent,dest,6)
    OUT.mkdir(parents=True,exist_ok=True)
    try:
        w.publish()
        hist=read(HIST/"roots.json")["combat"]
        rows=combat(w,hist,label)
        assert len(rows)==654 and all(a["entry_hp"]==b["hp"] for a,b in zip(rows,hist))
        compact(OUT/(label+"-historical.json.gz"),rows)
        cases=manual()
        entries=[r for r,t in cases]
        entries.append({**entries[0],"fixture":True,"id":"five"})
        fights=combat(w,entries,label,True)
        singles=[]
        for root,tape in cases:
            exact=[{**root,"prefix":root["prefix"]+tape[:i],"id":i,"one_step":True} for i in range(len(tape))]
            singles.extend(combat(w,exact,label,True))
        if label=="REP4B":
            for (root,tape),row in zip(cases,fights):assert [x["native"] for x in row["detail"]]==tape
        compact(OUT/(label+"-manual.json.gz"),dict(fights=fights,decisions=singles))
        if label in ("Latest","EMA"):
            full={mode:evaluate(w,range(base,base+n),mode=="sample",True,1.5) for mode,base,n in
                (("greedy",824607100,256),("sample",824608100,128))}
            compact(OUT/(label+"-frozen-runs.json.gz"),full)
            compact(OUT/(label+"-calibration.json.gz"),calibration(w,db,label))
    finally:w.close()
if __name__=="__main__":
    import sys
    for name in sys.argv[1:]:diagnose(name)
