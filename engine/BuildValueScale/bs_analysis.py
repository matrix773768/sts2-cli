"""Score the sealed BV64s on independent physics, agreement and paired growth."""
from collections import Counter, defaultdict
from time import perf_counter

import numpy as np
import torch

from bs_paths import BV, OUT, POLICY, RAW, open_pin, pin, read, save, sha
from bs_data import panel
from bs_model import model

BASELINE="BV64-OUTER1"
DATA_ARM="BV64-DATA"
PROGRESS_ARM="BV64-PROGRESS"


def sigmoid(x):
    return 1./(1.+np.exp(-np.clip(x,-42.,42.)))


def mae_rmse(y,p):
    if len(y)==0:
        return dict(n=0)
    e=p-y
    return dict(n=len(y),mae=float(np.abs(e).mean()),rmse=float(np.sqrt((e*e).mean())),
                bias=float(e.mean()),target_mean=float(y.mean()),prediction_mean=float(p.mean()))


def by_world_bootstrap(rows, mode="mean", seed=127612):
    worlds=defaultdict(list)
    for item in rows:
        worlds[item[0]].append(item[1:])
    if len(worlds)<2:
        return None
    rng=np.random.default_rng(seed)
    tab=np.array([np.sum(np.asarray(y),axis=0) for y in worlds.values()])
    draw=rng.integers(0,len(tab),size=(4000,len(tab)))
    totals=tab[draw].sum(1)
    if mode=="RMSE":
        bootstrap=np.sqrt(totals[:,0]/totals[:,2])-np.sqrt(totals[:,1]/totals[:,2])
    else:
        bootstrap=totals[:,0]/totals[:,1]
    return np.quantile(bootstrap,[.025,.975]).tolist()


def values(raw, h):
    p=sigmoid(raw[:,0])
    return p,20*raw[:,1],(1-p)*(h-20*raw[:,1]), sigmoid(raw[:,2]) if raw.shape[1]==3 else 1-p


def progress_features(outputs):
    survival = 1-sigmoid(outputs[:,0])
    loss = outputs[:,1]
    return np.column_stack((np.ones(len(outputs)),survival,loss,survival*loss))


def progress_control(dev, dev_predictions, confirm_predictions):
    labels = dev.expected.numpy()
    known = labels[:,4].astype(bool)
    coefficients = np.linalg.lstsq(progress_features(dev_predictions[known]),labels[known,3],rcond=None)[0]
    return np.clip(progress_features(confirm_predictions) @ coefficients,0,1), int(known.sum())


def calibration(death,p,logits):
    bins=np.minimum((p*10).astype(int),9)
    rows=[]
    for i in range(10):
        in_bin=bins==i
        if in_bin.any():
            rows.append(dict(bin=i,n=int(in_bin.sum()),mean=float(death[in_bin].mean()),p=float(p[in_bin].mean())))
    return dict(n=len(p),bce=float((np.logaddexp(0,logits)-death*logits).mean()),
                brier=float(((p-death)**2).mean()),bins=rows,ece=sum(a["n"]*abs(a["mean"]-a["p"]) for a in rows)/len(p))


def slices(meta, scope):
    out=defaultdict(list)
    for i in scope:
        m=meta[i]
        out["all"].append(i)
        out["room/"+m["room"]].append(i)
        out["encounter/"+m["enc"]].append(i)
        f=m["floor"]
        out["stage/"+("early" if f<=5 else "middle" if f<=10 else "late")].append(i)
        ratio=m["h"]/m["max_hp"]
        out["HP/"+("under_40pct" if ratio<.4 else "full" if ratio==1 else "intermediate")].append(i)
        cards=set(m["cards"])
        if "Rupture" in cards and cards & {"Bloodletting","Hemokinesis","Offering"}:
            out["rare/HP_loss"].append(i)
        if cards & {"FeelNoPain","DarkEmbraceCard","Corruption"} and cards & {"BurningPact","TrueGrit","SecondWind","Severance"}:
            out["rare/exhaust"].append(i)
    return {k:np.asarray(v) for k,v in out.items()}


def absolute(data, score):
    y=data.expected.numpy()
    dead,h,hp,z,known=y.T
    kinds=[m["kind"] for m in data.meta]
    ix=slices(data.meta,[i for i,name in enumerate(kinds) if name=="absolute"])
    result={}; paired={}
    terminals={arm:values(raw,h)[2] for arm,raw in score.items()}
    for name, rows in ix.items():
        by_query=defaultdict(list)
        for i in rows:
            by_query[data.meta[i]["unit"]].append(i)
        surv=rows[dead[rows]==0]
        metrics={}
        for arm, raw in score.items():
            p, loss, w, progress=values(raw,h)
            target=np.array([hp[q].mean() for q in by_query.values()])
            predicted=np.array([w[q].mean() for q in by_query.values()])
            metrics[arm]=dict(death=calibration(dead[rows],p[rows],raw[rows,0]),
                              loss=mae_rmse(h[surv]-hp[surv],loss[surv]),
                              terminal_sample=mae_rmse(hp[rows],w[rows]),terminal_query=mae_rmse(target,predicted))
        pairs=[(arm,BASELINE,arm) for arm in score if arm!=BASELINE]
        if DATA_ARM in score and PROGRESS_ARM in score:
            pairs.append((PROGRESS_ARM,DATA_ARM,"PROGRESS−DATA"))
        for arm,reference,tag in pairs:
            here, prior=terminals[arm],terminals[reference]
            sides=[(data.meta[q[0]]["seed"],float((here[q].mean()-hp[q].mean())**2),
                     float((prior[q].mean()-hp[q].mean())**2),1) for q in by_query.values()]
            paired.setdefault(name,{})[tag]=dict(rmse_delta=metrics[arm]["terminal_query"]["rmse"]-
                metrics[reference]["terminal_query"]["rmse"],ci=by_world_bootstrap(sides,"RMSE"))
        result[name]=metrics
    return result, paired


