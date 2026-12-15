"""One empty archive per world and arm. CPU of proof, assays and restoration is charged."""
from domain3 import *
from rp_world_run import safe, summarise, rp_panel, Archive, Rollout, Lab2, FIX, pin, put
from rp_probe import fixed
from rp_worlds import partitions,identity as canonical
from rp_chain import execute, point, old_record,trace_state
from rp_counts import accounted
from rp_robust3 import Robust, Population, Variation
from rp_features3 import encode,structure,digest,metrics
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from collections import Counter
import traceback

WORKER=None
STREAM="rp3-v1"
SOURCES=("domain3.py","rp_cycle3.py","rp_features3.py","rp_robust3.py")


def study_rows(home):
    return [read(f) for f in sorted(home.glob("*.receipt.json"))]


def conditional(book,lab,home,tag,seed,current,rec,cfg,cpu):
    if not book.book or not rec.get("file") or cpu()>=cfg["cap"]-3:
        return None
    # At most one pair of conditions per step, with a gradual release of the budget.
    allowance=cfg["fraction"]*min(cfg["cap"],cpu()+28)
    if book.exam_cpu>=allowance:
        return None
    start=lab.cpu()
    task=book.pending()
    if not task:
        return None
    j,why,indices=task
    entry=book.book[j]
    ref=entry["file"]
    source=current if rec["index"]==j else old_record(ref)
    prior=book.scored.get(j)
    rows=[]
    for k in indices:
        folder=home/"conditions"/str(j)/str(time.time_ns())
        try:
            row=execute(lab,ref,FIX,"rp3-search-"+tag,k,folder,source)
            assert row["before"]==entry["state"]
            if any(row["profile"].get(a+"_verified",0)!=row["profile"].get(a+"_samples",0) for a in "bc"):
                accounted(row["profile"],old_record(row["ref"]))
            rows.append(row)
        finally:
            lab.draw=None
            lab.who=FIX
    cost=lab.cpu()-start
    book.observe(j,rows,cost)
    return dict(owner=j,source=why,rows=rows,before=prior,after=book.scored[j],cost=cost,end=cpu())


def derive(archive,r,pol,choice,i,lab,raw):
    if r["verified"]:
        d=rp_panel.derive(r,pol,choice,archive,i,lab)
        if r["status"]=="Victory" and hasattr(archive,"remember"):
            archive.remember(r["world"],d["marks"],i)
        accounted(r["search"],r)
    else:
        archive.tapes.append([])
        d=dict(status=r["status"],prefix=pol.cut)
    summarise(r,d,archive,choice,i)
    node=archive.nodes[choice["id"]] if choice else None
    d.update(index=i,seed=r["seed"],arm=archive.arm,selected=choice,file=raw,
        scale=pol.scale,source=choice["source"] if choice else "initial",origin=choice["origin"] if choice else None,
        back=[node.act,node.floor,node.kind] if node else None)
    if d.get("marks"):
        w=r["world"]
        t=point(w)
        x=encode(w,d["marks"])
        d.update(public=x,state=sig(t["ov_pre"]),mechanism=structure(x),full_features=digest(x),cut=t["step"],
                 entrance=sig([r["seed"],FIX,w["tape"][:t["step"]],t["rp_rng"],t["ov_pre"],t["menu"]]))
        if isinstance(archive,Robust):
            archive.offer(i,d)
    if isinstance(archive,Robust):
        d["feedback"]=archive.audit
    if r["verified"]:
        d["bc"]={k:v for k,v in r["search"].items() if k.endswith(("_transitions","_verified","_samples"))}
    return d


def choice_for(a,i):
    sel=a.choose() if i else None
    if i and sel is None:
        return None,None
    if isinstance(a,Robust):
        pol=a.policy(sel,i)
    else:
        pol=(Variation if isinstance(a,Population) else Rollout)(a,sel,i)
    return sel,pol


