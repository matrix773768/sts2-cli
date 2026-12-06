"""Revalidate the archived proofs and estimate held-out conditional selection."""
from collections import Counter
from itertools import combinations
from time import perf_counter
import numpy as np

from pilot_portfolio_paths import DRAWS, NAMES, OUT, RAW, checked, pin, read, save
from pilot_portfolio_run import native_proof_matches

DOSES=(4,8,16,32)
PAIRS=tuple(combinations(range(len(NAMES)),2))
BOOTSTRAPS=8192


def scalar(x):
    return None if not np.isfinite(x) else float(x)


def interval(x,draws):
    x=np.asarray(x)
    means=np.mean(x[draws],axis=1)
    return dict(mean=float(np.mean(x)),ci95=np.quantile(means,[.025,.975]).tolist())


def load_data(roots,plan,gate):
    from pipeline import digest
    index={r["id"]:i for i,r in enumerate(roots)}
    shape=(len(roots),len(NAMES),2,DRAWS)
    hp=np.full(shape,np.nan)
    potions=np.full(shape,np.nan)
    cost=np.full(shape,np.nan)
    seen=set()
    counts=Counter()
    details=[]
    timings=Counter()
    models={n:Counter() for n in NAMES}
    index_path=OUT/"condition-index.json"
    registered={q["path"]:q for q in read(index_path)["files"]} if index_path.exists() else {}
    refs=[pin(p) for p in sorted((RAW/"conditions").rglob("*.json.gz"))]
    for ref in refs:
        if ref["path"] in registered:
            assert ref==registered[ref["path"]]
        q=read(checked(ref)[0])
        r=index[q["root"]]
        k=NAMES.index(q["policy"])
        s=("A","B").index(q["phase"])
        root=roots[r]
        name=NAMES[k]
        assert q["identity"]==plan["policies"][name]["strategy_sha"]
        assert q["public_sha"]==digest(gate["roots"][root["id"]])
        assert q["seed"]==root["seed"]
        timings.update(proof_s=q["proof_s"],shard_s=q["wall_s"])
        models[name].update(proof_s=q["proof_s"],shard_s=q["wall_s"])
        for row in q["rows"]:
            j=row["index"]
            slot=(r,k,s,j)
            assert slot not in seen and row["key"]==root["conditions"][q["phase"]][j]
            seen.add(slot)
            status=row["status"] if row["verified"] else "unverified:"+row["status"]
            counts[root["room"],name,status]+=1
            play=row["timing"]["play_s"]
            cost[slot]=play+q["proof_s"]/len(q["rows"])
            timings["play_s"]+=play
            models[name].update(play_s=play,routes=1,transitions=row.get("transitions",0),
                                menus=row.get("menu_count",0),steps=row.get("steps",0))
            for metric,val in row["timing"].items():
                if metric.endswith("_ns"):
                    timings[metric]+=val
                    models[name][metric]+=val
            if row["verified"]:
                assert native_proof_matches(row["proof"],row["fight"])
                assert row["hp"]==row["fight"]["hp"] and row["win"]==(row["hp"]>0)
                hp[slot]=row["hp"]
                potions[slot]=row["potions"]
            else:
                assert row["hp"] is None
            if not row["verified"] or row["terminal_deferrals"]:
                details.append(dict(root=q["root"],room=root["room"],encounter=root["encounter"],policy=name,
                    phase=q["phase"],status=status,index=j,key=row["key"],steps=row.get("steps"),
                    deferrals=row.get("terminal_deferrals",[]),hp=row["hp"],asset=ref["path"]))
    assert set(registered)<={ref["path"] for ref in refs}
    save(OUT/"replay-index.json",dict(files=refs,revalidated=int(np.isfinite(hp).sum()),
         counts=[dict(room=k[0],policy=k[1],status=k[2],count=v) for k,v in sorted(counts.items())],
         rows=details,timings=dict(timings),by_model=models,planned=int(np.prod(shape)),observed=len(seen)))
    return hp,potions,cost


