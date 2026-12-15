"""One H archive per old world. Charge each independent slate; deduplicate identical physical tests."""
from domain4 import *
from rp_assess3 import spec,run_fold,read,put,pin,ProcessPoolExecutor
from rp_select3 import promote,blind,PASSES
from rp_chain import stream
from collections import Counter

ARMS=("original","resource","full")


def freeze():
    root=JOB/"chain/fixed"
    trial=read(JOB/"chain/omission/complete.json")
    models=read(JOB/"models/result.json.gz")
    ref=read(JOB/"chain/omission/cohort.json")["audit"]
    entries={}
    for name,v in ref["worlds"].items():
        t=old("main/owners/"+name+".json.gz")
        raw=t["rows"]
        source=models["lists"].get(name,{k:[] for k in ARMS})
        rosters={k:source[k] for k in ARMS}
        assert rosters["original"]==v["original"]==[z["index"] for z in blind(raw,t["meta"]["cap"])]
        for ids in rosters.values():
            assert len(ids)==len(rosters["original"])==len({raw[i]["entrance"] for i in ids})
            assert all(raw[i]["inside"] and raw[i]["seed"] not in models["folds"][name[2:]]["donors"] for i in ids)
        all_ids=sorted({j for ids in rosters.values() for j in ids})
        specs={str(i):spec(raw[i]) for i in all_ids}
        entries[name]=dict(rosters=rosters,specs=specs,old=t["source"],
            omitted={k:[i for i in ids if raw[i]["mechanism"] not in
                     {raw[j]["mechanism"] for j in rosters["original"]}] for k,ids in rosters.items()})
    pairs=[stream("rp3-"+fold+"-rp4-fixed",int(name[2:]),i) for name in entries
        for fold,n,_ in PASSES for i in range(n)]
    assert all(len(set(t))==len(pairs) for t in zip(*pairs))
    return put(root/"cohort.json",dict(time=now().isoformat(),entries=entries,folds=PASSES,
        weights=pin(JOB/"models/result.json.gz"),pilot=pin(JOB/"chain/omission/complete.json"),
        probe_cpu=trial["cpu"]/trial["count"],source=sha(HERE/"rp_fixed4.py"),
        protocols="same cap, diversity, failed slot, ordinary sample, entry uniqueness. Physical dedup by owner and index."))


def run(count):
    root=JOB/"chain/fixed"
    path=root/"cohort.json"
    if not path.exists():
        print(freeze(),flush=True)
    cfg=read(path)
    assert cfg["source"]==sha(HERE/"rp_fixed4.py")
    roster={k:t["rosters"] for k,t in cfg["entries"].items()}
    refs=[]
    with ProcessPoolExecutor(max_workers=count) as pool:
        for phase,n,limit in PASSES:
            if refs:
                roster={owner:{arm:promote({j:by_owner[owner][j]["metrics"] for j in ids},limit)
                                   for arm,ids in schedules.items()} for owner,schedules in roster.items()}
            subjects={o:[cfg["entries"][o]["specs"][str(j)] for j in sorted({i for v in m.values() for i in v})]
                           for o,m in roster.items()}
            plan=root/f"{phase}-roster.json"
            if not plan.exists():
                put(plan,dict(schedules=roster,time=now().isoformat()))
            assert read(plan)["schedules"]==roster
            panel=run_fold(pool,"fixed","rp4-fixed",phase,n,subjects,root)
            by_owner={k:{v["entry"]["index"]:v for v in tests.values()} for k,tests in panel.items()}
            refs.append(pin(root/(phase+".json.gz")))
    print(put(root/"complete.json",dict(cohort=pin(path),folds=refs,
        rosters=[pin(root/f"{k}-roster.json") for k,n,m in PASSES])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(int(sys.argv[1]))
