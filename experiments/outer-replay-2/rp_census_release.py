"""Join the all-final census by original arm, seed and attempt, including zeroes."""
from rp_release2 import *
from collections import defaultdict


def census():
    folder=JOB/"census"
    done=read(folder/"complete.json")
    selection=read(open_pin(done["selected"]))
    groups=read(pub.OUT/"paired/groups.json.gz")
    assigned={t["file"]["sha256"] for g in groups for t in g["rows"] if t["status"] in ("Death","Victory")
              and len(t.get("marks",[]))==2}
    checked=selection["all"]
    assert assigned=={t["ref"]["sha256"] for t in selection["items"]} and len(checked)==len(selection["items"])
    all_rows=[]
    by=defaultdict(list)
    links=[]
    keyspace={}
    for ref in checked+done["confirmation"]:
        item=read(open_pin(ref))
        trials=[read(open_pin(p)) for p in item["records"]]
        assert sum(t["win"] for t in trials)==item["wins"] and item["n"]==len(trials)
        assert item["ref"]["sha256"] in assigned
        assert len({t["state"] for t in trials})==1
        for t in trials:
            assert t["actor"]==t["seed"]==item["seed"] and t["origin"]==item["ref"]
            addr=item["seed"],item["fold"],t["index"]
            assert keyspace.setdefault(addr,t["key"])==t["key"]
        line={k:v for k,v in item.items() if k not in ("receipt","records","ref")}
        line["state"]=trials[0]["state"]
        by[item["fold"],item["arm"],item["seed"],item["status"],item["inside"]].append(line)
        all_rows.append(line)
        links.append(dict(link=ref,item=item,rows=trials))
    assert len(keyspace)==len(set(keyspace.values()))
    assert len(checked)==sum(t["fold"]=="trial" for t in all_rows)
    assert {t["key"] for t in all_rows if t["fold"]=="holdout"}==set(selection["keys"])
    records=[]
    for (fold,arm,seed,status,inside),data in sorted(by.items()):
        records.append(dict(fold=fold,arm=arm,seed=seed,status=status,inside=inside,n=len(data),
            states=len({x["state"] for x in data}),keys=data[0]["n"],any=sum(v["wins"]>0 for v in data),
            wins=sum(v["wins"] for v in data),trials=sum(v["n"] for v in data),
            top=max(v["wins"] for v in data),cost=sum(v["cost"] for v in data)))
    history=[]
    for phase,items in [("worlds",[t for g in read(ONE/"results/search/groups.json.gz") for t in g["rows"]]),
                        ("followup",[t for g in read(ONE/"results/witnesses/branches.json.gz").values() for t in g["rows"]])]:
        for t in items:
            if t["status"]=="Death" and len(t.get("marks",[]))==2:
                history.append(dict(phase=phase,trace=t["trace"],ref=t.get("file",t.get("ref"))))
    write("census/plan.json",read(open_pin(selection["plan"])))
    write("census/ledger.json.gz",dict(source=pin(folder/"complete.json"),records=links,summary=records))
    csvtable("census/routes.csv",all_rows)
    csvtable("census/worlds.csv",records)
    write("census/history.json.gz",dict(records=history,unique=len({q["trace"] for q in history})))
    print("census",len(checked),len(done["confirmation"]),records,flush=True)


def highlight():
    source=JOB/"study/paired/H/1926197246"
    index=404
    path=[]
    while True:
        r=read(source/f"{index:05}.receipt.json")
        path.append({k:r.get(k) for k in ("index","source","origin","cpu","lineage","back","changes","seed","marks","file")})
        if r["source"]!="evolve":
            break
        index=r["origin"]
    entries={}
    arms=read(JOB/"siblings/locked.json")["rows"]
    files={r["name"]:r["ref"] for r in arms}
    files.update({r["control"]:r["original"] for r in arms})
    for key,ref in files.items():
        w=read(open_pin(ref))["world"]
        controls=[]
        for t in w["rows"]:
            if t["step"]<442:
                continue
            controls.append(dict(step=t["step"],floor=t["ov_pre"]["floor"],action=t["menu"][t["action"]],
                options=t["offers"].get("options",[]),hp=t["ov_pre"]["hp"]))
        battles=[]
        for f in w["settled"][-3:]:
            prev=next(t["ov_pre"] for t in w["rows"] if t["step"]==f["entry_step"]-1)
            battles.append(dict(before=prev,enemy=f["enc"],entry=f["entry"],exit=f["hp"],won=f["win"]))
        entries[key]=dict(ref=ref,steps=controls,battles=battles)
    assert len(entries)==4 and path[0]["index"]==404
    write("paired/turning.json.gz",dict(line=list(reversed(path)),branches=entries))


