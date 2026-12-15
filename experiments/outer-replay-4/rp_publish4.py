"""Independent small publications. Repeated invocations require byte-identical outputs."""
from domain4 import *
from rp_publish3 import pack_owner,pack_chain,pub,write,csvtable
from rp_summary3 import aggregate,world,fold,pair,interval,mean
from rp_roster4 import report,cost,ARMS
from rp_audit3 import load,pin
from rp_select3 import promote,blind
from collections import Counter


def base():
    x=read(JOB/"start.json")
    x["sample"]={k:x["sample"][k] for k in ("power","mem","free_bytes")}
    write("engineering/start.json",x)
    for path in ("warning.json","stage2/backend.json","pilot/passed.json"):
        write("engineering/"+path,read(JOB/path))
    model=read(JOB/"models/result.json.gz")
    assert all(open_pin(v["weights"]) for v in model["folds"].values())
    for q in ("result","replica"):
        write(f"learning/{q}.json.gz",read(JOB/f"models/{q}.json.gz"))
    write("learning/report.json",model["report"])
    write("learning/folds.json",model["folds"])
    write("learning/config.json",{k:model[k] for k in ("version","backend","ensemble","epochs","code","train_cpu")})
    write("mechanism/openings.json.gz",read(JOB/"mechanism/openings.json.gz"))
    write("mechanism/paths.json.gz",read(JOB/"mechanism/paths.json.gz"))
    write("branch/anchors.json.gz",read(JOB/"branches.json.gz"))
    omissions=pack_chain("omission")
    panel=pack_chain("fixed")
    rosters={Path(f["path"]).name.split("-")[0]:load(f)["schedules"] for f in panel["ledger"]["rosters"]}
    write("fixed/rosters.json",rosters)
    result=report(panel,rosters,model)
    result["omission"]=cost(omissions["folds"])
    write("fixed/report.json",result)
    rows=[]
    for owner,t in result["worlds"].items():
        for arm in ARMS:
            v=t[arm]
            d=v["result"]
            m=d["confirm"] if d else {}
            rows.append(dict(owner=owner,method=arm,new=v["new"],omitted=len(v["omitted"]),
                slate=" ".join(map(str,v["sets"]["qualify"])),selected=d["entry"]["index"] if d else None,
                screen=d["screen"]["wins"] if d else None,stable=d["stable"] if d else None,
                **{k:m.get(k) for k in ("first","wins","n","z1","z12","z2","hp_after","saved","tails","carry")},
                total=v["cost"]["n"],cpu=v["cost"]["cpu"]))
    csvtable("fixed/worlds.csv",rows)
    print("fixed",result["unique"],flush=True)


def advice(d):
    x=[v for v in d["rows"] if v["inside"]]
    eligible=[v for v in x if v["advice"] and v["advice"]["alternatives"]]
    live=[v for v in eligible if v["advice"]["enabled"]]
    altered=[v for v in live if v["advice"]["changed"]]
    for j,v in enumerate(eligible):
        op=v["advice"]
        assert j==op["prior"] and (not op["enabled"] or (j>=5 and op["draw"]<.15))
        assert all(u<v["index"] and x[u]["score"] for u,_,n in op["alternatives"])
        assert op["changed"]==(v["origin"]!=op["masked"]["origin"])
        if op["changed"]:
            assert op["proposed"]==v["origin"] and v["selected"]["id"]==op["proposal"]
        else:
            assert v["selected"]==op["masked"]
    choices=[t["advice"]["channel"] for t in altered]
    return dict(scored=sum(v["score"] is not None for v in x),eligible=len(eligible),enabled=len(live),
        changed=len(altered),quality=choices.count("z1"),uncertain=choices.count("sd"),
        on_changed=sum(v["tree"] for v in altered),on_eligible=sum(v["tree"] for v in eligible),
        inference=d["meta"]["stats"]["proposal_cpu"],
        reached=sum(bool(v.get("marks")) for v in altered),last=sum(len(v.get("marks",[]))==2 for v in altered),
        won=sum(v["status"]=="Victory" for v in altered))


