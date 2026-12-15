"""Match immediate blind continuation with the selected descendant on the same 24 refresh keys."""
from domain4 import *
from rp_assess3 import run_fold,spec,ProcessPoolExecutor,pin,put
from rp_select3 import promote


def freeze():
    root=JOB/"chain/direct"
    search=JOB/"chain/branch"
    # Read discovery and a frozen roster only. Never open the refresh outcomes here.
    subjects=read(search/"refresh-plan.json")["subjects"]
    records={}
    for owner,plans in subjects.items():
        if owner[0] not in "XY":
            continue
        parent=JOB/"audit/branch"/(owner+".json.gz")
        t=read(parent)["rows"][0]
        valid=t["inside"] and t.get("marks") and t["status"] in ("Death","Victory")
        same=bool(plans and plans[0]["index"]==0)
        if same:
            assert valid and plans[0]["ref"]==t["file"]
        records[owner]=dict(candidates=[spec(t)] if valid and not same else [],
               status="shared" if same else "new" if valid else "unreached",source=pin(parent))
    print(put(root/"cohort.json",dict(time=now().isoformat(),entries=records,n=24,
        source=pin(search/"refresh-plan.json"),code=sha(HERE/"rp_direct4.py"),
        rule="immediate H continuation if reached, missing otherwise. Same domain for paired effects, no selection.")),flush=True)


def run(count):
    root=JOB/"chain/direct"
    if not (root/"cohort.json").exists():
        freeze()
    if count:
        cfg=read(root/"cohort.json")
        assert cfg["code"]==sha(HERE/"rp_direct4.py")
        subjects={k:v["candidates"] for k,v in cfg["entries"].items()}
        with ProcessPoolExecutor(max_workers=count) as pool:
            run_fold(pool,"direct","rp4-branch","refresh",24,subjects,root)
        print(put(root/"complete.json",dict(cohort=pin(root/"cohort.json"),folds=[pin(root/"refresh.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(int(sys.argv[1]))
