"""Portable research tables. Read immutable evidence only. Seal after every job exits."""
from cradle import *
from rp_run import read,put,open_pin,pin
import rp_publish as pub
from rp_publish import write,csvtable
from rp_tables import regression,curve,sequential,resource_effect
import rp_eval
from rp_counts import accounted
from collections import Counter
from statistics import fmean

pub.OUT=HERE/"results"
WITNESS="new-H-1926197246-00404"


def export(path,dst):
    info=read(path)
    write(dst,info)
    return info


def engine():
    cfg=read(JOB/"start.json")
    cfg["sample"]={k:cfg["sample"][k] for k in ("free_bytes","power","mem")}
    write("engineering/start.json",cfg)
    for name in ["stage2/backend.json","shuffle/backend.json","shuffle/instrument.json",
                 "warning.json","regression/schedule.json","sampling.json"]:
        export(JOB/name,"engineering/"+name)
    for k in ("chain/p2","chain/isolation","credit/probe1"):
        export(JOB/k/"passed.json","engineering/"+k+".json")
    suite=JOB/"regression/tests/done.json"
    items=sorted((read(open_pin(t)) for t in read(suite)["rows"]),key=lambda x:x["i"])
    assert len(items)==40
    write("engineering/pairs.json.gz",dict(source=pin(suite),items=items))
    csvtable("engineering/regression.csv",regression(items))
    write("engineering/history.json",{name:dict(source=pin(source/"closed.json"),
        cpu=read(repo/"results/resources.json")["cpu"]) for name,repo,source in
        [("RP0",PREV,PRIOR),("RP1",ONE,OLD)]})


def rows_at(path):
    done=read(path/"complete.json")
    assert done["plan"]==pin(path/"plan.json")
    plan=read(open_pin(done["plan"]))
    candidates={t["key"]:t for t in plan["settings"]}
    counts=Counter()
    rows=[]
    for ref in done["rows"]:
        f=open_pin(ref)
        name=f.parent.name
        t=read(f)
        assert t["origin"]==candidates[name]["ref"] and t["seed"]==candidates[name]["seed"]
        assert t["who"]==candidates[name]["id"] and t["tag"]==f.parent.parent.name
        assert t["index"]==int(f.stem)
        if any(t["profile"].get(k+"_samples",0)!=t["profile"].get(k+"_verified",0) for k in "bc"):
            accounted(t["profile"],read(open_pin(t["ref"])))
        counts[name,t["tag"]]+=1
        rows.append(dict(t,candidate=name))
    assert all(counts[k,fold]==n for fold,n in plan["folds"] for k in candidates)
    return dict(source=pin(path/"complete.json"),plan=plan,rows=rows,summary=sequential(rows))


def chain(tag):
    obj=rows_at(JOB/"chain"/tag)
    write("chains/"+tag+".json.gz",obj)
    if obj["summary"]:
        csvtable("chains/"+tag+".csv",obj["summary"])
    if tag=="resources":
        write("chains/cost_effect.json",resource_effect(obj["rows"]))
    print(tag,len(obj["rows"]),sum(r["win"] for r in obj["rows"]),flush=True)
    return obj


def last(tag):
    home=JOB/"credit"/tag
    done=read(home/"complete.json")
    n=read(open_pin(done["plan"]))["n"]
    rows=[dict(read(open_pin(f)),candidate=open_pin(f).parent.name) for f in done["rows"]]
    summary=[]
    for key in sorted({r["candidate"] for r in rows}):
        group=[r for r in rows if r["candidate"]==key]
        assert sorted(t["index"] for t in group)==list(range(n))
        assert len({t["state"] for t in group})==1 and len({t["key"] for t in group})==n
        assert all(t["actor"]==t["seed"] and not t["control"] for t in group)
        wins=sum(t["win"] for t in group)
        control=home/key/"control/0.json"
        summary.append(dict(key=key,seed=group[0]["seed"],n=n,hp=group[0]["mark"]["hp"],win=wins,
            interval=rp_eval.wilson(wins,n),progress=fmean(t["mark"]["z"] for t in group),
            physical=sum(t["steps"] for t in group),cpu=sum(t["cpu"] for t in group),proof=sum(t["proof"] for t in group),
            control=pin(control) if control.is_file() else None))
    write("shuffle/"+tag+".json.gz",dict(source=pin(home/"complete.json"),plan=read(open_pin(done["plan"])),
          rows=rows,summary=summary))
    csvtable("shuffle/"+tag+".csv",summary)
    print(tag,len(rows),sum(r["win"] for r in rows),flush=True)
    return rows


