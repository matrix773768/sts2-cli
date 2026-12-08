"""Independent confirmation and two-fold estimates for one sealed BV64 weight."""
from collections import Counter,defaultdict
from itertools import combinations
from math import sqrt
from statistics import fmean
from time import perf_counter

import numpy as np
import torch

from bv_paths import OUT, open_pin, read, save, sha
from bv_data import Dataset, ROOMS
from model_bv import BV64


def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-700,700)))


def predict_v(raw,h):
    p=float(sigmoid(raw[0]))
    damage=float(raw[1]*20)
    return dict(p=p,loss=damage,value=(1-p)*(h-damage),logit=float(raw[0]))


def ridge(data):
    encounters=sorted({x["enc"] for x in data.meta if x["role"]=="train"})
    index={k:i for i,k in enumerate(encounters)}
    def vector(q):
        h=q["h"]; g=q["description"]
        v=[1,h/100,q["max"]/100,h/q["max"],g["cards"]/24,g["upgrades"]/5,g["relics"]/5,g["potions"]/3,
           g["dmg"]/100,g["block"]/100,g["cost"]/25,g["gold"]/250,*[q["room"]==k for k in ROOMS]]
        aux=[0]*len(index)
        if q["enc"] in index:
            aux[index[q["enc"]]]=1
        return np.array(v+aux,dtype=np.float64)
    x=np.stack([vector(r) for r in data.meta])
    query=np.array([q for _,role,q,z,y in data.labels if role=="train"])
    xx=x[query]
    z=np.array([z for _,role,q,z,y in data.labels if role=="train"])
    y=np.array([y for _,role,q,z,y in data.labels if role=="train"])
    reg=np.eye(xx.shape[1])*.001
    reg[0,0]=.00001
    beta=np.zeros(xx.shape[1])
    for i in range(30):
        p=sigmoid(xx@beta)
        grad=xx.T@(p-z)/len(z)+reg@beta
        variance=p*(1-p)
        hess=xx.T@(variance[:,None]*xx)/len(z)+reg
        delta=np.linalg.solve(hess,grad)
        # Damping prevents a nearly separated ordinary cohort overshooting.
        beta-=delta/min(20,max(1,np.linalg.norm(delta)/2))
        if max(abs(delta))<1e-6:
            break
    win=z==0
    target=np.array([data.meta[i]["h"] for i in query])-y
    y_true=target[win]/20
    xw=xx[win]
    damage=np.linalg.solve(xw.T@xw/len(xw)+reg,xw.T@y_true/len(xw))
    predictions=np.c_[x@beta,x@damage]
    return predictions,dict(encounters=encounters,death=beta.tolist(),survivor_loss=damage.tolist(),reg=.001)


def world_bootstrap(pairs,seed=12872):
    by=defaultdict(list)
    for source,value in pairs:
        by[source].append(value)
    if not by:
        return dict(worlds=0,mean=None,ci=None)
    vec=np.asarray([fmean(v) for v in by.values()])
    gen=np.random.default_rng(seed)
    samples=np.concatenate([vec[gen.integers(len(vec),size=(500,len(vec)))].mean(1) for _ in range(20)])
    return dict(worlds=len(vec),mean=float(vec.mean()),ci=np.quantile(samples,[.025,.975]).tolist())


