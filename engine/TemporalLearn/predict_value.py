"""Same-root public prediction curves, with world-clustered intervals."""
from collections import defaultdict
from time import perf_counter, sleep, time
import hashlib

import numpy as np
import torch

from study_paths import HARD, INDEX, LEARN, OUT, RAW, SEED, STEPS, cutoff, pinned, read, save, sha
from corpus import pinned as asset
from corpus_io import dev_groups
from checkpoints_v2 import deploy, initial
from public_v2 import PublicEncoder

PAIR_A,PAIR_B=np.triu_indices(4,1)
RESAMPLES=1000


def heldout():
    ledger=read(INDEX)
    for p in ledger["shards"]:
        if p["origin"]=="12J" or not p["admit"]: continue
        r=asset(p);assert r["identity"]==ledger["identity"]
        tables=r["proofs"]
        rows=asset(tables["pairs"])["rows"]
        roots=[rows[i] for i in p["admit"] if rows[i]["split"]=="holdout"]
        if not roots:continue
        natural={x["id"]:x for x in asset(tables["natural"])["rows"] if "id" in x}
        for g in roots:
            entry=natural[g["natural"]];assert entry["split"]=="holdout"
            yield entry,g


def data():
    src={"new":list(dev_groups(OUT/"new-dev-index.json")),"legacy":list(heldout())}
    assert len(src["legacy"])==191
    batches={}
    details={}
    enc=PublicEncoder()
    for label,groups in src.items():
        rows=[(e,g,c) for e,g in groups for c in g["choices"]]
        assert all(len(g["choices"])==4 for _,g in groups)
        batches[label]=[(enc.prepare_pairs([c["C"] for _,_,c in rows[i:i+128]],
                                          [e["deck"] for e,_,_ in rows[i:i+128]]).batch,
                         np.asarray([c["C"]["hp"] for _,_,c in rows[i:i+128]],np.float32))
                        for i in range(0,len(rows),128)]
        facts=[]
        for e,g in groups:
            vals=g["choices"]
            assert all(not c["C"].get("terminal") for c in vals)
            facts.append(dict(seed=g["seed"],room=g["room"],enc=g["enc"],id=g["id"],
                              hp=[c["hp"] for c in vals],scores=[c["score"] for c in vals],
                              categories=[c["category"] for c in vals]))
        details[label]=facts
    return batches,details


def by_world(world, columns, *, seed=SEED):
    if len(world)==0:return {}
    if any(len(x[0])!=len(world) or len(x[1])!=len(world) for x in columns.values()):
        raise ValueError("Mismatched cluster summary")
    labels,ix=np.unique(world,return_inverse=True)
    stack=[]
    for v,c,mode in columns.values():
        stack.extend([np.bincount(ix,weights=v,minlength=len(labels)),np.bincount(ix,weights=c,minlength=len(labels))])
    cells=np.stack(stack).T
    rng=np.random.default_rng(seed)
    selections=rng.integers(len(labels),size=(RESAMPLES,len(labels)))
    replicate=cells[selections].sum(1)
    total=cells.sum(0)
    out={}
    for j,(key,(_,_,mode)) in enumerate(columns.items()):
        num,den=2*j,2*j+1
        if not total[den]: continue
        valid=replicate[:,den]>0
        b=replicate[valid,num]/replicate[valid,den]
        point=total[num]/total[den]
        if mode=="rmse":
            point=np.sqrt(point);b=np.sqrt(b)
        out[key]=dict(value=float(point),ci95=np.quantile(b,[.025,.975]).tolist(),n=int(total[den]))
    out["worlds"]=len(labels)
    return out


def absolute(errors):
    one=np.ones(errors.size)
    return dict(rmse=(errors.ravel()**2,one,"rmse"),mae=(np.abs(errors.ravel()),one,"mean"),
                bias=(errors.ravel(),one,"mean"))


def pair_columns(p,y):
    q=p-y
    one=np.ones(q.size)
    nonzero=y!=0
    return dict(delta_rmse=(q*q,one,"rmse"),delta_mae=(abs(q),one,"mean"),
                sign=((np.sign(p)==np.sign(y))*nonzero,nonzero,"mean"),
                ties=(~nonzero,one,"mean"),tie_abs_prediction=(abs(p)*(~nonzero),~nonzero,"mean"),
                tie_signed_prediction=(p*(~nonzero),~nonzero,"mean"))


