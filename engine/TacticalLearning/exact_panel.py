"""After selection, measure D5 error on provably improving all-active witnesses in natural confirmation games."""
import argparse
from collections import defaultdict
import gzip
import json
import re
import subprocess
import time
import numpy as np
from contract import ROOT,OUT,assets
from policy import torch,setup,base
from checkpoint import read_checkpoint
from pack import evidence,manifest
from library import reduce_tree
from supervision import Bank

def main(name):
    source=assets.verify(base.read(OUT/"recommended.json")["file"])
    work=assets.resolve("experiment-logs/"+name);work.mkdir(parents=True)
    roots={r["id"]:r for r in evidence(manifest()) if r["split"]=="confirm"}
    info=base.read(OUT/"packed.json")["files"]["confirm-observed"]
    jobs=[];frames=[];seen=set()
    with gzip.open(assets.verify(info["labels"]),"rt") as f:
        for i,line in enumerate(f):
            rid,n,_,_,tag,*_=json.loads(line);r=roots[rid]
            if n==0:prefix=r["prefix"].copy()
            key=(r["seed"],tuple(prefix))
            if n%2==0 and n<=30 and key not in seen:
                jobs.append(dict(seed=r["seed"],enc=r["enc"],prefix=prefix.copy(),walk=[],budget=4096,verify=True))
                frames.append(i);seen.add(key)
            prefix.append(tag[-1])
    tasks=work/"jobs.json";raw=work/"proof.jsonl";tasks.write_text(json.dumps(jobs))
    start=time.perf_counter();subprocess.run([ROOT/"rep7a-work/target/release/rep7a.exe",tasks,raw],check=True)
    elapsed=time.perf_counter()-start
    panels=defaultdict(list);replayed=0
    with raw.open() as f:
        for i,line in zip(frames,f,strict=True):
            r=json.loads(line);rows,_,edges=reduce_tree(r,4096);replayed+=r["replayed"]
            assert r["replayed"]==sum(e[2] is not None for e in edges)
            bypath={tuple(e[0]):e for e in edges}
            for x in rows:
                if not x["choice"]:continue
                physical=x["first"];menu=r["menu"][physical];t=re.search(r"target: Some\((\d+)\)",menu)
                columns=[("total",8),("block",9)]+([(f"damage/{t[1]}",7)] if t else [])
                for key,k in columns:
                    best=x["levels"][5]["values"][0].get(key)
                    if best is None:continue
                    ev,val,eid=best;path=tuple(edges[eid][0])
                    if len(path)<2 or not all(bypath[path[:j]][6] for j in range(1,len(path)+1)):continue
                    prior=x["levels"][len(path)-1]["values"][0].get(key)
                    if prior is None or val<=prior[1]:continue
                    assert ev in ("exact","lower")
                    panels[(k,ev)].append([i,physical,val,r["job"]["seed"]])
    metrics={}
    for label,cp in [("initial",source.parents[1]/"rep7b-warm-v2/start.pt"),("selected",source)]:
        db,h,*_=setup(read_checkpoint(cp));h.net.eval()
        bank=Bank("confirm","observed",np.array([r[1] for r in db["rows"]]))
        preds=[]
        with torch.no_grad():
            for k in range(0,len(bank.records),128):
                z,*_=bank.batch(list(range(k,min(k+128,len(bank.records)))),h);preds.append(z.cpu().numpy())
        z=np.concatenate(preds);result={}
        for (k,ev),items in panels.items():
            errors=[];worlds=set();rs=set()
            for i,physical,val,world in items:
                matches=np.flatnonzero(bank.records[i].act[:,2]==physical)
                if len(matches)==0:continue
                j=bank.starts[i]+matches.item();pred=float(z[j,k]*32)
                errors.append(abs(pred-val) if ev=="exact" else max(0,val-pred));worlds.add(world);rs.add(i)
            result[f"{k}/{ev}"]=dict(n=len(errors),worlds=len(worlds),roots=len(rs),mean=float(np.mean(errors)) if errors else None)
        metrics[label]=result
    base.save(OUT/"exact-combos.json",dict(roots=len(jobs),budget=4096,seconds=elapsed,replayed=replayed,raw=assets.entry(raw),metrics=metrics))
if __name__=="__main__":
    import sys
    main(sys.argv[1])