def summarize(data,errors,selection):
    chosen=[i for i in selection if i in errors]
    if not chosen:
        return {"n":0}
    ph=[]
    yh=[]
    qh=[]
    losses=[]
    proba=[]
    zflat=[]
    logits=[]
    pred=[]
    hull=[]
    rm=[]
    bias=[]
    for n in chosen:
        row=errors[n]
        q=data.meta[n]
        p=row["estimate"]
        z,y=row["z"],row["y"]
        h=q["h"]
        ph.extend([p["value"]]*len(z))
        yh.extend(y)
        proba.extend([p["p"]]*len(z))
        logits.extend([p["logit"]]*len(z))
        zflat.extend(z)
        qh.append(p["value"]-fmean(y))
        errors_loss=[p["loss"]-(h-true) for true,flag in zip(y,z,strict=True) if flag==0]
        losses.extend(errors_loss)
        if errors_loss:
            rm.append(fmean(errors_loss))
            bias.append(p["loss"])
        pred.append(p["value"])
        hull.append(q["max"])
    pd,zd,ld=np.asarray(proba),np.asarray(zflat),np.asarray(logits)
    yp,yt=np.asarray(ph),np.asarray(yh)
    bins=[]
    for k in range(10):
        idx=(pd>=k/10)&((pd<(k+1)/10) if k<9 else (pd<=1))
        if np.any(idx):
            bins.append(dict(bin=k,n=int(idx.sum()),pred=float(pd[idx].mean()),observed=float(zd[idx].mean())))
    err=np.asarray(losses)
    return dict(n=len(zd),queries=len(chosen),deaths=int(zd.sum()),surviving=len(losses),
       no_win_queries=len(chosen)-len(rm),death_bce=float(np.mean(np.logaddexp(0,ld)-ld*zd)),
       death_brier=float(np.mean((pd-zd)**2)),death_bias=float(np.mean(pd-zd)),
       ece=sum(x["n"]/len(pd)*abs(x["pred"]-x["observed"]) for x in bins),bins=bins,
       survivor_mae=float(abs(err).mean()) if err.size else None,
       survivor_rmse=float(np.sqrt(np.mean(err**2))) if err.size else None,
       survivor_bias=float(err.mean()) if err.size else None,
       expected_hp_sample_rmse=float(np.sqrt(np.mean((yp-yt)**2))),
       expected_hp_query_rmse=float(np.sqrt(np.mean(np.asarray(qh)**2))),
       expected_hp_bias=float(np.mean(yp-yt)),out_of_range=dict(negative=int(np.sum(np.asarray(pred)<0)),
       above_pre_max=int(np.sum(np.asarray(pred)>np.asarray(hull)))))


