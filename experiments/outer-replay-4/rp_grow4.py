"""Constrained H growth or an empty paired archive with a weak V proposal channel."""
from domain4 import *
from rp_cycle3 import (Population,Variation,derive,Lab2,safe,FIX,pin,put,canonical,partitions,
                       ProcessPoolExecutor,Finalize,traceback)
from rp_vector4 import Estimator
from rp_select3 import PASSES
import random
from math import sqrt

WORKER=None
LOCAL=("rp_grow4.py","rp_vector4.py","domain4.py","rp_finish4.py")
OLD_CODE=("rp_select3.py","rp_cycle3.py","rp_robust3.py","rp_features3.py","rp_assess3.py")


class Constrained(Population):
    def admit(self,index,w,cut,profile,selected):
        q=self.anchor
        s=q["step"]
        assert w["tape"][:s+1]==q["prefix"]+[q["actions"][self.arm]]
        row=next(t for t in w["rows"] if t["step"]==s)
        assert sig([row["rp_rng"],row["ov_pre"],row["offers"],row["menu"],row["mask"]])==q["state"]
        receipt=super().admit(index,w,cut if index else 0,profile,selected)
        if index==0:
            for n in self.nodes.values():
                if n.step<=s:
                    n.refused.update(n.free())
        else:
            assert cut>s
        return receipt


def advise(a,masked,i,book,prior,cfg):
    shadow=dict(masked=masked,changed=False,alternatives=[],channel="protected")
    if not masked or masked["source"]!="evolve" or masked["origin"] not in book:
        return masked,shadow,prior
    old=masked["origin"]
    act=a.nodes[masked["id"]].act
    nodes={}
    for k,p in a.parents.items():
        if k not in book:
            continue
        live=[a.nodes[u] for u in p["nodes"] if a.nodes[u].act==act and a.nodes[u].free()]
        if live:
            nodes[k]=live
    assert old in nodes
    if len(nodes)<2:
        return masked,shadow,prior
    rng=random.Random(int(sig(["rp4-adv",a.seed,i]),16))
    gate=rng.random()
    channel="sd" if .12<=gate<.15 else "z1"
    scores=[]
    for k in nodes:
        draws=a.draws[k]-int(k==old)
        score=book[k][channel]-(.008 if channel=="sd" else .035)*sqrt(draws)
        scores.append([k,score,draws])
    pick=max(scores,key=lambda x:x[1])[0]
    live=nodes[pick]
    weights=[(2. if n.kind in ("card","shop","smith") else 1.)/(1+n.attempts)**.6 for n in live]
    n=rng.choices(live,weights)[0]
    use=cfg["enabled"] and prior>=5 and gate<.15
    change=use and old!=pick and masked["id"]!=n.path
    shadow.update(changed=change,channel=channel,draw=gate,proposed=pick,step=n.step,proposal=n.path,
        enabled=use,alternatives=scores,prior=prior,act=act)
    if change:
        a.draws[old]-=1
        a.draws[pick]+=1
        masked=dict(masked,id=n.path,origin=pick,step=n.step,remaining=n.free(),channel="model-"+channel,
            attempts=n.attempts,eligible=len(live),conditional_weight=weights[live.index(n)]/sum(weights),
            donor=None if masked["donor"]==pick else masked["donor"])
        a.selected=masked
    return masked,shadow,prior+1


def trial(lab,h,tag,arm,seed):
    home=h/arm/str(seed)
    assert not list(home.glob("*.receipt.json"))
    wall=time.time()
    begin=lab.cpu()
    cpu=lambda:lab.cpu()-begin
    cfg=read(h/"plan.json")
    cap=cfg["cap"]
    anchor=cfg["details"].get("anchors",{}).get(str(seed))
    a=(Constrained if anchor else Population)(seed,arm,VERSION,cfg["stream"])
    if anchor:
        a.anchor=anchor
    model=None
    book={}
    prior=0
    last=0
    advice_time=0
    if arm=="M":
        model=Estimator(read(open_pin(cfg["weights"])))
        advice_time=cpu()
    reason="budget"
    refs=[]
    while cpu()<cap:
        check()
        if time.time()>cfg["cutoff"]:
            reason="deadline"
            break
        i=len(refs)
        sel=a.choose() if i else None
        if i and not sel:
            reason="exhausted"
            break
        opinion=None
        if model:
            t=time.process_time()
            sel,opinion,prior=advise(a,sel,i,book,prior,cfg)
            advice_time+=time.process_time()-t
        pol=Variation(a,sel,i)
        if anchor and not i:
            pol.cut=anchor["step"]+1
            pol.prefix=anchor["prefix"]+[anchor["actions"][arm]]
        r=safe(lab,seed,arm,pol)
        raw=put(home/f"{i:05}.{time.time_ns()}.json.gz",r)
        d=derive(a,r,pol,sel,i,lab,raw)
        if model and d.get("marks") and d["status"] in ("Death","Victory"):
            t=time.process_time()
            book[i]=model.score(d)
            advice_time+=time.process_time()-t
        cost=cpu()
        d.update(cpu=cost,end=cost,increment=cost-last,tree=cost-last,inside=cost<=cap,
            timestamp=now().isoformat(),wall=time.time()-wall,advice=opinion,score=book.get(i),assay=None)
        a.time[d["source"]]+=d["tree"]
        last=cost
        refs.append(put(home/f"{i:05}.receipt.json",d))
        if i%60==0 or d["status"]=="Victory":
            print(tag,arm,seed,i,round(cost),d["status"],prior,flush=True)
        if d["status"]=="Truncated":
            reason="truncated"
            break
    return put(home/"complete.json",dict(method=arm,seed=seed,cap=cap,reason=reason,receipts=refs,
        stats=dict(a.stats(),proposal_cpu=advice_time,opportunities=prior),start=wall,end=time.time(),
        spent=cpu(),policy=lab.who))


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
        print(task,err[-950:],flush=True)
        put(h/"faults"/f"{arm}-{seed}-{time.time_ns()}.json",dict(task=task,error=err))
        raise


