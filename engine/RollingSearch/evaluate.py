"""Paired evaluation on the existing development worlds, in isolated worker directories."""
import argparse
import gzip
import json
import random
import shutil
import sys
import time
from pathlib import Path
from build import EXE,HERE,assets
from contract import OUT,REPO
sys.path.insert(0,str(HERE.parent/"Capacity"))
from workers import Workers

RESULT=OUT.parent/"m1-rep-8a"
def read(p):return json.loads(p.read_bytes())
def loadgz(p):
    with gzip.open(p,"rt",encoding="utf8") as f:return json.load(f)
def archive(work,name,data):
    dest=work/(name+".json.gz")
    with gzip.open(dest,"xt",encoding="utf8",compresslevel=2) as f:json.dump(data,f,separators=(",",":"),allow_nan=False)
    return assets.entry(dest)

def historic():
    cases={}
    for path in sorted((REPO/"experiments/m1-rep-4c/homogeneous").glob("*.gz")):
        with gzip.open(path,"rb") as f:
            for line in f:
                r=json.loads(line)
                if r["arm"]!="BB" or r["sample"] or r["seed"] not in (84700000,84700012):continue
                tape=[x[0] for x in r["trace"]]
                for pos,act,enc,*_ in r["fights"]:
                    if enc=="RUBY_RAIDERS_NORMAL":
                        cases["raiders-turn3"]=dict(seed=r["seed"],act=act,enc=enc,prefix=tape[:pos+9])
                        cases["five-card"]=dict(seed=r["seed"],act=act,enc=enc,prefix=tape[:pos],fixture=True)
                    if enc=="SPINY_TOAD_NORMAL":
                        cases["spiny-toad"]=dict(seed=r["seed"],act=act,enc=enc,prefix=tape[:pos])
    example=loadgz(REPO/"experiments/m1-rep-6/mechanisms.json.gz")[-1]["episode"]["detail"]
    for name,n,block in (("slam-high",5,40),("slam-zero",12,0)):
        assert example[n]["board"]["block"]==block
        cases[name]=dict(cases["five-card"],fixture_walk=[x["native"] for x in example[:n]])
    assert len(cases)==5
    return [dict(j,id=name) for name,j in cases.items()]

def natural():
    worlds=read(OUT/"library.json")["worlds"]
    dev=set(worlds["dev"])
    assert dev.isdisjoint(worlds["confirm"]) and dev.isdisjoint(worlds["train"])
    roots=[r for r in loadgz(REPO/"experiments/m1-rep-6b/confirm-roots.json.gz") if r["seed"] in dev]
    assert len({(r["seed"],tuple(r["prefix"])) for r in roots})==len(roots)
    random.Random(81023).shuffle(roots)
    return roots

def jobs(roots,arm,**options):
    return [dict(root,task="C",local=True,upgrade=True,prune=True,sample=False,temperature=1.5,eval=True,
                 rng=81000+i,arm=arm,**options) for i,root in enumerate(roots)]

def install(folder):
    folder.mkdir(parents=True,exist_ok=False)
    frozen=read(RESULT/"frozen.json")
    for label in ("description","weights"):
        src=assets.verify(frozen[label]);shutil.copyfile(src,folder/src.name)

def execute(w,tasks,probe=False):
    out=[]
    for i in range(0,len(tasks),32):
        chunk=tasks[i:i+32]
        rows=[]
        for shard in w.collect(chunk):rows.extend(read(shard/"episodes.json"))
        assert len(rows)==len(chunk)
        for job,r in zip(chunk,rows):
            assert (r["seed"],r["rng"])==(job["seed"],job["rng"])
            if probe:
                assert r["status"]=="ProbeComplete" and r["steps"]==job["probe_step"]
            else:
                assert r["valid"] and r["status"] in ("BattleVictory","Death"), (job["id"],r["status"])
            r["id"]=job["id"]
        out.extend(rows)
    return out

def main(name,group,limit):
    roots=historic() if group=="history" else natural()
    roots=roots[:limit]
    folder=assets.resolve("experiment-logs/"+name)
    install(folder)
    release=assets.resolve("engine-builds/rep8a-releases/"+assets.sha(EXE)+"/rep4a1.exe")
    release.parent.mkdir(parents=True,exist_ok=True)
    if not release.exists():shutil.copyfile(EXE,release)
    assert assets.sha(release)==assets.sha(EXE)
    index=dict(binary=assets.entry(release),roots=archive(folder,"roots",roots),top=3,depth=3,group=group)
    w=Workers(release,REPO/"experiments",folder,6)
    try:
        w.publish()
        for arm in ("A","D"):
            tasks=jobs(roots,arm,detail=group=="history")
            start=time.perf_counter()
            rows=execute(w,tasks)
            wall=time.perf_counter()-start
            index[arm]=dict(episodes=archive(folder,arm,rows),wall=wall)
            print(arm,len(rows),sum(r["status"]=="BattleVictory" for r in rows),round(wall,2),flush=True)
        if group=="history":
            normal=execute(w,jobs(roots,"D",perturb=True,detail=True))
            def clean(r):
                return [{k:v for k,v in x.items() if k not in ("ns","search_ns")} for x in r["decisions"]]
            assert all(clean(a)==clean(b) and a["actions_hash"]==b["actions_hash"] for a,b in zip(rows,normal))
            index["hidden_perturb_identical"]=sum(len(r["decisions"]) for r in rows)
    finally:w.close()
    (folder/"index.json").write_text(json.dumps(index,indent=2))
    print(folder)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("name");p.add_argument("group",choices=("history","natural"));p.add_argument("--limit",type=int,default=100000)
    a=p.parse_args();main(a.name,a.group,a.limit)
