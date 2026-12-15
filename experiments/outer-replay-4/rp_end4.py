"""Secondary end-to-end arm, rerun identical physical conditions in a separate paid ledger."""
from domain4 import *
from rp_assess3 import spec,run_fold,promoted,ProcessPoolExecutor,pin,put
from rp_select3 import PASSES


def freeze():
    h=JOB/"study/main"
    return put(JOB/"secondary.json",dict(main=pin(h/"plan.json"),time=now().isoformat(),
        selector=sha(HERE/"rp_fit4.py"),code=sha(HERE/"rp_end4.py"),passes=PASSES,
        cost_rule="only if main search closed at least 1140 seconds before deadline",
        population="all M archives. Same full six-seat method as fixed. Matched primary keys, separately paid."))


def run(count):
    if not count:
        print(freeze(),flush=True)
        return
    from rp_fit4 import select
    lock=read(JOB/"secondary.json")
    folder=JOB/"study/main"
    root=JOB/"chain/endpoint"
    assert lock["selector"]==sha(HERE/"rp_fit4.py") and lock["code"]==sha(HERE/"rp_end4.py")
    assert (folder/"done.json").stat().st_mtime<=END.timestamp()-1140
    cfg=read(open_pin(lock["main"]))
    plan=root/"cohort.json"
    if not plan.exists():
        entries={}
        for t in cfg["pool"]:
            path=folder/"M"/str(t["seed"])/"complete.json"
            rows=[read(open_pin(v)) for v in read(path)["receipts"]]
            scores={d["index"]:d["score"]["z1"] for d in rows if d["inside"] and d["score"]}
            ids=select(rows,scores)
            entries["M-"+str(t["seed"])]=dict(origin=pin(path),candidates=[spec(rows[i]) for i in ids])
        print(put(plan,dict(entries=entries,lock=pin(JOB/"secondary.json"),time=now().isoformat())),flush=True)
    subjects={o:v["candidates"] for o,v in read(plan)["entries"].items()}
    refs=[]
    with ProcessPoolExecutor(max_workers=count) as pool:
        for stage,n,limit in PASSES:
            if refs:
                subjects=promoted(table,limit)
            table=run_fold(pool,"endpoint","rp4-main",stage,n,subjects,root)
            refs.append(pin(root/(stage+".json.gz")))
    print(put(root/"complete.json",dict(cohort=pin(plan),folds=refs)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(int(sys.argv[1]))