def performance(h,y,entry,draws,potions=None):
    diff=(h-y).mean(axis=1)
    result=dict(gain=interval(diff,draws),loss=float(np.mean(entry-h.mean(axis=1))),
                deaths=int((h==0).sum()),routes=h.size,death_rate=float((h==0).mean()),
                rescued=int(((h>0)&(y==0)).sum()),new_deaths=int(((h==0)&(y>0)).sum()))
    if potions is not None:
        result["potions"]=float(potions.mean())
    return result


def cross(h,p,selectors,held,base,entries,draws,mapper):
    a=h[np.arange(len(h)),selectors,held]
    out=performance(a,base,entries,draws,p[np.arange(len(h)),selectors,held])
    out["vs_encounter"]=interval((a-mapper).mean(axis=1),draws)
    counts=Counter(NAMES[i] for i in selectors)
    out["selected"]=dict(counts)
    return out,a


def choice_ranks(x):
    # Pairwise midranks do not turn ties into arbitrary rank agreement.
    return ((x[:,None]<x).sum(axis=0) + .5*(x[:,None]==x).sum(axis=0))


def pair_stats(h,draws,roots):
    delta=np.stack([h[:,i]-h[:,j] for i,j in PAIRS],axis=1)
    means=delta.mean(axis=-1)
    a,b=means[:,:,0],means[:,:,1]
    var=delta.var(axis=-1,ddof=1).mean(axis=-1)
    cross=a*b
    noise=.5*(a-b)**2
    eligible=(a!=0)&(b!=0)
    agree=(np.sign(a)==np.sign(b)) & eligible
    summary=dict(cross_hp2=interval(cross.mean(axis=1),draws),single_batch_noise_hp2=interval(noise.mean(axis=1),draws),
                 repeat_rmse=float(np.sqrt(2*noise.mean())),sign_agreement=scalar(agree.sum()/eligible.sum()) if eligible.any() else None,
                 nonzero_pairs=int(eligible.sum()),pairs=int(a.size))
    summary["pairwise"]=[
        dict(left=NAMES[i],right=NAMES[j],cross_hp2=interval(cross[:,k],draws),noise_hp2=interval(noise[:,k],draws),
             repeat_rmse=float(np.sqrt(2*noise[:,k].mean())),nonzero=int(eligible[:,k].sum()),
             sign_agreement=float(agree[:,k].sum()/eligible[:,k].sum()) if eligible[:,k].any() else None,
             per_world_variance=float(var[:,k].mean()))
        for k,(i,j) in enumerate(PAIRS)]
    summary["stderr"]={
        str(n):dict(rms=float(np.sqrt(var.mean()/n)),median=float(np.median(np.sqrt(var/n))),
                    p90=float(np.quantile(np.sqrt(var/n),.90))) for n in (4,8,16,32,64,100,128)}
    summary["by_encounter"]={
        enc:dict(n=len(ix),per_world_variance=float(var[ix].mean()),
                 repeat_rmse=float(np.sqrt(2*noise[ix].mean())),cross_hp2=float(cross[ix].mean()))
        for enc in sorted({r["encounter"] for r in roots})
        for ix in [[i for i,r in enumerate(roots) if r["encounter"]==enc]]}
    return summary,means,var


