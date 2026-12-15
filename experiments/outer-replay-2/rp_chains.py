"""Lock candidate pairs, folds and identities before reading panel results."""
from rp_chain import *
from itertools import product

BANK=None


def start():
    global BANK
    if BANK is None:
        BANK=Lab2(JOB/"chain/workers"/f"{os.getpid()}-{time.time_ns()}",chain=True)
        Finalize(None,BANK.close,exitpriority=5)
    return BANK


def validate(tag):
    h=JOB/"chain"/tag
    ref=freeze_roots()["second"]["positive"]
    lab=start()
    rows=[]
    for k in [0,1,0]:
        a=execute(lab,ref,STOCK,tag,k,h/str(len(rows)),policy_key=43121212)
        rows.append(a)
    w,x,y=[old_record(t["ref"])["world"] for t in rows]
    assert trace_state(w)==trace_state(y) and w["tape"]!=x["tape"]
    assert point(w)["rp_rng"]==point(x)["rp_rng"]
    # Same parent, actor and first public move. Demand a different native action or board.
    assert all(point(w)[k]==point(x)[k] for k in ("action","menu","mask","ov_pre"))
    assert w["rr_entries"][0][0:3]==x["rr_entries"][0][0:3]
    first=[next(f for f in world["settled"] if f["boss"]==3) for world in (w,x)]
    assert first[0]["cs"]!=first[1]["cs"] or first[0]["actions"]!=first[1]["actions"]
    for label in ("hash","ov_end","steps"):
        assert w[label]==y[label]
    print(put(h/"passed.json",dict(rows=rows,entry=point(w)["step"],different=True,
           digest=[sig(f) for f in first])))


def freeze(tag):
    h=JOB/"chain"/tag
    roots=freeze_roots()
    settings=[]
    for name,x in sorted(roots.items()):
        for role in ("positive","neighbor"):
            ref=x[role]
            r=old_record(ref)
            assert r["seed"]==x["seed"] and r["verified"]
            assert r["status"]==("Victory" if role=="positive" else "Death")
            q=point(r["world"])
            settings.append(dict(key=name+"-"+role,ref=ref,seed=x["seed"],id=STOCK,cut=q["step"],state=sig(q["ov_pre"])))
    return locked(tag,settings,[("screen-old",16),("confirm-old",48)])


def locked(tag,settings,folds):
    h=JOB/"chain"/tag
    keys={}
    for spec in settings:
        for fold,n in folds:
            for i in range(n):
                address=(fold,spec["seed"],i)
                keys[address]=stream(*address)
    assert len({v[0] for v in keys.values()})==len(keys)
    assert len({v[1] for v in keys.values()})==len(keys)
    return put(h/"plan.json",dict(time=now().isoformat(),settings=settings,folds=folds,draws=len(keys),
        approval=pin(JOB/"chain/p2/passed.json"),engine_check=pin(JOB/"chain/isolation/passed.json"),
        endpoint="full Victory; all conditions in denominator. No loss label for unreachable fourth boss.",
        rule="only 16+48 panels: >=1/16 screen AND >=5/48 confirmation. Others descriptive only.",
        source={k:sha(HERE/k) for k in ("rp_labs.py","rp_chain.py","rp_chains.py")},backend=pin(JOB/VERSION/"backend.json")))


def units(plan):
    for fold,n in plan["folds"]:
        for block in range(0,n,4):
            for spec in plan["settings"]:
                yield fold,spec,range(block,min(block+4,n))


def block(task):
    tag,(fold,spec,indices)=task
    h=JOB/"chain"/tag/fold/spec["key"]
    out=[]
    ref=spec["ref"]
    d=old_record(ref)
    assert d["seed"]==spec["seed"]
    q=point(d["world"])
    assert spec["cut"]==q["step"] and spec["state"]==sig(q["ov_pre"])
    lab=start()
    for i in indices:
        check()
        receipt_file=h/f"{i}.json"
        if not receipt_file.exists():
            try:
                result=execute(lab,ref,spec["id"],fold,i,h,d)
                put(receipt_file,result)
            except Exception:
                error=traceback.format_exc()
                print(tag,fold,spec["key"],i,error[-700:],flush=True)
                put(h/f"fault-{i}-{time.time_ns()}.json",dict(i=i,error=error))
                raise
        out.append(pin(receipt_file))
    print(fold,spec["key"],indices.stop,flush=True)
    return out


def run(tag,count):
    h=JOB/"chain"/tag
    plan=read(h/"plan.json")
    for k,v in plan["source"].items():
        assert sha(HERE/k)==v
    with ProcessPoolExecutor(max_workers=count) as pool:
        all_refs=sum(pool.map(block,[(tag,t) for t in units(plan)]),[])
    print(put(h/"complete.json",dict(rows=all_refs,plan=pin(h/"plan.json"))))


if __name__=="__main__":
    verify_backend()
    check()
    tag=sys.argv[1]
    if tag=="historical" and not (JOB/"chain"/tag/"plan.json").exists():
        if not (JOB/"chain/isolation/passed.json").exists():
            validate("isolation")
        print(freeze(tag),flush=True)
    run(tag,int(sys.argv[2]))
