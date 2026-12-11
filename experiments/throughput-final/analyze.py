"""Independent old-reader checks and paired ancestry-level summaries for the review."""
from collections import Counter, defaultdict
import gzip
import os
from pathlib import Path
from statistics import fmean
import sys
import numpy as np
from common import Archive, ASSET, EXTERNAL, HERE, TP8, read, sha, write
sys.path[:0]=[str(HERE.with_name(k)) for k in ("throughput-8","throughput-1.1","throughput-3")]
from tp8_validate import CORE, p, query_for, rank_native, validate_policy, without_times
from tp8_build import open_pin


def paired(pairs):
    """Paired bootstrap, equal weight per fight, resampling entire seed clusters."""
    by_seed=defaultdict(list)
    for seed,vector in pairs:
        by_seed[seed].append(vector)
    matrix=np.array([np.sum(v,axis=0).tolist()+[len(v)] for v in by_seed.values()])
    rng=np.random.default_rng(81007)
    draws=matrix[rng.integers(0,len(matrix),size=(6000,len(matrix)))].sum(axis=1)
    mean=matrix.sum(axis=0)
    low,high=np.quantile(draws[:,:-1]/draws[:,-1,None],[.025,.975],axis=0)
    return dict(n=len(pairs),seeds=len(matrix),effects={key:[value,lo,hi] for key,value,lo,hi in
        zip(("hp","win_pp","actions","potions"),mean[:-1]/mean[-1],low,high,strict=True)})


def differences(old,new,ids):
    return paired([(old[i]["seed"],[new[i][k]-old[i][k] for k in ("hp","win_pp","actions","potions")]) for i in ids])


def values(proof):
    return dict(hp=proof["hp"] if proof["win"] else 0,win_pp=100*int(proof["win"]),actions=len(proof["actions"]),
                potions=proof["fight"]["potions"],seed=proof["seed"])


def validate_file(data, ledger, case, arm):
    body=p.orjson.loads(gzip.decompress(data))
    proof=body["proof"]
    assert proof["seed"]==case["menu"]["seed"] and proof["query"]==case.get("study_query",query_for(case))
    fields=tuple(case["source"]) if proof["query"].get("tp8_natural") else rank_native.INVENTORY
    rank_native.equal(case["source"],proof["entry"]["source"],fields)
    assert proof["verified"] and not proof["invalid"]
    metrics=validate_policy(case,body,"o96")
    if arm in ("o8","o8-bc"):
        assert all(q["stats"]["steps"]<=8 for q in proof["queries"])
    if arm in ("o8","actor"):
        assert not (proof["conditional_B"] or proof["conditional_C"])
    if arm=="actor":
        assert not proof["queries"]
    identity="B2-NBC" if arm=="o96" else "diagnostic-"+arm
    assert proof["arm"]==identity
    assert proof["actual_proof"]["actions"]==[r[2] for r in proof["fight"]["actions"]]
    assert proof["actions"]==[r[1] for r in proof["fight"]["actions"]]
    assert 1+proof["short_verified"]==sum(m["host"]["jobs"] for m in body["meters"])
    semantic=without_times(proof)
    def canon(obj):
        return sha(p.orjson.dumps(obj,option=p.orjson.OPT_SORT_KEYS))
    assert canon({k:semantic[k] for k in CORE})==body["digest"]==ledger["digest"]
    return values(proof)|dict(full=canon(semantic),blocked=metrics.get("roots",0),
        shorts=proof["short_verified"],transitions=metrics.get("transitions",0))