def evaluate(h,p,roots,plan):
    n=len(roots)
    if n==0:
        return dict(roots=0),[]
    rng=np.random.default_rng(15201)
    if roots[0]["room"]=="Ordinary":
        draws=rng.integers(n,size=(BOOTSTRAPS,n))
    else:
        groups={e:[i for i,r in enumerate(roots) if r["encounter"]==e]
                for e in sorted({r["encounter"] for r in roots})}
        draws=np.concatenate([rng.choice(ix,size=(BOOTSTRAPS,len(ix))) for ix in groups.values()],axis=1)
    entries=np.asarray([r["hp"] for r in roots])
    hmean=h.mean(axis=-1)
    observed=hmean.argmax(axis=1)
    aggregate=h.reshape(n,len(NAMES),-1)
    pot=p.reshape(n,len(NAMES),-1)
    base=aggregate[:,0]
    mapidx=np.asarray([NAMES.index(plan["historical_five_map"].get(r["encounter"],NAMES[0])) for r in roots])
    mapped=aggregate[np.arange(n),mapidx]
    bestidx=NAMES.index(plan["historical_global"])
    historical_map=np.asarray([plan["historical_full_map"].get(r["encounter"]) in NAMES for r in roots])
    oracle=aggregate.max(axis=1)
    fixed={name:performance(aggregate[:,i],base,entries,draws,pot[:,i]) for i,name in enumerate(NAMES)}
    out=dict(roots=n,fixed=fixed,historical_global=plan["historical_global"],
             five_encounter=performance(mapped,base,entries,draws,pot[np.arange(n),mapidx]),
             oracle=performance(oracle,base,entries,draws),
             full_map_in_study=int(historical_map.sum()))
    if historical_map.any():
        chosen=np.asarray([NAMES.index(plan["historical_full_map"][roots[i]["encounter"]]) for i in np.flatnonzero(historical_map)])
        local=np.flatnonzero(historical_map)
        use=rng.integers(len(local),size=(BOOTSTRAPS,len(local)))
        out["full_map_supported"]=performance(aggregate[local,chosen],base[local],entries[local],use,pot[local,chosen])
    global_idx=hmean.mean(axis=0).argmax(axis=0)
    held_global=np.concatenate((h[:,global_idx[1],0],h[:,global_idx[0],1]),axis=1)
    held_global_p=np.concatenate((p[:,global_idx[1],0],p[:,global_idx[0],1]),axis=1)
    out["crossfit_global"]=dict(picks=[NAMES[i] for i in global_idx],
                               **performance(held_global,base,entries,draws,held_global_p))
    out["best_fixed_observed"]=max(NAMES,key=lambda name:fixed[name]["gain"]["mean"])
    out["best_batch_match"]=float(np.mean(observed[:,0]==observed[:,1]))
    ranks=[(choice_ranks(a),choice_ranks(b)) for a,b in hmean.transpose(0,2,1)]
    correlations=[float(np.corrcoef(a,b)[0,1]) for a,b in ranks if np.ptp(a) and np.ptp(b)]
    out["rank_spearman"]=float(np.mean(correlations)) if correlations else None
    out["ranking_roots"]=len(correlations)
    out["ties_at_max"]=(hmean==hmean.max(axis=1,keepdims=True)).sum(axis=1).astype(int).tolist()
    out["pair"],means,var=pair_stats(h,draws,roots)
    routes={}
    choices={}
    for k in DOSES:
        choose=h[:,:,:,:k].mean(axis=-1).argmax(axis=1)
        choices[k]=choose
        ab,a=cross(h,p,choose[:,0],1,h[:,0,1],entries,draws,h[np.arange(n),mapidx,1])
        ba,b=cross(h,p,choose[:,1],0,h[:,0,0],entries,draws,h[np.arange(n),mapidx,0])
        both=np.concatenate((b,a),axis=1)
        select_pot=np.concatenate((p[np.arange(n),choose[:,1],0],p[np.arange(n),choose[:,0],1]),axis=1)
        sym=performance(both,base,entries,draws,select_pot)
        sym["vs_encounter"]=interval((both-mapped).mean(axis=1),draws)
        sym["vs_historical_fixed"]=interval((both-aggregate[:,bestidx]).mean(axis=1),draws)
        om=out["oracle"]["gain"]
        sym["oracle_fraction"]=sym["gain"]["mean"]/om["mean"] if om["mean"]>=.25 and om["ci95"][0]>0 else None
        for obj,held in ((ab,1),(ba,0)):
            ceiling=performance(h[:,:,held].max(axis=1),h[:,0,held],entries,draws)
            obj["oracle"]=ceiling
            om=ceiling["gain"]
            obj["oracle_fraction"]=obj["gain"]["mean"]/om["mean"] if om["mean"]>=.25 and om["ci95"][0]>0 else None
        routes[str(k)]={"A_to_B":ab,"B_to_A":ba,"symmetric":sym,"fold_best_match":float(np.mean(choose[:,0]==choose[:,1]))}
    for k,choose in choices.items():
        routes[str(k)]["changes_vs_K32"]=int((choose!=choices[32]).sum())
        routes[str(k)]["changes_from_previous"]=None if k==4 else int((choose!=choices[k//2]).sum())
    out["routes"]=routes
    rows=[]
    for i,r in enumerate(roots):
        rows.append(dict(id=r["id"],seed=r["seed"],room=r["room"],encounter=r["encounter"],entry=r["hp"],
                   mean_hp={name:hmean[i,k].tolist() for k,name in enumerate(NAMES)},
                   pair_means={NAMES[a]+"|"+NAMES[b]:means[i,k].tolist() for k,(a,b) in enumerate(PAIRS)},
                   pair_variance={NAMES[a]+"|"+NAMES[b]:float(var[i,k]) for k,(a,b) in enumerate(PAIRS)},
                   selected={k:[NAMES[t] for t in choices[k][i]] for k in DOSES},encounter_policy=NAMES[mapidx[i]]))
    return out,rows


def missing_sensitivity(h,roots,plan):
    """A/B selection remains fixed wherever the selection batch has all labels."""
    n=len(roots)
    if not n:
        return {}
    mapidx=np.asarray([NAMES.index(plan["historical_five_map"].get(r["encounter"],NAMES[0])) for r in roots])
    complete_select=np.isfinite(h).all(axis=(1,3))
    a=np.where(np.isfinite(h),h,0.)
    optimistic=np.where(np.isfinite(h),h,np.inf)
    out=dict(missing=int((~np.isfinite(h)).sum()),total=int(h.size),
             fully_known_selection_folds=int(complete_select.sum()),all_folds=2*n)
    for k in DOSES:
        choice=a[:,:,:,:k].mean(axis=-1).argmax(axis=1)
        valid=np.isfinite(h[:,:,:,:k]).all(axis=(1,3))
        bases={}
        for opponent,idx in (("jb",np.zeros(n,dtype=int)),("encounter",mapidx)):
            pieces=[]
            opportunities=[]
            for s in (0,1):
                route=a[np.arange(n),choice[:,s],1-s]
                reference=optimistic[np.arange(n),idx,1-s]
                bound=np.where(choice[:,s,None]==idx[:,None],0,route-reference)
                pieces.append(bound[valid[:,s]])
                opportunities.append(int(valid[:,s].sum()))
            concat=np.concatenate(pieces,axis=0)
            bases[opponent]=dict(known_selection_folds=sum(opportunities),missing_comparator_keys=int((~np.isfinite(concat)).sum()),
                                 conservative_gain=scalar(concat.mean()) if concat.size else None)
        out[str(k)]=bases
    return out


def run():
    t=perf_counter()
    all_roots=read(OUT/"root-plan.json")["roots"]
    plan=read(OUT/"policy-plan.json")
    gate=read(OUT/"public-gate.json")
    hp,potions,cost=load_data(all_roots,plan,gate)
    panels={}
    details=[]
    complete=np.isfinite(hp).all(axis=(1,2,3))
    for group in ("Hard","Elite","Boss","Ordinary"):
        relevant=np.array([r["room"]==group or (group=="Hard" and r["room"] in ("Elite","Boss")) for r in all_roots])
        root_index=np.flatnonzero(relevant&complete)
        rr=[all_roots[i] for i in root_index]
        value,rows=evaluate(hp[root_index],potions[root_index],rr,plan)
        value["planned_roots"]=int(relevant.sum())
        value["observed_labels"]=int(np.isfinite(hp[relevant]).sum())
        value["observed_attempts"]=int(np.isfinite(cost[relevant]).sum())
        value["missing_sensitivity"]=missing_sensitivity(hp[relevant],[r for i,r in enumerate(all_roots) if relevant[i]],plan)
        value["sampling_worker_s"]={k:dict(A=float(np.nansum(cost[relevant,:,0,:k])),
                  B=float(np.nansum(cost[relevant,:,1,:k]))) for k in DOSES}
        panels[group]=value
        if group!="Hard":
            details.extend(rows)
    # Full Hard is balanced by contract. Suppress an ostensibly equal-Hard number if missingness broke this.
    if panels["Hard"]["roots"]!=panels["Hard"]["planned_roots"]:
        panels["Hard"]["scope"]="complete-root subset; missing roots can break encounter balance"
    save(OUT/"root-estimates.json",details)
    save(OUT/"analysis.json",dict(panels=panels,doses=DOSES,bootstrap=BOOTSTRAPS,elapsed=perf_counter()-t))
    print("analyzed",[(k,v["roots"],v["observed_labels"]) for k,v in panels.items()],flush=True)


if __name__=="__main__":
    run()