def build_errors(data,scores,role):
    out={}
    for n,row in enumerate(data.meta):
        if row["role"]==role:
            out[n]=dict(estimate=predict_v(scores[n],row["h"]),z=[],y=[],fold=[{},{}])
    for i,r,q,z,y in data.labels:
        if r!=role:
            continue
        sample=out[q]
        sample["z"].append(z)
        sample["y"].append(y)
        sample["fold"][i//8][i%8]=(z,y)
    return {q:v for q,v in out.items() if v["z"]}


def grouped(data,errors,train_builds):
    kinds={
        "room":lambda q:q["room"], "stage":lambda q:q["stage"], "entry":lambda q:q["mode"],
        "hp_band":lambda q:"<40%" if q["h"]/q["max"]<.4 else "40-70%" if q["h"]/q["max"]<.7 else "70-100%" if q["h"]<q["max"] else "full",
        "construct": lambda q:"initial-repeat" if q["initial"] and q["fingerprint"] in train_builds else
            "seen" if q["fingerprint"] in train_builds else "unseen",
        "encounter":lambda q:q["enc"],
    }
    terms={"all":summarize(data,errors,errors)}
    for group,key in kinds.items():
        slate=defaultdict(list)
        for q in errors:
            slate[key(data.meta[q])].append(q)
        terms[group]={k:summarize(data,errors,s) for k,s in sorted(slate.items())}
    return terms


def sample_delta(x,y):
    a,b=[],[]
    for i in (0,1):
        overlap=sorted(x["fold"][i].keys()&y["fold"][i].keys())
        if len(overlap)!=8:
            return None
        a.append([fmean(y["fold"][i][j][k]-x["fold"][i][j][k] for j in overlap) for k in (0,1)])
        b.append(len(overlap))
    return a,b


def crosses(data,errors,role):
    strata=defaultdict(list)
    for q,info in errors.items():
        m=data.meta[q]
        field=(m["group"],m["room"]) if role=="marginal" else (m["group"],m["mode"])
        strata[field].append(q)
    rows=[]
    for qs in strata.values():
        if role=="marginal":
            qs.sort(key=lambda i:data.meta[i]["view"])
        else:
            qs.sort(key=lambda i:data.meta[i]["room"])
        for x,y in combinations(qs,2):
            a,b=errors[x],errors[y]
            pair=sample_delta(a,b)
            if pair is None:
                continue
            m=data.meta[x]
            obs,_=pair
            p=a["estimate"]; q=b["estimate"]
            dh=q["value"]-p["value"]
            dp=q["p"]-p["p"]
            reference=[o[1] for o in obs]
            refdeath=[o[0] for o in obs]
            score=fmean(reference)
            meaningful=reference[0]*reference[1]>0 and abs(score)>=2
            oracle=(float(reference[0]>0)*reference[1]+float(reference[1]>0)*reference[0])/2
            model=float(dh>0)*score
            rows.append(dict(seed=m["seed"],kind=m["kind"],room=m["room"],mode=m["mode"],
                qa={k:m[k] for k in ("enc","h","recipe")},qb={k:data.meta[y][k] for k in ("enc","h","recipe")},
                predicted_hp=dh,predicted_p=dp,folds_hp=reference,folds_p=refdeath,
                denoised_hp_sq=(dh-reference[0])*(dh-reference[1]),
                denoised_p_sq=(dp-refdeath[0])*(dp-refdeath[1]),
                mean_ref=score, naive_hp_sq=(dh-score)**2,
                hp_noise=(reference[0]-reference[1])**2/4,
                correct=int((score>0)==(dh>0)) if meaningful else None,
                model_edge=model,model_vs_equal=model-score/2,oracle_cross_edge=oracle))
    groups={"all":rows}
    for row in rows:
        key=row["kind"] if role=="marginal" else row["mode"]
        groups.setdefault(key,[]).append(row)
    stats={}
    for k,group in groups.items():
        a=[r["correct"] for r in group if r["correct"] is not None]
        names=("denoised_hp_sq","denoised_p_sq","naive_hp_sq","hp_noise","model_edge","model_vs_equal","oracle_cross_edge")
        stats[k]=dict(n=len(group),strong_pairs=len(a),strong_sign_accuracy=fmean(a) if a else None,
          negative_crossproducts=sum(r["denoised_hp_sq"]<0 for r in group),
          **{n:world_bootstrap((r["seed"],r[n]) for r in group) for n in names})
    return dict(summary=stats,rows=rows)


def swap_queries(data,errors):
    by=defaultdict(list)
    for n in errors:
        q=data.meta[n]
        by[(q["group"],q["mode"])].append(n)
    counter={}
    for group in by.values():
        if len(group)!=3:
            continue
        for i,q in enumerate(sorted(group)):
            pred=sorted(group)[(i+1)%3]
            counter[q]=dict(errors[q],estimate=errors[pred]["estimate"])
    return dict(correct=summarize(data,errors,counter),wrong_legal_query=summarize(data,counter,counter))


def evaluate():
    start=perf_counter()
    seal=read(OUT/"model-sealed.json")
    torch.set_num_threads(2)
    data=Dataset(("train","confirm","marginal"),after_seal=True)
    net=BV64()
    state=torch.load(open_pin(seal["weights"]),map_location="cpu",weights_only=True)
    assert state["step"]==seal["best"]
    net.load_state_dict(state["state"],strict=True)
    net.eval()
    ref,linear=ridge(data)
    models={}
    train_ids={m["fingerprint"] for m in data.meta if m["role"]=="train"}
    contrasts={}
    predictions=[]
    for role in ("confirm","marginal"):
        raw=data.predict(net,role)
        result=build_errors(data,raw,role)
        classic=build_errors(data,ref,role)
        matrix=grouped(data,result,train_ids)
        relative=crosses(data,result,role)
        control=crosses(data,classic,role)
        models[role]=dict(BV64=matrix,resource_control=grouped(data,classic,train_ids),swapped=swap_queries(data,result) if role=="confirm" else None,
                     crossfold=relative["summary"],control_crossfold=control["summary"])
        contrasts[role]=relative["rows"]
        predictions.extend(dict(query=data.meta[i],BV64=r["estimate"],baseline=classic[i]["estimate"],
                          reference_folds=r["fold"],n=len(r["z"])) for i,r in result.items())
    save(OUT/"confirmation-predictions.json.gz",dict(sealed=sha(OUT/"model-sealed.json"),rows=predictions,comparisons=contrasts))
    save(OUT/"confirmation-analysis.json",dict(sealed=sha(OUT/"model-sealed.json"),roles=data.receipts,
         missing=dict(data.missing),results=models,cheap_regression=linear,
         coverage={k:v for k,v in data.coverage.items() if k!="train"},wall=perf_counter()-start))
    print("independent panels opened after seal",seal["best"],{k:v["BV64"]["all"]["n"] for k,v in models.items()},flush=True)


if __name__=="__main__":
    evaluate()
