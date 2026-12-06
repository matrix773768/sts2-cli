"""Round-robin orchestration for the three independent closed-loop chains."""
from collections import Counter
from pathlib import Path
from statistics import fmean,median
from time import perf_counter,time
import sys

import numpy as np
import torch

from loop1_paths import EXTENSION,OUT,RAW,REPO,ARMS,ROOMS,cutoff,open_pin,pin,read,save,sha
from loop1_play import pool,process
from loop1_roster import bound_plan,catalog,plan
from loop1_fit import development,fit,make_cache,setup,LR,WEIGHT_DECAY,EPOCHS,GROUP_BATCH,NATURAL_BATCH
from loop1_eval import eligible,evaluate,improve,panel_plan,safety
from runtime_audit import identity
from pipeline import digest

PILOT_FACTORS={"Ordinary":2.3,"Elite":1.6,"Boss":1.45}
FACTORS={"Ordinary":1.90,"Elite":1.10,"Boss":1.10}
PILOT=64


def rows_from(refs):
    return [r for f in refs for r in read(open_pin(f))["rows"]]


def produce(work,arm,gen,weight,design,stage,stop):
    pilot=stage=="pilot"
    name=f"pilot-{arm}" if pilot else f"gen-{gen:02}-{arm}"
    dest=OUT/f"{name}-production.json"
    policy=dict(arm=arm,gen=gen,roll=ARMS[arm],kind="production",weight=weight)
    files_root=(f"pilot/{arm}" if pilot else f"production/{arm}/{gen:02}")
    if dest.exists():
        info=read(dest)
        assert info["policy"]==policy and info["plan"]==digest(design)
        return info,rows_from(info["files"])
    refs,cost=process(work,files_root,policy,design["entries"],True,stop,progress=OUT/f"{name}-producing.json")
    actual=rows_from(refs)
    assert len({r["seed"] for r in actual})==len(actual)
    by=Counter(r["provenance"]["room"] for r in actual if "group" in r)
    coverage=Counter(r["provenance"]["room"] for r in actual)
    work_s=sum(read(open_pin(f))["work_seconds"] for f in refs)
    done=dict(policy=policy,files=refs,cost=cost,worlds=len(actual),plan=digest(design),attempted=coverage,
              qualified=by,required=design["quotas"],worker_seconds=work_s,complete=len(actual)==len(design["entries"]))
    if done["complete"]:save(dest,done)
    print("produce",stage,arm,gen,len(actual),dict(by),round(cost["wall"],1),flush=True)
    return done,actual


def pilot_produce():
    stage=bound_plan(PILOT,0,set(),PILOT_FACTORS)
    assert stage
    base=identity()["weight"]
    with pool() as work:
        for arm in ("FIX","LOOP-H"):
            produce(work,arm,0,base,stage,"pilot",cutoff("production"))


def select(rows,desired):
    counts=Counter()
    chosen=[]
    for row in rows:
        a=row.get("group")
        room=row["provenance"]["room"]
        if a is None or counts[room]>=desired[room]:continue
        counts[room]+=1
        chosen.append(a["root"]["id"])
    return chosen,dict(counts)