def trial(lab,h,tag,arm,seed):
    cfg=read(h/"plan.json")
    home=h/arm/str(seed)
    cap=cfg["cap"]
    if (home/"complete.json").exists():
        return pin(home/"complete.json")
    wall=time.time()
    begin=lab.cpu()
    a=dict(A=Archive,C=Archive,H=Population,R=Robust)[arm](seed,arm,VERSION,cfg["stream"])
    robust=arm=="R"
    past=0
    cpu=lambda:past+lab.cpu()-begin
    refs=[]
    previous=0
    last=0
    for path in sorted(home.glob("*.receipt.json")):
        d=read(path)
        i=len(refs)
        sel,pol=choice_for(a,i)
        assert d["index"]==i and sel==d["selected"] and pol.cut==d["prefix"]
        r=old_record(d["file"])
        checked=derive(a,r,pol,sel,i,lab,d["file"])
        assert checked.get("trace")==d.get("trace") and checked.get("state")==d.get("state")
        if robust:
            assert checked["feedback"]==d["feedback"]
            if d["assay"]:
                t=d["assay"]
                assert tuple(a.pending())==(t["owner"],t["source"],[x["index"] for x in t["rows"]])
                a.observe(t["owner"],t["rows"],t["cost"])
                assert a.scored[t["owner"]]==t["after"]
        if hasattr(a,"time"):
            a.time[d["source"]]+=d["tree"]
        previous=d["cpu"]
        last=d["end"]
        refs.append(pin(path))
    past=last
    if refs:
        put(home/f"restore-{time.time_ns()}.json",dict(n=len(refs),prior=last,paid=cpu()))
    reason="budget"
    while cpu()<cap:
        check()
        if time.time()>cfg["cutoff"]:
            reason="deadline"
            break
        i=len(refs)
        if arm=="A" and i:
            reason="reference"
            break
        sel,pol=choice_for(a,i)
        if i and not sel:
            reason="exhausted"
            break
        warm=cfg["warm"].get(str(seed))
        if not i and warm:
            ancestor=old_record(warm)
            r=fixed(lab,seed,ancestor["world"])
            assert r["identity"]==FIX and trace_state(r["world"])==trace_state(ancestor["world"])
        else:
            r=safe(lab,seed,arm,pol)
        raw=put(home/f"{i:05}.{time.time_ns()}.json.gz",r)
        d=derive(a,r,pol,sel,i,lab,raw)
        cost=cpu()
        d.update(cpu=cost,tree=cost-last,increment=cost-previous,inside=cost<=cap,
                 timestamp=now().isoformat(),wall=time.time()-wall)
        if hasattr(a,"time"):
            a.time[d["source"]]+=d["tree"]
        d["assay"]=conditional(a,lab,home,tag,seed,r,d,cfg,cpu) if robust and d["inside"] else None
        d["end"]=cpu()
        last=d["end"]
        previous=d["cpu"]
        refs.append(put(home/f"{i:05}.receipt.json",d))
        if i%40==0 or d["status"]=="Victory":
            print(tag,arm,seed,i,round(last),d["status"],len(a.witness),getattr(a,"studies",0),flush=True)
        if arm=="A":
            reason="reference"
            break
        if d["status"]=="Truncated":
            reason="truncated"
            break
    stats=a.stats()
    if robust:
        stats.update(measured=len(a.scored),exam_cpu=a.exam_cpu,pending=len(a.queue),
                     batches=a.studies,any_entry=len(a.book))
    return put(home/"complete.json",dict(method=arm,seed=seed,cap=cap,reason=reason,receipts=refs,
             stats=stats,start=wall,end=time.time(),spent=cpu(),policy=lab.who))


def worker(task):
    global WORKER
    tag,arm,seed=task
    h=JOB/"study"/tag
    try:
        if WORKER is None:
            WORKER=Lab2(h/"workers"/f"{os.getpid()}-{time.time_ns()}",FIX,chain=True)
            Finalize(None,WORKER.close,exitpriority=5)
        assert WORKER.who==FIX and not WORKER.draw
        return trial(WORKER,h,tag,arm,seed)
    except Exception:
        err=traceback.format_exc()
        print(task,err[-960:],flush=True)
        put(h/"faults"/f"{arm}-{seed}-{time.time_ns()}.json",dict(task=task,error=err))
        raise


def fresh(n):
    old=sum(partitions().values(),[])+read(OLD/"roster.json")["pool"]
    old+=read(SECOND/"regression/schedule.json")["pool"]+read(SECOND/"study/paired/plan.json")["pool"]
    pool=[canonical(2030000000+int(sig(["rp3-independent-v1",HEAD,i]),16)%9000000) for i in range(n)]
    for k in ("seed","canon","master","low32"):
        assert len({x[k] for x in old+pool})==len(old)+len(pool)
    return pool


def pilot_cases():
    family=read(TWO/"results/credit/family.json.gz")["rows"]
    new=read(TWO/"results/chains/per-world.json.gz")["plan"]["settings"]
    return [next(s for s in family if s["key"]=="v02"),next(s for s in new if s["seed"]==1920254519)]


def lock(tag,pool,arms,cap,cutoff,fraction,warm=None,extra=None):
    assert len(pool)==len(arms)
    entries=[dict(arm=k,seed=t["seed"]) for letters,t in zip(arms,pool) for k in letters]
    return put(JOB/"study"/tag/"plan.json",dict(tag=tag,time=now().isoformat(),assign=entries,
        pool=pool,arms=arms,cap=cap,cutoff=cutoff,fraction=fraction,warm=warm or {},identity=FIX,
        stream=STREAM,points=sorted({x for x in (144,300,480,840,1200,1440,cap) if x<=cap}),
        header=pin(JOB/"start.json"),backend=pin(JOB/VERSION/"backend.json"),
        test=pin(JOB/"checks/pilot/passed.json"),source={k:sha(HERE/k) for k in SOURCES},
        stop="all except A continue after witness; count first actual victory by cost before next assay",
        details=extra or {}))


def run(tag,n):
    h=JOB/"study"/tag
    cfg=read(h/"plan.json")
    assert cfg["source"]=={k:sha(HERE/k) for k in SOURCES}
    todo=[(tag,t["arm"],t["seed"]) for t in cfg["assign"]]
    def done(t):
        return h/t[1]/str(t[2])/"complete.json"
    jobs=[t for t in todo if not done(t).exists()]
    if jobs:
        with ProcessPoolExecutor(max_workers=n) as pool:
            list(pool.map(worker,jobs))
    files=[pin(done(t)) for t in todo]
    print(put(h/"done.json",dict(plan=pin(h/"plan.json"),files=files)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    tag=sys.argv[1]
    h=JOB/"study"/tag
    if tag.startswith("pilot") and not (h/"plan.json").exists():
        cases=pilot_cases()
        print(lock(tag,[canonical(s["seed"]) for s in cases],["HR","RH"],int(sys.argv[3]),
              END.timestamp()-1000,.27,{str(s["seed"]):s["ref"] for s in cases}),flush=True)
    run(tag,int(sys.argv[2]))
