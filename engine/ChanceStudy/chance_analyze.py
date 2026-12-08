"""Independent labels, shared-key error decomposition, and prospective online gate."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
from statistics import fmean

import numpy as np

from chance_design import DOSES, is_b, rank, room
from chance_paths import OUT, RAW, open_pin, read, save

POLICIES=("P-A","P-S","P-H")
MARGINS=(0,1,2)


def mean(values):
    return fmean(values) if values else None


def error(values):
    values=list(values)
    return dict(n=len(values),bias=mean(values),mae=mean([abs(v) for v in values]),
                rmse=sqrt(fmean(v*v for v in values)) if values else None)


def clustered(items):
    """Bootstrap source worlds with replacement, giving every included root equal weight."""
    world=defaultdict(list)
    for seed,gain in items:
        world[seed].append(gain)
    if not world:
        return dict(n=0,worlds=0,mean=None,ci=[None,None])
    totals=np.array([sum(world[s]) for s in sorted(world)])
    counts=np.array([len(world[s]) for s in sorted(world)])
    n=len(world)
    rng=np.random.default_rng(18012026)
    indices=rng.integers(n,size=(4000,n))
    samples=totals[indices].sum(1)/counts[indices].sum(1)
    return dict(n=len(items),worlds=n,mean=float(totals.sum()/counts.sum()),
                ci=np.quantile(samples,[.025,.975]).tolist())


def group(rows,key):
    buckets=defaultdict(list)
    for r in rows:
        buckets[r[key]].append(r)
    return buckets


def valid(values, n):
    return len(values)==n and all(r.get("verified") for r in values)


def stage_records(stage):
    folder=RAW/"series"/("independent-r2" if stage=="independent" else "development")
    for path in sorted(folder.glob("*.complete.json.gz")):
        record=read(path)
        if "error" in record:
            yield record
            continue
        assets=record["data"]
        result={k:read(open_pin(assets[k])) for k in ("short","select","holdout")}
        record["short"]=group(result["short"]["rows"],"policy")
        record["full"]={k:group(result[k]["rows"],"candidate") for k in ("select","holdout")}
        record["draws"]=len(result["select"]["keys"])
        record["retained_order"]=list(record["retained"])
        yield record


def dose_quote(rows, k, field="quote"):
    prefix=rows[:k]
    if valid(prefix,k) and all(field in r for r in prefix):
        return fmean(r[field] for r in prefix)
    return None


def label(group_, draws):
    return {tag:fmean(r["hp"] for r in branch) for tag,branch in group_.items() if valid(branch,draws)}


def comparisons(row):
    known={k:v["score"] for k,v in row["retained"].items()}
    retained=["F", *row["retained_order"]]
    label_={f:label(row["full"][f],row["draws"]) for f in ("select","holdout")}
    top=row["retained_order"][0]
    return retained, known, label_, top


def decisions(records, policy, k, threshold):
    out=[]
    covered=0
    skipped=0
    cost=[]
    for r in records:
        retained,known,truth,top=comparisons(r)
        hold=truth["holdout"]
        quote=dose_quote(r["short"][policy],k)
        covered+=quote is not None
        selected=top if quote is not None and known[top]-quote>threshold and (
            r["retained"][top]["eligible"] or not any(v["eligible"] for v in r["retained"].values())
        ) else "F"
        samples=r["short"][policy][:k]
        cost.append(sum(a["wall_s"]+a.get("endpoint_score_s",0) for a in samples))
        if "F" not in hold or selected not in hold:
            skipped+=1
            continue
        gain=hold[selected]-hold["F"]
        incumbent,candidate=r["full"]["holdout"]["F"],r["full"]["holdout"][selected]
        death=Counter()
        for f,d in zip(incumbent,candidate,strict=True):
            death.update(rescue=not f["terminal"]["win"] and d["terminal"]["win"],
                         added=f["terminal"]["win"] and not d["terminal"]["win"])
        out.append(dict(id=r["id"],seed=r["seed"],room=r["room"],enc=r["enc"],
                        barrier=r["barrier"]["event"]+"/"+r["barrier"]["binding"]["kind"],
                        selected=selected,gain=gain,death=death,supported=quote is not None,
                        margin=None if quote is None else known[top]-quote))
    changed=[r for r in out if r["selected"]!="F"]
    return dict(qualified=covered,total=len(records),incomparable=skipped,
                changed_positive=sum(r["gain"]>0 for r in changed),
                changed_negative=sum(r["gain"]<0 for r in changed),
                changed_tied=sum(r["gain"]==0 for r in changed),
                quote_wall_s=mean(cost),selected=sum(r["selected"]!="F" for r in out),
                paired_world_samples=sum(r["death"]["rescue"]+r["death"]["added"] for r in out),
                rescued=sum(r["death"]["rescue"] for r in out),
                added=sum(r["death"]["added"] for r in out),
                gain=clustered([(r["seed"],r["gain"]) for r in out]),
                groups={label:{**clustered([(r["seed"],r["gain"]) for r in grouped]),
                               "selected":sum(r["selected"]!="F" for r in grouped)}
                        for label,grouped in sorted(group(out,"room").items())},
                mechanisms={label:{**clustered([(r["seed"],r["gain"]) for r in grouped]),
                                   "selected":sum(r["selected"]!="F" for r in grouped)}
                            for label,grouped in sorted(group(out,"barrier").items())},
                rows=out)


def gate(records):
    # Source-world assignment is fixed before either fold is scored.
    split=lambda r:rank("development-world-split",r["seed"])[0] < 128
    train=[r for r in records if split(r)]
    validation=[r for r in records if not split(r)]
    options=[]
    for policy in POLICIES[:2]:
        for k in DOSES:
            for margin in MARGINS:
                data=decisions(train,policy,k,margin)
                del data["rows"]
                options.append(dict(policy=policy,k=k,margin=margin,**data))
    best=max((r["gain"]["mean"] or 0 for r in options),default=0)
    allowed=[r for r in options if best>0 and r["gain"]["mean"] is not None
             and r["gain"]["mean"]>0 and r["gain"]["mean"]>=best-.05]
    choice=min(allowed,key=lambda r:(r["quote_wall_s"],r["k"],-r["gain"]["mean"],r["margin"])) if allowed else None
    report=None
    passed=False
    if choice:
        report=decisions(validation,choice["policy"],choice["k"],choice["margin"])
        low=report["gain"]["ci"][0]
        passed=(low is not None and low>0 and
                all(report["groups"].get(room_,{}).get("mean",-1)>=0 for room_ in ("Elite","Boss"))
                and report["rescued"]>=report["added"])
    return dict(rule="fixed world hash split; Dev-label-holdout; tune P-A/P-S and K/0,1,2; among +0.05 HP of best choose fastest positive; validation lower95>0, Elite/Boss nonnegative and rescues>=added",
                calibrated=options,chosen=choice,validation=report,passed=passed,
                roots={"calibration":len(train),"validation":len(validation)},
                action="limited intervention" if passed else "zero-intervention shadow")


def reference_summary(records):
    choices=[]
    noise=[]
    noise_rel=[]
    for r in records:
        ids,_,truth,top=comparisons(r)
        a,b=truth["select"],truth["holdout"]
        if set(a)!=set(ids) or set(b)!=set(ids):
            continue
        chosen=max(ids,key=a.__getitem__)
        choices.append(dict(id=r["id"],seed=r["seed"],room=r["room"],choice=chosen,
                            gain=b[chosen]-b["F"],in_sample=a[chosen]-a["F"],
                            best_d=b[top]-b["F"],potential=chosen!="F"))
        noise.extend(a[k]-b[k] for k in ids)
        noise_rel.extend((a[i]-a[j])-(b[i]-b[j]) for i,j in combinations(ids,2))
    return dict(roots=len(choices),select_gain=mean([r["in_sample"] for r in choices]),
                independent_gain=clustered([(r["seed"],r["gain"]) for r in choices]),
                best_fixed_D_gain=clustered([(r["seed"],r["best_d"]) for r in choices]),
                switched=sum(r["potential"] for r in choices),fold_absolute=error(noise),
                fold_relative=error(noise_rel),rows=choices)


def quote_summary(records, policy, k, b40=False):
    abs_F,abs_all,delta,pair,mc,cheap=[],[],[],[],[],[]
    agree,sign_total,ties=0,0,0
    picks,optimal=0,0
    coverage=0
    for r in records:
        ids,known,truth,top=comparisons(r)
        long=truth["holdout"]
        field="b40" if b40 else "quote"
        v=dose_quote(r["short"][policy],k,field)
        if v is None:
            continue
        coverage+=1
        if b40:
            known={a:r["retained"][a]["b40"] for a in known}
            if any(a is None for a in known.values()):
                continue
        tie_free={"F":v,**known}
        largest=dose_quote(r["short"][policy],32,field)
        if largest is not None:
            mc.append(v-largest)
        ph=dose_quote(r["short"]["P-H"],k)
        if ph is not None and not b40:
            cheap.append(v-ph)
        if "F" in long:
            abs_F.append(v-long["F"])
        compared=[candidate for candidate in ids if candidate in long]
        abs_all.extend(tie_free[c]-long[c] for c in compared)
        for i,j in combinations(compared,2):
            prediction=tie_free[i]-tie_free[j]
            outcome=long[i]-long[j]
            pair.append(prediction-outcome)
            if i=="F" or j=="F":
                delta.append(prediction-outcome)
            if prediction!=0 and outcome!=0:
                sign_total+=1
                agree+=(prediction>0)==(outcome>0)
            else:
                ties+=1
        if set(compared)==set(ids):
            optimal+=1
            chosen=max(ids,key=tie_free.__getitem__)
            picks+=long[chosen]==max(long.values())
    return dict(coverage=coverage,roots=len(records),F_absolute=error(abs_F),all_absolute=error(abs_all),
                F_D_relative=error(delta),all_relative=error(pair),vs_K32=error(mc),vs_P_H=error(cheap),
                sign={"same":agree,"nonzero":sign_total,"ties":ties},choice={"best":picks,"total":optimal})


def endpoint_errors(records):
    c_all=[]
    c_b40=[]
    c_d=[]
    absolute_by_hp=defaultdict(list)
    relative=[]
    relative_b40=[]
    term,parity,n=0,0,0
    avg_jb,avg_b40=[],[]
    for r in records:
        same_seed,same_seed_b40=[],[]
        fshort=r["short"]["P-H"]
        ffull=r["full"]["select"]["F"]
        for idx, (short,full,matched) in enumerate(zip(fshort,ffull,r["paired_ph"])):
            n+=1
            parity+=matched
            if not matched:
                continue
            deviation=short["quote"]-full["hp"]
            same_seed.append(deviation)
            if "b40" in short:
                same_seed_b40.append(short["b40"]-full["hp"])
            if "first_c" in short:
                c_all.append(deviation)
                if "b40" in short:
                    c_b40.append(short["b40"]-full["hp"])
                hp=short["first_c"]["board"]["hp"]
                absolute_by_hp[f"{hp//20*20:02d}-{hp//20*20+19:02d}"].append(deviation)
            else:
                assert deviation==0
                term+=1
            for candidate,facts in r["retained"].items():
                row=r["full"]["select"][candidate][idx]
                if not row.get("verified"):
                    continue
                det=facts["score"]-row["hp"]
                if "first_c" in row:
                    c_d.append(det)
                relative.append(deviation-det)
                if "b40" in short and facts["b40"] is not None:
                    relative_b40.append((short["b40"]-full["hp"])-(facts["b40"]-row["hp"]))
        if len(same_seed)==r["draws"]:
            avg_jb.append(fmean(same_seed))
        if len(same_seed_b40)==r["draws"]:
            avg_b40.append(fmean(same_seed_b40))
    return dict(pairs_attempted=n,pairs_matched=parity,terminal=term,
                F_root_averaged_J_B=error(avg_jb),F_root_averaged_B40=error(avg_b40),
                J_B_C_only=error(c_all),B40_same_C_only=error(c_b40),
                D_J_B_C_only=error(c_d),F_minus_D_J_B=error(relative),F_minus_D_B40=error(relative_b40),
                J_B_F_by_C_HP={k:error(v) for k,v in sorted(absolute_by_hp.items())})


def cost(records):
    groups={}
    for policy in POLICIES:
        rows=[r for root in records for r in root["short"][policy]]
        ts=[a["wall_s"]+a.get("endpoint_score_s",0) for a in rows]
        groups[policy]=dict(n=len(rows),status=Counter(r["status"] for r in rows),
                            verified=sum(r.get("verified",False) for r in rows),physical=sum(r["physical"] for r in rows),
                            search=sum(r["search"] for r in rows),wall_s=sum(ts),p50_ms=1000*float(np.median(ts)) if ts else None,
                            p95_ms=1000*float(np.quantile(ts,.95)) if ts else None,
                            prediction_s=sum(x.get("endpoint_score_s",0) for x in rows))
    full=[a for r in records for fold in r["full"].values() for rows in fold.values() for a in rows]
    groups["full"]=dict(n=len(full),status=Counter(r["status"] for r in full),
                        verified=sum(r.get("verified",False) for r in full),physical=sum(r["physical"] for r in full),
                        search=sum(r["search"] for r in full),wall_s=sum(r["wall_s"] for r in full))
    groups["proof_batch_wall_s"]={k:sum(r["proof_seconds"][k] for r in records) for k in ("short","select","holdout")}
    groups["failed_rows"]=Counter(a.get("failure","unverified") for r in records for a in (
        [j for rows in r["short"].values() for j in rows]+
        [j for fold in r["full"].values() for rows in fold.values() for j in rows])
        if not a.get("verified"))
    return groups


def recovery(records, decisions_):
    """Describe individually repeated evidence without using it to select a policy."""
    picks={r["id"]:r["selected"] for r in decisions_["rows"] if r["selected"]!="F"}
    repeated, rows=[],[]
    for r in records:
        if r["id"] not in picks:
            continue
        d=picks[r["id"]]
        folds={}
        for name,fold in r["full"].items():
            if not (valid(fold["F"],r["draws"]) and valid(fold[d],r["draws"])):
                break
            pair=[y["hp"]-x["hp"] for x,y in zip(fold["F"],fold[d],strict=True)]
            folds[name]=clustered(list(enumerate(pair)))
        if set(folds)=={"select","holdout"}:
            evidence=folds["select"]["mean"]>0 and folds["holdout"]["ci"][0]>0
            if evidence:
                repeated.append(r["id"])
            rows.append(dict(id=r["id"],candidate=d,folds=folds,repeated=evidence))
    return dict(roots=len(rows),two_fold_positive_with_holdout_lower_positive=repeated,rows=rows)


def representation(plan):
    groups=defaultdict(Counter)
    for r in plan["representative"]:
        c=r["census"]
        metrics=dict(queries=1,B=is_b(c),no_reference=not c["has_reference"],
                     B_any_stop=not c["has_reference"] and c["count"]>=2,
                     no_complete=c["count"]==0,actor=c["choice"] is None,
                     reference_random=c["stats"]["reference_stop"] in ("unknown_draw","mechanism_rng"))
        for name in ("all",room(r["job"])):
            groups[name].update(metrics)
    return dict(groups)


def analyze(stage, lock=None, preview=False):
    obj=list(stage_records(stage))
    records=[r for r in obj if "error" not in r]
    plan=read(OUT/f"{stage}-plan.json.gz")
    result=dict(roots_planned=len(plan["roots"]),roots_completed=len(obj),roots_labelled=len(records),
                rooms=Counter(r["room"] for r in records),
                mechanisms=Counter(r["barrier"]["event"]+"/"+r["barrier"]["binding"]["kind"] for r in records),
                root_errors=[r for r in obj if "error" in r], representative=representation(plan),
                reference=reference_summary(records), cost=cost(records), endpoints=endpoint_errors(records),
                quotes={p:{str(k):quote_summary(records,p,k) for k in DOSES} for p in POLICIES},
                b40={str(k):quote_summary(records,"P-H",k,True) for k in DOSES},
                grid={f"{p}/{k}/{m}":{a:b for a,b in decisions(records,p,k,m).items() if a!="rows"}
                      for p in POLICIES for k in DOSES for m in MARGINS})
    if stage=="development":
        rule=gate(records)
        if not preview:
            destination=OUT/"online-gate.json"
            if destination.is_file():
                assert read(destination)==rule
            else:
                save(destination,rule)
        result["decision_gate"]=rule
    elif lock and lock["chosen"]:
        p,k,m=(lock["chosen"][x] for x in ("policy","k","margin"))
        evidence=decisions(records,p,k,m)
        result["locked_config"]={"policy":p,"k":k,"margin":m,"passed_dev":lock["passed"],
                                 "evidence":evidence,"descriptive_recovery":recovery(records,evidence)}
    return result


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("development","independent"))
    cli.add_argument("--preview",action="store_true")
    args=cli.parse_args()
    if args.preview and args.stage!="development":
        raise ValueError("Independent labels are read only after development freeze")
    if not args.preview:
        canonical="independent-r2" if args.stage=="independent" else "development"
        if not (OUT/f"{canonical}-run.json").is_file():
            raise RuntimeError("Stage must stop before its formal summary")
    lock=read(OUT/"online-gate.json") if args.stage=="independent" else None
    report=analyze(args.stage,lock,args.preview)
    if not args.preview:
        save(OUT/f"{args.stage}-analysis.json",report)
    print(args.stage,report["roots_labelled"],dict(report["rooms"]),report["reference"]["independent_gain"])
    if args.stage=="development":
        gate_=report["decision_gate"]
        print("gate",gate_["action"],[(k,gate_["chosen"][k]) for k in ("policy","k","margin")] if gate_["chosen"] else None)
        print("validation",gate_["validation"]["gain"] if gate_["validation"] else None)
