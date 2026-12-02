"""Outcome-blind panel selection and paired, frozen native evaluations."""
import gzip
import json
import random
import shutil
import sys
from collections import Counter
from contextlib import contextmanager
from build import REPO, DEST, assets

sys.path.insert(0,str(REPO/"engine/Capacity"))
from workers import Workers
WORK=assets.resolve("experiment-logs/rep9a")
MODELS=json.loads((REPO/"experiments/m1-rep-7b1-final/evaluation-index.json").read_bytes())["models"]
EXE=DEST/"target/release/rep4a1.exe"

def save(name,data):
    with gzip.open(WORK/name,"wt",encoding="utf8") as f:json.dump(data,f,separators=(",",":"))
def load(name):
    with gzip.open(WORK/name,"rt",encoding="utf8") as f:return json.load(f)

@contextmanager
def pool(model,exe=EXE,label=""):
    d=WORK/(model+"-"+exe.parent.parent.parent.name+label)
    d.mkdir(exist_ok=True)
    for k,n in [("weights","capacity.bin"),("meta","capacity.json")]:
        shutil.copyfile(assets.verify(MODELS[model][k]),d/n)
    w=Workers(exe,REPO/"experiments",d,8)
    try:
        w.publish()
        yield w
    finally:w.close()

def run(w,jobs):
    out=[]
    for i in range(0,len(jobs),96):
        dirs=w.collect(jobs[i:i+96])
        out.extend(r for d in dirs for r in json.loads((d/"episodes.json").read_bytes()))
    assert len(out)==len(jobs)
    return out

def job(r,pct=0,sample=False):
    if pct not in (0,50,75,100) or (pct and not r["boss"]):
        raise ValueError("HP intervention requires a Boss and a predefined HP condition")
    return dict(r,task="C",eval=True,local=True,upgrade=True,prune=True,temperature=1.5,
                rng=r["seed"],sample=sample,pct=pct)

def choose(rows):
    rng=random.Random(90301)
    unique={}
    for r in sorted(rows,key=lambda r:("donor_parent" in r,r["id"])):
        unique.setdefault((r["seed"],r["enc"],r["hp"],r["build"]),r)
    pool=list(unique.values())
    rng.shuffle(pool)
    world,enc,bins,build=[Counter() for _ in range(4)]
    def keys(r):return r["seed"],r["enc"],min(3,4*r["hp"]//r["max"]),r["build"]
    selected=[]
    for i in range(min(128,len(pool))):
        def rank(r):
            w,e,h,b=keys(r)
            return world[w],int(build[b]>0),enc[e],bins[h],int("donor_parent" in r)
        idx=min(range(len(pool)),key=lambda i:rank(pool[i]))
        r=pool.pop(idx)
        for counts,k in zip((world,enc,bins,build),keys(r)):counts[k]+=1
        selected.append(r)
    return selected

def main():
    rows=load("roots.json.gz")
    with pool("latest") as w:
        inventory=run(w,[dict(job(r),inventory=True) for r in rows])
        save("inventory.json.gz",inventory)
        full=[dict(r,**v) for r,v in zip(rows,inventory)]
        panel=sum((choose([r for r in full if r["boss"]==stage]) for stage in range(1,5)),[])
        save("panel.json.gz",[r["id"] for r in panel])
        lookup={r["id"]:r for r in rows}
        jobs=[job(lookup[r["id"]],pct,sample) for r in panel for sample in (False,True)
              for pct in ((0,) if r["boss"]==1 else (0,50,75,100))]
        output=[]
        for i in range(0,len(jobs),96):
            batch=jobs[i:i+96]
            for j,x in zip(batch,run(w,batch)):
                assert (x["seed"],x["rng"])==(j["seed"],j["rng"])
                x.update(id=j["id"],pct=j["pct"],sample=j["sample"],stage=j["boss"],enc=j["enc"])
                output.append(x)
        save("latest.json.gz",output)
    for model in ("R3","combat"):
        subset=[job(lookup[r["id"]],100) for r in panel if r["boss"]>1]
        with pool(model) as w:res=run(w,subset)
        for r,j in zip(res,subset):r.update(id=j["id"],stage=j["boss"],enc=j["enc"],pct=100,sample=False)
        save(model+".json.gz",res)
    # Production entry-point parity on the first natural root in each stage and both modes.
    check=[job(lookup[next(r["id"] for r in panel if r["boss"]==s)],0,m) for s in range(1,5) for m in (False,True)]
    with pool("latest",assets.resolve("engine-builds/rep7b-v1/target/release/rep4a1.exe")) as w:
        ref=run(w,check)
    for j,r in zip(check,ref):
        x=next(x for x in output if (x["id"],x["pct"],x["sample"])==(j["id"],0,j["sample"]))
        for k in ("actions_hash","status","reward","steps","entry_hp"):assert r[k]==x[k],k
    save("parity.json.gz",ref)

if __name__=="__main__":main()