def summary_load(archive):
    results,worlds={},{}
    for folder in sorted(EXTERNAL.iterdir()):
        if not folder.name.startswith(("pool-","natural-")):
            continue
        init=read(folder/"launch.json")
        arm=init["arm"]
        natural=init.get("panel")=="natural"
        refjob="ability-o96" if natural else "cap-mix-o96-first"
        historical={r["id"]:r for r in archive.get(TP8/refjob/"tp8-validated.json.gz")["rows"]}
        status=read(next((folder/"jobs").glob("*.json")))
        assert status["exit"]==0 and status["active_after"]==0
        roster=read(folder/"panel.json.gz")["cases"]
        cases={r["id"]:r for r in roster}
        result=read(folder/"result.json")
        phase,=result["phases"]
        assert len(cases)==phase["completed"]==result["expected"]
        assert open_pin(result["panel"])==folder/"panel.json.gz"
        files={}
        for lane in sorted(folder.glob("lane-*.jsonl")):
            for line in lane.read_bytes().splitlines():
                row=p.orjson.loads(line)
                i=row["id"]
                assert i not in files
                ref=row["file"]
                data=(ASSET/ref["path"]).read_bytes()
                assert sha(data)==ref["sha256"] and len(data)==ref["bytes"]
                value=validate_file(data,row,cases[i],arm)
                if arm=="o96":
                    assert value["full"]==historical[i]["full_proof"]
                value.update(act=cases[i]["act"],tier=cases[i]["tier"],
                    accounted_ms=(row["collector_cpu_cycles"][0]+row["host_cpu_cycles"][0]+row["verifier_cpu_cycles"][0])/1e6,
                    collector_ms=row["collector_cpu_cycles"][0]/1e6,
                    host_ms=(row["host_cpu_cycles"][0]-row["writer"]["cpu_ns"])/1e6,
                    verifier_ms=row["verifier_cpu_cycles"][0]/1e6,writer_ms=row["writer"]["cpu_ns"]/1e6,
                    bytes=len(data))
                files[i]=value
        assert files.keys()==cases.keys()
        n=len(files)
        old={i:dict(hp=r["hp"] if r["win"] else 0,win_pp=100*int(r["win"]),seed=r["seed"],
                    actions=r["actions"],potions=r["potions"]) for i in files for r in [historical[i]]}
        by_room={}
        for act,tier in sorted({(r["act"],r["tier"]) for r in files.values()}):
            ids=[i for i,v in files.items() if (v["act"],v["tier"])==(act,tier)]
            by_room[f"{act}/{tier}"]=differences(old,files,ids)
        survivors=[i for i,r in files.items() if old[i]["win_pp"] and r["win_pp"]]
        recovered=sum(not old[i]["win_pp"] and r["win_pp"]>0 for i,r in files.items())
        lost=sum(old[i]["win_pp"]>0 and not r["win_pp"] for i,r in files.items())
        wall=phase["wall_ns"]/1e9
        job_wall=status["stop"]-status["start"]
        results[folder.name]=dict(n=n,warm_s=wall,job_s=job_wall,warm=n/wall,job=n/job_wall,
            job_cpu_ms=status["cpu"]*1000/n,warm_cpu_ms=phase["cpu_s"]*1000/n,
            peak_mib=status["peak_mb"],tail_s=phase["tail_ns"]/1e9,reset_after=status["active_after"],
            power_ac=sorted({r["power"]["ac"] for r in status["samples"]}),source=refjob,
            staff={k:fmean(r[k] for r in files.values()) for k in ("collector_ms","host_ms","verifier_ms","writer_ms")},
            means={k:fmean(r[k] for r in files.values()) for k in ("hp","win_pp","actions","potions","shorts","blocked","transitions","bytes")},
            old_hp=fmean(v["hp"] for v in old.values()),old_win_pp=fmean(v["win_pp"] for v in old.values()),
            paired=differences(old,files,files),room=by_room,lost=lost,recovered=recovered,
            surviving_n=len(survivors),same_survivor_ms=fmean(files[i]["accounted_ms"] for i in survivors))
        baseline=worlds.setdefault((natural,arm),files)
        assert all(row["full"]==baseline[i]["full"] for i,row in files.items())
    return results,worlds


def summary_probe():
    folder=EXTERNAL/"panel-01"
    rows=read(folder/"measurements.json.gz")
    modes=defaultdict(list)
    for row in rows:
        raw=(folder/row["file"]).read_bytes()
        assert row["sha256"]==sha(raw) and len(raw)==row["bytes"]
        modes[row["mode"]].append(row)
    detailed={r["id"] for r in modes["live"]}
    out={}
    for name,items in modes.items():
        ok=[r for r in items if "unresolved" not in r and r["id"] in detailed]
        out[name]=dict(n=len(items),matched_n=len(ok),unresolved=len([r for r in items if "unresolved" in r]),
            mean_ms={k:fmean(r[k] for r in ok)/1e6 for k in ("collector_ns","verifier_ns","host_ns",
            "online_host_ns","proof_host_ns","analysis_checks_ns","publish_host_ns","wall_ns","hash_wall_ns","model_wall_ns")})
    seen=set()
    per_fight=Counter()
    for r in modes["live"]:
        keys=[tuple([k[0],tuple(k[1]),*k[2:]]) for k in r["keys"]]
        per_fight["calls"]+=len(keys)
        per_fight["within_fight"]+=len(keys)-len(set(keys))
        per_fight["global_new"]+=len(set(keys)-seen)
        seen.update(keys)
    out["exact_input"]=dict(per_fight)
    floor=read(EXTERNAL/"floor-01/measurements.json.gz")
    for row in floor:
        raw=(EXTERNAL/"floor-01"/row["file"]).read_bytes()
        assert sha(raw)==row["sha256"] and len(raw)==row["bytes"]
        body=p.orjson.loads(gzip.decompress(raw))
        proof=without_times(body["proof"])
        assert sha(p.orjson.dumps({k:proof[k] for k in CORE},option=p.orjson.OPT_SORT_KEYS))==row["target_sha"]
    out["floor"]=dict(n=len(floor),shorts=sum(r["shorts"] for r in floor),means={
        k:fmean(r[k] for r in floor)/(1e6 if k.endswith("_ns") else 1) for k in
        ("collector_ns","host_ns","verifier_ns","wall_ns","bytes")})
    return out


