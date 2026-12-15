"""Fresh, isolated A/C/H owners with a common SF8 battle identity."""
from rp_labs import *
from rp_safety import panel,unique
from rp_evolve import Population,Variation,phenotype
import rp_panel
from rp_next import terminal
from rp_worlds import identity as canonical
from copy import copy
from collections import Counter
from random import Random

rp_panel.label=terminal
WORKER=None
FAMILY="rp2-mixture-v1"


def eligible():
    test=read(JOB/"regression/tests/done.json")
    assert len(test["rows"])==40
    for f in test["rows"]:
        v=read(open_pin(f))
        x,y=v["pair"]
        if v["case"]["case"]=="stall":
            assert x["code"]=="Truncated" and y["fights"][0]["won"] and y["recovery"]
            assert y["fights"][0]["hp"]==y["fights"][0]["after"][0] and y["fights"][0]["n"]<100
        else:
            assert x["trace"]==y["trace"] and x["fights"]==y["fights"] and not y["recovery"]
    return pin(JOB/"regression/tests/done.json")


def safe(lab,seed,arm,agent):
    failed=[]
    for _ in range(2):
        trial=copy(agent)
        trial.rng=copy(agent.rng)
        try:
            value=lab.play(seed,trial if arm!="A" else None,agent.prefix,False)
        except RuntimeError:
            proc=lab.bridge.proc
            if not proc or proc.poll() is None:
                raise
            lab.bridge.err.flush()
            message=(lab.bridge.work/"stderr").read_text(errors="replace")
            if "projected permanent deck" in message:
                code="ProjectionRejected"
            elif "planned C missing" in message or "C-end step=" in message:
                code="NativeCRejected"
            else:
                raise
            failed.append(dict(status=code,requests=lab.bridge.requests,stderr=message))
            lab.replace_collector()
        else:
            assert not failed,"inconsistent rejection"
            return value
    assert failed[0]["requests"]==failed[1]["requests"] and failed[0]["status"]==failed[1]["status"]
    assert failed[0]["stderr"].split("panicked at")[-1]==failed[1]["stderr"].split("panicked at")[-1]
    return dict(seed=seed,prefix=agent.prefix,verified=False,status=code,attempts=failed,identity=lab.who)


def replay_store(a,d,r,choice):
    i=d["index"]
    if r["verified"]:
        w=r["world"]
        assert d["trace"]==sig(w["tape"])
        if d["status"] in ("Death","Victory",REFUSED):
            a.admit(i,w,d["prefix"],None,choice)
            if hasattr(a,"remember") and d["status"]=="Death":
                a.remember(w,terminal(r),i)
        else:
            a.tapes.append([])
    else:
        a.tapes.append([])
    if hasattr(a,"time"):
        a.time[d["source"]]+=d["increment"]


def summarise(r,d,a,choice,i):
    if r["verified"]:
        w=r["world"]
        d["trace"]=sig(w["tape"])
        d["guard"]=r["finish_guard"]
        d["terminal_group"]=group(w["ov_end"])
        d["actual"]=w["steps"]-r["prefix"]
        d["renewal"]=dict(Counter(t["reason"] for t in r["model_requests"] if t["step"]>=r["prefix"]))
        if d["status"] in ("Death","Victory"):
            d["observed"]=phenotype(w,d["marks"])
            if hasattr(a,"refs") and i in a.refs:
                d["lineage"]=a.refs[i]
            if d["status"]=="Victory" and hasattr(a,"refs"):
                old=a.refs.get(choice["origin"]) if choice else None
                evolve=bool(choice and choice["source"]=="evolve")
                d["lineage"]=dict(**d["observed"],depth=old["depth"]+1 if old and evolve else 0,
                    parent=choice["origin"] if choice else None,regress=False,
                    past_dip=bool(evolve and old and (old["regress"] or old["past_dip"])))
    if hasattr(a,"parents"):
        d["retained"]=a.retained
        d["live"]=len(a.parents)