def selection():
    selected=export(JOB/"credit/selected.json","credit/selected.json")
    sets=chain("credit")
    sh=last("verify")
    table=rp_eval.credit(selected,sets["rows"],sh)
    write("credit/comparison.json",table)
    csvtable("credit/comparison.csv",table["outcomes"])


def scores(tags):
    from rp_predict import collect
    return collect(tags)


def learning(tag):
    root=JOB/"segments"/tag
    done=read(root/"complete.json")
    plan=read(open_pin(done["plan"]))
    cases=[]
    count=Counter()
    for i,files in enumerate(done["files"]):
        for ref in files:
            p=read(open_pin(ref))
            for r in p["records"]:
                if "denial" in r:
                    count["rejected"]+=1
                else:
                    v=r["label"]
                    count.update(dict(fights=1,won=int(v["win"]),physical=v["physical"],
                       cpu=v["cpu_run"],proof=v["cpu_proof"],prefix=v["step"]))
                    count.update(v["search"])
            cases.append(dict(ref=ref,point=p["point"],case=i,seed=p["seed"],records=p["records"]))
    write("growth/"+tag+"-evidence.json.gz",dict(plan=plan,points=cases,source=pin(root/"complete.json"),counts=dict(count)))
    print(tag,len(cases),count["fights"],count["rejected"],flush=True)
    return plan


def lesson():
    for tag in ("smoke","train","repeat"):
        learning(tag)
    write("growth/locked.json",read(JOB/"learn/locked.json"))
    train=scores(["train"])
    repeat=scores(["repeat"])
    write("growth/historical.json.gz",train)
    write("growth/repeat.json.gz",repeat)
    original=list(rp_eval.deltas(train+scores(["new0"])))
    index={(x["before"],x["enemy"],x["start"]):x for x in original}
    plan=read(JOB/"segments/repeat/plan.json")
    summary=[]
    for x in rp_eval.deltas(repeat):
        i=int(x["before"].split("/")[-1])
        item=plan["items"][i]
        target=plan["targets"][i]
        y=index[item["from_route"],x["enemy"],x["start"]]
        summary.append(dict(seed=x["seed"],route=item["from_route"],enemy=x["enemy"],start=x["start"],
            selected=x["start"]==target["start"] and x["enemy"]==target["enemy"],
            before=x["left"],after=x["right"],screen=y["y"],initial=x["x0"],end=x["x1"],confirm=x["y"],
            agree=x["y"]*y["y"]>0,positive=sum(v>0 for v in x["by_key"])))
    csvtable("growth/repeat.csv",summary)


def assessment():
    for tag in ("new0","new1"):
        learning(tag)
    test=export(JOB/"learn/external.json.gz","growth/external.json.gz")
    stats=rp_eval.evaluate(test["rows"])
    csvtable("growth/metrics.csv",stats["metrics"])
    csvtable("growth/enemies.csv",stats["by_enemy"])
    write("growth/deltas.json.gz",stats)
    print(len(test["rows"]),len(stats["opposing"]),flush=True)


