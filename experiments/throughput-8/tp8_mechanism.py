"""Freeze exact public-root restarts and analyze first-root search interventions."""
from argparse import ArgumentParser
from collections import Counter, defaultdict

from tp8_build import ROOT, open_pin, pin, read, save
from tp8_panel import ordering


def receipts(name):
    run=ROOT/name
    rows=read(run/"tp8-validated.json.gz")["rows"]
    return {r["id"]:read(open_pin(r["file"])) for r in rows}


def early(q):
    return q.get("tp8_search",{}).get("early_c",False)


def selected(q):
    return q.get("chance_override",q.get("chosen"))


def c_offer(proof,step):
    return next((r for r in proof["conditional_C"] if r["step"]==step),None)


def c_actions(c):
    return [item["path"][0] for item in c["candidates"]] if c else []


def first_root(case, body, q, category):
    proof=body["proof"]
    step=q["step"]
    trace=next((r for r in body.get("search_observation",()) if r["step"]==step),None)
    query=proof["query"] | dict(tp8_resume=proof["actions"][:step],tp8_first_only=True)
    reference=c_offer(proof,step)
    selected_no=selected(q)
    return dict(act=case["act"],tier=case["tier"], option=case["option"], source=case["source"], menu=case["menu"],
        scenario=case["scenario"], study_query=query, origin=dict(case=case["id"],step=step,tags=[category],
             actor=q["actor"],first=proof["actions"][step],quote=c_actions(reference),
             prefixes=q["prefixes"],stats=q["stats"],options=q["count"],cpu=trace["cpu_ns"] if trace else None,
             cycles=trace["thread_cycles"] if trace else None,forwards=trace["branch_forwards"] if trace else None,
             board=trace["board"] if trace else None,indices=trace["search"] if trace else None,
             picked=selected_no,path=q["options"][selected_no]["actions"] if selected_no is not None else None))


def dev_roots(name,baseline,changed):
    published=[read(ROOT/run/"tp8-validated.json.gz") for run in (baseline,changed)]
    assert published[0]["panel"]==published[1]["panel"]
    plan=read(open_pin(published[0]["panel"]))
    cases={r["id"]:r for r in plan["cases"] if (r["act"],r["tier"])==(2,"N")}
    by_key={}
    for folder,arm in ((changed,"early"),(baseline,"o96")):
        for cid,body in receipts(folder).items():
            if cid not in cases:
                continue
            proof=body["proof"]
            c_steps={r["step"] for r in proof["conditional_C"]}
            for q,obs in zip(proof["queries"],body["search_observation"],strict=True):
                assert obs["step"]==q["step"]
                index=selected(q)
                late=arm=="o96" and index is not None and obs["search"]["admitted_at"][index]>64
                unplanned=arm=="o96" and index is None and q["step"] not in c_steps
                if not (early(q) or late or unplanned):
                    continue
                tag="early" if early(q) else "late" if late else "unplanned"
                key=(cid,tuple(proof["actions"][:q["step"]]))
                row=first_root(cases[cid],body,q,tag)
                if key in by_key:
                    by_key[key]["origin"]["tags"].append(tag)
                else:
                    by_key[key]=row
    # Include every Early-C root. Other categories supply a bounded diagnostic sample.
    roots=[r for r in by_key.values() if "early" in r["origin"]["tags"] or "late" in r["origin"]["tags"]]
    roots+=sorted((r for r in by_key.values() if r["origin"]["tags"]==["unplanned"]),
                  key=lambda r:ordering("root",r["origin"]["case"],r["origin"]["step"]))[:12]
    for id,row in enumerate(roots):
        row["id"]=id
    out=ROOT/name
    out.mkdir(exist_ok=False)
    save(out/"panel.json.gz",dict(cases=roots,policy=plan["policy"],binary=plan["binary"],proof=plan["proof"],
        sources=[pin(ROOT/r/"tp8-validated.json.gz") for r in (baseline,changed)]))
    print(len(roots),dict(Counter(t for r in roots for t in r["origin"]["tags"])),flush=True)


