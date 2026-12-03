"""Replay each physical alternative from a fresh opening, without using a fork."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json, os, shutil, subprocess, tempfile
from pathlib import Path
from produce import DATA, LOG, OUT, W, EXE11, REPO, OUTSIDE, full, read, save, zipped
def rot(value,shift):
    k=shift%64
    return ((value<<k)|(value>>(64-k)))&((1<<64)-1)
def check(job):
    actual,branches=job
    w=actual["world"];ordered=sorted(branches,key=lambda r:r["fork"][1])
    step,_,meta=ordered[0]["fork"];original=ordered[meta["base"]]
    # Undo suffix rotations from the verified original to obtain the prefix fingerprint.
    prefix=rot(actual["hash"]^original["hash"],-7*original["steps"])
    with tempfile.TemporaryDirectory(dir=LOG) as tmp:
        d=Path(tmp)
        for name in ("capacity.bin","capacity.json"):shutil.copyfile(W/name,d/name)
        jobs=[full(w,force=[None]*step+[r["fork"][1]]) for r in ordered]
        (d/"jobs.json").write_text(json.dumps(jobs))
        subprocess.run([EXE11,"collect",REPO/"experiments",d],cwd=REPO,env=dict(os.environ,REP6B_OUTSIDE=str(OUTSIDE)),check=True,capture_output=True)
        result=read(d/"episodes.json");checks=[]
        for fresh,branch in zip(result,ordered,strict=True):
            assert fresh["status"]==branch["status"] and fresh["end"]==branch["end"]
            assert fresh["steps"]==step+branch["steps"]
            assert fresh["hash"]==rot(prefix,7*branch["steps"])^branch["hash"]
            checks.append(dict(physical=branch["fork"][1],steps=fresh["steps"],status=fresh["status"],fingerprint=f"{fresh['hash']:016x}"))
        return dict(world=w,boss=actual["boss"],step=step,base=meta["base"],branches=checks)
if __name__=="__main__":
    grouped=defaultdict(list)
    groups=zipped(DATA/"counterfactual-index.json.gz")
    for g in groups:grouped[g["boss"]].append(g)
    selected=[x for group in grouped.values() for x in sorted(group,key=lambda x:(x["floor"],x["world"]))[::max(1,len(group)//5)][:5]]
    work=[]
    for g in selected:
        rows=[r for r in zipped(DATA/"natural"/g["source"])["rows"] if r["world"]==g["world"]]
        work.append((rows[0],rows[1:]))
    with ThreadPoolExecutor(6) as pool:result=list(pool.map(check,work))
    save(OUT/"fork-isolation.json",result)
