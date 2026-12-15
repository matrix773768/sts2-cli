"""Enumerate one actual multigeneration line per arm and wave on fresh common conditions."""
from domain3 import *
from rp_assess3 import read,put,pin,open_pin,run_fold,spec,ProcessPoolExecutor


def path(rows,i):
    rev=[]
    while True:
        d=rows[i]
        rev.append(i)
        if d["source"]!="evolve" or d["origin"] is None:
            break
        assert d["origin"]<i
        i=d["origin"]
    return rev[::-1]


def pick(owners,arm):
    # Maximise coverage of a lineage, independent of scores on later evaluation folds.
    candidates=[]
    for label,rows in owners.items():
        if not label.startswith(arm+"-"):
            continue
        for d in rows:
            if not d["inside"] or not d.get("marks") or d["source"]!="evolve":
                continue
            seq=path(rows,d["index"])
            selected=[k for k in seq if rows[k].get("marks")]
            reroutes=sum((rows[k].get("feedback") or {}).get("changed_parent",False) for k in seq)
            if len(selected)>=2 and (arm=="H" or reroutes):
                candidates.append(((len(selected),reroutes,-d["index"],label),seq,selected))
    if not candidates:
        return {}
    (_,_,_,label),seq,selected=max(candidates)
    return {label:dict(path=seq,eligible=selected,candidates=[spec(owners[label][k]) for k in selected])}


def run(part,count):
    base=JOB/"study/main"
    cfg=read(base/"plan.json")
    group="descent-main-"+part
    root=JOB/"chain"/group
    cohort=root/"cohort.json"
    if not cohort.exists():
        assert part in ("first","second")
        pool=cfg["pool"][:6] if part=="first" else cfg["pool"][6:]
        owners={}
        sources={}
        for w in pool:
            for arm in "HR":
                label=arm+"-"+str(w["seed"])
                f=base/arm/str(w["seed"])/"complete.json"
                sources[label]=pin(f)
                owners[label]=[read(open_pin(p)) for p in read(f)["receipts"]]
        print(put(cohort,dict(entries=pick(owners,"H")|pick(owners,"R"),sources=sources,time=now().isoformat(),
                rule="H and redirected R separately, most reachable ancestors, then redirects, earlier tip, label",
                code=sha(HERE/"rp_descent3.py"),n=12)),flush=True)
    subjects={k:v["candidates"] for k,v in read(cohort)["entries"].items()}
    with ProcessPoolExecutor(max_workers=count) as pool:
        run_fold(pool,group,"main","diagnostic",12,subjects,root)
    print(put(root/"complete.json",dict(cohort=pin(cohort),folds=[pin(root/"diagnostic.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(sys.argv[1],int(sys.argv[2]))
