"""Publish receipt-level public projections and immutable references. No raw native objects in Git."""
from domain3 import *
import rp_publish as pub
pub.OUT=HERE/"results"
from rp_publish import write,csvtable
from rp_audit3 import pin,load
from rp_summary3 import aggregate,fold,world
from rp_select3 import blind,stable,promote,PASSES
from rp_features3 import metrics
from collections import Counter


def sources():
    for p in ("start.json","warning.json","stage2/backend.json","checks/pilot/passed.json","checks/features.json"):
        x=load(pin(JOB/p))
        if p=="start.json":
            x["sample"]={k:x["sample"][k] for k in ("power","mem","free_bytes")}
        write("engineering/"+p,x)


def pack_owner(tag,arm,seed):
    label=f"{arm}-{seed}"
    path=JOB/"audit"/tag/(label+".json.gz")
    t=load(pin(path))
    assert load(t["source"])==t["meta"]
    assert len(t["meta"]["receipts"])==len(t["rows"])
    write(f"{tag}/owners/{label}.json.gz",t)
    return t


def pack_chain(name):
    path=JOB/"audit/chain"/(name+".json")
    audit=load(pin(path))
    raw=load(audit["source"])
    data=dict(audit=audit,ledger=raw,cohort=load(raw["cohort"]),folds={},plans={})
    folder=JOB/"chain"/name
    for ref in raw["folds"]:
        label=Path(ref["path"]).name.split(".")[0]
        data["plans"][label]=load(pin(folder/f"{label}-plan.json"))
        data["folds"][label]=load(ref)
    write(f"chains/{name}.json.gz",data)
    return data


def phases(tag):
    return ["first","second"] if tag=="main" else ["all"]


def publish(tag):
    folder=JOB/"study"/tag
    source=pin(folder/"done.json")
    done=load(source)
    plan=load(done["plan"])
    complete=pin(JOB/"witness"/tag/"closed.json")
    witness=load(complete)
    assert witness["source"]==source
    cold=[load(f) for f in witness["rows"]]
    proofs={(v["arm"],v["seed"],v["index"]):v for v in cold}
    write(f"{tag}/study.json",dict(source=source,done=done,plan=plan,witness=witness,complete=complete,cold=cold))
    groups={}
    for part in phases(tag):
        t=pack_chain(f"{tag}-{part}")
        for group in t["cohort"]["entries"]:
            assert group not in groups
            groups[group]=t
    assert len(groups)==len(plan["assign"])==len(done["files"])
    owners=[]
    rows=[]
    indexed=[]
    wins=set()
    for q in plan["assign"]:
        arm=q["arm"]
        seed=q["seed"]
        label=f"{arm}-{seed}"
        data=pack_owner(tag,arm,seed)
        indexed.append(data["source"])
        for d in data["rows"]:
            if d["status"]=="Victory":
                key=arm,seed,d["index"]
                assert proofs[key]["immutable"]==d["file"] and proofs[key]["inside"]==d["inside"]
                wins.add(key)
        detail=world(data,plan)
        panel=groups[label]
        assert panel["cohort"]["entries"][label]["origin"]==data["source"]
        selected=blind(data["rows"],plan["cap"])
        assert [v["index"] for v in selected]==[t["index"] for t in panel["cohort"]["entries"][label]["candidates"]]
        summary=fold(label,panel["folds"])
        assert bool(summary)==bool(detail["first"])
        detail["readout"]=summary
        owners.append(detail)
        table={k:v for k,v in detail.items() if k not in ("feedback","readout") and not isinstance(v,(dict,list))}
        table["feedback"]=None  # Detailed feedback stays in worlds.json.gz.
        if summary:
            table.update(index=summary["entry"]["index"],kind=summary["entry"]["kind"],status=summary["entry"]["original"],
                    stable=summary["stable"],positive=summary["positive"],screen=summary["screen"]["wins"])
        else:
            table.update(index=None,kind=None,status=None,stable=None,positive=None,screen=None)
        for k in ("n","first","wins","p1","z1","p12","z12","z2","hp_after","hp_last","saved","tails"):
            table["confirm_"+k]=summary["confirm"][k] if summary else None
        rows.append(table)
    assert indexed==done["files"] and wins==set(proofs)
    report=aggregate(owners)
    write(tag+"/worlds.json.gz",owners)
    write(tag+"/report.json",report)
    csvtable(tag+"/worlds.csv",rows)
    print(tag,len(owners),len(cold),{k:[v["totals"]["n"],v["totals"]["wins"],v["readout"]["stable"]]
                  for k,v in report["groups"].items()},flush=True)


def seal():
    sealed()
    sources()
    check()
    for root in ("main","pilotA","neighbors"):
        assert (pub.OUT/root/"report.json").is_file()
        assert (JOB/"study"/root/"done.json").is_file() and not list((JOB/"study"/root/"faults").glob("*.json"))
    for group in (JOB/"chain").iterdir():
        if not group.is_dir() or group.name=="workers":
            continue
        assert (group/"complete.json").exists(),group
        assert (pub.OUT/"chains"/(group.name+".json.gz")).exists(),group
    write("engineering/code.json",{p.name:sha(p) for p in sorted(HERE.glob("*.py"))})
    from rp_cost3 import write_costs
    write_costs(pub.OUT,read,pub.resources(),write)
    assert not (JOB/"stop.json").exists()
    pub.close()


def paper(tag):
    import runpy
    publish(tag)
    for p in phases(tag):
        pack_chain("stages-"+tag+"-"+p)
        if tag=="main":
            pack_chain("descent-main-"+p)
    if tag=="neighbors":
        for phase in ("witness","contrast"):
            pack_chain(phase+"-neighbors")
        from rp_case3 import compare
        def chain(name):
            return read(pub.OUT/f"chains/{name}.json.gz")
        owners={p.name.split(".")[0]:read(p) for p in (pub.OUT/tag/"owners").glob("*.json.gz")}
        write("learning/failed-child.json.gz",compare(owners,chain("neighbors-all"),
              chain("witness-neighbors"),chain("contrast-neighbors")))
    sys.argv=["rp_learning3.py",tag]
    runpy.run_module("rp_learning3",run_name="__main__")
    if tag=="main":
        runpy.run_module("rp_transfer3",run_name="__main__")


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    check()
    if cmd=="study":
        for tag in args:
            publish(tag)
    elif cmd=="paper":
        for tag in args:
            paper(tag)
    elif cmd=="chain":
        for name in args:
            pack_chain(name)
    elif cmd=="engineering":
        sources()
    elif cmd=="seal":
        seal()
    else:
        raise ValueError(cmd)
