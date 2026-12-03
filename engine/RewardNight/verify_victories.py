"""Preserve and independently replay intervention-free victories exposed by development or donor generation."""
import argparse
from night_inputs import *

def capture(weight):
    dest=MODEL/"observed-winners"/weight
    if (dest/"capacity.bin").exists() and assets.sha(dest/"capacity.bin")==weight:return dest
    folders=[MODEL,assets.verify(INDEX["best"]["files"]["weights"]).parent]
    folders.extend(p.parent for p in MODEL.glob("*/index.json"))
    for d in folders:
        if not (d/"capacity.bin").is_file():continue
        if assets.sha(d/"capacity.bin")!=weight:continue
        dest.mkdir(exist_ok=True,parents=True)
        for n in ("capacity.bin","capacity.json"):copyfile(d/n,dest/n)
        if assets.sha(dest/"capacity.bin")==weight:return dest
    return None

def verify(record,policy,part,*,sample):
    assert not record["interventions"]
    seed=record["seed"];name=f"{part}-{seed}-{policy[:16]}"
    path=LOG/"observed-victories"/(name+".json.gz")
    if path.exists():return
    folder=capture(policy)
    if folder is None:
        save(LOG/"unrecovered-victories"/(name+".json.gz"),dict(original=record,weight=policy));return
    job=full(seed,rng=record["rng"],sample=sample,record_roots=True)
    tapes=[]
    for _ in range(1 if "tape" in record else 2):
        with workers(folder,1) as w:r=rows(w,[job])[0]
        assert r["status"]=="Victory" and not r["interventions"] and record["actions_hash"]==r["actions_hash"] and r["steps"]==len(r["tape"])
        assert "tape" not in record or r["tape"]==record["tape"]
        tapes.append(r)
    assert all(r["tape"]==tapes[0]["tape"] for r in tapes)
    save(path,dict(partition=part,model=assets.entry(folder/"capacity.bin"),meta=assets.entry(folder/"capacity.json"),outside=assets.entry(OUTSIDE/"capacity.bin"),
                   native=assets.entry(EXE),job=job,original=record,replays=tapes))
    print("verified",name,r["steps"],flush=True)

def watch():
    seen=set()
    while time.time()<deadline("deadline")-130:
        for p in (LOG/"dev").glob("*.json.gz"):
            if p in seen:continue
            q=zipped(p)
            for r in q["episodes"]["full"]:
                if r["status"]=="Victory":verify(r,q["result"]["weight"],"dev-"+p.name.split(".")[0],sample=False)
            seen.add(p)
        for p in (LOG/"supply/training_worlds").glob("*.json.gz"):
            if p in seen:continue
            b=zipped(p)
            for r in b["worlds"]:
                if r["status"]=="Victory" and not r["assist"]:verify(r,b["policy"],"training-donor",sample=r["sample"])
            seen.add(p)
        if (LOG/"supervisor.json").exists():return
        time.sleep(1)
if __name__=="__main__":watch()
