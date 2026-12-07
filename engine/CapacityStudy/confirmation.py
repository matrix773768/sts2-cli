"""Independent native and cross-fit value confirmation after identities freeze."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
from pathlib import Path
from time import perf_counter,time

import numpy as np
import torch

from capacity_study import ARM_ORDER,OUT,RAW,cutoff,read,receipt,save,seal,sha,verify_asset
from native_eval import checkpoint,compare,evaluate,frozen_assets,key,lane_for,target_model,p,ROOMS
from source_worlds import confirmation_sources,rank
from optimize import settings,stats
import pipeline

PRIMARY=(("W160","W40"),("W256","W40"),("W160-DEPTH","W160"))
SECONDARY=(("W160-DEPTH","W256"),)


def frozen_models():
    status=OUT/"development-end.json"
    if not status.is_file() or not read(status)["full_complete"]:
        raise RuntimeError("Complete historical development before independent confirmation")
    selected=OUT/"selection.json"
    data=read(selected)
    assert read(status)["selection"]==sha(selected)
    models={a:v["weight"] for a,v in data["points"].items()}
    models["J_B_2048"]=data["baseline"]
    assets=frozen_assets()
    assert models["J_B_2048"]==assets["J_B_2048"]
    for pin in models.values():
        verify_asset(pin)
    act_choices={}
    for arm,note in data["points"].items():
        if arm=="W40" or not note["qualified"]:
            continue
        desc=note["battle_screen_scores"][str(note["step"])]
        act_choices[arm]=(desc,arm)
    act_candidate=max(act_choices,key=act_choices.get) if act_choices else None
    manifest=dict(selection=sha(selected),weights=models,primary=[list(a) for a in PRIMARY],
                  secondary=[list(a) for a in SECONDARY],act1_candidate=act_candidate,
                  act1_seeds=list(range(4001760000,4001760064)),
                  rules="equal Elite/Boss weights, source-world bootstrap, Holm primary family",
                  condition_markers=[step for step in (65536,131072) if step<=data["shared"]])
    seal(OUT/"confirmation-models.json",manifest)
    return manifest


def world_ci(joint,groups=3000,seed=12082026):
    """Each observation is (world, room, signed scalar); Hard gives rooms equal weight."""
    data={}
    hard={r for _,r,_ in joint}==set(ROOMS)
    for world,room,value in joint:
        cell=data.setdefault(world,np.zeros((2 if hard else 1,2)))
        idx=ROOMS.index(room) if hard else 0
        cell[idx,:]+=(value,1)
    if not data:
        return None
    cube=np.stack(list(data.values()))
    base=cube.sum(0)
    point=float((base[:,0]/base[:,1]).mean())
    rng=np.random.default_rng(seed)
    ratios=[]
    for low in range(0,groups,128):
        ids=rng.integers(0,len(cube),size=(min(128,groups-low),len(cube)))
        a=cube[ids].sum(1)
        a=a[(a[:,:,1]>0).all(1)]
        ratios.extend((a[:,:,0]/a[:,:,1]).mean(1).tolist())
    reps=np.asarray(ratios)
    center=np.abs(reps-point)
    return dict(mean=point,ci95=np.quantile(reps,[.025,.975]).tolist(),
                n=len(joint),worlds=len(cube),p_centered=float((1+(center>=abs(point)).sum())/(1+len(reps))))


def holm(results):
    order=sorted(results,key=lambda k:results[k]["p_centered"])
    previous=0.
    for i,label in enumerate(order):
        previous=min(1.,max(previous,(len(order)-i)*results[label]["p_centered"]))
        results[label]["p_holm"]=previous


def matched_native(a,b,hard=False):
    def indexed(x):
        rows=read(verify_asset(x["raw"]))
        return {(r["seed"],r["offset"]):r for r in rows if r["verified"]}
    x,y=map(indexed,(a,b))
    shared=x.keys()&y.keys()
    pairs=[(x[k],y[k]) for k in sorted(shared)]
    for m,n in pairs:
        assert (m["entry"],m["room"],m["enc"])==(n["entry"],n["room"],n["enc"])
    metrics={}
    for label,cohort in (("Hard",pairs) if hard else ("Natural",pairs),
                         ("Ordinary",[(m,n) for m,n in pairs if m["room"] not in ROOMS])):
        if not cohort:
            continue
        metrics[label]=dict(HP=world_ci([(m["seed"],m["room"] if label=="Hard" else "",m["hp"]-n["hp"]) for m,n in cohort]),
                            potions=world_ci([(m["seed"],m["room"] if label=="Hard" else "",m["potions"]-n["potions"]) for m,n in cohort]),
                            win=world_ci([(m["seed"],m["room"] if label=="Hard" else "",float(m["win"])-float(n["win"])) for m,n in cohort]))
    return dict(metrics,details=compare(a,b),missing_pair=a["attempted"]-len(shared))


def native(lanes):
    manifest=frozen_models()
    fixed_latencies(manifest)
    confirmation_sources(lanes)
    panels={k:OUT/f"confirm-{k}-panel.json" for k in ("hard","natural")}
    if not all(p.is_file() for p in panels.values()):
        return
    selection=sha(OUT/"selection.json")
    seal(OUT/"native-confirmation-lock.json",dict(weights=sha(OUT/"confirmation-models.json"),
                panels={k:sha(q) for k,q in panels.items()},selection=selection))
    data={}
    for label,panel in panels.items():
        meta=read(panel)
        assert meta["selection"]==selection
        entries=meta["entries"]
        out={}
        for arm,pin in manifest["weights"].items():
            result=evaluate("independent",label,entries,arm,pin,lanes)
            if result is None:
                return
            out[arm]=result
        group="Hard" if label=="hard" else "Natural"
        table={f"{a}-{b}":matched_native(out[a],out[b],hard=label=="hard") for a,b in (*PRIMARY,*SECONDARY)}
        holm({f"{a}-{b}":table[f"{a}-{b}"][group]["HP"] for a,b in PRIMARY if group in table[f"{a}-{b}"]})
        data[label]=dict(raw=out,major=table,vs_JB={a:matched_native(out[a],out["J_B_2048"],hard=label=="hard") for a in ARM_ORDER})
        save(OUT/"native-confirmation.json",data)
    print("Independent native confirmation complete",flush=True)


@torch.inference_mode()
def fixed_latencies(manifest):
    from deploy import fixed_menus
    result=OUT/"deployment-timing.json"
    if result.is_file():
        return
    sources,menus=fixed_menus()
    arms={}
    for arm,pin in manifest["weights"].items():
        lane=lane_for(target_model(arm,pin))
        lane.clock=Counter()
        for _,q,_,_ in menus[:12]:
            lane.score(q)
        forward,whole,encode=[],[],[]
        for _,q,_,_ in menus:
            old=lane.clock.copy()
            before=perf_counter()
            lane.score(q)
            whole.append((perf_counter()-before)*1000)
            packed=(lane.clock["c_encode_pack_other_ns"]-old["c_encode_pack_other_ns"])/1e6
            runtime=(lane.clock["c_forward_ns"]-old["c_forward_ns"])/1e6
            encode.append(packed)
            if runtime:
                forward.append(runtime)
        arms[arm]=dict(weight=pin,whole_ms=stats(whole),forward_ms=stats(forward),encode_ms=stats(encode),
                       menus=len(menus),forward_menus=len(forward))
        lane.close()
    save(result,dict(source=sources,precision="CPU FP32",arms=arms))


def paired_arrays(plan,dose,receipts):
    # Native tapes and public C histories can be large. Keep one root's
    # verified shards live at a time and retain just its terminal HP array.
    phase=[{Path(pin["path"]).name:pin for pin in item["files"]} for item in receipts]
    out,missing=[],[]
    for card in plan["rows"]:
        ident=card["root"]["id"]
        name=ident.replace(":","-")+".json.gz"
        pins=[r.get(name) for r in phase]
        if any(x is None for x in pins):
            missing.append(dict(root=ident,reason="missing physical shard"))
            continue
        block=[read(verify_asset(pin)) for pin in pins]
        assert all(b["root"]==ident for b in block)
        paired_keys=[]
        hp=[]
        for tag in ("capacity1-choice","capacity1-recheck"):
            values=[r for x in block for r in x["batches"][tag]]
            complete=all(r["verified"] for r in values)
            if len(values)!=4*dose or not complete:
                break
            first_values=[values[i:i+4] for i in range(0,len(values),4)]
            for draw,v in enumerate(first_values):
                assert v[0]["draw"]==draw and len({r["sample"] for r in v})==1
                assert [r["candidate"] for r in v]==[c["id"] for c in card["candidates"]]
            paired_keys.append({v[0]["sample"] for v in first_values})
            hp.append([[r["fight"]["hp"] for r in v] for v in first_values])
        if len(hp)!=2:
            missing.append(dict(root=ident,reason="missing or rejected conditional proof"))
            continue
        assert len(paired_keys[0])==len(paired_keys[1])==dose and not paired_keys[0]&paired_keys[1]
        out.append((card,np.asarray(hp,np.float64)))
    return out,missing


def eligible(card):
    good=[i for i,c in enumerate(card["candidates"]) if not c["endpoint"].get("terminal") or c["endpoint"]["hp"]>0]
    return good or list(range(4))


def score_menu(bridge,card):
    bridge.clock=Counter()
    q=dict(c_menu=[dict(end=c["endpoint"]) for c in card["candidates"]],deck=card["deck"])
    chosen,vals=bridge.score(q)
    assert chosen in eligible(card)
    return np.asarray(vals),chosen


def condition_evidence(aligned, named):
    models={k:lane_for(target_model(arch,pin)) for k,(arch,pin) in named.items()}
    distribution=[]
    try:
        for card,data in aligned:
            scores=dict((k,score_menu(lane,card)) for k,lane in models.items())
            estimate=data.mean(1)
            masks=eligible(card)
            best=max(masks,key=estimate[0].__getitem__)
            s0,s1=data[0].var(0,ddof=1),data[1].var(0,ddof=1)
            edge_a,edge_b=np.triu_indices(4,1)
            delta=data[:,:,edge_a]-data[:,:,edge_b]
            reference=estimate[1,best]
            def pack(f,choice):
                second=estimate[1]
                e=f-estimate
                d=f[edge_a]-f[edge_b]
                e_delta=d-delta.mean(1)
                return dict(score=f.tolist(),chosen=int(choice),absolute_cross=(e[0]*e[1]).tolist(),
                            delta_cross=(e_delta[0]*e_delta[1]).tolist(),
                            absolute_one_mse=float(np.mean(e[1]**2)),delta_one_mse=float(np.mean(e_delta[1]**2)),
                            near_cross=float(e_delta[0,0]*e_delta[1,0]),picked_HP=float(second[choice]),
                            regret_HP=float(reference-second[choice]),gain_vs_original=float(second[choice]-second[0]))
            distribution.append(dict(world=card["world"],root=card["root"]["id"],room=card["room"],enc=card["enc"],
                                     label_var=[s0.tolist(),s1.tolist()],delta_se=(delta.std(1,ddof=1)/data.shape[1]**.5).tolist(),
                                     labels=estimate.tolist(),reference=int(best),deployed_second_HP=float(estimate[1,0]),
                                     model={k:pack(*v) for k,v in scores.items()}))
    finally:
        for model in models.values():
            model.close()
    return distribution


def estimate_row(rows, extract):
    return world_ci([(r["world"],r["room"],extract(r)) for r in rows])


def condition_report(rows, names):
    output={}
    for tag, subset in (("all",rows),*((r,[q for q in rows if q["room"]==r]) for r in ROOMS)):
        if not subset:
            continue
        metrics={}
        for name in names:
            model=lambda r:r["model"][name]
            metrics[name]=dict(
                absolute_cross_HP2=estimate_row(subset,lambda r:float(np.mean(model(r)["absolute_cross"]))),
                delta_cross_HP2=estimate_row(subset,lambda r:float(np.mean(model(r)["delta_cross"]))),
                near_cross_HP2=estimate_row(subset,lambda r:model(r)["near_cross"]),
                absolute_single_RMSE=float(np.mean([model(r)["absolute_one_mse"] for r in subset])**.5),
                delta_single_RMSE=float(np.mean([model(r)["delta_one_mse"] for r in subset])**.5),
                negative_absolute=sum(x<0 for r in subset for x in model(r)["absolute_cross"]),
                negative_delta=sum(x<0 for r in subset for x in model(r)["delta_cross"]),
                gain_vs_original=estimate_row(subset,lambda r:model(r)["gain_vs_original"]),
                regret=estimate_row(subset,lambda r:model(r)["regret_HP"]),
                vs_JB=estimate_row(subset,lambda r:model(r)["picked_HP"]-r["model"]["J_B_2048"]["picked_HP"]))
        comparison={}
        for a,b in (*PRIMARY,*SECONDARY):
            comparison[f"{a}-{b}"]=dict(selection_HP=estimate_row(subset,lambda r:r["model"][a]["picked_HP"]-r["model"][b]["picked_HP"]),
                     absolute_cross_HP2=estimate_row(subset,lambda r:float(np.mean(r["model"][a]["absolute_cross"])-np.mean(r["model"][b]["absolute_cross"]))),
                     delta_cross_HP2=estimate_row(subset,lambda r:float(np.mean(r["model"][a]["delta_cross"])-np.mean(r["model"][b]["delta_cross"]))))
        output[tag]=dict(roots=len(subset),metrics=metrics,direct=comparison)
    return output


def conditions():
    manifest=frozen_models()
    outline=OUT/"condition-plan.json"
    plan=read(verify_asset(read(outline)["raw"]))
    notes=[OUT/"condition-base-end.json"]
    if (OUT/"condition-extension-end.json").exists():
        notes.append(OUT/"condition-extension-end.json")
    if not notes[0].exists():
        notes[0]=OUT/"condition-base-progress.json"
    if not notes[0].exists():
        raise ValueError("No complete conditional group ledger")
    dose=16*len(notes)
    panel_key=sha(OUT/"confirmation-models.json")
    seal(OUT/f"conditional-confirmation-lock-{dose}.json",dict(identity=panel_key,rounds={p.name:sha(p) for p in notes},
         candidates=sha(outline),dose_per_batch=dose))
    aligned,missing=paired_arrays(plan,dose,[read(p) for p in notes])
    assert aligned
    named={a:(a,pin) for a,pin in manifest["weights"].items()}
    named["old_C"]=("old_C",frozen_assets()["old_C"])
    for step in manifest["condition_markers"]:
        for arm in ARM_ORDER:
            if checkpoint(arm,step)!=named[arm][1]:
                named[f"{arm}@{step}"]=(arm,checkpoint(arm,step))
    started=perf_counter()
    result=condition_evidence(aligned,named)
    target=RAW/"condition"/f"comparison-{dose}.json.gz"
    save(target,result)
    summaries=condition_report(result,named)
    two=np.asarray([r["labels"] for r in result])
    differences=two[:,0]-two[:,1]
    i,j=np.triu_indices(4,1)
    term=sum(c["endpoint"].get("terminal") is True for r,_ in aligned for c in r["candidates"])
    issue=dict(roots=len(result),dose_per_batch=dose,missing=missing,raw=receipt(target),
               summaries=summaries,encounters=dict(Counter(r["enc"] for r in result)),wall_s=perf_counter()-started,
               between_batches_RMS_HP=float(np.mean(differences**2)**.5),
               delta_between_batches_RMS_HP=float(np.mean((differences[:,i]-differences[:,j])**2)**.5),
               terminal_slots_executed=2*dose*term,terminal_slots_reused=0,
               label_var_HP2=stats([v for r in result for batch in r["label_var"] for v in batch]),
               pair_se_HP=stats([v for r in result for batch in r["delta_se"] for v in batch]))
    save(OUT/f"conditional-confirmation-{dose}.json",issue)
    describe_mechanisms(aligned,result,dose)
    print("Independent conditioned value confirmation",len(result),dose,flush=True)


def describe_mechanisms(aligned,result,dose):
    names=("LAGAVULIN_MATRIARCH_BOSS","CEREMONIAL_BEAST_BOSS","WATERFALL_GIANT_BOSS")
    reports={k:dict(roots=0,states=Counter(),wake_pairs=[]) for k in names}
    for (card,_),row in zip(aligned,result,strict=True):
        if card["enc"] not in reports:
            continue
        info=reports[card["enc"]]
        info["roots"]+=1
        asleep,awake=[],[]
        for i,c in enumerate(card["candidates"]):
            enemies=c["endpoint"].get("enemies",[])
            for enemy in enemies[:1]:
                powers={name for name,_ in enemy.get("powers",[])}
                intent=enemy.get("intent")
                state="asleep" if "Asleep" in powers or intent=="Sleep" else "awake"
                if card["enc"]==names[0]:
                    (asleep if state=="asleep" else awake).append((i,enemy["hp"]))
                    info["states"][state]+=1
                elif card["enc"]==names[1]:
                    info["states"]["Plow present" if "Plow" in powers else "Plow absent"]+=1
                else:
                    info["states"][intent]+=1
        for i,h in asleep:
            for j,w in awake:
                if w>=h:
                    continue
                model={k:v["score"][j]-v["score"][i] for k,v in row["model"].items()}
                labels=[batch[j]-batch[i] for batch in row["labels"]]
                info["wake_pairs"].append(dict(world=card["world"],root=row["root"],asleep=i,awake=j,
                     damage_difference=h-w,reference_delta_HP=labels,predicted_delta_HP=model))
    for enc,info in reports.items():
        rows=[r for r in result if r["enc"]==enc]
        info["selected_gain_vs_JB"]={name:estimate_row(rows,lambda r:r["model"][name]["picked_HP"]-r["model"]["J_B_2048"]["picked_HP"])
                                    for name in ARM_ORDER} if rows else {}
    save(OUT/f"mechanisms-{dose}.json",dict(evidence=reports,scope="descriptive, all predicates on public candidate C",
        wake_proxy="an awake candidate C with lower enemy HP than a same-root asleep candidate C"))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("phase",choices=("native","condition"))
    cli.add_argument("--lanes",type=int,default=4)
    opt=cli.parse_args()
    settings()
    if opt.phase=="native":
        native(opt.lanes)
    else:
        conditions()
