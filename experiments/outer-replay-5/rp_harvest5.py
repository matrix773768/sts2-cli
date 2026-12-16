"""Independent common keys by node and phase. Missing reach is zero delivery only."""
from domain5 import *
from rp_points5 import POINTS,BRANCH
from rp_pool5 import put5
from rp_design5 import spec
from rp_batch5 import collect,run_chains,metrics,old_record
from rp_select3 import blind,promote
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor

ROSTER=BRANCH/"roster.json.gz"

def candidate(t,arm,node):
    if t.get("marks") and t["inside"] and t["status"] in ("Death","Victory"):
        return dict(spec(dict(t,key=f"{node}-{arm}-{t['index']:05}",enemy=t["marks"][0]["enemy"])),owner=arm)


def freeze():
    plan=read(POINTS)
    records=read(BRANCH/"all.json.gz")
    assert records["anchors"]==pin(POINTS)
    registry={}
    for p in plan["points"]:
        gate(200000000)
        name=p["name"]
        parent=dict(p["parent"],key=name+"-parent")
        result=dict(name=name,seed=p["seed"],parent=parent,arms={})
        h=JOB/"study"/name
        study=read(open_pin(records["studies"][name]["study"]))
        witness=read(open_pin(records["studies"][name]["cold"]))
        assert study["plan"]==pin(h/"plan.json")
        for f in study["files"]:
            m=read(open_pin(f))
            arm=m["method"]
            assert arm in ("X","Y") and m["seed"]==p["seed"] and m["cap"]==168
            ts=[read(open_pin(t)) for t in m["receipts"]]
            assert ts and ts[0]["index"]==0
            assert all(t["inside"]==(t["cpu"]<=m["cap"]) and t["arm"]==arm and t["index"]==i for i,t in enumerate(ts))
            assert all(t["selected"]["step"]>p["step"] for t in ts[1:])
            by={t["index"]:candidate(t,arm,name) for t in ts}
            windows={}
            for stamp in plan["params"]["locks"]:
                inside=[t for t in ts if t["cpu"]<=stamp]
                selected=blind(ts,stamp)[:3]
                valid=[t for t in inside if by[t["index"]]]
                windows[str(stamp)]=dict(n=len(inside),reach=len(valid),mechanisms=len({t["mechanism"] for t in valid}),
                    raw_wins=sum(t["status"]=="Victory" for t in inside),blind=selected)
            nominated=[by[x["index"]] for x in selected]
            assert all(nominated)
            assert all(t["index"] in m["stats"]["witness"] for t in ts if t["status"]=="Victory")
            result["arms"][arm]=dict(origin=f,nominated=nominated,cold=by[0],cold_record=ts[0]["file"],
                paid=m["spent"],cause=m["reason"],charge=ts[-1]["cpu"],windows=windows,
                status=ts[0]["status"],attempts=len(ts),technical=[t["index"] for t in ts if t["status"] not in ("Death","Victory")])
        assert set(result["arms"])==set("XY")
        registry[name]=result
    print("nominated",sum(len(t["nominated"]) for v in registry.values() for t in v["arms"].values()),flush=True)
    print(put5(ROSTER,dict(at=now().isoformat(),records=pin(BRANCH/"all.json.gz"),groups=registry)))


def assess(stage,n,workers,pool):
    root=BRANCH/stage
    manifest=root/"plan.json.gz"
    result=root/"complete.json.gz"
    if result.exists():
        assert read(result)["plan"]==pin(manifest)
        return pin(result)
    roster=read(ROSTER)["groups"]
    selected=None if stage=="discover" else read(BRANCH/"discover/complete.json.gz")["winners"]
    hold=read(POINTS)["params"]["hold"]
    tasks=[]
    mapping={}
    for name,details in roster.items():
        if stage in ("screen","confirm") and name not in hold:
            continue
        ids={}
        if stage=="refresh":
            ids["old"]=[details["parent"]]
        for arm,table in details["arms"].items():
            choices=table["nominated"]
            if selected is not None:
                choices=[c for c in choices if c["key"]==selected[name][arm]]
                assert len(choices)==int(selected[name][arm] is not None)
            ids[arm]=choices
            if stage=="refresh":
                ids[arm+"0"]=[table["cold"]] if table["cold"] else []
        mapping[name]=ids
        prefix=f"rp5-{stage}-{name}"
        all_rows={t["key"]:t for values in ids.values() for t in values}
        for t in all_rows.values():
            for j in range(0,n,4):
                tasks.append((root/"chains",t,prefix,range(j,j+4)))
    plan=dict(n=n,mapping=mapping,roster=pin(ROSTER),source=None if selected is None else pin(BRANCH/"discover/complete.json.gz"))
    if not manifest.exists():
        put5(manifest,plan)
    assert read(manifest)==plan
    tasks.sort(key=lambda t:(t[3].start,sig([stage,t[1]["key"]])))
    print("growth",stage,len(tasks),now(),flush=True)
    refs=collect(run_chains,tasks,workers,"growth-"+stage,pool,new_search=True)
    by=defaultdict(list)
    for (_,t,tag,r),rr in zip(tasks,refs,strict=True):
        by[t["key"]].extend(rr)
    scores={}
    for k,rows in by.items():
        rs=[read(open_pin(f)) for f in rows]
        assert len(rs)==n and [t["index"] for t in rs]==list(range(n))
        assert all(t["tag"]=="rp5-"+stage+"-"+k[:7] for t in rs)
        scores[k]=dict(refs=rows,metrics=metrics(rs),cpu=sum(t["cpu"] for t in rs),fights=sum(len(t["bouts"]) for t in rs))
    winners={}
    if stage=="discover":
        for name,ids in mapping.items():
            winners[name]={}
            for arm,rows in ids.items():
                rev={t["index"]:t["key"] for t in rows}
                win=promote({j:scores[k]["metrics"] for j,k in rev.items()},1)
                winners[name][arm]=rev[win[0]] if win else None
    return put5(result,dict(plan=pin(manifest),scores=scores,winners=winners))


if __name__=="__main__":
    gate(1300000000)
    verify_backend()
    if not ROSTER.exists():
        freeze()
    n=int(sys.argv[1])
    if n:
        with ProcessPoolExecutor(max_workers=n) as pool:
            refs=[assess(stage,count,n,pool) for stage,k,count in read(POINTS)["params"]["folds"]]
        print(put5(BRANCH/"readout.json.gz",dict(roster=pin(ROSTER),folds=refs)))