def evidence(tag):
    folder=JOB/"study"/tag
    source=pin(folder/"done.json")
    done=load(source)
    plan=load(done["plan"])
    complete=pin(JOB/"witness"/tag/"closed.json")
    witness=load(complete)
    assert witness["source"]==source
    cold=[load(f) for f in witness["rows"]]
    proofs={(v["arm"],v["seed"],v["index"]):v for v in cold}
    assert len(proofs)==len(cold)
    write(f"{tag}/study.json",dict(source=source,done=done,plan=plan,witness=witness,complete=complete,cold=cold))
    panel=pack_chain(tag)
    owners=[]
    recovery=[]
    for q,reference in zip(plan["assign"],done["files"],strict=True):
        arm,seed=q["arm"],q["seed"]
        label=f"{arm}-{seed}"
        data=pack_owner(tag,arm,seed)
        assert reference==data["source"]==panel["cohort"]["entries"][label]["origin"]
        for d in data["rows"]:
            if d["status"]=="Victory":
                cold_row=proofs.pop((arm,seed,d["index"]))
                assert cold_row["immutable"]==d["file"] and cold_row["inside"]==d["inside"]
                open_pin(cold_row["evidence"])
            if d.get("recovery"):
                recovery.append(dict(owner=label,index=d["index"],**d["recovery"]))
        entry=world(data,plan)
        slots=plan["details"]["passes"][0][2]
        ids=[v["index"] for v in blind(data["rows"],plan["cap"])[:slots]]
        assert ids==[v["index"] for v in panel["cohort"]["entries"][label]["candidates"]]
        assert entry["reason"] in ("budget","exhausted")
        if tag=="main":
            for phase,n,limit in plan["details"]["passes"]:
                table=panel["folds"][phase][label]
                assert sorted(ids)==sorted(v["entry"]["index"] for v in table.values())
                assert all(v["metrics"]["n"]==n for v in table.values())
                ids=promote({v["entry"]["index"]:v["metrics"] for v in table.values()},2 if phase=="qualify" else 1)
            z=fold(label,panel["folds"])
            entry["readout"]=z
            entry["model"]=advice(data)
            found=data["rows"][z["entry"]["index"]] if z else None
            entry["representative_cpu"]=found["cpu"] if found else None
            entry["stable_cpu"]=found["cpu"] if z and z["stable"] else None
            entry["confirmed_source_changed"]=None if not found else bool((found["advice"] or {}).get("changed"))
            entry["delivery"]={k:z["confirm"][k] if z else 0 for k in ("p1","p12","z12")}
            entry["chain_cpu"]=sum(z["cpu"].values()) if z else 0.
        owners.append(entry)
    assert not proofs
    write(tag+"/worlds.json.gz",owners)
    if tag=="main":
        write("engineering/recovery.json",recovery)
    print(tag,len(owners),len(cold),len(recovery),flush=True)
    return owners


def branches():
    owners=evidence("branch")
    pack_chain("direct")
    data=read(JOB/"mechanism/directions.json.gz")
    write("branch/directions.json.gz",data)
    out=[]
    for s,v in data["worlds"].items():
        for a in "XY":
            d=v[a]
            row=dict(seed=s,group=v["group"],kind=v["kind"],floor=v["floor"],arm=a,action=d["choice"]["action"])
            for k in ("reason","cost","n","tech","reached","n2","wins","first_index","cpu_found","original"):
                row[k]=d.get(k)
            for stage in ("parent","immediate","selected"):
                t=v["parent"] if stage=="parent" else d[stage] or {}
                for k in ("first","wins","z1","z12","z2","hp_after","saved","tails"):
                    row[stage+"_"+k]=t.get(k)
            out.append(row)
    csvtable("branch/worlds.csv",out)
    write("branch/report.json",dict(groups=data["groups"],shadow=data["shadow"]["groups"]))
    print("attempts",sum(q["n"] for q in owners),flush=True)


def main_panel():
    owners=evidence("main")
    result=aggregate(owners)
    result["pairs"]={"M-H":pair(owners,"M","H")}
    rows=[]
    for x in owners:
        d={k:x[k] for k in ("seed","arm","n","spent","technical","time1","time2","n1","n2","wins",
            "first_win","restricted","solved","pass2","dips","evolve","depth","representative_cpu","stable_cpu","chain_cpu")}
        d.update(x["model"])
        z=x["readout"]
        d.update(index=z["entry"]["index"] if z else None,source=z["entry"]["original"] if z else None,
                     screen=z["screen"]["wins"] if z else None,stable=int(z["stable"]) if z else 0)
        d.update({"confirm_"+k:z["confirm"][k] if z else None for k in
                     ("n","first","wins","p1","p12","z1","z12","z2","hp_after","hp_last","saved","tails")})
        rows.append(d)
    for a,g in result["groups"].items():
        owned=[x for x in owners if x["arm"]==a]
        winners=[v["readout"]["confirm"]["wins"] for v in owned if v["readout"]]
        g["delivery"]={k:mean(t["delivery"][k] for t in owned) for k in ("p1","p12","z12")}
        g["concentration"]=max(winners)/sum(winners) if sum(winners) else None
        g["model"]={k:sum(v["model"][k] for v in owned) for k in owned[0]["model"]}
    write("main/report.json",result)
    csvtable("main/worlds.csv",rows)
    print([(a,q["totals"],q["delivery"]) for a,q in result["groups"].items()])


if __name__=="__main__":
    check()
    sealed()
    verify_backend()
    for part in sys.argv[1:]:
        if part=="base":
            base()
        elif part=="branch":
            branches()
        elif part=="main":
            main_panel()
        elif part=="seal":
            from rp_cost4 import seal
            seal()
        else:
            raise ValueError(part)
