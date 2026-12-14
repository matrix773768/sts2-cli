"""Exploratory comparison with a scalar margin matched on development recommendations."""
from concurrent.futures import ThreadPoolExecutor
from os1_effects import *
from os1_audit import load
from os1_policy import act,cards,prefer

DIR=JOB/"control"
SOURCE=JOB/"control.json"
LOCK=JOB/"locksheets/control.json"
ARMS=("all","table")
BEGIN=3255000000


def protocol():
    active()
    note=read(SOURCE)
    assert note["note"]==sha256((HERE/"ablation.md").read_bytes()).hexdigest()
    return read(open_pin(note["primary"]))


def base():
    d=protocol()
    return read(open_pin(d["model"]))["rule"]


def calibrate():
    p=base()
    assert p["cost"]==.006 and p["recommended_only"] and p["adapter"]=="feedback"
    # Feed the exact same recommendations. For the stripped rule, the
    # decision to switch is a threshold test against the best alternative.
    contexts=[]
    target=[]
    for seed in range(3250100000,3250100768):
        if seed%64==0:
            active()
        w,_,_=load("dev-raw",seed)
        n=0
        options=[]
        for m in w["menus"]:
            cs=cards(m)
            if not cs:
                continue
            ids,opts=cs
            b=m["decision"]["base"]
            j=ids.index(b)
            proposals={ids.index(prefer(m,v,cs)) for v in p["recommended_only"].values()}
            a=m["public"]["act"]-1
            score=[p["mix"]*(p["values"].get(k,[0.,0.])[a]+.004*lv) for k,lv in opts]
            options.append([score[j],max(score[k] for k in proposals)])
            n+=int(act(m,p)[0]!=b)
        contexts.append(options)
        target.append(n)
    goals=[sum(v>0 for v in target),sum(target)]
    grid=[]
    for i in range(501):
        cost=i/10000
        result=[sum(v>u+cost for u,v in row) for row in contexts]
        grid.append([i,sum(k>0 for k in result),sum(result)])
    def order(r):
        i,changed,total=r
        return abs(changed-goals[0]),abs(total-goals[1]),abs(i-60),i
    best=min(grid,key=order)
    policy=dict(p,coef={},cost=best[0]/10000)
    # Re-run actual chooser, including floating-point ties, on all 768 references.
    checked=[]
    for seed in range(3250100000,3250100768):
        if seed%64==0:
            active()
        w,_,_=load("dev-raw",seed)
        checked.append(sum(act(m,policy)[0]!=m["decision"]["base"] for m in w["menus"]))
    assert [sum(x>0 for x in checked),sum(checked)]==best[1:]
    fixed(DIR/"table.json",policy)
    fixed(DIR/"calibration.json",dict(plan=pin(SOURCE),source=pin(JOB/"models/main-all.json"),grid=grid,
        goal=goals,reference=[3250100000,len(contexts)],best=best,policy=pin(DIR/"table.json"),
        exact=sum((a>0)==(b>0) for a,b in zip(target,checked))))
    print(goals,best,flush=True)


def freeze():
    assert (JOB/"comparisons/end.json").exists()
    verify_backend()
    p=base()
    q=read(open_pin(read(DIR/"calibration.json")["policy"]))
    assert dict(q,coef=p["coef"],cost=p["cost"])==p
    if LOCK.exists():
        return read(LOCK)
    seconds=left()
    n=min(2048,max(0,int((seconds-1120)*2.55/2/256)*256))
    if n<1024:
        n=0
    plans={}
    if n:
        for f in JOB.glob("panels/*/plan.json"):
            first,count=read(f)["assigned"]
            assert BEGIN+n<=first or BEGIN>=first+count
        for arm,policy in zip(ARMS,[p,q],strict=True):
            tag="control-"+arm
            plan(tag,BEGIN,n,policy)
            plans[arm]=pin(home(tag)/"plan.json")
    doc=dict(time=now().isoformat(),seconds=seconds,seeds=[BEGIN,n],plans=plans,
       goal="clear2(all)-clear2(table)",calibration=pin(DIR/"calibration.json"),protocol=pin(SOURCE),
       code=sha256(Path(__file__).read_bytes()).hexdigest())
    fixed(LOCK,doc)
    print("control",seconds,n,flush=True)
    return doc


def compare():
    protocol()
    start,n=read(LOCK)["seeds"]
    panels=[rows("control-"+k) for k in ARMS]
    ids=list(range(start,start+n))
    assert all(sorted(d)==ids for d in panels)
    xs,ys=([d[i] for i in ids] for d in panels)
    flags=[]
    for i,(x,y) in enumerate(zip(xs,ys,strict=True)):
        if i%128==0:
            active()
        if not (x["ok"] and y["ok"]):
            flags.append(None)
        elif x["tape"]==y["tape"]:
            assert x["win"]==y["win"] and x["first"]==y["first"]
            flags.append(False)
        else:
            w,v=(load("control-"+k,start+i)[0] for k in ARMS)
            t=next(t for t,(a,b) in enumerate(zip(w["tape"],v["tape"])) if a!=b)
            r,s=(next(m for m in u["menus"] if m["step"]==t) for u in (w,v))
            assert r==s and cards(r) is not None and r["decision"]["kind"]=="card"
            flags.append(True)
    pair=paired(xs,ys)
    table=dict(labels=ARMS,seeds=ids,fork=flags,
        clear2=[[bit(z) if z["ok"] else -1 for z in row] for row in zip(xs,ys)],
        act1=[[bit(z,"act1") for z in row] for row in zip(xs,ys)],
        reach=[[bit(z,"reach") for z in row] for row in zip(xs,ys)])
    f=JOB/"comparisons/control-pairs.json.gz"
    fixed(f,table)
    fixed(JOB/"comparisons/control.json",dict(freeze=pin(LOCK),pairs=pin(f),primary=pair,
        fork=flags.count(True),equal=flags.count(False),summary=dict(all=details(xs),table=details(ys))))
    print(pair,flush=True)


def execute():
    doc=freeze()
    if not doc["seeds"][1]:
        return
    with ThreadPoolExecutor(1) as service:
        reads=[]
        for k in ARMS:
            name="control-"+k
            assert doc["plans"][k]==pin(home(name)/"plan.json")
            assert doc["code"]==sha256(Path(__file__).read_bytes()).hexdigest()
            run(name)
            reads.append(service.submit(subprocess.run,[sys.executable,"-u",str(HERE/"os1_env.py"),
                "os1_audit",name],check=True))
        for f in reads:
            f.result()
    job("os1_control",["compare"],"control-compare")


if __name__=="__main__":
    {"calibrate":calibrate,"execute":execute,"compare":compare}[sys.argv[1]]()
