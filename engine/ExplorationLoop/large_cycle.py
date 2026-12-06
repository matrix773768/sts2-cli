"""One continuously evolving K16 research chain with immutable generations."""
from collections import Counter
from math import ceil
from statistics import fmean
from time import perf_counter, time
from traceback import format_exc
import sys

from large_paths import ARM, CLOCK, DRAWS, EVAL_BUDGET, FRESH_CAP, GEN_BUDGET, OUT, RAW, ROLL_BUDGET, WEIGHTS, cutoff, pin, read, save, sha
from large_metrics import assess, parts, predict, summarize
from large_play import LANES, configure, policy, pool, produce
from large_roster import Roster, quotas
from large_source import acquire
from runtime_audit import identity
import loop1_eval as evaluation
import loop1_fit as learning


def bind():
    configure()
    evaluation.OUT, evaluation.RAW = OUT, RAW
    learning.OUT, learning.RAW, learning.WEIGHTS, learning.cutoff = OUT, RAW, WEIGHTS, cutoff
    learning.setup()


def freeze(roster, pilot):
    lock = OUT/"formal-design.json"
    if lock.exists():
        return read(lock)
    assert pilot["passed"]
    a = pilot["next"]
    n = len(a["selected"])
    mean_cpu = a["cost"]["native_worker_s"]/n
    # Short pilot includes cold startup and low utilization in its last wave.
    # The upper projection discounts neither the per-worker timings nor the source budget.
    measured_source = read(OUT/"fresh-source.json")
    source_quote = measured_source["wall"]/measured_source["worlds"]
    attempts_per_group = a["worlds"]/n
    per_group = max(mean_cpu/(LANES*.76), a["cost"]["wall"]/n*.72)
    estimate = {x: 45+1.13*x*(per_group+.75*attempts_per_group*source_quote) for x in (1024,1536,2048)}
    left = cutoff("production")-time()-90.
    size = next((x for x in (2048,1536,1024) if 5*estimate[x]<=left),1024)
    spec = dict(arm=ARM, dose=size, quotas=quotas(size), draws=DRAWS, nominal_slots=2*DRAWS*size,
                budgets=dict(root=GEN_BUDGET, rollout=ROLL_BUDGET, evaluation=EVAL_BUDGET), root_exposures=4,
                initial=pilot["base"]["weight"], native=pilot["base"], pilot=sha(OUT/"pilot.json"), clock=CLOCK,
                freeze_at=time(), initial_available=roster.available(set(pilot["worlds"])),
                quote=dict(seconds={str(k):v for k,v in estimate.items()}, remaining=left,
                           per_group=per_group, attempt_ratio=attempts_per_group, fresh_seconds_per_world=source_quote),
                tasks="single arm, old latest owns next production; no repeat source worlds",
                sample=dict(rule="LOOP-1 earliest four eligible queries + original 80/20 two-route mix",
                            namespace="loop2-large-conditions-v1"),
                optimizer=dict(lr=learning.LR, weight_decay=learning.WEIGHT_DECAY, epochs=learning.EPOCHS,
                               group=learning.GROUP_BATCH,natural=learning.NATURAL_BATCH,clip=10,fp32=True),
                losses=dict(group=.75,natural=.25,relative=1.,hp_scale=8.),
                gate="original LOOP-1 screen; positive Hard and eligible; maximum Hard then earliest, J-B fallback")
    save(lock,spec)
    print("K16 formal freeze",size,spec["quotas"],"pilot projected seconds",int(estimate[size]),flush=True)
    return spec


def learn(gen, prod, rows, parent, history, frozen):
    name=f"gen-{gen:02}"
    path=OUT/f"{name}-learning.json"
    receipt=dict(production=prod["files"], model=prod["policy"], selected=prod["selected"])
    chosen={x["id"] for x in prod["selected"]}
    assert len(chosen)==frozen["dose"] and prod["policy"]["weight"]==parent
    if path.exists():
        s=read(path)
        assert s["hp_training"]["state_parent"]==parent and s["recipe"]==receipt
        return s
    stage=perf_counter()
    cache,feature=learning.make_cache(RAW/"features"/f"{name}.pt",rows,chosen,receipt)
    assert len(cache["groups"])==frozen["dose"]
    initial=dict(JB=predict(frozen["initial"],cache),
                 production=predict(parent,cache) if gen>1 else None)
    if initial["production"] is None:
        initial["production"]=initial["JB"]
    pre_file=RAW/"diagnostic"/f"{name}-before.json.gz"
    pre=assess(rows,cache,{"J-B":initial["JB"],"production":initial["production"]})
    save(pre_file,dict(policy=prod["policy"],initial=frozen["initial"],rows=pre,before_training=True))
    save(OUT/f"{name}-before.json",dict(production=prod["policy"],features=feature,asset=pin(pre_file),
                                      all_roots=len(pre),prediction_time=perf_counter()-stage))
    result=learning.fit(ARM,gen,cache,feature,parent,gen>1,history,"formal",diagnostic_roots=frozen["dose"])
    assert result["group_presentations"]==4*frozen["dose"]
    assert result["updates"]==ceil(frozen["dose"]/learning.GROUP_BATCH)*4
    assert initial["production"]["rows"]==result["before"]["rows"]
    scores=dict(zip(("J-B","production","after"),(initial["JB"],initial["production"],result["after"]),strict=True))
    records=assess(rows,cache,scores)
    file=RAW/"diagnostic"/f"{name}.json.gz"
    save(file,dict(rows=records,weight=result["weight"],parent=parent,source=feature))
    # Compact Git ledger. Root-level records and fixed predictions are external and pinned.
    report={key:summarize(value,key=="all") for key,value in parts(records) if value}
    for k in ("before","after","historical_before","historical"):
        result[k]=result[k]["summary"]
    report["timing_s"]=perf_counter()-stage
    output=dict(gen=gen, feature=feature, recipe=receipt, diagnostic=pin(file), report=report,
                counts=dict(natural_fights=len(cache["natural"]), natural_C=sum(len(n["ids"]) for n in cache["natural"]),
                            worlds=len(rows), natural_verified=sum(q["verified"] for q in rows),
                            candidate_C=sum(any(group["variable"]) and sum(group["variable"]) for group in records),
                            all_verified_routes=sum(len(row["group"]["labels"]) for row in rows if "group" in row)),
                hp_training=result, encoding_s=cache["seconds"], wall=perf_counter()-stage)
    save(path,output)
    return output


