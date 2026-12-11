"""Summarize paired battle ability, CPU cost, and natural-run effects."""
from argparse import ArgumentParser
from collections import Counter, defaultdict

import numpy as np

from tp8_build import ROOT, open_pin, read, save

MAIN_METRICS=("hp","death","net_loss","potions","turns","actions","collector_ms","host_ms","proof_ms","writer_ms",
              "total_ms","roots","transitions","branch_encoded","branch_forwards","actor_calls","endpoint_jb","endpoint_b40",
              "early","b_samples","c_samples","b_transitions","c_transitions","b_forwards","c_forwards",
              "remaining_enemy_hp","remaining_enemy_hp_without_paels_legion")
ROOT_METRICS=("root_prediction","root_transitions","root_wall_ms","root_cpu_ms","root_tick","root_forward")


def chunks(x,n=128):
    for i in range(0,x,n):
        yield min(n,x-i)


def paired(rows, fields, samples=8000):
    if not rows:
        return {"n":0,"ancestors":0,"effects":{}}
    clusters=defaultdict(list)
    for seed,a,b in rows:
        clusters[seed].append(([a.get(k) for k in fields],[b.get(k) for k in fields]))
    values=[]
    for group in clusters.values():
        original=np.asarray([a for a,_ in group],dtype=float)
        variant=np.asarray([b for _,b in group],dtype=float)
        good=np.isfinite(original)&np.isfinite(variant)
        values.append((np.where(good,original,0).sum(axis=0),np.where(good,variant,0).sum(axis=0),good.sum(axis=0)))
    old,new,count=np.asarray(values).transpose(1,0,2)
    divisor=count.sum(axis=0)
    safe=np.maximum(divisor,1)
    source=np.random.default_rng(2081208)
    moments=[]
    for n in chunks(samples):
        waves=source.integers(0,len(clusters),size=(n,len(clusters)))
        denominator=count[waves].sum(axis=1)
        numerator=(new-old)[waves].sum(axis=1)
        moments.append(np.divide(numerator,denominator,out=np.full_like(numerator,np.nan),where=denominator>0))
    intervals=np.concatenate(moments)
    summary={}
    for i,field in enumerate(fields):
        if not divisor[i]:
            continue
        bounds=np.nanquantile(intervals[:,i],[.025,.975])
        summary[field]=dict(n=int(divisor[i]),old=float(old[:,i].sum()/safe[i]),new=float(new[:,i].sum()/safe[i]),
            delta=float((new-old)[:,i].sum()/safe[i]),ci=bounds.tolist())
    return dict(n=len(rows),ancestors=len(clusters),effects=summary)


def remaining_hp(row, exclude_legion=False):
    if row["win"]:
        return 0
    enemies=row.get("enemies")
    if enemies is None:
        return None
    return sum(max(0,hp) for species,hp,max_hp in enemies
               if not (exclude_legion and species=="PaelsLegion" and max_hp==9999))


def battle_values(row):
    result=dict(row["metrics"])
    result.update(hp=row["hp"],death=not row["win"],net_loss=row["actual_hp"]-row["hp"],
                  potions=row["potions"],turns=row["turns"],actions=row["actions"],
                  collector_ms=row["collector_ns"]/1e6,host_ms=row["host_ns"]/1e6,proof_ms=row["proof_ns"]/1e6,
                  writer_ms=row.get("writer_ns",0)/1e6,remaining_enemy_hp=remaining_hp(row),
                  remaining_enemy_hp_without_paels_legion=remaining_hp(row,exclude_legion=True),
                  branch_encoded=row["counters"].get("actor_calls",0),branch_forwards=row["counters"].get("tp2_forward_calls",0),
                  actor_calls=row.get("actual_actor",0))
    result["total_ms"]=sum(result[k] for k in ("collector_ms","host_ms","proof_ms","writer_ms"))
    fields={k:result.get(k,0) for k in MAIN_METRICS}
    fields.update(row.get("root_metrics") or {})
    return fields


def windows(times,left,right,width):
    if right-left<width:
        return []
    ends=np.array(sorted(times),dtype=np.int64)
    starts=np.concatenate(([left,right-width],ends[(ends>=left)&(ends<right-width)]+1))
    rates=(np.searchsorted(ends,starts+width)-np.searchsorted(ends,starts))/(width/1e9)
    return [float(np.min(rates)),float(np.quantile(rates,.1)),float(np.median(rates)),float(np.max(rates))]


def read_battles(job):
    base=ROOT/job
    data=read(base/"tp8-validated.json.gz")
    stamp,=(base/"jobs").glob("*.json")
    status=read(stamp)
    result=read(base/"result.json")
    phase,=result["phases"]
    n=len(data["rows"])
    times=[r["end"] for r in data["rows"]]
    stats=dict(arm=data["arm"],panel=data["panel"],n=n,job_cpu_s=status["cpu"],job_s=status["stop"]-status["start"],
        warm_cpu_s=phase["cpu_s"],warm_s=phase["wall_ns"]/1e9,tail_s=phase["tail_ns"]/1e9,
        warm_rate=n/(phase["wall_ns"]/1e9),job_rate=n/(status["stop"]-status["start"]),
        complete_60s=windows(times,phase["start"],phase["end"],60*10**9),
        complete_120s=windows(times,phase["start"],phase["end"],120*10**9),
        ac=sorted({s["power"]["ac"] for s in status["samples"]}),peak_mib=status["peak_mb"],
        min_free=min(s["free_bytes"] for s in status["samples"]),historic_equal=Counter(str(r["historic_equal"]) for r in data["rows"]))
    assert len(times)==phase["completed"]==n
    return stats,{r["id"]:r for r in data["rows"]}