def boss_progress(data, scores, control, control_n):
    dead,h,y,z,known=data.expected.numpy().T
    base_p=sigmoid(scores[BASELINE][:,0])
    selected=defaultdict(list)
    for i,m in enumerate(data.meta):
        if not known[i] or m["kind"]!="absolute" or m["room"]!="boss":
            continue
        selected["all"].append(i)
        selected[m["enc"]].append(i)
        f=m["floor"]
        selected["stage/"+("early" if f<=5 else "middle" if f<=10 else "late")].append(i)
        if dead[i]:
            selected["actual_failure"].append(i)
        if base_p[i]>=.90:
            selected["outer1_death_p_ge_90pct"].append(i)
    result={}
    predictions={name:values(s,h)[3] for name,s in scores.items()} | control
    for ident,pop in selected.items():
        i=np.asarray(pop)
        result[ident]={a:mae_rmse(z[i],p[i]) for a,p in predictions.items()}
        if PROGRESS_ARM in scores and "PROGRESS P/L" in control:
            head=predictions[PROGRESS_ARM][i]
            prior=control["PROGRESS P/L"][i]
            sides=[(data.meta[row]["seed"],float((a-t)**2),float((b-t)**2),1)
                   for row,a,b,t in zip(i,head,prior,z[i])]
            result[ident][PROGRESS_ARM]["paired_RMSE_vs_own_PL"]={
                "rmse_delta":result[ident][PROGRESS_ARM]["rmse"]-result[ident]["PROGRESS P/L"]["rmse"],
                "ci":by_world_bootstrap(sides,"RMSE")}
    result["baseline_semantics"]=("OUTER-1 and DATA use 1-minus-death as a survival-only reference. "
        f"P/L controls use only existing two-head predictions and unweighted least squares on {control_n} development Boss labels, "
        "with intercept, survival probability, normalized survival loss and their interaction, clipped to [0,1].")
    return result


def rel_evaluate(data, score):
    h=data.expected.numpy()[:,1]; hp=data.expected.numpy()[:,2]
    score_w={k:values(raw,h)[2] for k,raw in score.items()}
    groups=defaultdict(lambda:defaultdict(dict))
    for i,row in enumerate(data.meta):
        if row["kind"]=="absolute":
            continue
        groups[row["unit"]][(row["condition"],row["fold"])][row["view"]]=i
    cases=[]
    collected=defaultdict(list)
    for name,root in groups.items():
        fold={0:[],1:[]}; options=[]
        for (_,f),pair in root.items():
            if set(pair)=={0,1}:
                a,b=pair[0],pair[1]
                fold[f].append(float(hp[b]-hp[a]));options.append((a,b))
        if not options or min(map(len,fold.values()))<2:
            continue
        a,b=options[0]
        m=data.meta[a]
        truth=[float(np.mean(fold[x])) for x in (0,1)]
        ref=float(np.mean(truth))
        diffs={k:float(v[b]-v[a]) for k,v in score_w.items()}
        base=int(diffs[BASELINE]>0)
        entry=dict(seed=m["seed"],group=name,kind=m["kind"],encounter=m["enc"],h=m["h"],
                   actual_paired_counts=list(map(len,fold.values())),fold=truth,prediction=diffs,baseline_pick=base)
        cases.append(entry)
        collected[m["kind"]].append((entry,ref))
    results={}
    for kind,rows in collected.items():
        methods={}
        for name in score:
            hit=[]; denoise=[]; gains=[]; target=[]; p=[]; errors=[]
            for row,truth in rows:
                x=row["prediction"][name]
                a,b=row["fold"]
                target.append(truth);p.append(x)
                denoise.append((x-a)*(x-b))
                delta=(int(x>0)-row["baseline_pick"])*truth
                gains.append((row["seed"],delta,1))
                bpred=row["prediction"][BASELINE]
                errors.append((row["seed"],(x-truth)**2,(bpred-truth)**2,1))
                if a*b>0 and min(abs(a),abs(b))>=2:
                    hit.append(int((x>0)==(a>0)))
            accuracy=float(np.mean(hit)) if hit else None
            methods[name]=dict(error=mae_rmse(np.asarray(target),np.asarray(p)),direction_accuracy=accuracy,
                               directional_n=len(hit),cross_fold_MSE=float(np.mean(denoise)),
                               chosen_gain_vs_outer1=float(np.mean([r[1] for r in gains])),
                               gain_ci=by_world_bootstrap(gains),RMSE_delta_ci=by_world_bootstrap(errors,"RMSE"))
        results[kind]=dict(roots=len(rows),arms=methods)
    return results,cases


