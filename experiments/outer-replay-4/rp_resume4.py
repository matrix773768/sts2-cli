"""Replay already paid decisions and finish unchanged H/M jobs after a C receipt parsing fault."""
from domain4 import *
from rp_grow4 import Population,Estimator,Variation,Lab2,advise,safe,derive,put,pin,ProcessPoolExecutor,FIX,LOCAL
from rp_audit3 import load
from rp_check4 import accounted,tests
import rp_cycle3


def recover(job):
    error,arm,seed=job
    rp_cycle3.accounted=accounted
    h=JOB/"study/main"
    home=h/arm/str(seed)
    cfg=read(h/"plan.json")
    assert cfg["source"]=={k:sha(HERE/k) for k in LOCAL}
    fault=read(error)
    assert fault["task"]==["main",arm,seed] and "KeyError: 'quote'" in fault["error"]
    assert not (home/"complete.json").exists()
    lab=Lab2(h/"workers"/f"resume-{os.getpid()}-{time.time_ns()}",FIX,chain=True)
    try:
        start=lab.cpu()
        a=Population(seed,arm,VERSION,cfg["stream"])
        model=Estimator(read(open_pin(cfg["weights"]))) if arm=="M" else None
        cap=cfg["cap"]
        prior=0
        last=0
        refs=[]
        book={}
        files=sorted(home.glob("*.receipt.json"))
        orphan,=home.glob(f"{len(files):05}.*.json.gz")
        prev=read(files[-1])
        wall=time.time()
        spent=prev["end"]
        # Conservative charge for the unpublished bookkeeping and packaging.
        overhead=1.
        cpu=lambda:spent+lab.cpu()-start
        advice_time=cpu()-spent if model else 0.
        reason="budget"
        while len(refs)<=len(files) or cpu()<cap:
            check()
            if time.time()>cfg["cutoff"]:
                reason="deadline"
                break
            i=len(refs)
            sel=a.choose() if i else None
            if not sel:
                assert i==0 or i>len(files)
                if i:
                    reason="exhausted"
                    break
            opinion=None
            if model:
                t=time.process_time()
                sel,opinion,prior=advise(a,sel,i,book,prior,cfg)
                advice_time+=time.process_time()-t
            pol=Variation(a,sel,i)
            if i<len(files):
                oldrow=read(files[i])
                raw=oldrow["file"]
                r=load(raw)
                assert sel==oldrow["selected"] and opinion==oldrow["advice"]
            elif i==len(files):
                raw=pin(orphan)
                r=load(raw)
                assert r["verified"] and r["world"]["tape"][:pol.cut]==pol.prefix
                accounted(r["search"],r)
                spent+=r["cpu_run"]+r["cpu_proof"]+overhead
            else:
                r=safe(lab,seed,arm,pol)
                raw=put(home/f"{i:05}.{time.time_ns()}.json.gz",r)
            d=derive(a,r,pol,sel,i,lab,raw)
            if model and d.get("marks") and d["status"] in ("Death","Victory"):
                t=time.process_time()
                book[i]=model.score(d)
                advice_time+=time.process_time()-t
            if i<len(files):
                assert d.get("trace")==oldrow.get("trace") and d.get("state")==oldrow.get("state")
                assert oldrow["score"]==book.get(i)
                last=oldrow["end"]
                a.time[d["source"]]+=oldrow["tree"]
                refs.append(pin(files[i]))
                continue
            cost=cpu()
            d.update(cpu=cost,end=cost,increment=cost-last,tree=cost-last,inside=cost<=cap,
                timestamp=now().isoformat(),wall=time.time()-wall+prev["wall"],advice=opinion,score=book.get(i),assay=None)
            if i==len(files):
                d["recovery"]=dict(source=pin(error),count=i,orphan=raw,prior=prev["end"],
                    restore=cost-spent,conservative=overhead,native=r["cpu_run"]+r["cpu_proof"])
            a.time[d["source"]]+=d["tree"]
            last=cost
            refs.append(put(home/f"{i:05}.receipt.json",d))
            if i%60==0 or i==len(files):
                print(arm,seed,i,cost,flush=True)
            if d["status"]=="Truncated":
                reason="truncated"
                break
        return put(home/"complete.json",dict(method=arm,seed=seed,cap=cap,reason=reason,receipts=refs,
            stats=dict(a.stats(),proposal_cpu=advice_time,opportunities=prior),start=wall,end=time.time(),
            spent=cpu(),policy=lab.who,recovered=True))
    finally:
        lab.close()


def complete():
    h=JOB/"study/main"
    cfg=read(h/"plan.json")
    files=[pin(h/t["arm"]/str(t["seed"])/"complete.json") for t in cfg["assign"]]
    faults=[pin(f) for f in sorted((h/"faults").glob("*.json"))]
    assert {tuple(read(open_pin(t))["task"][1:]) for t in faults}=={
           (d["method"],d["seed"]) for d in map(load,files) if d.get("recovered")}
    print(put(h/"done.json",dict(plan=pin(h/"plan.json"),files=files,faults=faults,
          protocol={k:sha(HERE/k) for k in ("rp_resume4.py","rp_check4.py")})),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    tests()
    if sys.argv[1]=="close":
        complete()
    else:
        jobs=[]
        for path in sorted((JOB/"study/main/faults").glob("*.json")):
            _,arm,seed=read(path)["task"]
            if str(seed) in sys.argv[1:] and not (JOB/"study/main"/arm/str(seed)/"complete.json").exists():
                jobs.append((path,arm,seed))
        assert jobs
        with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
            print(list(pool.map(recover,jobs)))