def study(tag):
    src=JOB/"study"/tag
    done=read(src/"done.json")
    plan=read(open_pin(done["plan"]))
    groups=[]
    cold=[]
    for f in sorted((JOB/"witness"/tag).glob("*/confirmed.json")):
        cold.append(read(f))
    for ref in done["files"]:
        meta=read(open_pin(ref))
        assert meta["policy"]==plan["identity"]
        arm=meta["method"]
        seed=meta["seed"]
        data=[read(open_pin(r)) for r in meta["receipts"]]
        previous=0
        for i,t in enumerate(data):
            assert (i,seed,arm)==(t["index"],t["seed"],t["arm"])
            assert t["cpu"]>=previous and t["cpu"]-previous==t["increment"]
            previous=t["cpu"]
            assert t["inside"]==(t["cpu"]<=plan["cap"])
            if t.get("origin") is not None:
                assert t["origin"]<i
            if t["status"]=="Victory":
                assert any(x["immutable"]==t["file"] for x in cold)
        groups.append(dict(seed=seed,arm=arm,rows=data,stop=meta["reason"],cpu=meta["spent"],
                       elapsed=meta["end"]-meta["start"],stats=meta["stats"],source=ref))
    assert len(groups)==len(plan["pool"])*3
    result=curve(groups,plan["points"])
    write(tag+"/groups.json.gz",groups)
    write(tag+"/plan.json",plan)
    write(tag+"/cold.json",cold)
    write(tag+"/paired.json",result["paired"])
    csvtable(tag+"/worlds.csv",result["worlds"])
    csvtable(tag+"/curve.csv",result["summary"])
    print(tag,len(groups),len(cold),flush=True)


def audit():
    stats=[]
    for tag in ("pilot","paired"):
        for g in read(pub.OUT/tag/"groups.json.gz"):
            meta=read(open_pin(g["source"]))
            root=JOB/"audit"/tag/g["arm"]/str(g["seed"])
            totals=Counter()
            count=0
            links=[]
            for f in sorted(root.glob("*.json")):
                q=read(f)
                assert q["start"]==count and q["digest"]==sig(meta["receipts"][count:q["stop"]])
                totals.update(q["counters"])
                count=q["stop"]
                links.append(pin(f))
            assert count==len(g["rows"])==totals["verified"]+totals["technical"]
            stats.append(dict(tag=tag,seed=g["seed"],arm=g["arm"],covered=count,total=len(g["rows"]),
                              receipts=links,totals=dict(totals)))
    write("engineering/extra_checks.json.gz",stats)
    print("recounted",sum(x["covered"] for x in stats),sum(x["total"] for x in stats))


def foundation():
    engine()
    study("pilot")
    for tag in ("historical","resources","fresh0","candidates"):
        chain(tag)
    last("discover")
    export(JOB/"credit/design.json","credit/design.json")
    lesson()


def final_jobs():
    export(JOB/"siblings/locked.json","credit/siblings.json")
    for tag in (WITNESS,"tinker"):
        chain(tag)
        last(tag)
    chain("fresh1")
    selection()
    assessment()


def seal():
    audit()
    write("source/files.json",{p.name:sha(p) for p in sorted(HERE.glob("*.py"))})
    pub.close()


if __name__=="__main__":
    check()
    verify_backend()
    for action in sys.argv[1:]:
        if action=="study":
            study("paired")
        elif action=="arrivals":
            data=chain("all-arrivals")
            from rp_tables import arrivals
            csvtable("census/chains.csv",arrivals(data))
        elif action=="representatives":
            chain("per-world")
        elif action=="entries":
            from rp_tables import entry_audit,arrivals
            tables=[]
            for f in sorted((pub.OUT/"chains").glob("*.json.gz")):
                tables.extend(entry_audit(read(f)))
            csvtable("chains/combat-hp.csv",tables)
            csvtable("census/combat.csv",arrivals(read(pub.OUT/"chains/all-arrivals.json.gz"),True))
        elif action=="balance":
            import csv
            from rp_tables import final_family
            extra=chain("remaining")
            grid=list(csv.DictReader((pub.OUT/"credit/family-paired.csv").read_text().splitlines()))
            groups=[read(pub.OUT/f"chains/{tag}.json.gz") for tag in ("family","contrast","rest","hits")]
            rows=[t for group in groups+[extra] for t in group["rows"]]
            csvtable("credit/family-full.csv",final_family(grid,rows))
        else:
            dict(base=foundation,diagnostics=final_jobs,seal=seal)[action]()
