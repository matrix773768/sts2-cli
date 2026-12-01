"""Lock endpoints before opening model confirmation and preserve restartable milestones."""
import gzip
import hashlib
import os
import shutil
import sys
from base import *
from roots import dump
from with_rare import contract
from runner import seal
from finish_plan import COMPARISON,directory,invocations

def package(src,p):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+".writing")
    with src.open("rb") as f,tmp.open("wb") as g,gzip.GzipFile(filename="",fileobj=g,mode="wb",mtime=0,compresslevel=5) as z:shutil.copyfileobj(f,z)
    sha=file_hash(src)
    assert hashlib.sha256(gzip.decompress(tmp.read_bytes())).hexdigest()==sha
    os.replace(tmp,p)
    return dict(file=p.relative_to(OUT).as_posix(),raw=sha,gzip=file_hash(p),size=p.stat().st_size)
def lock():
    doc={};locks={}
    for arm in ARMS:
        folder=directory(arm)
        inv=invocations(arm)
        cp=torch.load(folder/"latest.pt",map_location="cpu",weights_only=False)
        step=cp["state"]["step"]
        assert cp["rep6b"]==(seal(arm) if folder.parent.name=="formal" else contract(arm))
        seconds=sum(r["elapsed_s"] for r in inv)
        if arm in COMPARISON:
            assert any(r["reason"]=="wall budget" for r in inv) and step>96 and abs(seconds-1800)<3
        else:
            assert seconds==read(OUT/"revised-plan.json")["prior_seconds"][arm] and seconds<1800
        locks[arm]=dict(step=step,sha=file_hash(folder/"latest.pt"),online=cp["state"]["weights"],seconds=seconds,invocations=inv,
                        status="complete" if arm in COMPARISON else "paused")
    save(OUT/"locked.json",locks)
    common=min(locks[a]["step"] for a in COMPARISON)//12*12
    for arm in ARMS:
        d=directory(arm)
        first=WORK/"formal"/arm
        files={"latest":d/"latest.pt","formal-first-end":first/"latest.pt","hold":d/"stage-000012.pt",
               "start":WORK/"engineering"/arm/"start.pt"}
        if (d/"phase1.pt").exists():files["phase1"]=d/"phase1.pt"
        if (first/"start.pt").exists():files["formal-start"]=first/"start.pt"
        if (d/"stage-000096.pt").exists():files["exit"]=d/"stage-000096.pt"
        if arm in COMPARISON:files["common"]=d/f"stage-{common:06}.pt"
        for folder in (first,d):
            for src in sorted(folder.glob("*.pt")):
                files.setdefault(src.stem,src)
        rows=[]
        for i in range(1,locks[arm]["step"]+1):
            p=d/f"update-{i:06}.json"
            if p.exists():r=read(p)
            else:r=torch.load(d/"latest.pt",map_location="cpu",weights_only=False)["state"]["last_update"]
            assert r["step"]==i and r["ppo"]["parity"]<4e-5 and r["rho"]==__import__("base").rho(arm,i-1)
            rows.append(r)
        assert rows[-1]["weights"]==locks[arm]["online"]
        dest=OUT/arm;dest.mkdir(exist_ok=True)
        dump(dest/"ledger.json.gz",rows)
        doc[arm]={}
        packed={}
        for name,src in files.items():
            sha=file_hash(src)
            if sha not in packed:
                result=package(src,dest/(name+".pt.gz"))
                result["step"]=torch.load(src,map_location="cpu",weights_only=False)["state"]["step"]
                packed[sha]=result
            doc[arm][name]=packed[sha]
    save(OUT/"archives.json",dict(arms=doc,common=common,worker=package(EXE,OUT/"worker.exe.gz"),
        observer=package(WORK/"target/release/rep6b_observer.exe",OUT/"observer.exe.gz")))
if __name__=="__main__":lock()
