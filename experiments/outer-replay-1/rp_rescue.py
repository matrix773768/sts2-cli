"""Adaptive follow-up ONLY. Its costs and results never enter the preassigned comparison."""
from cradle import *
from rp_run import *
from rp_guide import semantic
from rp_marks import label
import rp_pursue as pursuit
from random import Random
from collections import defaultdict
from concurrent.futures import wait,FIRST_COMPLETED

TARGETS=("shop","smith","card","rest","event","route","boss_relic")


def code(c,k,s,offers):
    name=semantic(k,c,s,offers)
    return [c["action"],name]


def genome(w,minimum):
    events=[]
    counts=defaultdict(int)
    for row in w["rows"]:
        s=row["ov_pre"]
        k=row["ov"]["kind"]
        if s["act"]<3 or s["floor"]<minimum or k not in TARGETS:
            continue
        key=(s["floor"],k)
        idx=counts[key]
        counts[key]+=1
        menu=row["ov"]["candidates"]
        current=next(c for c in menu if c["id"]==row["action"])
        choices={c["id"]:code(c,k,s,row["offers"]) for c in menu}
        options=[i for i in choices if i!=row["action"] and not choices[i][0].startswith("ConfirmDeckSelection")]
        events.append(dict(key=(*key,idx),step=row["step"],selected=row["action"],options=options,choices=choices))
    return events


def design(w,n,minimum,stream):
    rng=Random(stream)
    events=genome(w,minimum)
    active=[x for x in events if x["options"] and x["key"][1] in ("shop","smith","card","rest")]
    assert active
    seen=set()
    rows=[]
    def emit(mutations,combo=None):
        uniq=tuple((i,v) for i,v in sorted(mutations.items())),combo
        if uniq in seen or len(rows)>=n:
            return
        seen.add(uniq)
        desired=[[x["key"],x["choices"][mutations.get(x["step"],x["selected"])]] for x in events]
        rows.append(dict(start=min(mutations),gene=desired,extra=combo))
    for x in reversed(active):
        for i in x["options"]:
            emit({x["step"]:i})
    for _ in range(n*20):
        if len(rows)>=n:
            break
        sample=rng.sample(active,rng.randint(min(2,len(active)),min(5,len(active))))
        mutation={}
        combo=None
        for x in sample:
            options=x["options"]
            if x["key"][1]=="shop":
                preferred=[j for j in options if x["choices"][j][0].startswith(("ShopBuy","Leave"))]
                options=preferred*4+options
            selection=rng.choice(options)
            mutation[x["step"]]=selection
            if x["key"][1]=="shop" and x["choices"][selection][0].startswith("ShopBuy"):
                other=[x["choices"][j][0] for j in x["options"] if j!=selection and x["choices"][j][0].startswith("ShopBuy")]
                if other and rng.random()<.65:
                    combo=(x["key"][0],x["key"][2]+1,rng.choice(other))
        emit(mutation,combo)
    return rows


class Neighbor:
    def __init__(self,w,plan):
        self.cut=plan["start"]
        self.full=w["tape"]
        self.prefix=self.full[:self.cut]
        self.oracle=False
        self.rng=Random(0)
        self.desired={tuple(k):v for k,v in plan["gene"]}
        if plan["extra"]:
            floor,i,name=plan["extra"]
            self.desired[(floor,"shop",i)]=[name,None]
        self.counters=()
        self.offset=tuple((x["ov_pre"]["floor"],x["ov"]["kind"]) for x in w["rows"] if x["step"]<self.cut)

    def __call__(self,req):
        t=req["step"]
        assert not req["preview"]
        if t<self.cut:
            return receipt(req,self.full[t],reason="prefix")
        s=req["public"]
        m=req["decision"]
        k=m["kind"]
        index=s["floor"],k
        number=self.offset.count(index)+self.counters.count(index)
        self.counters+=index,
        want=self.desired.get((*index,number))
        choices=m["candidates"]
        if want:
            for c in choices:
                if code(c,k,s,req["offers"])==want:
                    return receipt(req,c["id"],reason="matched")
            if want[1]:
                for c in choices:
                    if code(c,k,s,req["offers"])[1]==want[1]:
                        return receipt(req,c["id"],reason="rebound")
        if k=="shop":
            end=next((c for c in choices if c["action"]=="LeaveShop"),None)
            if end:
                return receipt(req,end["id"],reason="leave")
        return receipt(req,m["base"],reason="unavailable" if want else "reference")


def child(src,seed,args):
    pursuit.HOT=JOB/src
    pursuit.SEED=seed
    pursuit.Draft=Neighbor
    return pursuit.work(args)


def run(tag,src,n,workers,minimum,minutes):
    check()
    verify_backend()
    h=JOB/"pursuit"/tag
    h.mkdir(exist_ok=False,parents=True)
    r=read(JOB/src)
    marks=label(r)
    assert marks and r["status"]=="Death"
    seed=r["seed"]
    plans=design(r["world"],n,minimum,seed+613)
    until=min(END.timestamp()-780,time.time()+minutes*60)
    launch=put(h/"plan.json",dict(anchor=pin(JOB/src),plans=plans,workers=workers,stop=until,
        selection="post hoc",minimum=minimum,code=sha(HERE/"rp_rescue.py"),backend=pin(JOB/VERSION/"backend.json")))
    results=[]
    hit=False
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending=set()
        count=0
        while pending or (count<len(plans) and time.time()<until and not hit):
            while not hit and len(pending)<workers and count<len(plans) and time.time()<until:
                check()
                pending.add(pool.submit(child,src,seed,(tag,count,plans[count],until)))
                count+=1
            if not pending:
                break
            done,pending=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                ref=f.result()
                if ref:
                    results.append(ref)
                    if read(open_pin(ref))["status"]=="Victory":
                        hit=True
    print(put(h/"complete.json",dict(plan=launch,results=results)))


if __name__=="__main__":
    run(*sys.argv[1:3],*map(int,sys.argv[3:]))