def fresh(n):
    prior=sum(partitions().values(),[])+read(OLD/"roster.json")["pool"]
    prior+=read(SECOND/"regression/schedule.json")["pool"]+read(SECOND/"study/paired/plan.json")["pool"]
    prior+=old("main/study.json")["plan"]["pool"]
    pool=[canonical(2040000000+int(sig(["rp4-v1",HEAD,i]),16)%9000000) for i in range(n)]
    for key in ("seed","canon","master","low32"):
        assert len({x[key] for x in prior+pool})==len(prior)+n
    return pool


def freeze(tag,cap,n):
    data=read(JOB/"models/result.json.gz")
    m=data["report"]["scores"]
    enabled=all(m["full"]["rank"]>m[k]["rank"] and m["full"]["top"]>m[k]["top"] and
                m["full"]["mae"]<m[k]["mae"] for k in ("small","ridge"))
    other={}
    if tag=="main":
        pool=fresh(n)
        arms="HM"
        other.update(passes=PASSES,primary=["world_delivered_screen1_confirm5","world_mean_p12"],
            zero="none reached",interval="world paired resampling",proposal="V only 5 shadow then 12% quality 3% sd on reached evolve, never prune")
    else:
        assert tag=="branch"
        entries=read(JOB/"branches.json.gz")["entries"]
        pool=[canonical(int(s)) for s in entries]
        arms="XY"
        other.update(anchors=entries,passes=[["discover",4,3],["refresh",24,1]],
            base="same immutable parent refreshed separately on all 24 keys",
            primary="all allocated, select by discovery only, unreachable zero delivery, exhaustion reported",
            jump="z1 increase >=0.20",study="independent of V tuning, shadow only")
    order=[arms[::1 if i%2==0 else -1] for i in range(len(pool))]
    jobs=[dict(seed=t["seed"],arm=k) for arm,t in zip(order,pool) for k in arm]
    return put(JOB/"study"/tag/"plan.json",dict(time=now().isoformat(),tag=tag,pool=pool,arms=order,
        cap=cap,stream="rp4-"+tag,assign=jobs,identity=FIX,enabled=enabled,details=other,
        points=sorted({x for x in [96,300,480,840,1200,1440,cap] if x<=cap}),
        cutoff=END.timestamp()-865,stop="first paid receipt above cap excluded, no stop for victory, tech missing",
        dev=pin(JOB/"models/result.json.gz"),weights=pin(JOB/"models/fold-None.json.gz"),
        backend=pin(JOB/VERSION/"backend.json"),pilot=pin(JOB/"pilot/passed.json"),
        source={k:sha(HERE/k) for k in LOCAL},old_code={k:sha(THREE/k) for k in OLD_CODE}))


def run(tag,count,cap,n):
    h=JOB/"study"/tag
    if not (h/"plan.json").exists():
        print(freeze(tag,cap,n),flush=True)
    cfg=read(h/"plan.json")
    assert cfg["cap"]==cap and cfg["source"]=={k:sha(HERE/k) for k in LOCAL}
    assert cfg["old_code"]=={k:sha(THREE/k) for k in OLD_CODE}
    jobs=[(tag,t["arm"],t["seed"]) for t in cfg["assign"]]
    done=lambda t:h/t[1]/str(t[2])/"complete.json"
    with ProcessPoolExecutor(max_workers=count) as pool:
        list(pool.map(worker,[t for t in jobs if not done(t).exists()]))
    print(put(h/"done.json",dict(plan=pin(h/"plan.json"),files=[pin(done(t)) for t in jobs])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(sys.argv[1],*map(int,sys.argv[2:]))
