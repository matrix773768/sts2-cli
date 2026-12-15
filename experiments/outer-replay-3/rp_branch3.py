"""Post-hoc pilot contrast. Four locked real trajectories on one fresh, paired fold."""
from domain3 import *
from rp_assess3 import spec,run_fold,ProcessPoolExecutor,read,put,pin
from rp_chain import stream
from collections import Counter
from rp_features3 import digest


def run():
    tag="pilotA"
    fold="branch"
    group=fold+"-"+tag
    root=JOB/"chain"/group
    seed=1813446130
    n=96
    sources=[("R",0),("R",59),("R",20),("H",45)]
    items=[read(JOB/"study"/tag/arm/str(seed)/f"{i:05}.receipt.json") for arm,i in sources]
    parent,child,legacy,_=items
    assert child["origin"]==0 and child["feedback"]["changed_parent"]
    assert child["feedback"]["masked"]["origin"]==legacy["index"]
    assert parent["status"]==child["status"]=="Death" and legacy["status"]=="Victory"
    u,v=parent["public"],child["public"]
    assert all(u[k]==v[k] for k in u if k!="cards")
    before,after=[Counter(digest(card) for card in x["cards"]) for x in (u,v)]
    assert sum((before-after).values())==sum((after-before).values())==1
    keys=[stream("rp3-"+mode+"-"+tag,seed,i) for mode,size in [
        ("search",1024),("qualify",4),("screen",16),("confirm",48),("stages",12),(fold,n)] for i in range(size)]
    assert all(len(set(c))==len(keys) for c in zip(*keys)) and all(t[1]!=seed for t in keys)
    plan=root/"cohort.json"
    entries={"case":dict(candidates=[spec(t) for t in items])}
    if not plan.exists():
        print(put(plan,dict(entries=entries,code=sha(HERE/"rp_branch3.py"),time=now().isoformat(),
            n=n,role="after reading pilot confirmation. No main selection or tuning.",
            baseline=pin(JOB/"chain/pilotA-all/complete.json"),labels=["parent","child","masked","H finalist"],
            primary="child minus parent. Repeat first win, full victory, Y1 times Z2, actual resources.")),flush=True)
    assert read(plan)["entries"]==entries
    with ProcessPoolExecutor(max_workers=1) as pool:
        run_fold(pool,group,tag,fold,n,{"case":entries["case"]["candidates"]},root)
    print(put(root/"complete.json",dict(cohort=pin(plan),folds=[pin(root/"branch.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run()
