import hashlib
import os
import shutil
from collections import defaultdict
import torch

def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def root_key(r):
    room=f"boss{r['boss']}" if r["boss"] else "elite" if r["room"]=="Elite" else "regular"
    return f"{r['act']}/{room}"

def pick(task,fixed,online,used,rng,success,exposures):
    # Without replacement within an update, including overlap between root banks.
    primary,backup=(fixed,online) if rng.random()<.5 else (online,fixed)
    for bank in (primary,backup):
        groups=defaultdict(list)
        for r in bank:
            if r["id"] in used or exposures.get(r["id"],0)>=64 or (task=="B" and r["act"]<2 and not r["boss"]):continue
            groups[root_key(r)].append(r)
        if groups: break
    if not groups:raise ValueError("root budget exhausted")
    weights=[]
    for s in groups:
        act,room=s.split("/")
        mass=(.28/4 if room.startswith("boss") else {"1":.10,"2":.46,"3":.16}[act]/2)
        weights.append(mass*(1.5-success.get(s,.5)))
    key=rng.choices(list(groups),weights)[0]
    r=rng.choice(groups[key])
    used.add(r["id"])
    exposures[r["id"]]=exposures.get(r["id"],0)+1
    return r

def ledger(r):
    return {k:r[k] for k in ("task","seed","rng","status","floor","act","boss","pass","steps","actions_hash","reward","pruned","coverage","candidates","preview_ns") if k in r}

def evaluate(workers,seeds,sample,prune,temp):
    from session import run_jobs
    rows=[]
    for i in range(0,len(seeds),32):
        jobs=[dict(task="A",seed=s,rng=s,sample=sample,prune=prune,temperature=temp,eval=True) for s in seeds[i:i+32]]
        result,_=run_jobs(workers,jobs)
        for job,r in zip(jobs,result):
            if r["status"]=="Victory" and "tape" in r and len(r["tape"])==r["steps"]:
                dest=workers.directory/f"evaluation-win-{r['seed']}-{file_hash(workers.directory/'capacity.bin')[:12]}"
                if not dest.exists():
                    from session import save
                    dest.mkdir()
                    for name in ("capacity.bin","capacity.json"):shutil.copyfile(workers.directory/name,dest/name)
                    replay,_=run_jobs(workers,[job])
                    if replay[0]["tape"]!=r["tape"] or replay[0]["status"]!="Victory":raise RuntimeError("win replay")
                    save(dest/"trajectory.json",dict(job=job,episode=r))
        rows.extend(map(ledger,result))
    return rows

def write_checkpoint(path,cp,aliases):
    temp=path.with_suffix(".writing")
    torch.save(cp,temp)
    os.replace(temp,path)
    for name in aliases:
        dest=path.with_name(name)
        temp=dest.with_suffix(".copying")
        shutil.copyfile(path,temp)
        os.replace(temp,dest)