def comparable(result,case):
    proof=result["proof"]
    q=proof["queries"][0]
    obs=result["search_observation"][0]
    assert q["step"]==obs["step"]==0 and proof["entry"]["resume"]["board"]==obs["board"]
    source=case["origin"]
    assert source["board"] is None or source["board"]==obs["board"]
    c=c_offer(proof,0)
    chosen=selected(q)
    record=dict(c=bool(c),menu=c_actions(c),actor=q["actor"],actual=proof["actions"][0],
         options=q["count"],steps=q["stats"]["steps"],early=early(q), wall_ns=q["generation_ns"],
         cpu_ns=obs["cpu_ns"],cycles=obs["thread_cycles"],forwards=obs["branch_forwards"],
         end_at=obs["search"]["admitted_at"],picked_at=obs["search"]["admitted_at"][chosen] if chosen is not None else None,
         path=q["options"][chosen]["actions"] if chosen is not None else None,quotes=c["estimates"] if c else None,
         sample_count=len(c["samples"]) if c else 0,sample_physical=sum(s["physical"] for s in c["samples"]) if c else 0,
         hp=proof["hp"],win=proof["win"],evidence=proof["entry"]["resume"]["mask"])
    return record


def root_results(panel,a,c,b):
    plan=read(ROOT/panel/"panel.json.gz")
    outcomes=[receipts(job) for job in (a,c,b)]
    assert all(set(x)=={r["id"] for r in plan["cases"]} for x in outcomes)
    output=[]
    for case in plan["cases"]:
        rows=[comparable(found[case["id"]],case) for found in outcomes]
        old,new,o64=rows
        origin=case["origin"]
        if "early" in origin["tags"]:
            assert new["early"] and new["steps"]==32 and new["actual"]==origin["first"] and new["menu"]==origin["quote"]
            assert old["steps"]>=32
            # The prefix is an exact portion of the same original O96 search.
            oq,nq=(found[case["id"]]["proof"]["queries"][0] for found in outcomes[:2])
            assert oq["prefixes"][:len(nq["prefixes"])]==nq["prefixes"]
        classification=("A_C" if old["c"] else "C_plan" if old["path"] else "B_new_endpoint" if old["options"] else "D_other")
        output.append(dict(id=case["id"],origin=origin,kind=classification,reference=old,early=new,o64=o64,
            c_menu_diff=old["c"] and new["c"] and old["menu"]!=new["menu"],
            missing_C=sorted(set(old["menu"])-set(new["menu"])) if old["c"] and new["c"] else [],
            changed_first=old["actual"]!=new["actual"]))
    path=ROOT/(panel+"-outcomes.json.gz")
    save(path,output)
    print(len(output),dict(Counter(r["kind"] for r in output if "early" in r["origin"]["tags"])),flush=True)


def conditional_panel(source, name, dose=8):
    frozen=read(ROOT/source/"panel.json.gz")
    groups=defaultdict(list)
    for summary in read(ROOT/(source+"-outcomes.json.gz")):
        tags=summary["origin"]["tags"]
        if "early" in tags and summary["c_menu_diff"]:
            groups["both_C_different_menu"].append(summary)
        if "early" in tags and summary["kind"] in {"B_new_endpoint","C_plan"}:
            groups["early_lost_endpoint"].append(summary)
        if "late" in tags and summary["reference"]["path"]!=summary["o64"]["path"]:
            groups["o64_missed_late_plan"].append(summary)
        if "unplanned" in tags:
            groups["reference_no_plan"].append(summary)
    cases=[]
    for group,rows in sorted(groups.items()):
        for summary in sorted(rows,key=lambda r:ordering("diagnosis",group,r["id"]))[:6]:
            for replicate in range(dose):
                original=frozen["cases"][summary["id"]]
                key=int.from_bytes(ordering("independent-world",group,summary["id"],replicate)[:8],"little")
                assert key!=original["scenario"].get("key")
                cases.append(original | dict(id=len(cases), study_query=original["study_query"] | {"tp8_world_key":key},
                    condition_group=group,condition_root=summary["id"],replicate=replicate))
    assert len({c["study_query"]["tp8_world_key"] for c in cases})==len(cases)
    output=ROOT/name
    output.mkdir(exist_ok=False)
    save(output/"panel.json.gz",{k:frozen[k] for k in ("policy","binary","proof")}|dict(cases=cases,dose=dose,
                source=pin(ROOT/(source+"-outcomes.json.gz")),groups=dict(Counter(r["condition_group"] for r in cases))))
    print(len(cases),"independent root/world pairs",flush=True)


