"""Independent trajectory checks. These evaluations never select official finalists."""
from domain3 import *
from rp_assess3 import spec,run_fold,ProcessPoolExecutor,read,put,pin,open_pin,name
from rp_cycle3 import study_rows
from rp_features3 import metrics
from rp_robust3 import merit


def checkpoints(rows,cap):
    reach=[q for q in rows if q["inside"] and q.get("marks")]
    if not reach:
        return {}
    ids={"entry":reach[0]["index"]}
    def fixed(t):
        return len(t["marks"]),t["marks"][-1]["z"],t["marks"][-1]["hp"],-t["index"]
    for stage,budget in [("mid",cap/2),("end",cap)]:
        eligible=[t for t in reach if t["cpu"]<=budget]
        if eligible:
            ids["fixed-"+stage]=max(eligible,key=fixed)["index"]
    seen={}
    for stage,budget in [("mid",cap/2),("end",cap)]:
        for t in rows:
            if t["end"]<=budget and t["assay"]:
                assay=t["assay"]
                seen[assay["owner"]]=assay["after"]
        if seen:
            ids["paid-"+stage]=max(seen,key=lambda j:(merit(seen[j],"joint"),-j))
    if seen:
        # One observed parent/child improvement. Select on discovery observations only.
        contrasts=[]
        for j,m in seen.items():
            d=rows[j]
            p=d["origin"]
            if p in seen and d["source"]=="evolve" and rows[p]["status"]=="Death":
                contrasts.append((merit(m,"joint")-merit(seen[p],"joint"),-j,p))
        if contrasts:
            _,minus,p=max(contrasts)
            ids.update(parent=p,child=-minus)
    return ids


def run(tag,part,count):
    folder=JOB/"study"/tag
    cfg=read(folder/"plan.json")
    name3="stages-"+tag+"-"+part
    root=JOB/"chain"/name3
    plan=root/"cohort.json"
    if not plan.exists():
        entries={}
        seeds=[s["seed"] for s in cfg["pool"]]
        seeds=seeds[:6] if part=="first" else seeds[6:] if part=="second" else seeds
        for s in cfg["assign"]:
            if s["seed"] not in seeds or s["arm"] not in ("H","R"):
                continue
            h=folder/s["arm"]/str(s["seed"])
            m=read(h/"complete.json")
            rows=[read(open_pin(f)) for f in m["receipts"]]
            ids=checkpoints(rows,cfg["cap"])
            entries[f'{s["arm"]}-{s["seed"]}']=dict(source=pin(h/"complete.json"),keys=ids,
                             candidates=[spec(rows[i]) for i in sorted(set(ids.values()))])
        print(put(plan,dict(entries=entries,time=now().isoformat(),study=pin(folder/"plan.json"),
              code=sha(HERE/"rp_stages3.py"))),flush=True)
    settings=read(plan)
    subjects={k:t["candidates"] for k,t in settings["entries"].items()}
    with ProcessPoolExecutor(max_workers=count) as pool:
        run_fold(pool,name3,tag,"stages",12,subjects,root)
    print(put(root/"complete.json",dict(cohort=pin(plan),folds=[pin(root/"stages.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]))
