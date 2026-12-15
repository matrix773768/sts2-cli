"""Post-hoc search from a FULL-certified historical near-win. Never a fresh-world trial."""
from cradle import *
from rp_run import *
from rp_probe import fixed
from rp_marks import label
from rp_lab import receipt
from random import Random
from itertools import product

HOT=JOB/"assay/test2/1692417282-root.json.gz"
OLD=(2,3,0,1,2,4,10)
SEED=1692417282
LIVE=None


def proposals():
    # Real Orrery draft, last shop, then rest (-1) or a particular upgrade.
    # Change one or several menus. Keep opportunities at every component.
    smith=[-1,26,24,8,25,6,7,16,13,22,9]+list(range(27))
    for s in smith:
        yield (*OLD[:6],s)
    for t in [0,1,2,3,4]:
        for new in range(4):
            if new==OLD[t]:
                continue
            for s in (10,-1,26,8):
                p=list(OLD)
                p[t]=new
                p[-1]=s
                yield tuple(p)
    for item in [5,6,7,0,1,2,3,8]:
        for s in (10,-1,8,24,19,0):
            yield (*OLD[:5],item,s)
    rng=Random(9102958)
    # Multi-step alternatives. Absolute smith menu indices are rebound to the
    # contemporaneous legal menu. Unavailable indices are not forced.
    while True:
        cards=[rng.randrange(4) if rng.random()<.52 else v for v in OLD[:5]]
        yield (*cards,rng.choice([4]*6+[0,1,2,3,5,6,7,8]),rng.choice([-1,10,8,16,25,26,rng.randrange(25)]))


class Draft:
    def __init__(self,original,plan):
        self.rng=Random(0)
        self.oracle=False
        self.plan=plan
        self.steps=[582,584,586,588,590,591,594,595]
        self.cut=min(t for t,i,j in zip(self.steps,plan,OLD) if i!=j)
        self.prefix=original["tape"][:self.cut]
        self.full=original["tape"]

    def __call__(self,req):
        t=req["step"]
        kind=req["decision"]["kind"]
        ids=[c["id"] for c in req["decision"]["candidates"]]
        assert not req["preview"]
        if t<self.cut:
            return receipt(req,self.full[t],reason="prefix")
        p=self.plan
        if t in self.steps[:5] and kind=="card":
            action=p[self.steps.index(t)]
        elif t==591 and kind=="shop":
            action=p[5]
        elif kind=="rest":
            action=int(p[6]>=0)
        elif kind=="smith":
            action=p[6]
        elif kind=="shop":
            action=next((c["id"] for c in req["decision"]["candidates"] if c["action"]=="LeaveShop"),-1)
        else:
            action=req["decision"]["base"]
        if action not in ids:
            return receipt(req,req["decision"]["base"],reason="unavailable",intended=action)
        return receipt(req,action,reason="growth")


def stop():
    if LIVE is not None:
        LIVE[0].close()


def work(args):
    global LIVE
    tag,seq,plan,until=args
    h=JOB/"pursuit"/tag
    if time.time()>=until or (h/"halt.json").exists():
        return
    if LIVE is None:
        LIVE=ReplayLab(VERSION,h/"runtime"/str(os.getpid())),read(HOT)["world"]
        Finalize(None,stop,exitpriority=100)
    lab,original=LIVE
    start=lab.cpu()
    policy=Draft(original,plan)
    try:
        r=protected_play(lab,SEED,"H",policy)
        data=put(h/f"{seq:05}.json.gz",r)
        row=dict(trial=seq,plan=plan,ref=data,status=r["status"],cut=policy.cut)
        if r["verified"]:
            w=r["world"]
            marks=label(r)
            row.update(marks=marks,trace=sig(w["tape"]),floor=w["ov_end"]["floor"],
                fallback=sum(x.get("reason")=="unavailable" for x in r["model_requests"]),
                stats=outcome(r))
        row.update(cpu=lab.cpu()-start,time=now().isoformat())
        if r["status"]=="Victory":
            put(h/f"win-{seq}.json",row)
        f=put(h/f"{seq:05}.receipt.json",row)
        print(seq,r["status"],[round(d["z"],4) for d in row.get("marks",[])],round(row["cpu"],2),flush=True)
        return f
    except Exception:
        save(h/f"fault-{seq}.json",dict(error=traceback.format_exc(),plan=plan))
        raise


def run(tag,n,workers):
    from concurrent.futures import wait,FIRST_COMPLETED
    check()
    verify_backend()
    h=JOB/"pursuit"/tag
    h.mkdir(exist_ok=False,parents=True)
    anchor=read(HOT)
    assert anchor["verified"] and anchor["seed"]==SEED and anchor["prefix"]==0
    assert label(anchor)[-1]["z"]>.93
    plans=[]
    seen={OLD}
    for plan in proposals():
        if plan in seen:
            continue
        seen.add(plan)
        plans.append(plan)
        if len(plans)==n:
            break
    until=min(END.timestamp()-1500,time.time()+900)
    launch=put(h/"plan.json",dict(anchor=pin(HOT),plans=plans,workers=workers,stop=until,
        code=sha(HERE/"rp_pursue.py"),backend=pin(JOB/VERSION/"backend.json")))
    results=[]
    hit=False
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending=set()
        count=0
        while pending or (count<n and time.time()<until and not hit):
            while not hit and len(pending)<workers and count<n and time.time()<until:
                check()
                pending.add(pool.submit(work,(tag,count,plans[count],until)))
                count+=1
            if not pending:
                break
            done,pending=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                ref=f.result()
                if not ref:
                    continue
                results.append(ref)
                if read(open_pin(ref))["status"]=="Victory":
                    hit=True
    print(put(h/"complete.json",dict(plan=launch,results=results)))


if __name__=="__main__":
    run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