def make_training(arm,gen,info,rows,design,learning,prior,history,stage,probe=False):
    tick=perf_counter()
    chosen,coverage=select(rows,design["quotas"])
    if coverage!=design["quotas"]:
        return None,dict(reason="insufficient_qualified_roots",actual=coverage,planned=design["quotas"])
    file=OUT/(f"pilot-{arm}-learning.json" if stage=="pilot" else f"gen-{gen:02}-{arm}-learning.json")
    if file.exists():
        q=read(file)
        assert q["selected"]==chosen and q["learning"]["state_parent"]==learning
        return q,None
    recipe=dict(production=info["files"],selected=chosen,identity=info["policy"])
    packed=RAW/"features"/stage/arm/f"gen-{gen:02}.pt"
    cache,ref=make_cache(packed,rows,set(chosen),recipe)
    stats=fit(arm,gen,cache,ref,learning,prior,history,stage,restore_probe=probe)
    selected=set(chosen)
    groups=[x["group"] for x in rows if "group" in x and x["group"]["root"]["id"] in selected]
    all_groups=[x["group"] for x in rows if "group" in x]
    hp=[fmean(v) for q in cache["groups"] for v in q["y"]]
    abs_d=[abs(fmean(q["y"][0])-fmean(q["y"][1])) for q in cache["groups"]]
    signed=[fmean(q["y"][1])-fmean(q["y"][0]) for q in cache["groups"]]
    mixed=Counter(a["mix"]["mode"] for a in groups)
    alternates=Counter("positive" if d>0 else "negative" if d<0 else "tie" for d in signed)
    x=dict(features=ref,selected=chosen,coverage=coverage,fresh=sum(r["provenance"]["origin"]=="fresh" for r in rows),
           source_count=len(rows),root_status=Counter(r.get("no_group") or "eligible" for r in rows),
           natural_fights=len(cache["natural"]),natural_C=sum(len(n["ids"]) for n in cache["natural"]),
           conditionals=sum(len(a["labels"]) for a in groups),produced_conditionals=sum(len(a["labels"]) for a in all_groups),
           nominal_slots=8*len(groups),qualified_total=len(all_groups),
           verified_conditionals=sum(z["verified"] for a in all_groups for z in a["labels"]),
           verified_naturals=sum(r["verified"] for r in rows),mode=mixed,
           redundancy=sum(a["mix"]["redundancy"] for a in groups),
           mechanism_axes=[sum(g["mix"]["mechanisms"][i]>0 for g in groups) for i in range(5)],
           score_gap_p10_p50_p90=np.quantile([a["mix"]["score_gap"] for a in groups],[.1,.5,.9]).tolist(),
           outcomes=alternates,mean_abs_pair_HP=fmean(abs_d),mean_signed_pair_HP=fmean(signed),
           large_negative=sum(d<=-4 for d in signed),mean_terminal_HP=fmean(hp),
           root_c=sum(t>=0 for r in cache["groups"] for t in r["c"]),
           natural_search={k:sum(r["search"][k] for r in rows) for k in ("zero","single","deploy","queries","reference")},
           encoding_s=cache["seconds"],wall=perf_counter()-tick,learning=stats)
    save(file,x)
    return x,None


def pilot_fit():
    stamp=OUT/"engineering.json"
    if stamp.exists():return read(stamp)
    t=perf_counter()
    setup()
    base=identity()["weight"]
    design=read(OUT/"pilot-plan.json")
    panels,subset=panel_plan()
    historical=development()
    summaries={}
    for arm in ("FIX","LOOP-H"):
        prod_name=OUT/f"pilot-{arm}-production.json"
        info=read(prod_name)
        # Initial producer derives the plan even if the old receipt precedes this ledger format.
        if "plan" not in info:
            info=dict(info,plan=digest(design),required=design["quotas"])
        rows=rows_from(info["files"])
        learned,why=make_training(arm,0,info,rows,design,base,False,historical,"pilot",probe=True)
        assert learned is not None,why
        summaries[arm]=dict(production=info,learning=learned)
    short={name:entries[:12] for name,entries in subset.items()}
    slate=plan(0,catalog(),16,{r["seed"] for r in design["entries"]},PILOT_FACTORS)
    assert slate
    save(OUT/"pilot-next-plan.json",slate)
    next_gen={}
    with pool() as work:
        parity=evaluate(work,dict(arm="J-B",gen=0,weight=base,roll=96,frozen_parity=True),
                        panels,short,"pilot-parity",cutoff("training"))
        assert sum(v["verified"] for v in parity["panels"].values())==24
        # Identical O32 slate. FIX keeps J-B, LOOP-L really loads the pilot
        # learner obtained under the matching O32 production contract.
        for arm in ("FIX","LOOP-L"):
            weight=base if arm=="FIX" else summaries["FIX"]["learning"]["learning"]["weight"]
            policy=dict(arm=arm,gen=1,roll=32,kind="pilot_next",weight=weight)
            refs,cost=process(work,"pilot-next/"+arm,policy,slate["entries"],True,cutoff("training"))
            rows=rows_from(refs)
            assert len(rows)==len(slate["entries"])
            assert all(r["verified"] for r in rows)
            next_gen[arm]=dict(files=refs,policy=policy,worlds=len(rows),cost=cost,
                              scores={str(r["seed"]):r["search"]["score_sha"] for r in rows})
        assert next_gen["FIX"]["policy"]["weight"]!=next_gen["LOOP-L"]["policy"]["weight"]
        changes=sum(v!=next_gen["FIX"]["scores"][s] for s,v in next_gen["LOOP-L"]["scores"].items())
        assert changes>0
    result=dict(passed=True,base=base,pilots=summaries,next=next_gen,changed_score_tapes=changes,
                parity=parity,duration=perf_counter()-t,
                next_worlds=[x["seed"] for x in slate["entries"]])
    save(stamp,result)
    print("engineering passed",changes,"changed score tapes",flush=True)
    return result