def adapt(data,scores):
    h=data.expected.numpy()[:,1]
    y=data.expected.numpy()[:,2]
    w={k:values(s,h)[2] for k,s in scores.items()}
    means=defaultdict(list)
    for i,m in enumerate(data.meta):
        if m["kind"]=="absolute" and m["unit"].endswith("/full") and m["room"] in ("ordinary","elite"):
            means[(m["seed"],m["room"],m["enc"])].append(i)
    groups=defaultdict(list)
    for (seed,room,enc),ix in means.items():
        groups[(seed,room)].append((enc,ix))
    rows=defaultdict(list)
    for (_,room),pair in groups.items():
        if len(pair)!=2:
            continue
        (_,a),(_,b)=sorted(pair)
        rows[room].append((y[b].mean()-y[a].mean(), {k:s[b].mean()-s[a].mean() for k,s in w.items()}))
    return {room:{name:mae_rmse(np.asarray([x[0] for x in a]),np.asarray([x[1][name] for x in a]))
                  for name in w} for room,a in rows.items()}


def run():
    begin=perf_counter()
    torch.set_num_threads(1)
    seal=read(OUT/"model-sealed.json")
    original=read(BV/"model-sealed.json")
    assert original["policy"]==sha(POLICY)
    reference=torch.load(open_pin(original["weights"]),map_location="cpu",weights_only=True)["state"]
    models={BASELINE:model(BASELINE,reference,"cpu")}
    for k,v in seal["best"].items():
        a=torch.load(open_pin(v["file"]),map_location="cpu",weights_only=True)
        assert a["role"]==k and a["freeze"]==seal["freeze"]
        models[k]=model(k,a["weights"],"cpu")
    data=panel("confirm","cpu",sealed=True)
    predicted={name:data.predict(net) for name,net in models.items()}
    matched={}
    latest_scores={}
    if DATA_ARM in models and PROGRESS_ARM in models:
        latest=torch.load(open_pin(seal["latest_file"]),map_location="cpu",weights_only=True)
        assert latest["freeze"]==seal["freeze"] and latest["step"]==seal["latest"]
        latest_scores={BASELINE:predicted[BASELINE]}
        for name in (DATA_ARM,PROGRESS_ARM):
            latest_scores[name]=data.predict(model(name,latest["weights"][name],"cpu"))
        latest_metrics,latest_paired=absolute(data,latest_scores)
        latest_growth,_=rel_evaluate(data,latest_scores)
        matched=dict(step=latest["step"],checkpoint=seal["latest_file"],absolute=latest_metrics,
                     paired=latest_paired,growth=latest_growth)
    dev=panel("dev","cpu")
    control={}
    for name,short in ((BASELINE,"OUTER-1"),(DATA_ARM,"DATA"),(PROGRESS_ARM,"PROGRESS")):
        if name in models:
            control[short+" P/L"],control_n=progress_control(dev,dev.predict(models[name]),predicted[name])
    abs_result,paired=absolute(data,predicted)
    growth,g_cases=rel_evaluate(data,predicted)
    marginal={}; m_cases=[]
    if (OUT/"battle-marginal.json").exists() and read(OUT/"battle-marginal.json")["counts"].get("verified",0):
        bridge=panel("marginal","cpu",sealed=True)
        marginal,m_cases=rel_evaluate(bridge,{name:bridge.predict(net) for name,net in models.items()})
    if "relic" in seal["panels"] and (OUT/"battle-relic.json").exists() and read(OUT/"battle-relic.json")["counts"].get("verified",0):
        bridge=panel("relic","cpu",sealed=True)
        results,cases=rel_evaluate(bridge,{name:bridge.predict(net) for name,net in models.items()})
        marginal.update(results)
        m_cases.extend(cases)
    raw=RAW/"evaluation"/"independent.json.gz"
    save(raw,dict(meta=data.meta, targets=data.expected.tolist(),predictions={k:s.tolist() for k,s in predicted.items()},
                  progress_controls={name:p.tolist() for name,p in control.items()},
                  latest_predictions={k:s.tolist() for k,s in latest_scores.items() if k!=BASELINE},
                  growth_cases=g_cases,marginal_cases=m_cases))
    save(OUT/"confirmation-analysis.json",dict(seal=sha(OUT/"model-sealed.json"), absolute=abs_result,paired=paired,
          adaptation=adapt(data,predicted),growth=growth,marginal=marginal,progress=boss_progress(data,predicted,control,control_n),
          matched_latest=matched,
          observations=data.rows,worlds=len({m["seed"] for m in data.meta}),raw=pin(raw),wall_s=perf_counter()-begin))
    print("independent evaluation complete",data.rows,perf_counter()-begin,flush=True)


if __name__=="__main__":
    run()