def battle_comparison(anchor, cases, *candidates):
    a,base=read_battles(anchor)
    plan=read(open_pin(a["panel"]))
    results={}
    for run in candidates:
        b,comparison=read_battles(run)
        assert a["panel"]==b["panel"] and comparison.keys()==base.keys()
        groups=defaultdict(list)
        for id,std in base.items():
            arm=comparison[id]
            assert std["seed"]==arm["seed"] and std["actual_hp"]==arm["actual_hp"]
            common=std["seed"],battle_values(std),battle_values(arm)
            for group,eligible in (("all",True),("low_hp_20",std["actual_hp"]<=20),
                ("low_hp_35pct",std["actual_hp"]<=.35*std["max_hp"]),
                ("both_survive",std["win"] and arm["win"]),
                ("unchanged_action_count",std["actions"]==arm["actions"] and std["win"]==arm["win"])):
                if eligible:
                    groups[group].append(common)
            if cases[id].get("condition_group"):
                groups[cases[id]["condition_group"]].append(common)
        contrasts={k:paired(v,MAIN_METRICS+ROOT_METRICS) for k,v in groups.items()}
        overall=contrasts["all"]["effects"]
        hp,death,total=(overall[k] for k in ("hp","death","total_ms"))
        survival=contrasts.get("both_survive",{}).get("effects",{}).get("total_ms",{})
        limits=plan.get("definition",{}).get("frozen_limits",dict(hp=-.5,death=.01))
        gates=dict(noninferiority=hp["ci"][0]>=limits["hp"] and death["ci"][1]<=limits["death"],
                   points_admitted=hp["delta"]>=limits["hp"] and death["delta"]<=limits["death"],
                   cpu_saving=total["delta"]<0 and survival.get("delta",1)<0 and b["warm_cpu_s"]/b["n"]<a["warm_cpu_s"]/a["n"])
        extra=int(sum(base[id]["win"] and not comparison[id]["win"] for id in base))
        results[run]=dict(run=b,groups=contrasts,gates=gates,
             both_live_death=int(sum(not base[id]["win"] and not comparison[id]["win"] for id in base)),
             additional_deaths=extra,zero_event_one_sided_upper=1-.05**(1/len(base)) if extra==0 else None,
             averted_deaths=int(sum(not base[id]["win"] and comparison[id]["win"] for id in base)))
        print(run,hp,death,total,gates,flush=True)
    return dict(baseline=a,comparisons=results)


def natural_comparison(anchor,*candidates):
    original=read(ROOT/anchor/"result.json")
    base={r["seed"]:r for r in original["records"] if "file" in r}
    def job_stats(name):
        stamp,=(ROOT/name/"jobs").glob("*.json")
        row=read(stamp)
        assert not row["active_after"] and not row["forced"] and not row["exit"]
        return dict(cpu_s=row["cpu"],wall_s=row["stop"]-row["start"],peak_mib=row["peak_mb"],
                    min_free=min(s["free_bytes"] for s in row["samples"]))

    def enrich(values):
        row=dict(values)
        for act in (1,2):
            row[f"act{act}/ordinary_loss"]=sum(row.get(f"act{act}/{room}/net_loss",0) for room in ("Weak","Normal","Ordinary"))
            row[f"act{act}/ordinary_visits"]=sum(row.get(f"act{act}/{room}/visits",0) for room in ("Weak","Normal","Ordinary"))
        return row

    compare={}
    for name in candidates:
        data=read(ROOT/name/"result.json")
        expected=read(open_pin(data["plan"]))["seeds"]
        assert expected==read(open_pin(original["plan"]))["seeds"]
        new={r["seed"]:r for r in data["records"] if "file" in r}
        keys=sorted(base.keys()&new.keys())
        assert keys
        changed=[seed for seed in keys if base[seed]["act1"]!=new[seed]["act1"]]
        if changed:
            diff=changed[0]
            save(ROOT/name/"act1-first-difference.json",dict(seed=diff,reference=base[diff],candidate=new[diff]))
            raise AssertionError((name,changed))
        all_rows=[(s,enrich(base[s]["metrics"]),enrich(new[s]["metrics"])) for s in keys]
        keys_used=sorted({key for row in all_rows for part in row[1:] for key in part})
        effects=paired([(s,{k:a.get(k,0) for k in keys_used},{k:b.get(k,0) for k in keys_used}) for s,a,b in all_rows],keys_used)
        boss_rate=[]
        for i in (1,2):
            reached=sum(r[i].get("reached_boss2",0) for r in all_rows)
            won=sum(r[i]["clear_act2"] for r in all_rows)
            boss_rate.append(dict(won=won,reached=reached,conditional=won/reached if reached else None))
        missing=sorted(set(expected)-new.keys())
        known_pass=sum(r["metrics"]["clear_act2"] for r in new.values())
        compare[name]=dict(shared=len(keys),full=data["full"],expected=data["expected"],first_act_equal=len(keys),
                           unresolved=missing,pass_count_bounds=[known_pass,known_pass+len(missing)],
                           results=effects,boss2=boss_rate,job=job_stats(name))
    return dict(reference=original["full"],reference_job=job_stats(anchor),comparisons=compare)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("out")
    cli.add_argument("baseline")
    cli.add_argument("candidates",nargs="+")
    cli.add_argument("--natural",action="store_true")
    args=cli.parse_args()
    assert all(s.isascii() and s.replace("-", "").isalnum() for s in (args.out,args.baseline,*args.candidates))
    if args.natural:
        report=natural_comparison(args.baseline,*args.candidates)
    else:
        data=read(ROOT/args.baseline/"tp8-validated.json.gz")
        cases={r["id"]:r for r in read(open_pin(data["panel"]))["cases"]}
        report=battle_comparison(args.baseline,cases,*args.candidates)
    save(ROOT/(args.out+".json"),report)