def freeze(gate):
    path=OUT/"formal-design.json"
    if path.exists():return read(path)
    assert gate["passed"]
    # Use measured high-budget work, not the old LOOP-0 rate. The engineering
    # quote includes short-slate scheduling overhead and is intentionally conservative.
    h=gate["pilots"]["LOOP-H"]["production"]
    q=read(OUT/"pilot-plan.json")
    pieces=[read(open_pin(f)) for f in h["files"]]
    h_cpu_elapsed=sum(p["work_seconds"] for p in pieces)
    pilot_count=len(q["entries"])
    projected_per_entry=max(h_cpu_elapsed/(10*pilot_count),h["cost"]["wall"]/pilot_count*.7)
    screening=max(14.,sum(x["cost"]["wall"] for x in gate["parity"]["panels"].values())*6)
    seconds_left=cutoff("training")-time()-60
    shared_secs=read(OUT/"fresh-source.json")["wall"]
    arm_cap=min(1800.,seconds_left/3)+shared_secs/3
    usable=arm_cap-shared_secs/3
    if usable<500:raise TimeoutError("Time remaining is insufficient for matching closed-loop generations")
    expected={}
    for n in (512,768,1024):
        expected[n]=projected_per_entry*n*1.26+screening+12
    n=max((size for size,s in expected.items() if 5*s<=usable),default=512)
    result=dict(dose=n,arm_seconds=arm_cap,shared_charge_seconds=shared_secs/3,expected_upper_s=expected[n],
                estimated={str(k):v for k,v in expected.items()},target_generation_cap=10,
                quote=dict(high=projected_per_entry,screening=screening,pilot=sha(OUT/"engineering.json")),
                slate_factors=FACTORS,roots_ratio=[.2,.4,.4],arms=ARMS,seed_role="same prospective slate",
                optimizer=dict(lr=LR,weight_decay=WEIGHT_DECAY,epochs=EPOCHS,group=GROUP_BATCH,natural=NATURAL_BATCH),
                root_sample="four earliest eligible native queries; stable root identity",
                gate="ordinary >= -0.25, deaths nonincreasing in both dev panels, highest Hard gain with earliest tie",
                study_priority=list(ARMS))
    save(path,result)
    print("formal freeze",n,round(arm_cap,1),dict(result["estimated"]),flush=True)
    return result


def cumulative(arm,points,charge):
    a=points[arm]
    return dict(wall=charge+sum(q["wall"] for q in a),groups=sum(sum(q["training"]["coverage"].values()) for q in a),
                routes=sum(q["training"]["conditionals"] for q in a),
                produced=sum(q["training"]["produced_conditionals"] for q in a),
                generations=len(a))


def final(work,base,points,panels):
    choices={}
    for arm,history in points.items():
        if not history:continue
        good=[p for p in history if eligible(p["evaluation"]) and improve(p["evaluation"])>0]
        best=max(good,key=lambda p:(improve(p["evaluation"]),-p["gen"]),default=None)
        choices[arm]=dict(latest=dict(arm=arm,gen=history[-1]["gen"],weight=history[-1]["training"]["learning"]["weight"]),
                          best=(dict(arm=arm,gen=best["gen"],weight=best["training"]["learning"]["weight"]) if best else
                                dict(arm="J-B",gen=0,weight=base)))
    save(OUT/"final-selection.json",dict(choices=choices,rank="fixed screen, eligible max Hard, base and earliest ties"))
    results={}
    final_points={}
    order=("latest","best")
    for mode in order:
        for arm,variants in choices.items():
            p=variants[mode]
            token=p["weight"]["sha256"]
            if p["arm"]=="J-B":
                results.setdefault(arm,{})[mode]=dict(archived_frozen_baseline=True,point=p)
                continue
            if token not in final_points:
                if time()+50>=cutoff("evaluation"):continue
                final_points[token]=evaluate(work,dict(p,roll=96),panels,None,"final",cutoff("evaluation"))
            results.setdefault(arm,{})[mode]=dict(point=p,result=final_points[token])
            save(OUT/"final.json",dict(choices=choices,results=results))
    save(OUT/"final.json",dict(choices=choices,results=results))


def read_progress(base,charge):
    file=OUT/"generation-progress.json"
    if file.exists():
        v=read(file)
        assert v["base"]==base
        return v["points"],v["failures"],v["plans"]
    return {arm:[] for arm in ARMS},{},[]