def detail_scores(facts,pred):
    y=np.asarray([r["hp"] for r in facts],np.float64)
    p=np.asarray(pred,np.float64)
    old=np.asarray([r["scores"] for r in facts])
    world=np.asarray([r["seed"] for r in facts])
    room=np.asarray([r["room"] for r in facts])
    enc=np.asarray([r["enc"] for r in facts])
    categories=np.asarray([r["categories"] for r in facts])
    e=p-y
    mean=e.mean(1)
    centered=e-mean[:,None]
    pd,yd,od=(z[:,PAIR_A]-z[:,PAIR_B] for z in (p,y,old))
    strata={"all":np.ones(len(e),bool),**{r:room==r for r in dict.fromkeys(room)},
            **{r:enc==r for r in dict.fromkeys(enc)}}
    output={}
    for tag,mask in strata.items():
        w=world[mask]
        groups=len(w)
        if not groups:continue
        point=by_world(np.repeat(w,4),absolute(e[mask]))
        all_d=by_world(np.repeat(w,6),pair_columns(pd[mask].ravel(),yd[mask].ravel()))
        near=by_world(w,pair_columns(pd[mask,0],yd[mask,0]))
        rates=np.ones(groups)
        positional=np.argmax(p[mask],axis=1)
        chosen=np.take_along_axis(y[mask],positional[:,None],axis=1).ravel()
        col=dict(group_mean_RMSE=(mean[mask]**2,rates,"rmse"),group_mean_MAE=(abs(mean[mask]),rates,"mean"),
                 group_mean_bias=(mean[mask],rates,"mean"),
                 centered_RMSE=((centered[mask]**2).mean(1),rates,"rmse"),
                 centered_MAE=(abs(centered[mask]).mean(1),rates,"mean"),
                 chosen_native_HP=(chosen,rates,"mean"),native_HP_gain_vs_deployed=(chosen-y[mask,0],rates,"mean"))
        output[tag]=dict(groups=groups,absolute=point,group=by_world(w,col),all_pairs=all_d,nearest_old=near)
    for name in np.unique(categories):
        mask=categories==name
        output["category/"+name]=by_world(np.broadcast_to(world[:,None],mask.shape)[mask],absolute(e[mask]))
    pairworld=np.broadcast_to(world[:,None],pd.shape)
    for tag,mask in (("<=1.5",abs(od)<=1.5),("1.5-3",(abs(od)>1.5)&(abs(od)<=3)),(">3",abs(od)>3)):
        if mask.any():output["old_gap/"+tag]=by_world(pairworld[mask],pair_columns(pd[mask],yd[mask]))
    return output


@torch.inference_mode()
def predict(model,batches,temporal):
    scores=[]
    for b,h in batches:
        y=model(b) if temporal else model(b.table,b.indices,b.groups)
        scores.extend((h-y.numpy()).tolist())
    return np.asarray(scores).reshape(-1,4).tolist()


def run():
    torch.set_num_threads(1)
    while not (OUT/"training-freeze.json").exists() or not (OUT/"new-dev-index.json").exists():
        if time()+60>=cutoff("research_stop"):return
        sleep(4)
    done=sorted((OUT/"jobs").glob("dev_produce-*.json"))
    while not done and time()+30<cutoff("validation_stop"):
        sleep(3);done=sorted((OUT/"jobs").glob("dev_produce-*.json"))
    batches,facts=data()
    save(RAW/"prediction"/"groups.json.gz",facts)
    init=initial()
    old=init.base.eval()
    jb=initial().base.eval()
    ref=read(LEARN/"dev-Hard-J-B-2048-O96.json")["identity"]["weight"]
    assert ref["sha256"]=="04d529d7d4b78f021fae1d56ef5afc089a36ea9701e454edd0ebd4cab49c4d02"
    state=torch.load(pinned(ref),map_location="cpu",weights_only=False)["model"]
    jb.load_state_dict(state,strict=True)

    def assess(tag,model,temporal):
        file=OUT/"prediction"/(tag+".json")
        if file.is_file():return
        t=perf_counter()
        scores={k:predict(model,u,temporal) for k,u in batches.items()}
        raw=RAW/"prediction"/(tag+".json.gz")
        save(raw,scores)
        result={k:detail_scores(facts[k],v) for k,v in scores.items()}
        save(file,dict(arm=tag,raw=raw.relative_to(RAW).as_posix(),raw_sha256=sha(raw),outcomes=result,
                       seconds=perf_counter()-t,new_groups=len(facts["new"]),legacy_groups=len(facts["legacy"])))
        near=result["new"]["all"]["nearest_old"]["delta_rmse"]["value"]
        print("Prediction",tag,"near RMSE",round(near,4),flush=True)

    assess("old",old,False)
    assess("JB",jb,False)
    while time()+45<cutoff("research_stop"):
        steps=[s for s in STEPS if (OUT/"points"/f"{s:05}.json").exists() and not (OUT/"prediction"/f"{s:05}.json").exists()]
        if not steps:
            if (OUT/"training-end.json").exists():break
            sleep(4);continue
        for s in steps:
            assess(f"{s:05}",deploy(read(OUT/"points"/f"{s:05}.json")),True)

if __name__=="__main__":run()
