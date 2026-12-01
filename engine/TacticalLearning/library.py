"""Extend the frozen 128-transition library by reference, using disjoint natural worlds."""
import gzip
import json
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from contract import HERE,ROOT,REPO,OUT,assets
sys.path.insert(0,str(HERE.parent/"TacticalLabels"))
from labels import reduce_tree

LIB=assets.resolve("tactical-labels/rep7b-natural-v1")
LEGACY=REPO/"experiments/m1-rep-7a/manifest.json"
OLD=REPO/"experiments/m1-rep-6b"
def read(path):return json.loads(path.read_bytes())
def zipped(path):return json.load(gzip.open(path))
def reduce_row(row,menu):
    level=row["levels"]
    d=level.get(5,level.get("5"))
    values=d["values"][0]
    t=re.search(r"target: Some\((\d+)\)",menu)
    j=t[1] if t else "-"
    names=[f"damage/{j}","total","block",f"kill/{j}","threat","loss","safe_damage"]
    return [values.get(k) for k in names]
def main():
    LIB.mkdir(parents=True,exist_ok=False)
    rng=random.Random(71003)
    old=list(assets.rows(read(LEGACY)))
    fixed={j["id"] for j in old}
    archive=zipped(OLD/"train-extra.json.gz")
    confirm=zipped(OLD/"confirm-roots.json.gz")
    allworlds=sorted({r["seed"] for r in confirm});rng.shuffle(allworlds)
    dev=set(allworlds[:len(allworlds)//2])
    groups=defaultdict(list)
    for j in archive:groups[j["seed"]].append(j)
    walks={}
    for world in groups.values():
        world.sort(key=lambda j:len(j["prefix"]))
        for a,b in zip(world,world[1:]):
            n=len(a["prefix"]);assert b["prefix"][:n]==a["prefix"]
            walks[a["id"]]=b["prefix"][n:n+rng.randrange(13)]
    more=rng.sample([j for j in archive if j["id"] not in fixed],1024)
    late=zipped(OLD/"rare-qualified.json.gz")
    jobs=[dict(j,split="train",panel="natural") for j in more]+[dict(j,split="train",panel="late") for j in late if j["id"] not in fixed and j["id"] not in {r["id"] for r in more}]
    for split,group in [("dev",[j for j in confirm if j["seed"] in dev]),("confirm",[j for j in confirm if j["seed"] not in dev])]:
        jobs.extend(dict(j,split=split,panel="independent") for j in rng.sample(group,min(256,len(group))))
    jobs=[dict(j,budget=128,walk=walks.get(j["id"],[]),verify=True) for j in jobs]
    def covered(r,rows):
        c=counts[(r["split"],r["panel"])]
        c["roots"]+=1;c["legal"]+=len(rows)
        for x in rows:
            for n in (2,3):c[f"D{n}+"]+=any(v["combo"] for k,v in x["levels"].items() if int(k)>=n)
    counts=defaultdict(Counter)
    worlds=defaultdict(set); records=[]
    def append(j,menu,rows,prefix):
        covered(j,rows)
        worlds[j["split"]].add(j["seed"])
        records.append(dict(id=j["id"],seed=j["seed"],act=j["act"],enc=j["enc"],prefix=prefix,
                            split=j["split"],panel=j["panel"],menu=menu,y=[reduce_row(x,m) for x,m in zip(rows,menu,strict=True)]))
    for r in old:append(r,r["menu"],r["labels"]["128"],r["prefix"])
    start=time.perf_counter()
    (LIB/"jobs.json").write_text(json.dumps(jobs))
    raw=LIB/"trees.jsonl"
    exe=ROOT/"rep7a-work/target/release/rep7a.exe"
    subprocess.run([exe,LIB/"jobs.json",raw],check=True)
    ns=0
    with raw.open() as f:
        for line in f:
            r=json.loads(line); rows,_,_=reduce_tree(r,128)
            assert r["replayed"]==sum(e[2] is not None for e in r["edges"])
            ns+=r["used"];append(r["job"],r["menu"],rows,r["prefix"])
    assert not (worlds["train"]&(worlds["dev"]|worlds["confirm"]) or worlds["dev"]&worlds["confirm"])
    dest=LIB/"targets.jsonl.gz"
    with gzip.open(dest,"wt") as f:
        for r in records:f.write(json.dumps(r,separators=(",",":"))+"\n")
    (OUT/"library.json").write_text(json.dumps(dict(parent=assets.sha(LEGACY),target=assets.entry(dest),trees=assets.entry(raw),search_exe=assets.sha(exe),transitions=ns,production_s=time.perf_counter()-start,worlds={k:sorted(v) for k,v in worlds.items()},counts={"/".join(k):v for k,v in counts.items()}),indent=2))
if __name__=="__main__":main()