def final(base,points,panels):
    if not points:
        save(OUT/"final.json",dict(choices={},results={},note="No complete formal generation"))
        return
    good=[x for x in points if evaluation.eligible(x["evaluation"]) and evaluation.improve(x["evaluation"])>0]
    best=max(good,key=lambda x:(evaluation.improve(x["evaluation"]),-x["gen"]),default=None)
    choices={}
    for label, index in (("latest",points[-1]),("best",best)):
        choices[label]=dict(arm=ARM,gen=index["gen"],weight=index["training"]["hp_training"]["weight"],roll=EVAL_BUDGET) if index else dict(arm="J-B",gen=0,weight=base,roll=EVAL_BUDGET)
    save(OUT/"final-selection.json",dict(choices=choices,rule="original LOOP-1 eligible positive Hard then earliest"))
    results={}
    with pool() as work:
        for label, point in choices.items():
            if point["arm"]=="J-B":
                results[label]=dict(point=point,archived_frozen_baseline=True)
            elif label=="best" and point==choices["latest"]:
                results[label]=results["latest"]
            elif time()+75<cutoff("evaluation"):
                value=evaluation.evaluate(work,point,panels,None,"final",cutoff("evaluation"))
                results[label]=dict(point=point,result=value)
            save(OUT/"final.json",dict(choices=choices,results=results))


def run(mode):
    bind()
    pilot=read(OUT/"pilot.json")
    roster=Roster()
    frozen=freeze(roster,pilot)
    progress=OUT/"generation-progress.json"
    old=read(progress) if progress.exists() else {"points":[],"stop":None}
    points=old["points"]
    halt=old["stop"]
    used=set(pilot["worlds"])
    parent=frozen["initial"]
    for point in points:
        assert point["production"]["policy"]["weight"]==parent
        assert used.isdisjoint(point["worlds"])
        used.update(point["worlds"])
        parent=point["training"]["hp_training"]["weight"]
    panels,subset=evaluation.panel_plan()
    historical=learning.development()

    def heartbeat():
        save(progress,dict(points=points,stop=halt,formal=sha(OUT/"formal-design.json"),
                           base=frozen["initial"],time=time(),active_parent=parent,
                           worlds=len(used)-len(pilot["worlds"])))

    carry=mode!="final" and not halt
    if carry:
        try:
            with pool() as work:
                while True:
                    gen=len(points)+1
                    recent=[r["wall"] for r in points[-2:]]
                    quote=max(recent)*1.11 if recent else frozen["quote"]["seconds"][str(frozen["dose"])]
                    remaining=cutoff("production")-time()
                    if remaining<quote+90:
                        halt=dict(gen=gen,reason="insufficient_time_for_next_complete_generation",estimated_seconds=quote,
                                  production_seconds_left=remaining)
                        break
                    started=perf_counter()
                    before=set(used)
                    source_s=0.
                    def more(target):
                        nonlocal source_s
                        old_count=roster.fresh_count
                        if target<=old_count:
                            return False
                        tick=perf_counter()
                        acquire(target, cutoff("production")-max(90,quote*.35))
                        roster.refresh()
                        source_s+=perf_counter()-tick
                        return roster.fresh_count>old_count

                    need=roster.available(used)
                    if any(need[room]<1.15*frozen["quotas"][room] for room in need):
                        more(min(FRESH_CAP,roster.fresh_count+3072))
                    def replenish():
                        return more(min(FRESH_CAP,roster.fresh_count+2048))

                    info,rows,_=produce(work,roster,used,frozen["quotas"],policy(ARM,gen,parent),
                                        cutoff("production"),replenish)
                    if not info["complete"]:
                        halt=dict(gen=gen,reason=info["reason"],partial=info)
                        break
                    learned=learn(gen,info,rows,parent,historical,frozen)
                    p=dict(arm=ARM,gen=gen,roll=EVAL_BUDGET,weight=learned["hp_training"]["weight"])
                    battle=evaluation.evaluate(work,p,panels,subset,"screen",cutoff("training"))
                    stop=evaluation.safety(battle)
                    point=dict(gen=gen,production=info,training=learned,evaluation=battle,worlds=sorted(used-before),
                               wall=perf_counter()-started,source_s=source_s)
                    assert len(point["worlds"])==info["worlds"] and info["policy"]["weight"]==parent
                    points.append(point)
                    parent=p["weight"]
                    if stop:
                        halt=dict(gen=gen,reason=stop)
                    heartbeat()
                    print("complete generation",gen,"roots",len(info["selected"]),"Hard",
                          evaluation.improve(battle),"s",round(point["wall"],2), "weight",parent["sha256"][:12],flush=True)
                    if stop:
                        break
        except Exception:
            halt=dict(gen=len(points)+1,reason="engineering_or_native_failure",traceback=format_exc())
            print(halt["traceback"],flush=True)
    heartbeat()
    if mode!="train-only":
        final(frozen["initial"],points,panels)


if __name__=="__main__":
    run(sys.argv[1] if len(sys.argv)>1 else "run")
