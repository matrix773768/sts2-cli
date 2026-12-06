"""K16 half-split noise and matched prospective candidate evidence."""
from collections import Counter
from statistics import fmean

import numpy as np
import torch

from large_paths import DRAWS, ROOMS, open_pin
from analysis_search import cluster_interval
from loop1_fit import diagnose, p

MECHANISMS = ("enemy", "player", "cards", "intent", "effects")


def predict(weight, cache):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = p.value().model.to(device)
    state = torch.load(open_pin(weight), weights_only=False, map_location="cpu")
    model.load_state_dict(state["model"])
    model.eval()
    return diagnose(model, cache, device, max_roots=len(cache["groups"]))


def assess(rows, cache, scores):
    groups = {row["group"]["root"]["id"]: row["group"] for row in rows if "group" in row}
    result = []
    for case in cache["groups"]:
        key = case["id"]
        group = groups[key]
        mix = group["mix"]
        wins, executions = [], []
        for route in mix["routes"]:
            records = sorted((x for x in group["labels"] if x["candidate"] == route["id"]), key=lambda q: q["i"])
            actual = [x["fight"]["win"] for x in records]
            wins.append(actual * (DRAWS // len(actual)))
            executions.append(len(actual))
        result.append(dict(id=key, seed=case["seed"], room=case["room"], mode=mix["mode"], axes=mix["mechanisms"],
                           redundant=mix["redundancy"], gap=mix["score_gap"], keys=group["keys"], payoffs=case["y"],
                           wins=wins, executions=executions, suffix_C=sum(x["suffix_C"] for x in group["labels"]),
                           variable=[i>=0 for i in case["c"]],
                           scores={model: p["rows"][key]["values"] for model,p in scores.items()}))
    return result


def parts(rows):
    yield "all", rows
    for key in ROOMS:
        yield key, [row for row in rows if row["room"] == key]
    for key in ("competitive", "broad"):
        yield key, [row for row in rows if row["mode"] == key]
    for i, key in enumerate(MECHANISMS):
        yield key, [row for row in rows if row["axes"][i] > 0]


def rms(values):
    return float(np.sqrt(np.mean(np.square(values)))) if len(values) else None


def summarize(rows, paired_interval=False):
    if not rows:
        return dict(n=0)
    payoffs = np.asarray([r["payoffs"] for r in rows])
    wins = np.asarray([r["wins"] for r in rows], dtype=bool)
    variable = np.asarray([r["variable"] for r in rows])
    d = payoffs[:,1]-payoffs[:,0]
    h1, h2 = d[:,:4].mean(1), d[:,4:].mean(1)
    empirical, variances = d.mean(1), d.var(1,ddof=1)
    both = (h1!=0)&(h2!=0)
    near = abs(empirical) <= 2.
    significantly_bad = (empirical<=-4.) & (empirical+2.365*np.sqrt(variances/DRAWS)<0)
    g = np.asarray([r["gap"] for r in rows])
    predicted_alt = -g
    high = predicted_alt-empirical >= 4.
    low = empirical-predicted_alt >= 4.
    bias = predicted_alt-empirical
    equal = (empirical == 0)
    meta = dict(n=len(rows), executed=sum(sum(r["executions"]) for r in rows), nominal=len(rows)*2*DRAWS,
                suffix_C=sum(r["suffix_C"] for r in rows),
                redundant=sum(r["redundant"] for r in rows), mechanic_counts=[sum(r["axes"][j]>0 for r in rows) for j in range(5)],
                score_gap_p10_p50_p90=np.quantile(g,[.1,.5,.9]).tolist(), predicted_minus_empirical=fmean(bias),
                half_delta_rmse=rms(h1-h2), half_nonzero_both=int(both.sum()),
                half_direction_agree=int(((h1*h2>0)&both).sum()),
                first_half_ties=int((h1==0).sum()), second_half_ties=int((h2==0).sum()),
                all8_ties=int(equal.sum()), alt_better=int((empirical>0).sum()), alt_worse=int((empirical<0).sum()),
                expected_se_4=float(np.sqrt(variances.mean()/4)), expected_se_8=float(np.sqrt(variances.mean()/8)),
                empirical_se_4=float(rms(h1-h2)/np.sqrt(2)), empirical_se_8=float(rms(h1-h2)/2),
                first_half_picks_alt=int((h1>0).sum()), half_hold_gain=fmean(np.where(h1>0,h2,0).tolist()),
                near=int(near.sum()), significant_bad=int(significantly_bad.sum()),
                known_bad=int((significantly_bad&(predicted_alt<=-4.)).sum()),
                overestimated=int(high.sum()), underestimated=int(low.sum()),
                anchor_alt_diff_quantiles=np.quantile(-empirical,[.1,.5,.9]).tolist())
    if paired_interval:
        meta["half_hold_gain_pair95"] = cluster_interval(
            [dict(seed=r["seed"],room=r["room"],gain=float(x)) for r,x in zip(rows,np.where(h1>0,h2,0),strict=True)])
    results={}
    models=rows[0]["scores"]
    baseline=np.asarray([r["scores"]["J-B"] for r in rows])
    base_choice=(baseline[:,1]>baseline[:,0]).astype(int)
    n=np.arange(len(rows))
    mean=payoffs.mean(2)
    for model in models:
        pred=np.asarray([r["scores"][model] for r in rows])
        pred_diff=pred[:,1]-pred[:,0]
        delta=pred_diff-empirical
        abs_error=(pred-mean)[variable]
        pick=(pred_diff>0).astype(int)
        improvement=mean[n,pick]-mean[n,base_choice]
        before= wins[n,base_choice]
        after= wins[n,pick]
        mask=empirical!=0
        stats=dict(abs_RMSE=rms(abs_error), abs_MAE=fmean(abs(abs_error)) if len(abs_error) else None,
                   abs_bias=fmean(abs_error) if len(abs_error) else None, abs_C=int(variable.sum()),
                   CC_RMSE=rms(delta), CC_MAE=fmean(abs(delta)), near_CC_RMSE=rms(delta[near]),
                   near_nonzero=int((mask&near).sum()), near_agree=int(((pred_diff*empirical>0)&near).sum()),
                   nonzero=int(mask.sum()), agree=int((pred_diff*empirical>0).sum()),
                   pred_gap_p10_p50_p90=np.quantile(-pred_diff,[.1,.5,.9]).tolist(),
                   picked_alt=int(pick.sum()), changed=int((pick!=base_choice).sum()),
                   gain=fmean(improvement), rescue=int((~before&after).sum()), new_deaths=int((before&~after).sum()))
        if paired_interval:
            stats["gain_pair95"]=cluster_interval([
                dict(seed=q["seed"],room=q["room"],gain=float(x)) for q,x in zip(rows,improvement,strict=True)])[1]
        results[model]=stats
    meta["prediction"]=results
    if paired_interval:
        meta["paired_RMSE_deltas"]=rmse_bootstrap(rows,payoffs,variable,empirical)
    return meta


def rmse_bootstrap(rows,payoffs,valid,empirical):
    # A single root per source world in this panel. Map each resample to a
    # common array for J-B/production/post, keeping the same pairs in all arms.
    assert len({r["seed"] for r in rows}) == len(rows)
    reference=payoffs.mean(2)
    models=tuple(rows[0]["scores"])
    preds=[np.array([r["scores"][m] for r in rows]) for m in models]
    a=np.array([((v-reference)**2*valid).sum(1) for v in preds]).T
    d=np.array([(v[:,1]-v[:,0]-empirical)**2 for v in preds]).T
    k=valid.sum(1)
    # Work in bounded batches when all completed generations are pooled.
    rng=np.random.default_rng(1416)
    samples=[]
    for _ in range(15):
        take=rng.integers(0,len(rows),size=(100,len(rows)))
        denom=k[take].sum(1)[:,None]
        abs_draw=np.sqrt(a[take].sum(1)/denom)
        cc_draw=np.sqrt(d[take].mean(1))
        samples.append(np.stack((abs_draw[:,1:]-abs_draw[:,:1],cc_draw[:,1:]-cc_draw[:,:1]),axis=2))
    draws=np.concatenate(samples)
    point=np.stack((np.sqrt(a.sum(0)/k.sum()),np.sqrt(d.mean(0))),axis=1)
    return {m:{kind:dict(delta=float(point[i,j]-point[0,j]),
                          ci95=np.quantile(draws[:,i-1,j],[.025,.975]).tolist())
               for j,kind in enumerate(("absolute","CC"))} for i,m in enumerate(models) if i}
