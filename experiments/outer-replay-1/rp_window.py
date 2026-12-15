"""Reserve different late routes as well as card/upgrade mutations."""
from cradle import *
from rp_run import *
import rp_rescue
import rp_pursue
from random import Random
from concurrent.futures import wait,FIRST_COMPLETED
from rp_marks import label
from itertools import product


def variants(w,n,minimum,seed):
    rng=Random(seed+731)
    rows=rp_rescue.genome(w,minimum)
    active=[r for r in rows if r["options"]]
    seen=set()
    records=[]
    def emit(selected):
        key=tuple(sorted(selected.items()))
        if not key or key in seen or len(records)>=n:
            return
        seen.add(key)
        gene=[[x["key"],x["choices"][selected.get(x["step"],x["selected"])]] for x in rows]
        records.append(dict(start=min(selected),gene=gene,extra=None))
    for x in reversed(active):
        for alt in x["options"]:
            emit({x["step"]:alt})
    late=active[-5:]
    options=[[x["selected"]]+x["options"] for x in late]
    if __import__("math").prod(map(len,options))<500:
        for group in product(*options):
            emit({x["step"]:v for x,v in zip(late,group) if x["selected"]!=v})
    for _ in range(20*n):
        if len(records)>=n:
            break
        group=rng.sample(active,rng.randint(1,min(5,len(active))))
        emit({x["step"]:rng.choice(x["options"]) for x in group})
    return records


def explore(tag,src,n,workers,minimum,minutes):
    check()
    verify_backend()
    h=JOB/"pursuit"/tag
    h.mkdir(exist_ok=False,parents=True)
    r=read(JOB/src)
    assert len(label(r)) and r["status"]=="Death"
    seed=r["seed"]
    plans=variants(r["world"],n,minimum,seed)
    until=min(END.timestamp()-900,time.time()+minutes*60)
    launch=put(h/"plan.json",dict(anchor=pin(JOB/src),plans=plans,workers=workers,stop=until,
        selection="post hoc route",minimum=minimum,code=sha(HERE/"rp_window.py"),backend=pin(JOB/VERSION/"backend.json")))
    results=[]
    hit=False
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending=set()
        count=0
        while pending or (count<len(plans) and time.time()<until and not hit):
            while not hit and len(pending)<workers and count<len(plans) and time.time()<until:
                check()
                pending.add(pool.submit(rp_rescue.child,src,seed,(tag,count,plans[count],until)))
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
    explore(*sys.argv[1:3],*map(int,sys.argv[3:]))
