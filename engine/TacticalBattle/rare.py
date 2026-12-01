"""Harvest later encounters on genuine frozen-policy continuations of training worlds only."""
from collections import Counter,defaultdict
import shutil
import time
from roots import *
OBS=WORK/"target/release/rep6b_observer.exe"

def main():
    tick=time.perf_counter()
    groups=bank(start("R0")["state"])
    rr=[r for by in groups.values() for xs in by.values() for r in xs if r["act"]>=2 and r["boss"]!=4]
    upstream=[r for r in rr if r["act"]==3 and not r["boss"]]
    late=[r for r in rr if r["boss"]==3]
    act2=[r for r in rr if r["boss"]==2]
    excluded={r["seed"] for r in load(OUT/"panel.json.gz")}
    assert all(r["seed"] not in excluded for r in rr)
    existing={r["id"] for r in rr};seen=set();original=set()
    candidates={};per=Counter();rng=random.Random(683819)
    directory=WORK/"rare-donor";directory.mkdir(exist_ok=True)
    for name in ("capacity.bin","capacity.json"):shutil.copyfile(OUTSIDE/name,directory/name)
    sha=file_hash(directory/"capacity.bin")
    w=Workers(OBS,EXP.parent,directory,8)
    try:
        w.publish()
        # Seed existing late roots' exact public signatures, including fully exposed encounters.
        original_roots=late+[r for xs in groups["3/boss4"].values() for r in xs]
        sources=list(original_roots)
        counts=Counter()
        for wave in range(192):
            starts=sources if wave==0 else [rng.choice(rng.choices([upstream,late,act2],[.44,.44,.12])[0]) for _ in range(96)]
            jobs=[dict(r,task="A",donor=True,record_roots=True,sample=True,eval=True,rng=rng.getrandbits(63),prune=True,temperature=1.5) for r in starts]
            rows,_=run_jobs(w,jobs)
            for j,r in zip(starts,rows):
                if not r["valid"]:continue
                for e in r.get("entries",[]):
                    if e["act"]!=3 or e["boss"] not in (3,4) or e["enc"]=="unknown":continue
                    kind=e["boss"];key=(r["seed"],e["enc"],e["public"])
                    if e["pos"]==0:original.add(key);continue
                    if key in original or key in seen or per[(r["seed"],kind)]>=12 or counts[kind]>=180:continue
                    entry={k:e[k] for k in ("act","floor","room","boss","enc")}
                    new=online_pool.identify(dict(entry,seed=r["seed"],prefix=j["prefix"]+r["tape"][:e["pos"]]),sha)
                    if new["id"] in existing:continue
                    seen.add(key);per[(r["seed"],kind)]+=1;counts[kind]+=1
                    new.update(donor_parent=j["id"],public_signature=e["public"])
                    candidates[key]=new
                    if kind==3:late.append(new)
            if wave%8==0:
                print(wave,dict(counts),flush=True)
            if counts[3]>=128 and counts[4]>=96:break
        result=list(candidates.values())
        if not all(any(r["boss"]==i for r in result) for i in (3,4)):raise ValueError("rare Boss donor insufficient")
        dump(OUT/"rare-training.json.gz",result)
        save(OUT/"rare-donor.json",dict(seconds=time.perf_counter()-tick,attempts=wave*96+len(original_roots),counts=Counter(r["boss"] for r in result),
            worlds={str(i):len({r["seed"] for r in result if r["boss"]==i}) for i in (3,4)},policy=sha,observer=file_hash(OBS),
            max_per_world_and_stage=12,distinct_public_entries=len(candidates)))
    finally:w.close()
if __name__=="__main__":main()
