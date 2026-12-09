"""Compare prepaired native simulations, respecting the shared condition blocks."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter

import numpy as np
import orjson

from adaptive import PAIRS, WEIGHTS, best, board, clear_directions, pairdiff, previous_cases
from run import ROOT, open_pin, output, pin, read, save
from rank_inventory import read_gzip

ARMS = ("native","coupled")
METRICS = ("L","death","potions","actions")
RESAMPLES = 4096


def finite(value):
    return float(value) if np.isfinite(value) else None


def ci(values):
    return np.moveaxis(np.percentile(values,(2.5,97.5),axis=0),0,-1).tolist()


def loss_stats(values):
    diff = pairdiff(values[...,0])
    variance = diff.var(-2,ddof=1)
    loss = values[...,0]
    centered = loss-loss.mean(-2,keepdims=True)
    cov = np.einsum("...ki,...kj->...ij",centered,centered)
    mixed = np.einsum("...tij,t->...ij",cov,WEIGHTS**2)
    cov = np.concatenate((cov,mixed[...,None,:,:]),axis=-3)
    diag = cov.diagonal(axis1=-2,axis2=-1)
    denom = np.sqrt(diag[..., :, None]*diag[..., None, :])
    corr = np.divide(cov,denom,out=np.full_like(cov,np.nan),where=(denom!=0))
    pair_corr = corr[..., [i for i,j in PAIRS], [j for i,j in PAIRS]]
    return variance,pair_corr


def aggregate_tiers(stat, variance=False):
    """Insert combined 2:1 estimate. Both room panels are independent."""
    weight = WEIGHTS**2 if variance else WEIGHTS
    combined = np.einsum("...asc,s->...ac",stat,weight)
    return np.concatenate((stat,combined[...,None,:]),axis=-2)


def data(rows):
    arm_data = []
    for arm in ARMS:
        tiers = []
        for t in ("N","E"):
            ordered = sorted((row for row in rows if row["block"]["tier"]==t),
                             key=lambda r:r["block"]["index"])
            tiers.append([[[o[k] for k in METRICS] for o in r["arms"][arm]] for r in ordered])
        arm_data.append(tiers)
    return np.array(arm_data)


def task_set(root, rows, opening, timings):
    values = data(rows)
    skip = root["menu"]["cards"].index(None)
    pair_mask = np.array([skip in (a,b) for a,b in PAIRS])
    order = np.zeros((2,2,2,4))
    positions = {arm: Counter() for arm in ARMS}
    rng_profiles = {arm:Counter() for arm in ARMS}
    changes, native_seconds, proof_seconds, cpu = np.zeros((4,2))
    reused = 0
    for i,case in enumerate(rows):
        index = 0 if case["block"]["tier"]=="N" else 1
        reused += sum(x==y for x,y in zip(*(case["chosen"][arm] for arm in ARMS)))
        for a,arm in enumerate(ARMS):
            acts = case["arms"][arm]
            native_seconds[a] += sum(o["native_s"] for o in acts)
            proof_seconds[a] += sum(o["proof_s"] for o in acts)
            cpu[a] += sum(o.get("cpu_s",o["native_s"]+o["proof_s"]) for o in acts)
            detail = [opening[c]["rows"][i][slot] for c,slot in enumerate(case["chosen"][arm])]
            for pair,(u,v) in enumerate(PAIRS):
                x,y = detail[u],detail[v]
                # Type/upgrade overlap complements strict permanent instance overlap.
                ident = lambda observation: Counter(orjson.dumps(c,option=orjson.OPT_SORT_KEYS)
                                                    for c in observation["initial"])
                common_facts = sum((ident(x) & ident(y)).values())
                h,s,d = case["metrics"][arm]["pair"][pair]
                order[a,index,int(pair_mask[pair])] += [h,common_facts,s/(s+d) if s+d else .5,1]
            for c,x in enumerate(detail):
                pos = case["metrics"][arm]["positions"][c]
                if pos is not None:
                    positions[arm][f"{c}/{pos[0]}/{pos[1]}"] += 1
                rng_profiles[arm][",".join(map(str,x["rng"]))]+=1
        changes[index] += case["chosen"]["native"]!=case["chosen"]["coupled"]
    var,corr = loss_stats(values)
    count = values.shape[2]
    extra = timings["open_cpu_s"]+timings["matching_cpu_s"]
    means = values.mean(2)
    return dict(root=root, values=values, variance=aggregate_tiers(var,True), correlation=corr,
                means=np.concatenate((means,np.einsum("atcm,t->acm",means,WEIGHTS)[:,None]),axis=1),
                pos=positions, opening=order, rng=rng_profiles, slot_changes=changes,
                cost=dict(native_s=native_seconds.tolist(),proof_s=proof_seconds.tolist(),
                          battle_cpu_s=cpu.tolist(), measured_cpu="cpu_s" in rows[0]["arms"]["native"][0],
                          extra_cpu_s=extra,
                          open_s=timings["open_wall_s"], recover_s=timings["recover_s"],
                          matched=reused, snapshots=timings["openings"], recoveries=timings["recoveries"],
                          virtual=count*2*4, physical=timings["counts"].get("FULL",0)))


def bootstrap(units,rng):
    n = len(units)
    ancestors = {}
    for i,u in enumerate(units):
        ancestors.setdefault(u["root"]["menu"]["seed"],[]).append(i)
    averaged = np.zeros((RESAMPLES,n,2,3,6))
    marginal = np.zeros((RESAMPLES,n,3,4,len(METRICS)))
    for i,unit in enumerate(units):
        vals = unit["values"]
        selected = rng.integers(vals.shape[2],size=(RESAMPLES,2,vals.shape[2]))
        projected = vals[:,np.arange(2)[None,:,None],selected].transpose(1,0,2,3,4,5)
        averaged[:,i] = aggregate_tiers(loss_stats(projected)[0],True)
        delta = projected[:,1].mean(2)-projected[:,0].mean(2)
        marginal[:,i] = np.concatenate((delta,np.einsum("rtcm,t->rcm",delta,WEIGHTS)[:,None]),axis=1)
    # Draw ancestors with replacement, preserving all their menus and each menu's six pairs.
    groups = list(ancestors.values())
    selected = rng.integers(len(groups),size=(RESAMPLES,len(groups)))
    counts = np.zeros((RESAMPLES,n))
    for i,indices in enumerate(groups):
        counts[:,indices] = (selected==i).sum(1)[:,None]
    counts /= counts.sum(1,keepdims=True)
    return averaged,marginal,counts


def panel(units, rng):
    samples,marg,counts = bootstrap(units,rng)
    pairsets = dict(all=np.ones((len(units),6),bool),
                    skip_add=np.array([[u["root"]["menu"]["cards"].index(None) in p for p in PAIRS] for u in units]))
    pairsets["add_add"] = ~pairsets["skip_add"]
    costs = {}
    costs["collect"] = np.sum([u["cost"]["native_s"] for u in units],axis=0)
    costs["proof"] = np.sum([u["cost"]["proof_s"] for u in units],axis=0)
    costs["extra"] = sum(u["cost"]["extra_cpu_s"] for u in units)
    costs["battle_cpu"] = np.sum([u["cost"]["battle_cpu_s"] for u in units],axis=0)
    arm_cost = costs["battle_cpu"]+[0,costs["extra"]]
    cost_ratio = arm_cost[1]/arm_cost[0]
    per_unit = []
    for u in units:
        vals=u["values"]
        per_unit.append(dict(id=u["root"]["menu"]["id"],seed=u["root"]["menu"]["seed"],
                             coverage=u["root"]["coverage"],variance=u["variance"].tolist(),
                             correlation=[[list(map(finite,b)) for b in t] for t in u["correlation"]],
                             means=u["means"].tolist(),marginal_ci=ci((marg[:,len(per_unit)])),
                             profiles=u["rng"],added_positions=u["pos"],times=u["cost"],
                             L_distribution=[[[[int(c) for c in np.bincount(vals[a,t,:,o,0].astype(int))]
                                               for o in range(4)] for t in range(2)] for a in range(2)]))
    output_groups = {}
    for label,mask in pairsets.items():
        selected = (samples*mask[None,:,None,None,:]).sum(-1)/mask.sum(-1)[None,:,None,None]
        paired = np.einsum("rn,rnat->rat",counts,selected)
        dv = paired[:,1]/np.maximum(paired[:,0],1e-9)
        var = np.mean([u["variance"][...,ids].mean(-1) for u,ids in zip(units,mask)],axis=0)
        ratios = var[1]/np.maximum(var[0],1e-9)
        se = np.sqrt(var/units[0]["values"].shape[2])
        correlations = np.stack([u["correlation"][...,ids] for u,ids in zip(units,mask)])
        supported = np.isfinite(correlations).sum((0,3))
        corr = np.divide(np.nansum(correlations,axis=(0,3)),supported,
                         out=np.full(supported.shape,np.nan),where=supported>0)
        output_groups[label]=dict(variance=var.tolist(),ratio=ratios.tolist(),ratio_ci=ci(dv),
                                  efficiency=(1/(ratios*cost_ratio)).tolist(),
                                  efficiency_ci=ci(1/np.maximum(dv*cost_ratio,1e-9)),
                                  se=se.tolist(),corr=[[finite(x) for x in row] for row in corr])
    means = np.mean([u["means"] for u in units],axis=0)
    # Pair the two methods within the very same menu, option and opened block.
    m = np.einsum("rn,rntom->rtom",counts,marg)
    quantiles, room_samples = {}, []
    for t,name in enumerate(("N","E")):
        q = np.stack([u["values"][:,t] for u in units]).transpose(1,0,2,3,4)
        room_samples.append(q.reshape(2,-1,len(METRICS)))
        quantiles[name] = np.percentile(room_samples[-1],[10,25,50,75,90],axis=1).transpose(1,2,0).tolist()
    mixed = np.concatenate((room_samples[0],*room_samples),axis=1)
    quantiles["M"] = np.percentile(mixed,[10,25,50,75,90],axis=1).transpose(1,2,0).tolist()
    opening = np.sum([u["opening"] for u in units],axis=0)
    marginal = dict(means=means.tolist(),delta=(means[1]-means[0]).tolist(),
                    delta_ci=ci(m),quantiles=quantiles,
                    all_option_mean=means.mean(-2).tolist(),
                    all_option_delta_ci=ci(m.mean(-2)))
    return dict(menus=len(units),ancestors=len(set(u["root"]["menu"]["seed"] for u in units)),
                cost=dict(collect=costs["collect"].tolist(),proof=costs["proof"].tolist(),
                          battle_cpu=costs["battle_cpu"].tolist(),
                          measured_cpu=all(u["cost"]["measured_cpu"] for u in units),
                          extra=costs["extra"],cost_ratio=float(cost_ratio),
                          open_s=sum(u["cost"]["open_s"] for u in units),
                          recover_s=sum(u["cost"]["recover_s"] for u in units),
                          **{k:sum(u["cost"][k] for u in units)
                             for k in ("snapshots","recoveries","matched","virtual","physical")}),
                slot_changes=np.sum([u["slot_changes"] for u in units],axis=0).tolist(),
                opening=(opening[...,:3]/opening[...,3:]).tolist(),groups=output_groups,
                marginal=marginal, per_menu=per_unit)


def choice_stats(units, old, rng, independent=None):
    selection = []
    for u in units:
        root = u["root"]
        bxl = root["menu"]["bxl"]
        vals = u["values"][...,0]
        if independent is not None:
            rows = independent[root["index"]]
        else:
            rows = (old[root["menu"]["id"]] if root["group"]=="history"
                    else read_gzip(root["ref"])["scenarios"])
        reference = board(rows)[...,0]
        ref_mean = WEIGHTS@reference.mean(1)
        ref_sides = [WEIGHTS@x.mean(1) for x in np.split(reference,2,axis=1)]
        clear = clear_directions(ref_mean,reference)
        fold_size = vals.shape[2]//2
        for k in (4,8,16):
            if k>2*fold_size:
                continue
            idx = rng.random((2,2,2048,fold_size)).argsort(-1)[...,:k]
            ref_idx = rng.random((2,2048,reference.shape[1])).argsort(-1)[...,:k]
            for a, arm in enumerate(ARMS):
                if k<=fold_size:
                    estimates = []
                    for f in (0,1):
                        focal = vals[a,:,f*fold_size:(f+1)*fold_size]
                        means = focal[np.arange(2)[:,None,None],idx[f]].mean(2)
                        estimates.append(np.einsum("t,trc->rc",WEIGHTS,means))
                    estimates = np.array(estimates)
                    selected = best(estimates,bxl)
                    agree = float((selected[0]==selected[1]).mean())
                else:
                    if k==2*fold_size:
                        estimates=np.array([WEIGHTS@vals[a].mean(1)])
                    else:
                        continue
                    selected=best(estimates,bxl)
                    agree=None
                truth = pairdiff(ref_mean)
                directions = np.sign(pairdiff(estimates))==np.sign(truth)
                by_ref = reference[np.arange(2)[:,None,None],ref_idx].mean(2)
                alternative = best(np.einsum("t,trc->rc",WEIGHTS,by_ref),bxl)
                ref_agree = float((selected==alternative).mean()) if selected.shape[0]==1 else None
                ref_crossfit = sum(side[selected]-side[int(best(other,bxl))]
                                   for side,other in (ref_sides,ref_sides[::-1]))/2
                selection.append(dict(id=root["menu"]["id"],seed=root["menu"]["seed"],k=k,arm=arm,
                    stability=agree,ref_agree=ref_agree,gain=float((ref_mean[bxl]-ref_mean[selected]).mean()),
                    regret=float((ref_mean[selected]-ref_mean.min()).mean()),
                    ref_crossfit_regret=float(ref_crossfit.mean()),
                    correct=float(directions[...,clear].mean()) if clear.any() else None,
                    clear=int(clear.sum()), eval_reference_n=reference.shape[1]))
    result = []
    for k in (4,8,16):
        for arm in ARMS:
            included=[e for e in selection if e["k"]==k and e["arm"]==arm]
            if included:
                metrics={}
                for key in ("stability","ref_agree","gain","regret","ref_crossfit_regret","correct"):
                    vals=[e[key] for e in included if e[key] is not None]
                    metrics[key]=float(np.mean(vals)) if vals else None
                result.append(dict(k=k,arm=arm,**metrics))
    return dict(group=result, menus=selection)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("sample")
    parser.add_argument("--independent")
    args = parser.parse_args()
    start = perf_counter()
    source = ROOT/args.sample/"result.json"
    previous = read(source)
    assert previous["passed"]
    plan = read(open_pin(previous["plan"]))
    truth,cases=previous_cases()
    additional = {}
    independent_file = ROOT/args.independent/"result.json" if args.independent else None
    if independent_file:
        independent = read(independent_file)
        assert independent["passed"]
        independent_plan = read(open_pin(independent["plan"]))
        planned = {r["index"]:r for r in plan["roots"]}
        assert all(all(r[k]==planned[r["index"]][k] for k in ("menu","source","alternatives","pool"))
                   for r in independent_plan["roots"])
        reference_keys = {s["key"] for r in independent_plan["roots"] for s in r["reference"]}
        formal_keys = {key for r in plan["roots"] for stage in ("pilot","formal")
                       for block in r.get(stage,[]) for key in block["keys"]}
        assert not reference_keys & formal_keys
        additional = {r["index"]:read_gzip(r["labels"]) for r in independent["records"]}
    roots={r["index"]:r for r in plan["roots"]}
    rng=np.random.default_rng(230205)
    units=[]
    for artifact in previous["records"]:
        units.append(task_set(roots[artifact["index"]],read_gzip(artifact["files"]["labels"]),
                              read_gzip(artifact["files"]["openings"]),artifact))
    groups={}
    for group in sorted(set(u["root"]["group"] for u in units)):
        items=[u for u in units if u["root"]["group"]==group]
        result=panel(items,rng)
        recovered_ids = {r["root"] for r in previous.get("replacements",[])}
        if recovered_ids:
            untouched = [u for u in items if u["root"]["index"] not in recovered_ids]
            if untouched and len(untouched)<len(items):
                v = np.mean([u["variance"].mean(-1) for u in untouched],axis=0)
                result["untouched_ratio"] = dict(menus=len(untouched),ratio=(v[1]/v[0]).tolist())
        result["selection"]=choice_stats(items,{r["menu"]["id"]:r["keys"] for r in cases},rng)
        if group=="natural" and additional:
            subset = [u for u in items if u["root"]["index"] in additional]
            result["new_Native_K32_selection"] = choice_stats(subset,{},np.random.default_rng(230215),additional)
        dest=output()/f"{group}.json"
        save(dest,result)
        groups[group]=pin(dest)
        print(group,result["menus"],result["groups"]["all"]["ratio"],result["cost"],flush=True)
    save(output()/"result.json",dict(source=pin(source),reference=pin(truth),groups=groups,
                                     independent=pin(independent_file) if independent_file else None,
                                     bootstrap=RESAMPLES,elapsed=perf_counter()-start))


if __name__=="__main__":
    main()
