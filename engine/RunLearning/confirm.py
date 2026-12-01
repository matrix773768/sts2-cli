"""Freeze candidates, generate disjoint paired seed panels, and evaluate all deployments."""
import argparse
import gzip
import json
import os
import random
import secrets
import shutil
import time
from learning import HERE,Path,np,torch,boot,Heads,Workers,EXP,read,save
from train_support import evaluate,file_hash
import online_pool

def matrix(rows):
    return np.asarray([[r["status"]=="Victory",r["act"]>=1,r["act"]>=2,r["act"]>=3,r["floor"],
                        *[b in r["boss"] for b in range(1,5)],*[b in r["pass"] for b in range(1,5)]]
                        for r in rows],np.float64)

def statistics(rows,original):
    a,b=matrix(rows),matrix(original)
    names=("win","act1","act2","act3","floor",*[f"encounter{i}" for i in range(1,5)],*[f"pass{i}" for i in range(1,5)])
    rng=np.random.default_rng(75218)
    samples=rng.integers(len(a),size=(2000,len(a)))
    delta=(a-b)[samples].mean(1)
    result={k:dict(mean=float(v),paired_delta=float(d),ci95=[float(x) for x in ci])
            for k,v,d,ci in zip(names,a.mean(0),(a-b).mean(0),np.quantile(delta,[.025,.975],axis=0).T)}
    for i in range(4):
        visits=a[:,5+i].sum()
        a_seen=a[:,5+i][samples].sum(1)
        b_seen=b[:,5+i][samples].sum(1)
        paired=(a_seen>0)&(b_seen>0)
        rates=(a[:,9+i][samples].sum(1)[paired]/a_seen[paired]-
               b[:,9+i][samples].sum(1)[paired]/b_seen[paired])
        result[f"boss{i+1}"]=dict(seen=int(visits),passed=int(a[:,9+i].sum()),
            pass_given_seen=float(a[:,9+i].sum()/visits) if visits else None,
            paired_bootstrap_valid=int(paired.sum()),
            conditional_delta_ci95=np.quantile(rates,[.025,.975]).tolist() if paired.all() else None)
    z=1.959963984540054
    prob=a[:,0].mean()
    n=len(a)
    mid=prob+z*z/(2*n)
    radius=z*np.sqrt(prob*(1-prob)/n+z*z/(4*n*n))
    result["win"]["wilson95"]=[max(0.,(mid-radius)/(1+z*z/n)),min(1.,(mid+radius)/(1+z*z/n))]
    return result

def confirm(run,out,greedy,stochastic):
    root=HERE.parents[2]
    sources={"REP4B":root/"rep4b1-work/ready-best/latest.pt","start":run/"start.pt","best":run/"best.pt","latest":run/"latest.pt"}
    if file_hash(sources["best"])==file_hash(sources["start"]):
        # Preserve the preregistered overall Best; also test the highest ranked
        # nonzero training stage when it would otherwise be missing.
        ranked=[]
        for stage in sorted(run.glob("stage-*.pt")):
            step=int(stage.stem.split("-")[1])
            rows=read(run/f"dev-{step:06}.json")
            rank=(sum(r["status"]=="Victory" for r in rows),sum(r["act"]>=3 for r in rows),
                  sum(r["act"]>=2 for r in rows),sum(r["floor"] for r in rows),-step)
            ranked.append((rank,stage))
        if ranked:sources["trained_best"]=max(ranked)[1]
    lock=out/"lock.json"
    out.mkdir(exist_ok=True,parents=True)
    if lock.exists():
        locked=read(lock)
        if {k:val["sha256"] for k,val in locked.items()}!={k:file_hash(p) for k,p in sources.items()}:
            raise ValueError("candidate lock differs")
    else:
        locked={}
        for k,p in sources.items():
            dest=out/k
            dest.mkdir(exist_ok=True)
            shutil.copyfile(p,dest/"locked.pt")
            locked[k]=dict(sha256=file_hash(dest/"locked.pt"),source=str(p.resolve()))
        save(lock,locked)
    panel=out/"seeds.json"
    if not panel.exists():
        # Distinct namespace from development, training and natural root programs.
        seeds=random.Random(secrets.randbits(128)).sample(range(1200000000,1900000000),greedy+stochastic)
        save(panel,dict(greedy=seeds[:greedy],sample=seeds[greedy:]))
    seeds=read(panel)
    if (len(seeds["greedy"]),len(seeds["sample"]))!=(greedy,stochastic):raise ValueError("panel size")
    allrows={}
    for key in sources:
        dest=out/key
        cp=torch.load(dest/"locked.pt",map_location="cpu",weights_only=False)
        db,net,_,_=boot("B2")
        if key!="REP4B":heads=Heads(net)
        net.load_state_dict(cp["model"])
        net.export(dest,db)
        exe=online_pool.EXE if key=="REP4B" else root/"rep5-work/target/release/rep4a1.exe"
        expected=cp["weights"] if key=="REP4B" else cp["state"]["weights"]
        if file_hash(dest/"capacity.bin")!=expected or file_hash(exe)!=cp["seal"]["native"]:
            raise ValueError(f"deployment failed its frozen identity check for {key}")
        workers=Workers(exe,EXP.parent,dest,8)
        tick=time.monotonic()
        try:
            workers.publish()
            for mode,ids in seeds.items():
                path=dest/(mode+".json")
                rows=read(path) if path.exists() else evaluate(workers,ids,mode=="sample",key!="REP4B",1. if key=="REP4B" else 1.5)
                if [r["seed"] for r in rows]!=ids:raise ValueError("seed mismatch")
                save(path,rows)
                allrows[key,mode]=rows
        finally:workers.close()
        save(dest/"deployment.json",dict(weights=file_hash(dest/"capacity.bin"),exe=file_hash(exe),
              step=cp["state"].get("step",cp["state"].get("update")),wall_s=time.monotonic()-tick))
    summary={}
    for mode in seeds:
        summary[mode]={k:statistics(allrows[k,mode],allrows["REP4B",mode]) for k in sources}
    save(out/"results.json",summary)
    save(out/"paired.json",{m:{f"{a}-{b}":statistics(allrows[a,m],allrows[b,m])
                               for i,a in enumerate(sources) for b in list(sources)[:i]} for m in seeds})

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--run",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--greedy",type=int,default=1024)
    p.add_argument("--sample",type=int,default=512)
    args=p.parse_args()
    confirm(args.run,args.out,args.greedy,args.sample)
