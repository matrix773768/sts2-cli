"""Evaluate sealed abilities and actual hybrid choices on independent native labels."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
from time import perf_counter

import numpy as np
import torch

from r1_entry import ROOT, RANK0, open_pin, output, pin, read, save
from r1_model import ARMS, Ability, Panel, SCHEMA, choose, predictions
from r1_plan import MECHANISMS
from rank_inventory import read_gzip
from rank_model import Scalar

SAMPLES=4096
PAIRS=tuple(zip(*combinations(range(4),2),strict=True))
NAMES=("N","E","M","Boss_HP","Boss_Win")


def add_m(hp,win):
    mixed=(2*hp[...,0,:]+hp[...,1,:])/3
    return np.stack((hp[...,0,:],hp[...,1,:],mixed,hp[...,2,:],win),axis=-2)


def difference(data,a,b):
    i=np.arange(len(data))
    return data[i,...,a]-data[i,...,b]


def groups(rows):
    membership={"all":np.ones(len(rows),bool)}
    for field in ("region","stage","defense_op"):
        vals=[r["coverage"][field] for r in rows]
        for v in sorted(set(vals)):
            membership[f"{field}/{v}"]=np.array([t==v for t in vals])
    for name,ids in MECHANISMS.items():
        deck=[bool(set(r["permanent_cards"])&ids) for r in rows]
        offered=[bool({c["kind"] for c in r["cards"] if c}&ids) for r in rows]
        membership[f"deck/{name}"]=np.array(deck)
        membership[f"offered/{name}"]=np.array(offered)
    for act in (1,2):
        membership[f"act/{act}"]=np.array([r["act"]==act for r in rows])
    for boss in sorted(set(r["boss"] for r in rows)):
        membership[f"boss/{boss}"]=np.array([r["boss"]==boss for r in rows])
    return membership


def cluster(rows,rng):
    groups={}
    for i,r in enumerate(rows):
        groups.setdefault(r["seed"],[]).append(i)
    index=rng.integers(len(groups),size=(SAMPLES,len(groups)))
    n=np.zeros((SAMPLES,len(rows)))
    for j,sites in enumerate(groups.values()):
        n[:,sites]=(index==j).sum(1)[:,None]
    return n/n.sum(1,keepdims=True)


def mean_ci(data,weights):
    flat=data.reshape(len(data),-1)
    draws=(weights@flat).reshape((len(weights),*data.shape[1:]))
    return dict(mean=data.mean(0).tolist(),ci=np.moveaxis(np.percentile(draws,[2.5,97.5],axis=0),0,-1).tolist())


def compare_choice(truth,choices,bxl,rows,bootstrap):
    weights=cluster(rows,np.random.default_rng(232311))
    gain=difference(truth,choices,bxl)
    ref=[]
    for f in (0,1):
        choice=truth[:,1-f,2].argmax(-1)
        ref.append(difference(truth[:,f],choice,choices))
    available=choices!=bxl
    # Each menu's candidate pair and all its conditions are resampled together.
    draws=np.einsum("rn,nrk->rk",weights,difference(bootstrap,choices,bxl))
    return dict(count=len(rows),ancestors=len({r["seed"] for r in rows}),
                gains=dict(mean=gain.mean((0,1)).tolist(),
                           ci=np.moveaxis(np.percentile(draws,[2.5,97.5],axis=0),0,-1).tolist()),
                folds=gain.mean(0).tolist(),crossfit_regret=mean_ci(np.mean(ref,axis=0),weights),
                changes=int(available.sum()),changed_gain=gain[available].mean((0,1)).tolist() if available.any() else None)


def prediction_errors(truth, predicted, groups_map):
    direction_threshold=np.array([1.,1.,1.,1.,.05])[None,None,:,None]
    diff_truth=truth[...,PAIRS[0]]-truth[...,PAIRS[1]]
    diff_pred=predicted[...,PAIRS[0]]-predicted[...,PAIRS[1]]
    sign=(diff_truth>direction_threshold).all(1)|(diff_truth< -direction_threshold).all(1)
    result={}
    for name,mask in groups_map.items():
        if not mask.any():
            continue
        t=truth[mask]; p=predicted[mask]
        pair_t=diff_truth[mask]; pair_p=diff_pred[mask]
        err=p-t.mean(1)
        d_err=pair_p-pair_t.mean(1)
        e0,e1=(p-t[:,j] for j in (0,1))
        r0,r1=(pair_p-pair_t[:,j] for j in (0,1))
        directional=sign[mask]
        correct=((np.sign(pair_p)==np.sign(pair_t.mean(1)))&directional).sum((0,2))
        denom=directional.sum((0,2))
        brier=(p[:,4]**2-2*p[:,4]*t.mean(1)[:,4]+t.mean(1)[:,4]).mean()
        result[name]=dict(menus=int(mask.sum()),absolute=np.sqrt((err**2).mean((0,2))).tolist(),
                         relative=np.sqrt((d_err**2).mean((0,2))).tolist(),
                         absolute_crossfold_mse=(e0*e1).mean((0,2)).tolist(),
                         relative_crossfold_mse=(r0*r1).mean((0,2)).tolist(),
                         direction=[float(u/v) if v else None for u,v in zip(correct,denom,strict=True)],
                         clear_pairs=denom.tolist(),boss_brier=float(brier))
    return result


def condition_rows(index):
    out=[]
    doses=[]
    for r in index:
        reference,=r["assessments"]
        compact=read_gzip(reference["label"])
        tiers=[]
        for room in ("N","E","Boss"):
            folds=[]
            for f in (0,1):
                batches=[x for x in compact["scenarios"] if (x["scenario"]["tier"],x["scenario"]["fold"])==(room,f)]
                folds.append(np.asarray([[[o["Y"],1-o["death"]] for o in x["options"]] for x in batches]))
            tiers.append(np.array(folds))
        out.append([t.reshape(-1,4,2) for t in tiers])
        doses.append(tiers)
    return out,doses


def condition_bootstrap(conditions):
    rng=np.random.default_rng(232312)
    drawn=[]
    for row in conditions:
        n,e,b=(segment[rng.integers(len(segment),size=(SAMPLES,len(segment)))].mean(1) for segment in row)
        drawn.append(np.stack((n[...,0],e[...,0],(2*n[...,0]+e[...,0])/3,b[...,0],b[...,1]),axis=1))
    return np.array(drawn)


def label_stability(rows,panels):
    rng=np.random.default_rng(232314)
    buffers=[]
    for meta,menu in zip(rows,panels,strict=True):
        bxl=meta["bxl"]
        ref=[t[...,0].mean(1) for t in menu]
        for k in (4,8,16,32):
            if k>menu[0].shape[1]:
                continue
            views=[]
            for fold in (0,1):
                stat=[]
                for room in (0,1):
                    arr=menu[room][fold,...,0]
                    ids=rng.random((1024,len(arr))).argsort(-1)[:,:k]
                    stat.append(arr[ids].mean(1))
                views.append((2*stat[0]+stat[1])/3)
            mat=np.array(views)
            choices=np.where(mat[...,bxl]==mat.max(-1),bxl,mat.argmax(-1))
            spent=[]
            real=[]
            pairs=[]
            for f in (0,1):
                t=(2*ref[0][1-f]+ref[1][1-f])/3
                spent.append(t[choices[f]]-t[bxl])
                oracle=t[choices[f]]-t[(2*ref[0][f]+ref[1][f]).argmax()]
                real.append(-oracle)
                left,right=PAIRS
                d=(mat[f][:,left]-mat[f][:,right])-(t[list(left)]-t[list(right)])
                pairs.append((d**2).mean())
            buffers.append(dict(menu=meta["id"],seed=meta["seed"],dose=k,
                agreement=float((choices[0]==choices[1]).mean()),gain=float(np.mean(spent)),
                regret=float(np.mean(real)),pair_mse=float(np.mean(pairs))))
    out=[]
    for k in sorted({r["dose"] for r in buffers}):
        vals=[r for r in buffers if r["dose"]==k]
        out.append(dict(k=k,agreement=float(np.mean([r["agreement"] for r in vals])),
                       gain=float(np.mean([r["gain"] for r in vals])),
                       regret=float(np.mean([r["regret"] for r in vals])),
                       pair_rmse=float(np.sqrt(np.mean([r["pair_mse"] for r in vals])))))
    return dict(overall=out,by_menu=buffers)


@torch.inference_mode()
def old_scores(panel,arm):
    old=read(RANK0/"models-v1/result.json")["best"][arm]["checkpoint"]
    model=Scalar().eval()
    state=torch.load(open_pin(old),map_location="cpu",weights_only=False)
    model.load_state_dict(state["state"],strict=True)
    data=model(panel.build.builds(panel.numbers.flatten()),panel.public[panel.numbers.flatten()])
    return data.reshape(-1,4,3)[:,:,2].numpy(),old


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("weights")
    cli.add_argument("pack")
    args=cli.parse_args()
    start=perf_counter()
    torch.set_num_threads(1)
    eval_file=ROOT/args.pack/"result.json"
    seal_file=ROOT/args.weights/"result.json"
    seal,manifest=read(seal_file),read(eval_file)
    assert seal["frozen"] and seal["plan"]==manifest["plan"]
    assert manifest["role"] in ("dev","confirm") and manifest["schema"]==SCHEMA
    if manifest["role"]=="confirm":
        assert pin(seal_file)==manifest["weight_seal"]
    index=read_gzip(manifest["index"])
    data=Panel(open_pin(manifest["panel"]),"cpu")
    bxl=data.bxl.numpy()
    target=add_m(data.target.numpy(),data.win.numpy())
    group=groups(index)
    conditions,doses=condition_rows(index)
    bootstrap=condition_bootstrap(conditions)
    models={}
    selected={}
    forecasts={}
    final=read(open_pin(seal["curve"]))[-1]
    candidates={arm:seal["best"][arm] for arm in ARMS}
    candidates.update({a["arm"]+"-matched-final":a for a in final})
    effective={}
    for name,m in candidates.items():
        checkpoint=m["checkpoint"]
        net=Ability().eval()
        weights=torch.load(open_pin(checkpoint),map_location="cpu",weights_only=False)
        assert weights["schema"]==SCHEMA and weights["step"]==m["step"] and weights["arm"]==m["arm"]
        net.load_state_dict(weights["weights"],strict=True)
        hp,logits=predictions(net,data)
        prob=1/(1+np.exp(-np.clip(logits,-40,40)))
        pred=add_m(hp,prob)
        choices={mode:choose(hp,prob,bxl,mode=="hybrid") for mode in ("hybrid","pure")}
        forecasts[name]=dict(hp=hp.tolist(),win=prob.tolist(),
                            choices={mode:ids.tolist() for mode,ids in choices.items()})
        models[name]=dict(checkpoint=checkpoint,step=m["step"],prediction=prediction_errors(target,pred,group),decisions={})
        for kind,choice in choices.items():
            effective[name,kind]=choice
            modes={}
            for field,mask in group.items():
                if not mask.any():
                    continue
                n=np.flatnonzero(mask)
                subrows=[index[i] for i in n]
                modes[field]=compare_choice(target[mask],choice[mask],bxl[mask],subrows,bootstrap[mask])
            models[name]["decisions"][kind]=modes
        if m["checkpoint"]==seal["chosen"]["checkpoint"] and name in ARMS:
            selected=dict(arm=name,choice=choices["hybrid"].tolist(),summary=models[name]["decisions"]["hybrid"]["all"])
        print("evaluated",name,m["step"],models[name]["decisions"]["hybrid"]["all"]["gains"],flush=True)
    matched={}
    for kind in ("hybrid","pure"):
        a=effective["Absolute-matched-final",kind]
        b=effective["Joint-matched-final",kind]
        matched[kind]=compare_choice(target,b,a,index,bootstrap)
    history={}
    for arm in ("Absolute","Delta"):
        score,ck=old_scores(data,arm)
        pred=np.where(score[np.arange(len(score)),bxl]==score.max(-1),bxl,score.argmax(-1))
        history[arm]=dict(checkpoint=ck,selection=compare_choice(target,pred,bxl,index,bootstrap))
    assert selected
    actual=selected["summary"]
    damage=any(hi<0 for low,hi in actual["gains"]["ci"][3:])
    reason=seal["admission"]
    if reason=="eligible":
        reason=("confirmation_boss_harm" if damage else "too_few_real_changes"
                if actual["changes"]<2 else "eligible")
    if manifest["role"]=="confirm" and not manifest["complete"]:
        reason="incomplete_confirmation"
    ref=output()/"predictions.json.gz"
    save(ref,dict(source=manifest["index"],models=forecasts))
    stability=label_stability(index,doses)
    zero=[r for r in index if r["act"]==1 and r["coverage"]["stage"]=="early"]
    i=[j for j,r in enumerate(index) if r in zero]
    no_boss_win=np.all(data.win.numpy()[i]==0,axis=(1,2))
    save(output()/"result.json",dict(role=manifest["role"],sealed=pin(seal_file),panel=pin(eval_file),
         frozen_selection=selected,base=dict(values=target[np.arange(len(index)),...,bxl].mean((0,1)).tolist()),
         count=len(index),complete=manifest["complete"],admission=reason,models=models,
         continuity=history,matched_final=matched,stability=stability,
         early_boss_zero=dict(menus=len(i),all_candidates_zero=int(no_boss_win.sum())),
         predictions=pin(ref),mechanism_tags={k:sorted(v) for k,v in MECHANISMS.items()},elapsed=perf_counter()-start))


if __name__=="__main__":
    main()