def natural_conditions(name, a, c, b, dose=8):
    manifests=[read(ROOT/job/"tp8-validated.json.gz") for job in (a,c,b)]
    assert all(doc["panel"]==manifests[0]["panel"] for doc in manifests)
    panel=read(open_pin(manifests[0]["panel"]))
    files=[{r["id"]:r["file"] for r in doc["rows"]} for doc in manifests]
    groups=defaultdict(list)
    desired=("natural_C_menu", "natural_early_lost_endpoint", "natural_O64_missing_path")
    seen=Counter()
    for entry in sorted(panel["cases"],key=lambda r:ordering("natural-mechanism",r["id"])):
        id=entry["id"]
        if not all(id in sources for sources in files):
            continue
        bodies=[read(open_pin(sources[id])) for sources in files]
        baseline=bodies[0]["proof"]
        by_step={q["step"]:q for q in baseline["queries"]}
        for index,body in enumerate(bodies[1:],1):
            proof=body["proof"]
            for q in proof["queries"]:
                step=q["step"]
                if step not in by_step or baseline["actions"][:step]!=proof["actions"][:step]:
                    continue
                old=by_step[step]
                selected_index=selected(old)
                tags=[]
                if index==1 and early(q):
                    o,n=c_offer(baseline,step),c_offer(proof,step)
                    if o and c_actions(o)!=c_actions(n):
                        tags.append("natural_C_menu")
                    if old["options"]:
                        tags.append("natural_early_lost_endpoint")
                if index==2 and selected_index is not None:
                    path=old["options"][selected_index]["actions"]
                    if path not in [opt["actions"] for opt in q["options"]]:
                        tags.append("natural_O64_missing_path")
                for tag in tags:
                    seen[tag]+=1
                    if len(groups[tag])<4 and all(existing["menu"]["seed"]!=entry["menu"]["seed"] for existing in groups[tag]):
                        groups[tag].append(first_root(entry,bodies[0],old,tag))
        if all(len(groups[group])>=4 for group in desired):
            break
    cases=[]
    for tag,rows in sorted(groups.items()):
        for index,row in enumerate(rows):
            for replicate in range(dose):
                key=int.from_bytes(ordering("natural-conditional",tag,row["menu"]["seed"],row["origin"]["step"],replicate)[:8],"little")
                cases.append(row | dict(id=len(cases),study_query=row["study_query"] | {"tp8_world_key":key},
                    condition_group=tag,condition_root=index,replicate=replicate))
    if not cases:
        raise ValueError("No common-root contrast on the natural panel")
    out=ROOT/name
    out.mkdir(exist_ok=False)
    save(out/"panel.json.gz",{k:panel[k] for k in ("policy","binary","proof")}|dict(cases=cases,dose=dose,
        upstream=[pin(ROOT/job/"tp8-validated.json.gz") for job in (a,c,b)],eligibility_seen=dict(seen),
        roots=dict(Counter({tag:len(rows) for tag,rows in groups.items()}))))
    print(len(cases),"independent natural-root pairs",dict(seen),flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="command",required=True)
    freeze=sub.add_parser("freeze")
    for field in ("name","baseline","early"):
        freeze.add_argument(field)
    check=sub.add_parser("compare")
    for field in ("panel","baseline","early","o64"):
        check.add_argument(field)
    cond=sub.add_parser("condition")
    cond.add_argument("source")
    cond.add_argument("name")
    natural=sub.add_parser("natural")
    for field in ("name","baseline","early","o64"):
        natural.add_argument(field)
    args=cli.parse_args()
    assert all(s.isascii() and s.replace("-", "").isalnum() for s in vars(args).values())
    if args.command=="freeze":
        dev_roots(args.name,args.baseline,args.early)
    elif args.command=="compare":
        root_results(args.panel,args.baseline,args.early,args.o64)
    elif args.command=="natural":
        natural_conditions(args.name,args.baseline,args.early,args.o64)
    else:
        conditional_panel(args.source,args.name)
