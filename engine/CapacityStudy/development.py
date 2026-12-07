"""Frozen historical development predict/screen/select workflow."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter,sleep,time

import numpy as np
import torch

from capacity_study import ARM_ORDER,BATTLE_POINTS,OUT,POINTS,RAW,REPO,cutoff,read,receipt,save,seal,sha
from corpus_io import dev_groups
from predict_value import heldout
from public_v2 import PublicEncoder
from study_paths import HARD,INDEX,OUT as TEMP
from battle_eval import baseline
from native_eval import checkpoint,compare,evaluate,key,target_model,frozen_assets
from optimize import settings


def panels():
    h,n=HARD/"panel.json",HARD/"natural-panel.json"
    frozen=read(TEMP/"panel-freeze.json")
    assert {"Hard":sha(h),"Natural":sha(n)}==frozen["panel_hashes"]
    hr=read(h)["panels"]
    nr=read(n)["panels"]["Natural"]
    high=[z for pair in zip(hr["Elite"],hr["Boss"],strict=True) for z in pair]
    idx={key(x):x for x in nr}
    ordinary=[idx[tuple(k)] for k in frozen["screens"]["Natural"]]
    assert len(high)==1024 and len(nr)==481 and len(ordinary)==128
    assert [list(key(x)) for x in high[:256]]==frozen["screens"]["Hard"]
    result=dict(screen=dict(Hard=high[:256],Natural=ordinary),full=dict(Hard=high,Natural=nr))
    seal(OUT/"development-freeze.json",dict(
        authority=frozen["panel_hashes"],panels={s:{k:[list(key(x)) for x in v] for k,v in q.items()} for s,q in result.items()},
        predictions=dict(old_191=sha(INDEX),new_1024=sha(TEMP/"new-dev-index.json")),
        screen_steps=list(BATTLE_POINTS),selection=[
            "Candidates are available shared points on frozen small battle panels, after the final common training dose.",
            "All 256 Hard and 128 ordinary independently verified, zero illegal transitions.",
            "Hard gain > 0 vs J-B, rescued >= new deaths, ordinary gain >= -0.25 HP.",
            "Rank eligible by Hard gain, rescues minus new deaths, ordinary gain, earlier step.",
            "When none qualifies, retain the best complete descriptive checkpoint plus latest. Incomplete checkpoints cannot promote.",
            "Full historical confirmation is a descriptive check of the selected point, never reselect from an independent panel."
        ]))
    return result


def observations():
    batches,facts={},{}
    data=dict(legacy=list(heldout()),existing=list(dev_groups(TEMP/"new-dev-index.json")))
    assert tuple(map(len,data.values()))==(191,1024)
    enc=PublicEncoder()
    for label,groups in data.items():
        facts[label]=[dict(id=g["id"],seed=g["seed"],room=g["room"],enc=g["enc"],
                    y=[c["hp"] for c in g["choices"]]) for _,g in groups]
        rows=[(e,c) for e,g in groups for c in g["choices"]]
        parts=[]
        for i in range(0,len(rows),128):
            chunk=rows[i:i+128]
            b=enc.prepare_pairs([c["C"] for _,c in chunk],[e["deck"] for e,_ in chunk],side=False).batch
            parts.append(((b.table,b.indices,b.groups),np.asarray([c["C"]["hp"] for _,c in chunk])))
        batches[label]=parts
    return batches,facts


def stats(pred,y):
    error=pred-y
    mean=error.mean(1)
    edge_a,edge_b=np.triu_indices(4,1)
    near_pred=pred[:,0]-pred[:,1]
    near_y=y[:,0]-y[:,1]
    diff=near_pred-near_y
    nonzero=near_y!=0
    ties=~nonzero
    selected=y[np.arange(len(y)),pred.argmax(1)]
    def rmse(x):
        return float(np.mean(x*x)**.5)
    return dict(n=len(y),absolute_rmse=rmse(error),absolute_mae=float(np.abs(error).mean()),bias=float(error.mean()),
                group_mean_rmse=rmse(mean),centered_rmse=rmse(error-mean[:,None]),
                six_pair_rmse=rmse(error[:,edge_a]-error[:,edge_b]),near_rmse=rmse(diff),
                near_nonzero=int(nonzero.sum()),near_direction=float((np.sign(near_pred[nonzero])==np.sign(near_y[nonzero])).mean()) if nonzero.any() else None,
                near_ties=int(ties.sum()),tie_mean_abs_delta=float(np.abs(near_pred[ties]).mean()) if ties.any() else None,
                pick_gain_HP=float((selected-y[:,0]).mean()))


@torch.inference_mode()
def predict(arm,label,pin,packed,facts):
    output=OUT/"prediction"/label/f"{arm}.json"
    if output.exists():
        saved=read(output)
        assert saved["weight"]==pin
        return saved
    now=perf_counter()
    net=target_model(arm,pin)
    by_split,raw={},{}
    for k,batches in packed.items():
        rows=np.concatenate([hp-net(*x).numpy() for x,hp in batches]).reshape(-1,4)
        y=np.asarray([r["y"] for r in facts[k]])
        subs={label:np.asarray([f[field]==label for f in facts[k]]) for field in ("room","enc")
              for label in sorted({r[field] for r in facts[k]})}
        subs["all"]=np.ones(len(y),bool)
        by_split[k]={key:stats(rows[mask],y[mask]) for key,mask in subs.items()}
        raw[k]=rows.tolist()
    dest=RAW/"prediction"/label/f"{arm}.json.gz"
    save(dest,dict(scores=raw))
    ans=dict(stage=label,arm=arm,weight=pin,results=by_split,raw=receipt(dest),wall_s=perf_counter()-now)
    save(output,ans)
    return ans


def battle_step(step,dataset,lanes,arm,use="screen"):
    tag=f"{step:06}"
    output=OUT/"development-battle"/use/tag/f"{arm}.json"
    pin=checkpoint(arm,step)
    if output.exists():
        obj=read(output)
        assert obj["step"]==step and obj["weight"]==pin
        return obj
    data={}
    for label,rows in dataset.items():
        proof=evaluate(f"dev-{use}-{tag}",label,rows,arm,pin,lanes)
        if proof is None:
            return None
        data[label]=dict(proof=proof,vs_JB=compare(proof,baseline(label,"JB")[0]),
                         vs_old=compare(proof,baseline(label,"old")[0]))
    ans=dict(step=step,weight=pin,arm=arm,entries=data)
    save(output,ans)
    return ans


def select(shared,dataset,lanes):
    frozen={}
    for arm in ARM_ORDER:
        records={}
        for step in BATTLE_POINTS:
            path=OUT/"development-battle"/"screen"/f"{step:06}"/f"{arm}.json"
            if step<=shared and path.exists():
                records[step]=read(path)
        complete,eligible={},[]
        for step,data in records.items():
            hard,natural=(data["entries"][name] for name in ("Hard","Natural"))
            if any(v["proof"]["attempted"]!=v["proof"]["verified"] or v["proof"]["stats"]["invalid"]
                   for v in (hard,natural)):
                continue
            h=hard["vs_JB"]["Hard"]
            o=natural["vs_JB"]["Ordinary"]
            out=h["outcome"]
            rank=(h["mean"],out.get("rescued",0)-out.get("new_deaths",0),o["mean"],-step)
            complete[step]=rank
            if rank[0]>0 and rank[1]>=0 and rank[2]>=-.25:
                eligible.append(step)
        chosen=max(eligible or list(complete),key=complete.get) if complete else shared
        frozen[arm]=dict(step=chosen,weight=checkpoint(arm,chosen),latest=shared,
                         qualified=bool(eligible),eligible=eligible,battle_screen_scores={str(k):list(v) for k,v in complete.items()})
    seal(OUT/"selection.json",dict(shared=shared,points=frozen,baseline=frozen_assets()["J_B_2048"],
                                    panel=sha(OUT/"development-freeze.json")))
    for arm,note in frozen.items():
        if battle_step(note["step"],dataset,lanes,arm,use="full") is None:
            return False
    save(OUT/"development-end.json",dict(selection=sha(OUT/"selection.json"),common=shared,full_complete=True))
    return True


def run(lanes, once=False):
    settings()
    selected_panels=panels()
    packed,facts=observations()
    fact_path=RAW/"prediction"/"facts.json.gz"
    if not fact_path.exists():
        save(fact_path,facts)
    night=REPO/"experiments/m1-rep-12-temp-2c-night/first/value"
    auxiliaries={a:sha(night/a/"prediction/16384.json") for a in ("B","T1")}
    t0=TEMP/"prediction/16384.json"
    if t0.is_file():
        auxiliaries["T0"]=sha(t0)
    seal(OUT/"prediction-freeze.json",dict(facts=receipt(fact_path),auxiliary_historic=auxiliaries,
        exact_inputs="same historical Elite 191 and existing development 1024, one physical HP draw per candidate"))
    refs=frozen_assets()
    for name in ("old_C","J_B_2048"):
        predict(name,"historical",refs[name],packed,facts)
    seen=set()
    while time()+120<cutoff("eval_stop"):
        shared=[n for n in POINTS[1:] if (OUT/"common"/f"{n:06}.json").is_file()]
        pending=[n for n in (0,*shared) if n not in seen]
        for step in pending:
            if not all((OUT/"points"/a/f"{step:06}.json").exists() for a in ARM_ORDER):
                continue
            for arm in ARM_ORDER:
                predict(arm,f"{step:06}",checkpoint(arm,step),packed,facts)
            if step in BATTLE_POINTS:
                for arm in ARM_ORDER:
                    if battle_step(step,selected_panels["screen"],lanes,arm) is None:
                        return
            seen.add(step)
            print("Development common",step,flush=True)
        training_done=(OUT/"training-end.json").exists() or time()>=cutoff("train_stop")
        if training_done:
            if shared:
                select(max(shared),selected_panels["full"],lanes)
            return
        if once:
            return
        sleep(15)


if __name__=="__main__":
    cmd=ArgumentParser()
    cmd.add_argument("--lanes",type=int,default=4)
    cmd.add_argument("--once",action="store_true")
    opts=cmd.parse_args()
    run(opts.lanes,opts.once)