def trial(lab,folder,settings,arm,seed):
    home=folder/arm/str(seed)
    cap=settings["cap"]
    if (home/"complete.json").exists():
        return pin(home/"complete.json")
    a=(Population if arm=="H" else Archive)(seed,arm,VERSION,FAMILY)
    agent=Variation if arm=="H" else Rollout
    start=lab.cpu()
    wall=time.time()
    spent=past=0
    refs=[]
    for f in sorted(home.glob("*.receipt.json")):
        rec=read(f)
        i=len(refs)
        choice=a.choose() if i else None
        pol=agent(a,choice,i)
        assert rec["index"]==i and choice==rec["selected"] and pol.cut==rec["prefix"]
        replay_store(a,rec,read(open_pin(rec["file"])),choice)
        past=rec["cpu"]
        refs.append(pin(f))
    spent=past+lab.cpu()-start
    if refs:
        put(home/("restored-"+str(time.time_ns())+".json"),dict(refs=len(refs),past=past,spent=spent))
    reason="budget"
    while spent<cap:
        check()
        if time.time()>settings["cutoff"]:
            reason="deadline"
            break
        i=len(refs)
        if a.witness or (arm=="A" and i):
            reason="solved" if a.witness else "reference"
            break
        choice=a.choose() if i else None
        if i and not choice:
            reason="exhausted"
            break
        pol=agent(a,choice,i)
        r=safe(lab,seed,arm,pol)
        raw=put(home/f"{i:05}.json.gz",r)
        if r["verified"]:
            d=rp_panel.derive(r,pol,choice,a,i,lab)
        else:
            a.tapes.append([])
            d=dict(status=r["status"],prefix=pol.cut)
        summarise(r,d,a,choice,i)
        node=a.nodes[choice["id"]] if choice else None
        cost=past+lab.cpu()-start
        source=choice["source"] if choice else "initial"
        delta=cost-(read(open_pin(refs[-1]))["cpu"] if refs else 0)
        if hasattr(a,"time"):
            a.time[source]+=delta
        d.update(index=i,seed=seed,arm=arm,selected=choice,file=raw,source=source,scale=pol.scale,
            origin=choice["origin"] if choice else None,back=[node.act,node.floor,node.kind] if node else None,
            cpu=cost,increment=delta,wall=time.time()-wall,inside=cost<=cap,timestamp=now().isoformat())
        refs.append(put(home/f"{i:05}.receipt.json",d))
        spent=cost
        if i%40==0 or d["status"]=="Victory":
            print(arm,seed,i,round(spent),d["status"],d.get("live"),flush=True)
        if d["status"]=="Victory":
            reason="solved" if d["inside"] else "overrun"
            break
        if arm=="A":
            reason="reference"
            break
        if d["status"]=="Truncated":
            reason="truncated"
            break
    return put(home/"complete.json",dict(method=arm,seed=seed,cap=cap,reason=reason,receipts=refs,
            stats=a.stats(),start=wall,end=time.time(),spent=past+lab.cpu()-start,policy=lab.who))


def worker(task):
    global WORKER
    tag,arm,seed=task
    h=JOB/"study"/tag
    config=read(h/"plan.json")
    try:
        if WORKER is None:
            WORKER=Lab2(h/"workers"/f"{os.getpid()}-{time.time_ns()}",config["identity"])
            Finalize(None,WORKER.close,exitpriority=5)
        return trial(WORKER,h,config,arm,seed)
    except Exception:
        error=traceback.format_exc()
        print(arm,seed,error[-900:],flush=True)
        put(h/"faults"/f"{arm}-{seed}-{time.time_ns()}.json",dict(task=task,error=error))
        if WORKER is not None:
            # Do not risk carrying broken protocol state to another owner.
            raise
        raise


def config(tag,n,cap,cutoff):
    pilot=tag.startswith("pilot")
    pool=[canonical(i) for i in (1813772708,1729382901)] if pilot else panel("paired-v1",n)
    if not pilot:
        unique(pool+read(JOB/"regression/schedule.json")["pool"])
    return dict(created=now().isoformat(),pool=pool,cap=cap,identity=FIX,cutoff=cutoff,stream=FAMILY,
        probes=eligible(),backend=pin(JOB/VERSION/"backend.json"),points=sorted({v for v in (144,300,480,840,1200,cap) if v<=cap}),
        source={k:sha(HERE/k) for k in ("rp_evolve.py","rp_world_run.py","rp_labs.py","rp_finish_guard.py")},
        rule="Independent owners. Only first FULL victory within cap. Truncation ends owner.",
        H="after 45 CPU, target evolution fraction .30/.53/.68; up to 144 multi-parents, sparse crossing",
        mode="pilot" if pilot else "confirmation",arms=["A","C","H"])


def run(tag,workers):
    h=JOB/"study"/tag
    settings=read(h/"plan.json")
    for f,s in settings["source"].items():
        assert sha(HERE/f)==s
    pairs=[(tag,arm,t["seed"]) for arm in ["A"] for t in settings["pool"]]
    for i,t in enumerate(settings["pool"]):
        pairs.extend((tag,arm,t["seed"]) for arm in ("CH" if i%2==0 else "HC"))
    pairs=[x for x in pairs if not (h/x[1]/str(x[2])/"complete.json").exists()]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        files=list(pool.map(worker,pairs))
    assert all(files)
    print(put(h/"done.json",dict(plan=pin(h/"plan.json"),files=[pin(h/arm/str(t["seed"])/"complete.json")
        for t in settings["pool"] for arm in settings["arms"]])))


if __name__=="__main__":
    check()
    verify_backend()
    tag=sys.argv[1]
    h=JOB/"study"/tag
    if sys.argv[2]=="freeze":
        settings=config(tag,int(sys.argv[3]),int(sys.argv[4]),END.timestamp()-int(sys.argv[5]))
        print(put(h/"plan.json",settings))
    elif tag.startswith("pilot") and not (h/"plan.json").exists():
        print(put(h/"plan.json",config(tag,2,105,END.timestamp()-1500)),flush=True)
        run(tag,int(sys.argv[2]))
    else:
        run(tag,int(sys.argv[2]))