def prior():
    rows=last("prior")
    spec=read(JOB/"credit/prior/plan.json")
    assert len(spec["settings"])*4==len(rows)
    groups=defaultdict(list)
    by={t["key"]:t for t in spec["settings"]}
    for t in rows:
        x=by[t["candidate"]]
        assert x["ref"]==t["origin"] and x["seed"]==t["seed"]
        groups[x["arm"],x["seed"],x["inside"]].append(t)
    table=[]
    for (arm,seed,inside),g in sorted(groups.items()):
        table.append(dict(arm=arm,seed=seed,inside=inside,routes=len(g)//4,trials=len(g),
                     wins=sum(t["win"] for t in g),any=len({t["candidate"] for t in g if t["win"]})))
    csvtable("shuffle/prior-worlds.csv",table)
    print("prior",len(rows),sum(t["win"] for t in rows))


def family():
    data=export(JOB/"family/selected.json","credit/family.json.gz")
    plan=export(JOB/"family/plan.json","credit/family-plan.json")
    refs=data["trials"]
    trials=[dict(read(open_pin(f)),candidate=open_pin(f).parent.name) for f in refs]
    write("credit/family-shuffles.json.gz",trials)
    assert len(trials)==4*sum(len(t["marks"])==2 for t in data["rows"])
    table=[]
    for t in data["rows"]:
        a=[x for x in trials if x["candidate"]==t["key"]]
        if len(t["marks"])==2:
            assert len(a)==4 and sum(x["win"] for x in a)==t["wins"]
        assert (t["cold"] is not None)==(t["status"]=="Victory")
        m=t["marks"]
        table.append(dict(key=t["key"],picks=t["picks"],fallback=t["fallback"],status=t["status"],
            first=m[0]["z"] if m else None,last=m[1]["z"] if len(m)==2 else None,
            hp=m[1]["hp"] if len(m)==2 else None,shuffle=t.get("wins"),progress=t.get("stable"),cost=t["cost"]))
    csvtable("credit/family.csv",table)
    if data["chosen"]:
        all_keys={}
        by_key=defaultdict(dict)
        for tag in ("family","contrast","rest","hits"):
            for t in chain(tag)["rows"]:
                addr=t["tag"],t["index"]
                assert all_keys.setdefault(addr,t["key"])==t["key"]
                by_key[t["candidate"]].setdefault(t["tag"],[]).append(t)
            if tag!="hits":
                for t in last(tag):
                    addr="shuffle",t["index"]
                    assert all_keys.setdefault(addr,t["key"])==t["key"]
                    by_key[t["candidate"]].setdefault("shuffle",[]).append(t)
        merged=[]
        for t in table:
            if t["last"] is None:
                continue
            sub=by_key[t["key"]]
            v=sub["shuffle"]
            a=sub["family-screen"]
            b=sub.get("family-verify",[])
            assert len(a)==16 and len(v)==24 and len(b) in (0,48)
            assert not t["shuffle"] or len(b)==48
            merged.append(dict(**t,independent=sum(x["win"] for x in v),
                 mean_z=fmean(x["mark"]["z"] for x in v),first16=sum(len(x["bouts"])==2 for x in a),
                 chain16=sum(x["win"] for x in a),confirmed=len(b),
                 first48=sum(len(x["bouts"])==2 for x in b) if b else None,
                 chain48=sum(x["win"] for x in b) if b else None))
        csvtable("credit/family-paired.csv",merged)
        print(len(merged),"reached the last boss")


if __name__=="__main__":
    check()
    for arg in sys.argv[1:]:
        dict(prior=prior,census=census,highlight=highlight,family=family)[arg]()
