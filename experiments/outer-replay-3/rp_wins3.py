"""Separate mechanism panel after discoveries, no selection or tuning privileges."""
from domain3 import *
from rp_assess3 import pin,put,read,open_pin,ProcessPoolExecutor,spec,run_fold
from rp_chain import stream


def study(tag,count,mode="witness"):
    assert tag=="neighbors" and mode in ("witness","contrast")
    base=JOB/"study"/tag
    cfg=read(base/"plan.json")
    group=mode+"-"+tag
    root=JOB/"chain"/group
    cohort=root/"cohort.json"
    amount=16 if mode=="witness" else 96
    if not cohort.exists():
        entries={}
        for item in cfg["assign"]:
            arm,seed=item["arm"],item["seed"]
            p=base/arm/str(seed)/"complete.json"
            doc=read(p)
            if not doc["stats"]["witness"]:
                continue
            rows=[read(open_pin(f)) for f in doc["receipts"]]
            winners=[v["index"] for v in rows if v["inside"] and v["status"]=="Victory"][:3]
            if not winners:
                continue
            keys=[stream("rp3-"+mode+"-"+tag,seed,k) for mode,n in [
                ("search",1024),("qualify",4),("screen",16),("confirm",48),("stages",12),
                ("diagnostic",64),("branch",96),("witness",16),("contrast",96)] for k in range(n)]
            assert all(len(set(c))==len(keys) for c in zip(*keys))
            assert not any(k[1]==seed for k in keys)
            ids=set(winners)
            ids.add(0)
            ids.add(rows[winners[0]]["origin"])
            if seed==1813772708 and arm=="H":
                # Selected after 5/16 on screen. No access to confirmation outcomes.
                from rp_features3 import digest
                from collections import Counter
                screen=read(JOB/"chain/neighbors-all/screen.json.gz")
                assert screen["H-1813772708"]["H-1813772708-00113"]["metrics"]["wins"]==5
                assert rows[113]["origin"]==88 and rows[113]["status"]=="Death"
                x,y=[rows[i]["public"] for i in (88,113)]
                assert all(x[k]==y[k] for k in x if k!="cards")
                u,v=[Counter(digest(c) for c in z["cards"]) for z in (x,y)]
                assert not v-u and sum((u-v).values())==1
                assert any(c["kind"]=="Anger" and digest(c) in u-v for c in x["cards"])
                if mode=="contrast":
                    ids={88,113}
                else:
                    ids.update(i for i in doc["stats"]["witness"] if rows[i]["inside"])
                    tail=113
                    while True:
                        ids.add(tail)
                        if rows[tail]["source"]!="evolve":
                            break
                        tail=rows[tail]["origin"]
            elif mode=="contrast":
                continue
            ids=sorted(i for i in ids if i is not None and rows[i].get("marks"))
            entries[f"{arm}-{seed}"]=dict(source=pin(p),winners=winners,candidates=[spec(rows[i]) for i in ids])
        print(put(cohort,dict(entries=entries,n=amount,time=now().isoformat(),
            rule="after screen, #88 vs #113" if mode=="contrast" else
                 "first three wins, first parent and initial, H 1813772708 all wins plus line to #113",
            code=sha(HERE/"rp_wins3.py"),role="supplement only")),flush=True)
    subjects={k:v["candidates"] for k,v in read(cohort)["entries"].items()}
    with ProcessPoolExecutor(max_workers=count) as pool:
        run_fold(pool,group,tag,mode,amount,subjects,root)
    print(put(root/"complete.json",dict(cohort=pin(cohort),folds=[pin(root/(mode+".json.gz"))])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    study(sys.argv[1],int(sys.argv[2]),*sys.argv[3:])
