"""Analyze paired OLD/NEW targets and verify the two separate study archives."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from math import sqrt
from statistics import fmean, median
from time import perf_counter, time
import numpy as np

from paths22 import BOOT, CHANCE21, CLOCK, DOMAINS, HERE, RAW_BOOT, RAW_ROUTE, REPO, ROUTE, cutoff, isolation, open_pin, pin, read, save, sha
from chance_analyze import clustered
from chance_archive import references, verify
from guard import win


def estimate(records):
    by_root=defaultdict(dict)
    for r in records:
        root=r["root"]
        x=by_root[root["id"]]
        if not x:
            x.update(root=root, rows=defaultdict(list))
        for fold,rows in r["batches"].items():
            x["rows"][fold].extend(rows)
    results=[]
    for x in by_root.values():
        r=x["root"]
        cs=r["candidates"]
        ids=[c["id"] for c in cs]
        pairs=list(combinations(ids,2))
        predictions={c["id"]:c["b40"] for c in cs}
        y={}
        actual={}
        for fold,batch in x["rows"].items():
            assert all(v["verified"] for v in batch)
            for policy in ("OLD","NEW"):
                sub=[o for o in batch if o["policy"]==policy]
                y[fold,policy]={c:fmean(o["hp"] for o in sub if o["candidate"]==c) for c in ids}
                actual[fold,policy]=dict(death=fmean(not o["win"] for o in sub),
                    potions=fmean(o["settlement"]["potions"] for o in sub),
                    fairy=fmean(o["resources"]["fairy_passive"] for o in sub),
                    lizard=fmean(o["resources"]["lizard_tail_state_changed"] for o in sub),
                    guards=fmean(o["guards"] for o in sub),branch_physical=fmean(o["steps"] for o in sub))
                assert all(len({o["key"] for o in sub if o["candidate"]==c})==len(sub)//len(cs) for c in ids)
        folds=("selection","recheck")
        a,b=folds
        g={fold:{c:y[fold,"NEW"][c]-y[fold,"OLD"][c] for c in ids} for fold in folds}
        winner={(fold,policy):max(ids,key=y[fold,policy].__getitem__) for fold in folds for policy in ("OLD","NEW")}
        b40=max(ids,key=predictions.__getitem__)
        metrics={"value_shift":fmean(g[fold][c] for fold in folds for c in ids),
                 "G_difference_cross_HP2":fmean((g[a][i]-g[a][j])*(g[b][i]-g[b][j]) for i,j in pairs),
                 "G_difference_naive_HP2":fmean((g[f][i]-g[f][j])**2 for f in folds for i,j in pairs),
                 "cross_policy_winner_flip":fmean(winner[f,"OLD"]!=winner[f,"NEW"] for f in folds)}
        for target in ("OLD","NEW"):
            err={f:{c:predictions[c]-y[f,target][c] for c in ids} for f in folds}
            metrics[f"{target}/absolute_cross_HP2"]=fmean(err[a][i]*err[b][i] for i in ids)
            metrics[f"{target}/relative_cross_HP2"]=fmean((err[a][i]-err[a][j])*(err[b][i]-err[b][j]) for i,j in pairs)
            metrics[f"{target}/absolute_naive_HP2"]=fmean(v*v for f in folds for v in err[f].values())
            metrics[f"{target}/relative_naive_HP2"]=fmean((err[f][i]-err[f][j])**2 for f in folds for i,j in pairs)
            metrics[f"{target}/within_policy_winner_flip"]=float(winner[a,target]!=winner[b,target])
            metrics[f"{target}/mean_terminal_HP"]=fmean(y[f,target][c] for f in folds for c in ids)
            metrics[f"{target}/select_B40_gain"]=fmean(y[f,target][b40]-y[f,target]["deployed"] for f in folds)
            for selector in ("OLD","NEW"):
                metrics[f"{target}/select_{selector}_gain"]=fmean(y[j,target][winner[i,selector]]-y[j,target]["deployed"]
                                                               for i,j in (folds,folds[::-1]))
            metrics[f"{target}/NEW_choice_minus_OLD_choice"]=fmean(y[j,target][winner[i,"NEW"]]-y[j,target][winner[i,"OLD"]]
                                                                for i,j in (folds,folds[::-1]))
            for name in actual[a,target]:
                metrics[f"{target}/{name}"]=fmean(actual[f,target][name] for f in folds)
        for name in ("absolute_cross_HP2","relative_cross_HP2","death","potions","fairy","lizard","guards","branch_physical"):
            metrics[f"NEW-minus-OLD/{name}"]=metrics[f"NEW/{name}"]-metrics[f"OLD/{name}"]
        metrics["pair_sign_changes_across_policies"]=fmean((y[f,"OLD"][i]>y[f,"OLD"][j])!=(y[f,"NEW"][i]>y[f,"NEW"][j])
                                                           for f in folds for i,j in pairs)
        public=[dict(candidate=c, B40=predictions[c], old=fmean(y[f,"OLD"][c] for f in folds),
                     new=fmean(y[f,"NEW"][c] for f in folds), lift=fmean(g[f][c] for f in folds)) for c in ids]
        results.append(dict(root=r["id"],seed=r["seed"],room=r["room"], metrics=metrics, public=public,
                            winners={f+"/"+p:c for (f,p),c in winner.items()}))
    return results


def figures(results):
    if not results:
        return {}
    output={}
    for name in ("Elite","Boss","Hard"):
        rows=[r for r in results if name=="Hard" or r["room"]==name]
        if not rows:
            continue
        def observe(metric):
            # Missing whole roots may leave unequal Elite and Boss sizes. Keep the Hard room estimand equal.
            if name=="Hard":
                n=Counter(r["room"] for r in rows)
                if set(n)=={"Elite","Boss"}:
                    from analysis1 import clustered_hard
                    return clustered_hard([dict(entry=dict(job=dict(seed=r["seed"],room=r["room"]))) for r in rows],
                                          [r["metrics"][metric] for r in rows])
            return clustered([(r["seed"],r["metrics"][metric]) for r in rows])
        stats={k:observe(k) for k in rows[0]["metrics"]}
        for target in ("OLD","NEW"):
            for kind in ("absolute","relative"):
                k=f"{target}/{kind}_cross_HP2"
                val=stats[k]["mean"]
                stats[k]["rmse_HP"] = sqrt(val) if val>=0 else None
        output[name]=dict(roots=len(rows),metrics=stats)
    return output


def diagnosis():
    base=read(BOOT/"diagnosis-base.json")
    records={}
    output={}
    for tier in ("base","extend"):
        path=BOOT/f"diagnosis-{tier}.json"
        if not path.exists():
            continue
        manifest=read(path)
        rows=[read(open_pin(r)) for r in manifest["files"]]
        ok={r["root"]["id"]:r for r in rows if r["summary"].get("qualified")}
        if tier=="base":
            records=ok
            selected=list(ok.values())
        else:
            common=records.keys()&ok.keys()
            selected=[v for k in sorted(common) for v in (records[k],ok[k])]
        stats=estimate(selected)
        output[tier]=dict(roots=len(stats),statistics=figures(stats),root_values=stats,raw=sha(path),
            slot_failure=dict(Counter(f for r in rows for f in r["summary"].get("slot_failures",{}))),
            wall=manifest["wall_s"], proofs=sum(r["summary"].get("proofs",0) for r in rows),
            nested=sum(r["summary"].get("nested",0) for r in rows),rejected=sum(r["summary"].get("rejected",0) for r in rows))
    assert output["base"]["roots"]==base["certified"]
    save(BOOT/"diagnosis-analysis.json",output)


def route_profile():
    progress=read(ROUTE/"act-progress.json")
    totals=defaultdict(Counter)
    room_trajectories=defaultdict(lambda:defaultdict(Counter))
    for wave in progress["waves"]:
        if not wave["complete"]:
            continue
        for arm,files in wave["execution"].items():
            count=totals[arm]
            for ref in files:
                for r in read(open_pin(ref))["rows"]:
                    data=r["result"]
                    if "world" not in r:
                        continue
                    count["worlds"]+=1
                    count["outer_wall_s"]+=data["wall_s"]
                    count.update({"native_"+k:v for k,v in data["native_profile"].items()})
                    count.update({"host_"+k:v for k,v in data["host"].items() if isinstance(v,(float,int))})
                    for evaluator, val in data["host"]["C_score"].items():
                        count.update({evaluator+"_"+k:v for k,v in val.items()})
                    for rtype in ("b","c"):
                        for q in data[rtype+"_receipts"]:
                            for sample in q["samples"]:
                                count[rtype+"_samples"]+=1
                                count.update({rtype+"_native_"+k:v for k,v in sample["native_profile"].items()})
                    for fight in r["world"]["settled"]:
                        room=fight["room"] if fight["room"] in ("Elite","Boss") else "Ordinary" if fight["room"] in ("Weak","Normal","Ordinary") else "Unknown"
                        room_trajectories[arm][room].update(fights=1,won=int(fight["win"]),
                            entry_HP=fight["entry"],terminal_HP=fight["hp"],loss=fight["entry"]-fight["hp"],potions=fight["potions"])
    finished=[w["deployment"] for w in progress["waves"] if w["complete"]]
    bootstrap={}
    if finished:
        size=len(finished)
        draws=np.random.default_rng(18022226).integers(size,size=(4000,size))
        for a,b in (("B2-NB","B2"),("B2-NBC","B2-NB"),("B2-NBC","B2")):
            x=np.asarray([d[a] for d in finished]); y=np.asarray([d[b] for d in finished])
            rr=x[draws].sum(1)/y[draws].sum(1)-1
            bootstrap[a+"-"+b]=dict(batches=size,point=float(x.sum()/y.sum()-1),ci=np.quantile(rr,[.025,.975]).tolist())
    save(ROUTE/"act-profile.json",dict(arms=totals,paired_batch_wall=bootstrap,room_trajectories=room_trajectories,
         source=sha(ROUTE/"act-progress.json")))


def direct_plan():
    source=ROUTE/"act-results.json"
    result=read(source)
    pair=result["comparisons"]
    positive=lambda name:pair[name]["clear"]["ci"][0]>0
    candidate=None
    if positive("B2-NBC-B2") and positive("B2-NBC-B2-NB"):
        candidate="B2-NBC"
    elif positive("B2-NB-B2"):
        candidate="B2-NB"
    elif positive("B2-NBC-B2"):
        candidate="B2-NBC"
    recent=[w for w in read(ROUTE/"act-progress.json")["waves"] if w["complete"]][-6:]
    required=1.2*median(w["wall"]/len(w["seeds"]) for w in recent)*DOMAINS["direct"][1]
    remaining=cutoff("assignment")-time()
    ok=candidate is not None and required+240<=remaining and result["complete_common"]>=2048
    save(ROUTE/"direct-decision.json",dict(rule=sha(ROUTE/"direct-rule.json"),primary=sha(source),selected=candidate,
        eligible=ok,forecast_conservative_s=required,remaining_s=remaining,reference="J0",direct_worlds=DOMAINS["direct"][1]))
    if ok:
        save(ROUTE/"direct-design.json",dict(arms=["J0",candidate],decision=sha(ROUTE/"direct-decision.json"),
            formal_role="new independent direct comparison, archived separate from primary three-arm analysis"))
    print("direct eligible",ok,candidate,round(required),round(remaining),flush=True)


def precision_plan():
    base=BOOT/"diagnosis-base.json"
    production=BOOT/"production-allocation.json"
    b=read(base)
    g=read(production)
    route=read(ROUTE/"act-progress.json")
    waves=[w for w in route["waves"] if w["complete"]]
    recent=waves[-5:]
    allocated=sum(len(w["seeds"]) for w in waves)
    route_left=max(0,DOMAINS["act"][1]-allocated)*median(w["wall"]/len(w["seeds"]) for w in recent)
    diagnostic=1.30*b["wall_s"]
    remaining=cutoff("assignment")-time()
    ok=b["allocated"]==b["planned"] and b["planned"]==128 and max(diagnostic,1.2*route_left)+520<remaining
    save(BOOT/"precision-decision.json",dict(passed=ok,base=sha(base),production=sha(production),
        production_scheduled=g["target_worlds"],route_current=allocated,route_forecast_s=route_left,
        same_roster_extension_s=diagnostic,remaining_s=remaining,dose="16+16 by appending eight keys to each fold",
        criterion="complete base allocations and sufficient protected throughput; no terminal labels used"))
    print("precision eligible",ok,round(diagnostic),round(route_left),round(remaining),flush=True)


def direct_nb_plan():
    primary=ROUTE/"act-results.json"
    source=read(primary)
    pair=source["comparisons"]["B2-NB-B2"]
    measured=read(ROUTE/"direct-results.json")
    # Use the slower completed NBC/J0 direct comparison as the provision for NB/J0.
    forecast=1.25*measured["wall_s"]
    remaining=cutoff("assignment")-time()
    accepted=pair["meets_route_gate"] and source["complete_common"]>=2048 and forecast+240<remaining
    save(ROUTE/"direct-nb-decision.json",dict(primary=sha(primary),experienced_cost=sha(ROUTE/"direct-results.json"),
        eligible=accepted,expected_s=forecast,remaining_s=remaining,reference="J0",challenger="B2-NB",
        rationale="validate the deployment candidate directly against the frozen formal baseline",
        panel=DOMAINS["direct-nb"],isolation=isolation()))
    if accepted:
        save(ROUTE/"direct-nb-design.json",dict(arms=["J0","B2-NB"],decision=sha(ROUTE/"direct-nb-decision.json"),
            formal_role="new independent direct confirmation of the lower-cost deployment candidate"))
    print("B2-NB direct eligible",accepted,round(forecast),round(remaining),flush=True)


def inventory_audit():
    path=BOOT/"production-results.json"
    plan=read(path)
    groups=Counter()
    natural=Counter()
    following=Counter()
    resolved=Counter()
    sample_reject=Counter()
    field=Counter()
    encounter=Counter()
    resource=Counter()
    native_cases=0
    per_world=set()
    bytes_inventory=0
    for ref in plan["files"]:
        item=read(open_pin(ref))
        s=item["summary"]
        seed=s["seed"]
        assert seed not in per_world
        per_world.add(seed)
        bytes_inventory+=ref["bytes"]
        resolved[s["status"]]+=1
        if not s["verified"] or s["status"] not in ("Death","Boss1Clear"):
            assert not item["groups"] and not item["N"]
        sample_reject.update(s.get("rejected",{}))
        tries=set()
        for g in item["groups"]:
            r=g["root"]
            assert r["seed"]==seed and len(r["candidates"])==len(g["proof"])==4
            assert g["continuation"]=="GB2 Hard" and g["source_policy"]=="GB2"
            assert all(x["pass_"] for x in g["proof"])
            assert len({x["id"] for x in r["candidates"]})==4
            assert r["natural"]["hp"]>0 if r["natural"]["victory"] else r["natural"]["hp"]==0
            for b in r["candidates"]:
                key=tuple(r["job"]["prefix"]+b["path"])
                assert key not in tries
                tries.add(key)
            groups[g["room"]]+=1
            encounter[g["enc"]]+=1
            for r in g["alternatives"]:
                assert r["verified"] and r["status"] in ("Death","BattleVictory","Boss1Clear") and r["proof"]
                assert r["hp"]>0 if r["win"] else r["hp"]==0
                resource["active_potions"]+=r["resources"]["active"]
                resource["fairy"]+=r["resources"]["fairy_passive"]
                resource["lizard"]+=r["resources"]["lizard_tail_state_changed"]
                resource["guard"]+=r["guards"]
                native_cases+=1
                for q in r["optional_b_receipts"]:
                    for part in q["samples"]:
                        if part.get("failure"):
                            sample_reject[part["failure"]]+=1
                            field.update(part.get("rejected_public_fields",[]))
                        else:
                            assert part["verified"]
        for c in item["N"]:
            assert c["C"]["phase"]=="PlayerTurnStart" and c["C"]["hp"]>0
            target=natural if c["provenance"]=="actual natural C" else following
            target[c["room"]]+=1
    assert dict(groups)==plan["groups"] and natural+following==Counter(plan["N"])
    assert native_cases==3*sum(groups.values())
    save(BOOT/"production-admission.json",dict(manifest=sha(path),worlds=len(per_world),outcomes=resolved,
        groups=groups,balanced_Hard=2*min(groups.values()),verified_alternatives=native_cases,
        natural_N=natural,following_N=following,resources=resource,encounters=encounter,bytes_inventory=bytes_inventory,
        failed_samples=sample_reject,failed_public_fields=field))


def sources():
    exact={}
    def check(role, seeds):
        lo,n=DOMAINS[role]
        ids=set(seeds)
        assert all(lo<=s<lo+n for s in ids)
        assert all(not (ids & s) for s in exact.values())
        exact[role]=ids

    check("engineering",[r["seed"] for r in read(ROUTE/"engineering.json")["rows"]])
    for role in ("act","direct","direct-nb"):
        path=ROUTE/f"{role}-lock.json"
        if path.exists():
            check(role,read(path)["seeds"])
    plan=BOOT/"diagnosis-plan-r2.json.gz"
    if plan.exists():
        a=read(plan)
        check("diagnosis",[int(f["path"].rsplit("/",1)[-1].split(".")[0]) for f in a["references"]])
        assert set(r["seed"] for r in a["chosen"])<=exact["diagnosis"]
    production=BOOT/"production-results.json"
    if production.exists():
        check("production",[r["seed"] for r in read(production)["summaries"]])
    return dict(**isolation(), actual={k:len(v) for k,v in exact.items()},
                audited_source_count=sum(map(len,exact.values())), previous=sha(CHANCE21/"archive.json"))


def provenance():
    docs=("rep-18-chance-2.1-results","rep-18-chance-2.1-contract","rep-18-chance-2-results",
          "rep-18-chance-1-results","rep-17-capacity-1e-results","rep-17-capacity-review-results",
          "rep-14-loop-2-large-results","rep-15-portfolio-5c-contract","rep-12-temp-2b-research-contract",
          "rep-17-capacity-1e-contract")
    prior=read(CHANCE21/"act-results.json")
    b2=prior["comparisons"]["B2-J0"]
    assert b2["promotion_supported"] and prior["assigned"]==4096
    assert round(b2["clear"]["mean"]*100,2)==2.27 and round(b2["deployment_wall_change"]*100,2)==6.39
    ordinary=read(CHANCE21/"online-battle.json")["statistics"]["Ordinary"]["pairs"]["C-A"]["gain"]
    assert round(ordinary["mean"],3)==0.979
    capacity=read(REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")
    historic=read(REPO/"experiments/m1-rep-12h-night/protocol.json")["assets"]
    pins=verify([*references(capacity),*references(historic),*references(read(CHANCE21/"build-r3.json"))])
    record=dict(contract_year=2026,source_isolation=isolation(),
                input_documents={f"docs/m1-{d}.md":sha(REPO/"docs"/f"m1-{d}.md") for d in docs},
                historical_B2=b2,historical_ordinary_BC=ordinary,route=capacity,pinned=list(pins.values()),
                previous_guard=sha(CHANCE21/"terminal-common-cap-detail.json"),clock=CLOCK)
    save(ROUTE/"provenance.json",record)
    save(BOOT/"provenance.json",dict(source=sha(ROUTE/"provenance.json"),old=historic["value"],
        new=capacity["hard"],route=capacity,inputs=record["input_documents"],clock=CLOCK))


def archive(which):
    t=perf_counter()
    assert time()<cutoff("absolute")
    dst,raw,prefix=(ROUTE,RAW_ROUTE,"m1-rep-18-chance-2.2") if which=="route" else (BOOT,RAW_BOOT,"m1-rep-19-bootstrap-0")
    save(dst/"source-isolation.json",sources())
    ext=[]
    jobs=[]
    for file in sorted((dst/"jobs").glob("*.json")):
        r=read(file)
        assert r["active_after"]==0 and win.process_identity(r["pid"])!=r["process_identity"]
        assert r["deadline"]==cutoff("hard")
        keys=("module","args","pid","start","stop","exit","forced","active_after","deadline_fired","peak_mb","cpu")
        log=pin(raw/r["log"])
        ext.append(log)
        jobs.append(dict(**{k:r[k] for k in keys},file=file.relative_to(REPO).as_posix(),sha256=sha(file),log=log))
    assert not list(raw.glob("tmp*")),"recover remaining scratch before archive"
    receipted={j["log"]["path"].rsplit("/",1)[-1] for j in jobs}
    unreceipted=[pin(f) for f in sorted(raw.glob("*.log")) if f.name not in receipted]
    ext.extend(unreceipted)
    local=[f for f in dst.rglob("*") if f.is_file() and f.name not in ("external-index.json.gz","archive.json")]
    for f in local:
        if f.name.endswith((".json",".json.gz")):
            ext.extend(references(read(f)))
    indexed=verify(ext)
    for f in sorted(raw.rglob("*")):
        if not f.is_file() or f.name.endswith((".writing",".partial")):
            continue
        r=pin(f)
        assert r["path"] not in indexed or indexed[r["path"]]["sha256"]==r["sha256"]
        indexed[r["path"]]=r
    index=dst/"external-index.json.gz"
    save(index,sorted(indexed.values(),key=lambda r:r["path"]))
    docs=[REPO/"docs"/f"{prefix}-{stem}.md" for stem in ("contract","results")]
    workspace=local+docs+[index]+[f for f in HERE.glob("*.py")]
    from hashlib import sha256
    record=dict(archived=datetime.now().astimezone().isoformat(),clock=CLOCK,active=0,jobs=jobs,
        unreceipted_interrupted_logs=unreceipted,
        cpu_s=sum(j["cpu"] for j in jobs),peak_mb=max(j["peak_mb"] for j in jobs),updates=0,official="J-B-2048",
        external_files=len(indexed),external_bytes=sum(r.get("bytes",0) for r in indexed.values()),external_index=sha(index),
        workspace={f.relative_to(REPO).as_posix():sha(f) for f in workspace},
        normalized_lf={f.relative_to(REPO).as_posix():sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                       for f in workspace if f.suffix in (".md",".py",".json")}, elapsed=perf_counter()-t)
    save(dst/"archive.json",record)
    print(which,len(jobs),"drained jobs",len(indexed),"external pins",round(record["elapsed"],2),flush=True)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("action",choices=("provenance","diagnosis","profile","direct-plan","direct-nb-plan","precision-plan","inventory",
                                     "archive-route","archive-bootstrap"))
    args=p.parse_args().action
    if args=="provenance":
        provenance()
    elif args=="diagnosis":
        diagnosis()
    elif args=="profile":
        route_profile()
    elif args=="direct-plan":
        direct_plan()
    elif args=="direct-nb-plan":
        direct_nb_plan()
    elif args=="precision-plan":
        precision_plan()
    elif args=="inventory":
        inventory_audit()
    else:
        archive(args.split("-",1)[1])
