"""Prospective namespaces. Paired model deployment is inaccessible unless the fixed archive passes."""
from domain5 import *
from rp_forward5 import run_one,close_tag,FIX,tests
from rp_grow4 import partitions,canonical
from rp_pool5 import put5
from rp_batch5 import collect
from rp_tables5 import RESULTS
from rp_pick5 import RULE,PHASES

FUTURE=JOB/"design/new-worlds.json.gz"
GATE=RESULTS/"selection/gate.json"
LOCKED=JOB/"future/assigned.json.gz"


def design():
    gate(100000000)
    v=read(RULE)
    prior=sum(partitions().values(),[])+read(OLD/"roster.json")["pool"]
    prior+=read(SECOND/"regression/schedule.json")["pool"]+read(SECOND/"study/paired/plan.json")["pool"]
    prior+=old("main/study.json",THREE)["plan"]["pool"]+old("main/study.json",FOUR)["plan"]["pool"]
    domain={"online":(2050000000,8),"supplement":(2060000000,16)}
    all_rows=list(prior)
    pools={}
    for tag,(base,n) in domain.items():
        group=[canonical(base+int(sig([tag,"rp5-v1",HEAD,i]),16)%9000000) for i in range(n)]
        all_rows.extend(group)
        pools[tag]=group
    assert all(canonical(x["seed"])==x for x in all_rows)
    for key in ("seed","canon","master","low32"):
        assert len({x[key] for x in all_rows})==len(all_rows)
    assert set(v["seeds"])<={t["seed"] for t in prior}
    settings=dict(online=dict(passes=True,arms=["H","M"],sizes=[8,4],readouts=["H","M"]),
            supplement=dict(passes=False,arms=["H"],sizes=[16,12,8,4],readouts=["H","resource","joint"]))
    print("disjoint",len(prior),len(all_rows),flush=True)
    print(put5(FUTURE,dict(t=now().isoformat(),gate=v["gate"],rules=pin(RULE),settings=settings,domains=pools,
           prior=prior,cap=1680,folds=PHASES,labels="qualify, screen and confirm each use a new common key domain",
           joint="0.90 z12 + 0.10 p12",sd="original RP4 estimator",online="RP4 opportunity rule + blind",
           supplement="empty H only, no online advice. Separate frozen within-archive diagnostic only")))


def assign(tag,n,workers,expected_cpu,reserved_bytes):
    gate(reserved_bytes)
    tests()
    verify_backend()
    assert now()<=START+timedelta(hours=7,minutes=20)
    reg=read(FUTURE)
    setting=reg["settings"][tag]
    result=read(GATE)
    assert result["passes"]==all(result["decision"].values())==setting["passes"]
    if tag=="online":
        assert result["passes"] and n in [8,4]
    else:
        assert tag=="supplement" and not result["passes"] and setting["arms"]==["H"]
    assert n in setting["sizes"] and reg["rules"]==pin(RULE)
    assert not (JOB/"study"/tag).exists() and not LOCKED.exists()
    cfg=read(JOB/"learn/complete.json.gz")
    weights=cfg["models"][-1]
    full=read(open_pin(weights))
    assert full["held"] is None and set(full["donors"])==set(read(RULE)["seeds"])
    previous=old("learning/folds.json",FOUR)["None"]["weights"]
    open_pin(previous)
    pool=reg["domains"][tag][:n]
    arms=setting["arms"]
    items=[dict(seed=s["seed"],arm=arm) for j,s in enumerate(pool) for arm in (arms if j%2==0 else arms[::-1])]
    r=reg["cap"]*len(items)
    nmax=104*n*len(setting["readouts"])
    assert reserved_bytes>=10**9 and expected_cpu>=r+nmax*3.5
    rate=min(workers*.52,5.8)
    remaining=(CUTOFF-now()).total_seconds()
    assert 4<=workers<=12 and expected_cpu/rate+1200<remaining
    plan=dict(tag=tag,assign=items,cap=reg["cap"],identity=FIX,points=[420,840,1680],stream=f"rp5-{tag}-proposal",
        pool=pool,details={},weights=weights,previous=previous,enabled=tag=="online",
        backend=pin(JOB/VERSION/"backend.json"),cutoff=CUTOFF.timestamp(),registry=pin(FUTURE),
        decision=sha(GATE),approved=result["passes"],workers=workers,channels=setting["readouts"],
        cost=dict(search=r,chains_upper=nmax,expected_cpu=expected_cpu,bytes=reserved_bytes,rate=rate,
              remaining=remaining,thin=n<setting["sizes"][0]),at=now().isoformat(),
        files={k:sha(HERE/k) for k in ("rp_expand5.py","rp_forward5.py","rp_folds5.py","rp_pick5.py","rp_net5.py")})
    print(put5(LOCKED,dict(plan=put5(JOB/"study"/tag/"plan.json",plan),name=tag)),flush=True)


def assignment():
    done=read(LOCKED)
    plan=read(open_pin(done["plan"]))
    assert sha(GATE)==plan["decision"] and plan["approved"]==read(GATE)["passes"]
    assert plan["approved"]==(plan["tag"]=="online")==plan["enabled"]
    if not plan["approved"]:
        assert all(t["arm"]=="H" for t in plan["assign"])
    return plan


def start(task):
    # Injection is scoped to the new-model process. Retain the frozen RP4
    # disagreement channel, including the same coin and draw penalty.
    if task[1]!="M":
        return run_one(task)
    from rp_vector4 import Estimator
    import rp_net5
    spec=assignment()
    assert spec["enabled"]
    original=rp_net5.Joint
    class Advice(original):
        def __init__(self,weights):
            super().__init__(weights)
            self.reference=Estimator(read(open_pin(spec["previous"])))
        def score(self,t):
            y=super().score(t)
            y["sd"]=self.reference.score(t)["sd"]
            return y
    rp_net5.Joint=Advice
    try:
        return run_one(task)
    finally:
        rp_net5.Joint=original


def run():
    gate(1500000000)
    verify_backend()
    detail=assignment()
    tag=detail["tag"]
    for k,h in detail["files"].items():
        assert h==sha(HERE/k)
    tasks=[(tag,t["arm"],t["seed"]) for t in detail["assign"]]
    assert len(set(tasks))==len(tasks)
    collect(start,tasks,detail["workers"],tag,new_search=True)
    print(put5(JOB/"future/complete.json.gz",dict(assign=pin(LOCKED),**close_tag(tag))))


if __name__=="__main__":
    if sys.argv[1]=="design":
        design()
    elif sys.argv[1]=="assign":
        assign(sys.argv[2],*map(int,sys.argv[3:]))
    elif sys.argv[1]=="run":
        run()
    else:
        raise ValueError("invalid stage")
