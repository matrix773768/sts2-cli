"""Optional independent full Act I pilot after the preselected arm clears both endpoints."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from statistics import mean
import threading
from time import perf_counter,time

from capacity_study import OUT,RAW,cutoff,read,save,seal,sha
from confirmation import frozen_models,world_ci
from native_eval import lane_for,target_model,p
from optimize import settings,stats
from source_worlds import independent_domains
import pipeline


def eligibility(manifest):
    candidate=manifest["act1_candidate"]
    gates=dict(candidate=candidate)
    if not candidate:
        return dict(gates,run=False,reason="no widening arm qualified on development")
    paths=[OUT/f"conditional-confirmation-{n}.json" for n in (32,16)]
    cond=next((path for path in paths if path.exists()),None)
    native_file=OUT/"native-confirmation.json"
    if not native_file.exists() or cond is None:
        return dict(gates,run=False,reason="independent inputs incomplete")
    h=read(native_file)["hard"]["vs_JB"][candidate]["Hard"]["HP"]
    c=read(cond)["summaries"]["all"]["metrics"][candidate]["vs_JB"]
    gates.update(native=h,conditional=c,native_sha256=sha(native_file),condition_sha256=sha(cond))
    good=h["ci95"][0]>0 and c["ci95"][0]>0 and time()+35*60<cutoff("eval_stop")
    return dict(gates,run=good,reason="both independent lower bounds positive and reserved wall available" if good else
                "positive independent lower bounds and remaining clock are jointly required")


def main():
    settings()
    manifest=frozen_models()
    decision=eligibility(manifest)
    seal(OUT/"act1-admission.json",decision)
    if not decision["run"]:
        print("Act I pilot",decision["reason"],flush=True)
        return
    seeds=manifest["act1_seeds"]
    assert not independent_domains().intersection(seeds)
    candidate=manifest["act1_candidate"]
    matrix={}
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    for name in ("J_B_2048",candidate):
        prototype=target_model(name,manifest["weights"][name])
        local,all_lanes=threading.local(),[]
        def one(seed):
            if not hasattr(local,"lane"):
                local.lane=lane_for(deepcopy(prototype))
                all_lanes.append(local.lane)
            return local.lane.run(seed,job=p.full(seed,infer=True,extended=True),archive=f"cap1-act1-{name}")
        started=perf_counter()
        try:
            with ThreadPoolExecutor(4) as pool:
                rows=list(pool.map(one,seeds))
        finally:
            for lane in all_lanes:
                lane.close()
        matrix[name]=dict(rows=rows,wall_s=perf_counter()-started)
    worlds={}
    for name,pack in matrix.items():
        out=[]
        for result in pack["rows"]:
            data=read(RAW/"experience"/f"cap1-act1-{name}"/f"{result['seed']}.json.gz")
            out.append(dict(seed=result["seed"],status=result["identity"]["status"],seconds=result["seconds"],
                transitions=result["identity"]["transitions"],proof=result["identity"]["proof"],
                hp=data["proof"]["boss_hp"],potions=sum(data["proof"]["drinks"])))
        worlds[name]=out
    base,alt=worlds["J_B_2048"],worlds[candidate]
    clear=world_ci([(a["seed"],"",float(a["status"]=="Boss1Clear")-float(b["status"]=="Boss1Clear")) for a,b in zip(alt,base,strict=True)])
    save(OUT/"act1-pilot.json",dict(arms=list(worlds),seeds=seeds,by_arm=worlds,clear_difference=clear,
        resources={name:dict(wall_s=matrix[name]["wall_s"],latency=stats([r["seconds"] for r in v]),
                     potions=mean(r["potions"] for r in v),status=dict(Counter(r["status"] for r in v))) for name,v in worlds.items()}))


if __name__=="__main__":
    main()
