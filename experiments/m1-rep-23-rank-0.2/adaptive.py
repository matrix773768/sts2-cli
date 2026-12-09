"""Replay fixed, uncertainty and decision-cost allocations on frozen outcomes."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
from math import erfc, exp, pi, sqrt
from time import perf_counter

import numpy as np

from run import RANK01, ROOT, open_pin, output, pin, read, save
from rank_inventory import read_gzip
from rank_native import write_gzip

PAIRS = tuple(combinations(range(4),2))
WEIGHTS = np.array([2/3,1/3])
METHODS = ("fixed","uncertainty","decision")
TOLERANCE = .75
COST_FIELDS = ("native_s","proof_s")


def board(rows, arm=None):
    arrays = []
    for tier in ("N","E"):
        chosen = []
        for row in rows:
            if arm:
                if row["block"]["tier"]==tier:
                    chosen.append((row["block"]["index"],row["arms"][arm]))
            elif row["scenario"]["tier"]==tier and row["scenario"]["mode"]=="full":
                s = row["scenario"]
                chosen.append((32*s["fold"]+s["index"],row["options"]))
        chosen.sort(key=lambda r:r[0])
        assert chosen and all("technical" not in o for _,values in chosen for o in values)
        arrays.append([[[o["L"],o.get("cpu_s",sum(o[k] for k in COST_FIELDS))] for o in v] for _,v in chosen])
    return np.array(arrays)


def previous_cases():
    path = RANK01/"reliability-v1/result.json"
    manifest = read(path)
    cases = read_gzip(manifest["cases"])
    return path, cases


def best(values, baseline):
    ties = values == values.min(-1,keepdims=True)
    return np.where(ties[...,baseline],baseline,values.argmin(-1))


def pairdiff(loss):
    return loss[..., [b for a,b in PAIRS]] - loss[..., [a for a,b in PAIRS]]


def clear_directions(eval_loss, eval_values):
    se = np.sqrt((WEIGHTS[:,None]**2 * pairdiff(eval_values).var(1,ddof=1)/eval_values.shape[1]).sum(0))
    difference = pairdiff(eval_loss)
    return (np.abs(difference)>1.96*se)&(np.abs(difference)>=TOLERANCE)


def summary_for(loss, times, k, bxl):
    observed = loss[:,:k]
    means = WEIGHTS @ observed.mean(1)
    option = int(best(means,bxl))
    # Gap uncertainty is paired on exactly the conditions revealed for this menu.
    spread = np.sqrt((WEIGHTS[:,None]**2 * (observed-observed[:,:,option,None]).var(1,ddof=1)/k).sum(0))
    gap = means-means[option]
    sig = np.maximum(spread, .25)
    scores = []
    for c in range(4):
        if c==option:
            continue
        z = gap[c]/sig[c]
        uncertain = .5*erfc(z/sqrt(2))
        z_cost = (gap[c]+TOLERANCE)/sig[c]
        risk = sig[c]*exp(-z_cost*z_cost/2)/sqrt(2*pi) - (gap[c]+TOLERANCE)*.5*erfc(z_cost/sqrt(2))
        scores.append((uncertain,risk))
    return means, option, times[:,:k].sum(), max(s[0] for s in scores), max(s[1] for s in scores)


def design(loss, costs, bxls, levels, opening_cost):
    n = loss.shape[0]
    designs = []
    for i in range(n):
        specs = {k:summary_for(loss[i],costs[i],k,bxls[i]) for k in levels}
        designs.append({k:(v[0],v[1],v[2]+k*opening_cost[i],v[3],v[4]) for k,v in specs.items()})
    return designs


def allocate(summaries, levels, method, budget, limit, unit, tie_order, label_only=False):
    n = len(summaries)
    if method=="fixed":
        return np.full(n,budget)
    doses = np.full(n,levels[0])
    def cost(i,k):
        return k if unit=="battles" else summaries[i][k][2]
    used = sum(cost(i,levels[0]) for i in range(n))
    if used > limit+1e-8:
        return None
    next_level = dict(zip(levels,levels[1:]))
    while True:
        choices = []
        for i in range(n):
            k = doses[i]
            if k not in next_level:
                continue
            step = next_level[k] - k
            state = summaries[i][levels[0] if label_only else k]
            score = state[3] if method=="uncertainty" else state[4]/sqrt(step)
            if label_only and method=="uncertainty":
                score /= sqrt(k)
            if unit=="battles" and used+step>limit:
                continue
            choices.append((score,-tie_order[i],i))
        if not choices:
            break
        _,_, i = max(choices)
        current = doses[i]
        next_k = next_level[current]
        marginal = cost(i,next_k)-cost(i,current)
        # The next unrevealed batch's CPU is a stop boundary only. A cheaper
        # alternative cannot use its unseen duration to move up the queue.
        if used+marginal>limit+1e-8:
            break
        used += marginal
        doses[i] = next_k
    return doses


def value(estimate, choice, evaluator, eval_values, bxl):
    truth = pairdiff(evaluator)
    error = pairdiff(estimate)-truth
    clear = clear_directions(evaluator,eval_values)
    ref_sides = [WEIGHTS@x.mean(1) for x in np.split(eval_values,2,axis=1)]
    ref_crossfit = sum(side[choice]-side[int(best(other,bxl))]
                       for side,other in (ref_sides,ref_sides[::-1]))/2
    return dict(gain=float(evaluator[bxl]-evaluator[choice]),
                regret=float(evaluator[choice]-evaluator.min()),
                ref_crossfit_regret=float(ref_crossfit),
                abs_pair=float(np.abs(error).mean()), mse_pair=float((error**2).mean()),
                signed_pair=error.tolist(), clear=int(clear.sum()),
                direction=int(((np.sign(pairdiff(estimate))==np.sign(truth)) & clear).sum()),
                bxl_gain_bias=float((estimate[bxl]-estimate[choice])-(evaluator[bxl]-evaluator[choice])),
                choice=int(choice))


def disjoint_pairs(rng,cases,width,fold):
    start = fold*width
    return np.stack([[rng.permutation(width)+start for _ in range(2)] for _ in cases])


def take(pool, keys):
    return pool[np.arange(len(pool))[:,None,None],np.arange(2)[None,:,None],keys]


def evaluations(held):
    return np.einsum("t,ntc->nc",WEIGHTS,held.mean(2))


def performance(arms, cases, held_source, opening_costs, *, repeats, seed):
    """Joint replays. If held_source is given, it is independent of the entire arm."""
    rng = np.random.default_rng(seed)
    n, _, size, _, _ = next(iter(arms.values())).shape
    crossfit = held_source is None
    levels = (4,8,16,32) if size>=64 else (4,8,16)
    bxls = [m["bxl"] for m in cases]
    data = []
    for draw in range(repeats):
        fold_records = []
        for fold in (0,1):
            if crossfit:
                selected = disjoint_pairs(rng,cases,size//2,fold)
                held = take(next(iter(arms.values())),disjoint_pairs(rng,cases,size//2,1-fold))[...,0]
            else:
                # Formal panel interchanges two independently shuffled partitions
                # for subsampling. All choices use the external native pool.
                selected = np.stack([[rng.permutation(size) for _ in range(2)] for _ in cases])
                held = held_source
            eval_loss = evaluations(held)
            tie_order = rng.permutation(n)
            configs = {}
            for name,pool in arms.items():
                chosen = take(pool,selected)
                configs[name] = design(chosen[...,0],chosen[...,1].sum(3),bxls,levels,opening_costs[name])
            for budget in levels:
                base_name = next(iter(configs))
                base_cpu = sum(d[budget][2] for d in configs[base_name])
                for unit in ("battles","cpu"):
                    limit = n*budget if unit=="battles" else base_cpu
                    for name,summaries in configs.items():
                        for method in METHODS:
                            if method=="fixed" and (unit=="cpu" and name!=base_name):
                                # A single dose for every menu under the Windows
                                # CPU proxy; use the largest paid fixed rung.
                                paid = [k for k in levels if sum(s[k][2] for s in summaries)<=limit+1e-8]
                                doses = np.full(n,max(paid)) if paid else None
                            else:
                                doses = allocate(summaries,levels,method,budget,limit,unit,tie_order)
                            if doses is None:
                                continue
                            results = []
                            for i,k in enumerate(doses):
                                estimate,choice,_,_,_ = summaries[i][k]
                                results.append(value(estimate,choice,eval_loss[i],held[i],bxls[i]))
                            fold_records.append(dict(condition=(name,method,unit,budget),fold=fold,draw=draw,
                                                     doses=doses.tolist(),
                                                     support=float(sum(s[k][2] for s,k in zip(summaries,doses))),
                                                     limit=float(limit),results=results))
        data.append(fold_records)
    return data


def supervisory(pool, cases, repeats, seed):
    """Pilot-driven dose and fresh labels versus the adaptive pooled estimator."""
    rng = np.random.default_rng(seed)
    data = []
    levels = (8,12,20,32)  # Includes four sunk pilot keys plus 4/8/16/28 new keys.
    for r in range(repeats):
        for fold in (0,1):
            first = take(pool,disjoint_pairs(rng,cases,32,fold))
            fresh = take(pool,disjoint_pairs(rng,cases,32,1-fold))
            pilot = first[:,:,:4]
            held = first[:,:,4:,...,0]
            truth = evaluations(held)
            choices = [m["bxl"] for m in cases]
            summaries = []
            for i,bxl in enumerate(choices):
                _,_,pilot_cost,uncertainty,risk = summary_for(pilot[i,...,0],pilot[i,...,1].sum(2),4,bxl)
                summaries.append({k:(None,None,pilot_cost+fresh[i,:,:k-4,...,1].sum(),uncertainty,risk)
                                  for k in levels})
            stacked = np.concatenate((pilot,fresh),axis=2)
            pooled = design(stacked[...,0],stacked[...,1].sum(3),choices,(4,8,16,32),np.zeros(len(choices)))
            for budget in (8,16,32):
                tie = rng.permutation(len(cases))
                baseline_cost = fresh[:,:,:budget,...,1].sum()
                for unit, limit in (("battles",len(cases)*budget),("cpu",baseline_cost)):
                    for method in METHODS:
                        estimates = []
                        if method=="fixed":
                            no_pilot = WEIGHTS@fresh[:,:,:budget,...,0].mean(2)
                            estimates.append(("fixed-no-pilot",no_pilot,[budget]*len(cases),baseline_cost))
                        else:
                            doses = allocate(summaries,levels,method,budget,limit,unit,tie,label_only=True)
                            if doses is not None:
                                estimate = np.array([WEIGHTS@fresh[i,:,:k-4,...,0].mean(1)
                                                     for i,k in enumerate(doses)])
                                estimates.append(("fresh",estimate,doses,sum(s[k][2] for s,k in zip(summaries,doses))))
                            doses = allocate(pooled,(4,8,16,32),method,budget,limit,unit,tie)
                            if doses is not None:
                                estimate = np.array([s[k][0] for s,k in zip(pooled,doses)])
                                estimates.append(("pooled-stop",estimate,doses,sum(s[k][2] for s,k in zip(pooled,doses))))
                        for label,estimate,paid,cost in estimates:
                            stats = [value(x,int(best(x,bxl)),truth[i],held[i],bxl)
                                     for i,(x,bxl) in enumerate(zip(estimate,choices))]
                            data.append(dict(draw=r,fold=fold,budget=budget,method=method,label=label,unit=unit,
                                             proxy_s=float(cost),paid=list(map(int,paid)),results=stats))
    return data


def grouped(records,cases):
    n = len(cases)
    groups = {}
    for r in records:
        for row in r:
            groups.setdefault(tuple(row["condition"]),[]).append(row)
    packed = []
    for (arm,method,unit,budget),rows in sorted(groups.items()):
        observations = [t for r in rows for t in r["results"]]
        def mean(name):
            return float(np.mean([r[name] for r in observations]))
        by_menu = [dict(menu=m["id"],seed=m["seed"],gain=float(np.mean([r["results"][i]["gain"] for r in rows])),
                        regret=float(np.mean([r["results"][i]["regret"] for r in rows])),
                        ref_crossfit_regret=float(np.mean([r["results"][i]["ref_crossfit_regret"] for r in rows])),
                        pair_mse=float(np.mean([r["results"][i]["mse_pair"] for r in rows])),
                        k=float(np.mean([r["doses"][i] for r in rows])),doses=dict(Counter(str(r["doses"][i]) for r in rows)))
                   for i,m in enumerate(cases)]
        each_pair = {(r["draw"],r["fold"]):r for r in rows}
        agreements = []
        for draw in {r["draw"] for r in rows}:
            if (draw,0) in each_pair and (draw,1) in each_pair:
                t = [each_pair[draw,f]["results"] for f in (0,1)]
                agreements.extend(a["choice"]==b["choice"] for a,b in zip(*t))
        clear = sum(r["clear"] for r in observations)
        packed.append(dict(arm=arm,method=method,unit=unit,budget=budget,replays=len(rows),
                           offered=float(np.mean([sum(r["doses"])/n for r in rows])),
                           battles=float(np.mean([8*sum(r["doses"]) for r in rows])),
                           proxy_s=float(np.mean([r["support"] for r in rows])),
                           spent=float(np.mean([(sum(r["doses"]) if unit=="battles" else r["support"])/r["limit"] for r in rows])),
                           gain=mean("gain"),regret=mean("regret"),pair_mae=mean("abs_pair"),
                           ref_crossfit_regret=mean("ref_crossfit_regret"),
                           pair_rmse=sqrt(mean("mse_pair")),signed_pair=np.mean([r["signed_pair"] for r in observations],axis=0).tolist(),
                           bxl_gain_bias=mean("bxl_gain_bias"),
                           stability=float(np.mean(agreements)) if agreements else None,
                           direction=sum(r["direction"] for r in observations)/clear if clear else None,
                           votes=clear, menus=by_menu))
    baseline = {(r["unit"],r["budget"]):r for r in packed if r["method"]=="fixed" and r["arm"]=="native"}
    rng = np.random.default_rng(230206)
    seed_groups = {seed:[i for i,m in enumerate(cases) if m["seed"]==seed]
                   for seed in sorted(set(m["seed"] for m in cases))}
    sampled = rng.integers(len(seed_groups),size=(4096,len(seed_groups)))
    weights = np.zeros((len(sampled),n))
    for j,indices in enumerate(seed_groups.values()):
        weights[:,indices] = (sampled==j).sum(1)[:,None]
    weights /= weights.sum(1,keepdims=True)
    for r in packed:
        control = baseline[r["unit"],r["budget"]]
        result = {}
        for metric in ("gain","ref_crossfit_regret","pair_mse"):
            d = np.array([x[metric]-y[metric] for x,y in zip(r["menus"],control["menus"])])
            result[metric] = dict(delta=float(d.mean()),ci=np.percentile(weights@d,[2.5,97.5]).tolist())
        r["contrast_native_fixed"] = result
    return packed


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument("--formal")
    arg.add_argument("--repeats",type=int,default=192)
    args = arg.parse_args()
    start = perf_counter()
    source,cases = previous_cases()
    if args.formal:
        path = ROOT/args.formal/"result.json"
        parent = read(path)
        assert parent["phase"]=="formal" and parent["passed"]
        plan = read(open_pin(parent["plan"]))
        histories = {c["menu"]["id"]:c["keys"] for c in cases}
        result = {}
        roots = {r["index"]:r for r in plan["roots"]}
        for group in ("history","natural"):
            recs = [r for r in parent["records"] if r["group"]==group]
            inputs = [roots[r["index"]] for r in recs]
            menus = [r["menu"] for r in inputs]
            matrices = [read_gzip(r["files"]["labels"]) for r in recs]
            pools = {m:np.stack([board(rows,m) for rows in matrices]) for m in ("native","coupled")}
            held = np.stack([board(histories[r["menu"]["id"]] if group=="history" else
                            read_gzip(r["ref"])["scenarios"])[...,0] for r in inputs])
            overhead = dict(native=np.zeros(len(inputs)),coupled=np.array(
                        [(r["open_cpu_s"]+r["matching_cpu_s"])/16 for r in recs]))
            rows = performance(pools,menus,held,overhead,repeats=args.repeats,seed=230201)
            dest = output()/f"{group}-replays.json.gz"
            write_gzip(dest,rows)
            result[group] = dict(replay=pin(dest), summaries=grouped(rows,menus))
        save(output()/"result.json",dict(source=pin(path), truth=pin(source), repeats=args.repeats,groups=result,
                                        elapsed=perf_counter()-start))
    else:
        menus = [r["menu"] for r in cases]
        pool = np.stack([board(r["keys"]) for r in cases])
        data = performance({"native":pool},menus,None,{"native":np.zeros(len(menus))},
                           repeats=args.repeats,seed=230202)
        data_file = output()/"decision-replays.json.gz"
        write_gzip(data_file,data)
        labels = supervisory(pool,menus,args.repeats,230204)
        lab_file = output()/"label-replays.json.gz"
        write_gzip(lab_file,labels)
        ledgers = {}
        for row in labels:
            ledgers.setdefault((row["budget"],row["method"],row["label"],row["unit"]),[]).extend(row["results"])
        labels_summary = [dict(paid=budget,method=method,kind=kind,unit=unit,
                               pair_rmse=sqrt(float(np.mean([v["mse_pair"] for v in vals]))),
                               signed_pair=np.mean([v["signed_pair"] for v in vals],axis=0).tolist(),
                               bxl_gain_bias=float(np.mean([v["bxl_gain_bias"] for v in vals])))
                          for (budget,method,kind,unit),vals in sorted(ledgers.items())]
        save(output()/"result.json",dict(source=pin(source),decision_replay=pin(data_file),label_replay=pin(lab_file),
             repeats=args.repeats,decision=grouped(data,menus),labels=labels_summary, elapsed=perf_counter()-start))


if __name__=="__main__":
    main()
