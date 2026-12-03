"""Seal predeclared choices and evaluate identical tensors only once per world."""
import concurrent.futures as ft
import subprocess
from contract import *
from train_scale import model_from,weight_hash,torch
from native_panels import deployed
def seal():
    curve=read(OUT/"B-XL-curve.json");new=[r for r in curve if r["step"]>32768]
    end=curve[-1]["step"];choices=dict(A=32000,B=32768,C=min(new,key=lambda r:r["score"])["step"],D=end)
    best_all=min(curve,key=lambda r:r["score"])["step"]
    candidates=[("A",historical("best"),32000),("B",historical("latest"),32768),
                ("C",checkpoint("interval-best"),choices["C"]),("D",checkpoint("latest"),end),
                ("all-time-best",checkpoint("best"),best_all)]
    fixed=[32768,*[s for s in MILESTONES if s<=end]]
    candidates += [(f"step-{s}",historical("latest") if s==32768 else checkpoint(s),s) for s in fixed]
    ix={};unique={};seen={}
    for label,path,step in candidates:
        state=torch.load(path,map_location="cpu",weights_only=False)
        assert state["step"]==step and state["initial"]==parent()["common_initial"]
        digest=weight_hash(model_from(path,"cpu"))
        uid=seen.setdefault(digest,f"weight-{step}")
        rec=dict(assets.entry(path),step=step,tensor_sha256=digest,uid=uid)
        ix[label]=rec;unique.setdefault(uid,rec)
    groups={"confirm":{k:ix[k]["uid"] for k in choices},"milestone":{str(s):ix[f"step-{s}"]["uid"] for s in fixed}}
    evidence=dict(index=ix,unique=unique,groups=groups,interval_best_step=choices["C"],all_time_best_step=best_all,end=end)
    dest=OUT/"sealed.json"
    if dest.exists():assert all(read(dest)[k]==v for k,v in evidence.items())
    else:save(dest,dict(evidence,epoch=now()))
def worker(kind,first,n):
    prior.bind();native.DATA=DATA;native.LOG=LOG
    if kind=="milestone":native.split=lambda _:"milestone-development"
    spec=read(OUT/"sealed.json");ids=set(spec["groups"][kind].values())
    models=deployed({k:v for k,v in spec["unique"].items() if k in ids})
    del models["A"]  # Historical native driver reserves this literal for REP-5.
    assert models and set(models)==ids
    with ft.ThreadPoolExecutor(3) as pool:
        def generate(w):
            if now()>=END-155:return
            native.produce(kind,w,8,models,0)
        for _ in pool.map(generate,range(first,first+n,8)):pass
def run_panel(kind,first,n):
    jobs=[];begin=now()
    for i in range(4):
        w=first+i*n//4
        with (LOG/f"{kind}-{w}.log").open("ab") as f:
            jobs.append(subprocess.Popen([sys.executable,__file__,kind,str(w),str(n//4)],stdout=f,stderr=subprocess.STDOUT,cwd=REPO))
    codes=[p.wait() for p in jobs]
    if any(codes):raise RuntimeError(f"{kind}: worker exits {codes}")
    measured=len(list((DATA/kind).glob("*.json.gz")))*8
    if measured!=n:raise RuntimeError(f"{kind}: {measured}/{n} complete worlds")
    return dict(start=begin,end=now(),worlds=measured)
if __name__=="__main__":worker(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
