"""Additional matched comparison on all real winners, the root and a runner-up."""
from rp_family import *

TAG="contrast"


def prepare():
    source=read(PLACE/"selected.json")
    items=source["rows"]
    failed=[t for t in items if t["key"]!="v00" and "wins" in t and t["status"]=="Death" and t["wins"]>0]
    extra=max(failed,key=lambda t:(t["wins"],t["stable"],t["marks"][-1]["z"])) if failed else None
    spec=[]
    for t in items:
        if t["key"]==source["chosen"] or not (t["key"]=="v00" or t["status"]=="Victory" or t==extra):
            continue
        r=old_record(t["ref"])
        q=point(r["world"])
        spec.append(dict(key=t["key"],seed=t["seed"],ref=t["ref"],id=STOCK,state=sig(q["ov_pre"]),cut=q["step"]))
    print(locked(TAG,spec,[("family-screen",16),("family-verify",48)]),flush=True)


def extra_shuffles(task):
    t,block=task
    lab=rp_shuffle.worker()
    root=JOB/"credit"/TAG/t["key"]
    raw=old_record(t["ref"])
    links=[]
    if block==0 and not (root/"control/0.json").exists():
        rp_shuffle.draw(t,raw,SOURCE,0,root/"control",control=True)
    for i in range(block,block+4):
        path=root/f"{i}.json"
        if not path.exists():
            rp_shuffle.draw(t,raw,SOURCE,i,root)
        links.append(pin(path))
    print("contrast shuffle",t["key"],block+4,flush=True)
    return links


def extend(n):
    home=JOB/"credit"/TAG
    plan=JOB/"chain"/TAG/"plan.json"
    if not plan.exists():
        prepare()
    settings=read(plan)["settings"]
    if not (home/"plan.json").exists():
        print(put(home/"plan.json",dict(code=sha(HERE/"rp_supplement.py"),settings=settings,n=24,
            source=pin(PLACE/"selected.json"),fold=SOURCE,identity=STOCK)),flush=True)
    if not (home/"complete.json").exists():
        with ProcessPoolExecutor(max_workers=n) as pool:
            links=sum(pool.map(extra_shuffles,[(t,i) for i in range(0,24,4) for t in settings]),[])
        print(put(home/"complete.json",dict(rows=links,plan=pin(home/"plan.json"))),flush=True)
    if not (JOB/"chain"/TAG/"complete.json").exists():
        run(TAG,n)


if __name__=="__main__":
    check()
    verify_backend()
    while not (PLACE/"selected.json").exists():
        check()
        if now()>END-timedelta(minutes=21):
            raise RuntimeError("nomination not available")
        time.sleep(20)
    extend(int(sys.argv[1]))