def room_routing(worlds, summary):
    """Cross-fit a six-room lottery. Only act and room are read by the proposed gate."""
    arms=("actor","o8","o8-bc","o96")
    all_runs={arm:worlds[False,arm] for arm in arms}
    control=all_runs["o96"]
    rooms=sorted({(r["act"],r["tier"]) for r in control.values()})
    overhead={}
    for arm,rows in all_runs.items():
        name={"actor":"pool-actor-first","o8":"pool-o8","o8-bc":"pool-o8bc","o96":"pool-o96-first"}[arm]
        overhead[arm]=summary[name]["warm_cpu_ms"]-fmean(r["accounted_ms"] for r in rows.values())
    partition={}
    for act in (1,2):
        seeds=sorted({r["seed"] for r in control.values() if r["act"]==act},
                     key=lambda seed:sha(f"final-gate-fold-v1/{seed}".encode()))
        partition.update({seed:i%2 for i,seed in enumerate(seeds)})
    predictions={}
    rules=[]
    for fold in (0,1):
        train=[i for i,r in control.items() if partition[r["seed"]]!=fold]
        cost=[]
        gain=[]
        for act,tier in rooms:
            ids=[i for i in train if (control[i]["act"],control[i]["tier"])==(act,tier)]
            for arm in arms:
                data=all_runs[arm]
                cost.append(sum(data[i]["accounted_ms"]+overhead[arm] for i in ids)/len(train))
                gain.append(sum(data[i]["hp"] for i in ids)/len(train))
        budget=112.6  # lower end of observed warm CPU supply, expressed in ms/fight
        # Reconciliation constants above describe the observed hardware, no outcome or
        # test-fold HP is used to choose the room-level mixture.
        # Upper concave envelope per room. Fractional room assignments let us buy
        # the positive marginal segments in descending HP per CPU millisecond.
        weights=np.zeros((len(rooms),len(arms)))
        edges=[]
        for j in range(len(rooms)):
            base=j*len(arms)
            order=sorted(range(base,base+len(arms)),key=lambda i:(cost[i],-gain[i]))
            hull=[]
            for i in order:
                if hull and (gain[i]<=gain[hull[-1]] or cost[i]==cost[hull[-1]]):
                    continue
                while len(hull)>1:
                    a,b=hull[-2:]
                    if (gain[b]-gain[a])*(cost[i]-cost[b])>(gain[i]-gain[b])*(cost[b]-cost[a]):
                        break
                    hull.pop()
                hull.append(i)
            weights[j,hull[0]-base]=1
            for left,right in zip(hull,hull[1:]):
                edges.append(((gain[right]-gain[left])/(cost[right]-cost[left]),left,right))
        remaining=budget-weights.flatten()@cost
        assert remaining>=0
        for slope,left,right in sorted(edges,reverse=True):
            j=left//len(arms)
            amount=min(1,remaining/(cost[right]-cost[left]))
            assert weights[j,left%len(arms)]>=amount-1e-9
            weights[j,left%len(arms)]-=amount
            weights[j,right%len(arms)]+=amount
            remaining-=amount*(cost[right]-cost[left])
            if remaining<1e-8:
                break
        assert np.allclose(weights.sum(axis=1),1) and weights.min()>=-1e-9
        rules.append(dict(held_fold=fold,arms=arms,rooms=rooms,weights=weights.tolist(),dev_ms=weights.flatten()@cost))
        for i,r in control.items():
            if partition[r["seed"]]!=fold:
                continue
            w=weights[rooms.index((r["act"],r["tier"]))]
            pred={k:sum(w[j]*all_runs[a][i][k] for j,a in enumerate(arms))
                  for k in ("hp","win_pp","actions","potions")}
            pred["cpu_ms"]=sum(w[j]*(all_runs[a][i]["accounted_ms"]+overhead[a]) for j,a in enumerate(arms))
            predictions[i]=pred
    return dict(budget_ms=budget,rooms=rules,n=len(predictions),cpu_ms=fmean(v["cpu_ms"] for v in predictions.values()),
                mean_hp=fmean(v["hp"] for v in predictions.values()),paired=differences(control,predictions,control))


def main():
    arc=Archive()
    summary,worlds=summary_load(arc)
    # A per-battle perfect chooser can see both outcomes. This is a diagnostic
    # opportunity bound for mixed experience, never a deployable gate.
    old=worlds[False,"o96"]
    actor=worlds[False,"actor"]
    optimistic=[]
    for fraction in (0,.05,.10,.15,.20,.25,1):
        ids=sorted(old,key=lambda i:old[i]["hp"]-actor[i]["hp"],reverse=True)
        selected=set(i for i in ids[:int(fraction*len(ids))] if old[i]["hp"]>actor[i]["hp"])
        scores={i:old[i] if i in selected else actor[i] for i in ids}
        optimistic.append(dict(max_teacher_fraction=fraction,selected=len(selected),
            mean_hp=fmean(r["hp"] for r in scores.values()),cpu_ms=fmean(r["accounted_ms"] for r in scores.values())))
    write(Path(os.environ["TP_FINAL_HOME"])/"results.json",dict(loads=summary,probes=summary_probe(),
          room_routing=room_routing(worlds,summary),
          optimistic_teacher=optimistic,historical_sources=list(arc.checked.values())))


if __name__=="__main__":
    main()