def record_initial_scope(points,failures):
    path=OUT/"initial-budget.json"
    if path.exists():
        return read(path)
    ledgers={}
    for name in ("generation-progress","final-selection","final"):
        original=OUT/f"{name}.json"
        archive=RAW/"initial-budget"/f"{name}.json"
        save(archive,read(original))
        ledgers[name]=pin(archive)
    obj=dict(ledgers=ledgers,completed={a:len(history) for a,history in points.items()},
             reasons=failures,original_clock=sha(OUT/"clock.json"),extension=sha(OUT/"clock-extension.json"))
    save(path,obj)
    return obj


def run(extended=False):
    setup()
    initial=identity()["weight"]
    gate=read(OUT/"engineering.json") if (OUT/"engineering.json").exists() else pilot_fit()
    stamp=freeze(gate)
    historical=development()
    panels,subset=panel_plan()
    points,failures,used_plans=read_progress(initial,stamp["shared_charge_seconds"])
    if extended:
        assert EXTENSION and set(EXTENSION["targets"])==set(ARMS)
        record_initial_scope(points,failures)
        failures={a:r for a,r in failures.items() if r["reason"]!="arm_wall_allotment"}
    targets=EXTENSION["targets"] if extended else dict.fromkeys(ARMS,stamp["target_generation_cap"])
    used={r["seed"] for r in read(OUT/"pilot-plan.json")["entries"]}|set(gate["next_worlds"])
    charge=stamp["shared_charge_seconds"]
    def save_progress():
        save(OUT/"generation-progress.json",dict(base=initial,points=points,failures=failures,plans=used_plans,
                     running={a:cumulative(a,points,charge) for a in ARMS},formal=sha(OUT/"formal-design.json")))
    with pool() as work:
        for gen in range(1,max(targets.values())+1):
            prior_slots=[a for a in ARMS if len(points[a])>=gen]
            armed=[a for a in ARMS if gen<=targets[a] and a not in failures and a not in prior_slots]
            n=stamp["dose"]
            for a in tuple(armed):
                estimate=(fmean(q["wall"] for q in points[a][-2:])*1.07 if points[a] else stamp["expected_upper_s"])
                if not extended and cumulative(a,points,charge)["wall"]+estimate>stamp["arm_seconds"]:
                    armed.remove(a)
                    failures[a]=dict(gen=gen,reason="arm_wall_allotment",estimated_next=estimate)
            if not armed and not prior_slots:break
            if time()+60>=cutoff("training"):break
            prospect=bound_plan(n,gen,used,stamp["slate_factors"])
            if prospect is None:
                failures["source"]=dict(gen=gen,reason="isolated_entrances_exhausted")
                break
            plan_sha=sha(OUT/f"gen-{gen:02}-plan.json")
            if plan_sha not in used_plans:used_plans.append(plan_sha)
            used.update(x["seed"] for x in prospect["entries"])
            arms=list(ARMS)
            order=arms[(gen-1)%3:]+arms[:(gen-1)%3]
            for arm in order:
                if arm not in armed:continue
                timer=perf_counter()
                if time()+100>=cutoff("training"):break
                previous=points[arm][-1]["training"]["learning"]["weight"] if points[arm] else initial
                production=initial if arm=="FIX" else previous
                assert len(points[arm])==gen-1
                info,rows=produce(work,arm,gen,production,prospect,"formal",cutoff("production"))
                if not info["complete"]:
                    failures[arm]=dict(gen=gen,reason="production_cutoff",info=info)
                    save_progress()
                    continue
                learned,why=make_training(arm,gen,info,rows,prospect,previous,bool(points[arm]),historical,"formal")
                if why is not None:
                    failures[arm]=dict(gen=gen,**why,production=info)
                    save_progress()
                    continue
                policy=dict(arm=arm,gen=gen,weight=learned["learning"]["weight"],roll=96)
                result=evaluate(work,policy,panels,subset,"screen",cutoff("training"))
                stop=safety(result)
                point=dict(gen=gen,production=info,training=learned,evaluation=result,wall=perf_counter()-timer)
                points[arm].append(point)
                if stop:failures[arm]=dict(gen=gen,reason=stop)
                save_progress()
                summarizer={k:{m:round(v["gain"],3) for m,v in result["panels"][k]["summary"].items() if "gain" in v} for k in panels}
                print("generation",arm,gen,round(point["wall"],1),summarizer,"stop",stop,flush=True)
        save_progress()
        final(work,initial,points,panels)
        if extended:
            save(OUT/"extension-result.json",dict(targets=targets,completed={a:len(v) for a,v in points.items()},
                                                  stops=failures,initial=sha(OUT/"initial-budget.json")))


if __name__=="__main__":
    command=sys.argv[1]
    {"pilot-prod":pilot_produce,"pilot-fit":pilot_fit,"run":run,"extend":lambda:run(extended=True)}[command]()
