"""Paired condition-key intervals, split-fold choices, and review-case shuffle evidence."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations

import numpy as np

from run import ROOT, open_pin, output, pin, read, save
from rank_inventory import DEFENSE, read_gzip

PAIRS = list(combinations(range(4),2))
NAMES = ("N","E","M")
METRICS = ("L","death","potions")
REPEATS = 12000


def interval(draws):
    return np.percentile(draws,[2.5,97.5],axis=0).T.tolist()


def conditions(ordinary, elite):
    return np.stack((ordinary,elite,(2*ordinary+elite)/3),axis=-2)


def matrix(rows, width):
    values=np.zeros((2,2,width,4,len(METRICS)))
    for j,tier in enumerate(("N","E")):
        for fold in (0,1):
            group=[r for r in rows if r["scenario"]["tier"]==tier and r["scenario"]["fold"]==fold]
            assert len(group)==width
            values[j,fold]=[[[opt[k] for k in METRICS] for opt in r["options"]] for r in group]
    return values


def estimates(values,rng,bxl):
    pool=values.reshape((2,-1,4,len(METRICS)))
    count=pool.shape[1]
    centers=conditions(*pool.mean(1).transpose(0,2,1))
    sampled=[part[rng.integers(count,size=(REPEATS,count))].mean(1).transpose(0,2,1) for part in pool]
    draws=conditions(*sampled)
    out={}
    for j,name in enumerate(NAMES):
        effects=np.asarray([draws[:,0,j,b]-draws[:,0,j,a] for a,b in PAIRS]).T
        means=np.asarray([centers[0,j,b]-centers[0,j,a] for a,b in PAIRS])
        se=effects.std(0)
        maximum=np.max(np.divide(np.abs(effects-means),se,out=np.zeros_like(effects),where=se>0),axis=1)
        joint=np.percentile(maximum,95)*se
        out[name]=dict(
            options=[{key:dict(mean=float(centers[i,j,k]),ci=interval(draws[:,i,j,k]))
                      for i,key in enumerate(METRICS)} |
                     dict(gain_vs_bxl=dict(mean=float(centers[0,j,bxl]-centers[0,j,k]),
                                           ci=interval(draws[:,0,j,bxl]-draws[:,0,j,k])))
                     for k in range(4)],
            pairs=[dict(a=a,b=b,gain=float(means[i]),ci=interval(effects[:,i]),
                        simultaneous=[float(means[i]-joint[i]),float(means[i]+joint[i])])
                   for i,(a,b) in enumerate(PAIRS)])
    fold_mean=conditions(*values[...,0].mean(2))
    ranks={name:[sorted(range(4),key=lambda k:(loss[k],k!=bxl,k)) for loss in fold_mean[:,j]]
           for j,name in enumerate(NAMES)}
    return out,fold_mean.tolist(),ranks


def best(loss,bxl):
    chosen=loss.argmin(axis=-1)
    return np.where(loss[...,bxl]==loss.min(axis=-1),bxl,chosen)


def reliability_study(values,rng,bxl):
    losses=values[...,0]
    out={}
    for size in (4,8,16,32):
        means=np.empty((2,2,REPEATS,4))
        for tier in range(2):
            for fold in range(2):
                idx=rng.random((REPEATS,32)).argsort(1)[:,:size]
                means[tier,fold]=losses[tier,fold][idx].mean(1)
        choice=best((2*means[0]+means[1])/3,bxl)
        true_fold=(2*losses[0].mean(1)+losses[1].mean(1))/3
        held=np.stack([true_fold[1-fold,bxl]-true_fold[1-fold,c] for fold,c in enumerate(choice)])
        out[str(size)]=dict(same_choice=float((choice[0]==choice[1]).mean()),
                            choose=[np.bincount(row,minlength=4).tolist() for row in choice],
                            held_mean=float(held.mean()),held_fold_means=held.mean(1).tolist(),
                            held_effect_q=interval(held.flatten()),repeats=REPEATS)
    return out


def f25_trials(rows,old_proof,rng):
    old=[]
    for row in old_proof:
        options=[dict(L=p["entry"]["entry_hp"]-(p["hp"] if p["win"] else 0),death=not p["win"],
                      potions=p["fight"]["potions"],opening=[c["kind"] for c in p["entry"]["initial"]["board"]["hand"]],
                      first_actions=p["fight"]["actions"][:6]) for p in row["options"]]
        old.append(dict(scenario=row["scenario"],options=options))
    n=np.asarray([[o["L"] for o in r["options"]] for r in rows if r["scenario"]["tier"]=="N"])
    old_n=np.asarray([[o["L"] for o in r["options"]] for r in old if r["scenario"]["tier"]=="N"])
    samples=n[rng.random((REPEATS,len(n))).argsort(1)[:,:4]].mean(1)
    loss_delta=samples[:,:3]-samples[:,3:]
    old_loss=old_n[:,:3]-old_n[:,3:]
    return dict(historical=old,historical_normal_delta=old_loss.tolist(),
                historical_correlations=np.corrcoef(old_loss.T).tolist(),
                new_normal_correlations=np.corrcoef((n[:,:3]-n[:,3:]).T).tolist(),
                normal_k4_worse_by_13_all=float((loss_delta>=13).all(1).mean()),
                normal_k4_each_std=loss_delta.std(axis=0).tolist(),
                normal_k4_ci=interval(loss_delta),normal_k4_skip_best=float((best(samples,3)==3).mean()))


def select_rows(root, records):
    sources={}
    ignored=[]
    for rec in records:
        if rec["index"] != root["index"]:
            continue
        for index,row in enumerate(read_gzip(rec["labels"])):
            s=row["scenario"]
            label=(s["mode"],s["tier"],s["fold"],s["index"])
            assert label not in sources
            if any("technical" in o for o in row["options"]):
                ignored.append(dict(scenario=s,options=row["options"],proof=rec["proof"],position=index))
                continue
            sources[label]=row|dict(proof=rec["proof"],position=index)
    primary=[]
    actual=[]
    for fold in (0,1):
        for tier in ("N","E"):
            group=[row for label,row in sorted(sources.items()) if label[:3]==("full",tier,fold)]
            assert len(group)>=32,(root["index"],fold,tier,len(group))
            primary.extend(group[:32])
            actual.extend(row for label,row in sorted(sources.items()) if label[:3]==("actual",tier,fold))
    return primary,actual,ignored


def shuffle_details(rows):
    look={}
    groups=Counter()
    examples=[]
    for row in rows:
        proof=row["proof"]
        if proof["path"] not in look:
            look[proof["path"]]=read_gzip(proof)
        options=look[proof["path"]][row["position"]]["options"]
        hands=[[c["kind"] for c in p["entry"]["initial"]["board"]["hand"]] for p in options]
        behind=Counter(hands[3])
        tier=row["scenario"]["tier"]
        for i in range(3):
            hand=Counter(hands[i])
            groups[tier,i,"keys"]+=1
            groups[tier,i,"same_order"]+=int(hands[i]==hands[3])
            groups[tier,i,"same_multiset"]+=int(hand==behind)
            groups[tier,i,"shared_cards"]+=sum((hand&behind).values())
        examples.append(dict(scenario=row["scenario"],opening=hands,source=row["proof"],position=row["position"]))
    return dict(summary={"|".join(map(str,k)):int(v) for k,v in groups.items()},hands=examples)


def tactical_gate(cases):
    candidates=[]
    for i,item in enumerate(cases):
        current=item["menu"]
        for name,metric in item["estimates"].items():
            for option,card in enumerate(current["cards"][:3]):
                if not (card["kind"] in DEFENSE or card["block"]>0):
                    continue
                skip=next(r for r in metric["pairs"] if (r["a"],r["b"])==(option,3))
                # A repeatable >=2 HP gap is sufficient to inspect mechanisms.
                if skip["gain"] <= -2 and skip["ci"][1] < 0:
                    candidates.append(dict(index=i,option=option,condition=name,skip_gap=skip))
    return candidates


def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("witness")
    arg.add_argument("--reserve")
    args=arg.parse_args()
    main_ref=ROOT/args.witness/"result.json"
    received=read(main_ref)
    assert not received["probe"]
    plan=read(open_pin(received["plan"]))
    reserve_ref=ROOT/args.reserve/"result.json" if args.reserve else None
    reserve=read(reserve_ref) if reserve_ref else None
    if reserve:
        assert reserve["previous"]==pin(main_ref)
    sources=received["records"]+(reserve["records"] if reserve else [])
    rng=np.random.default_rng(230104)
    cases=[]
    for root in plan["roots"]:
        primary,low,excluded=select_rows(root,sources)
        vals=matrix(primary,32)
        menu=root["menu"]
        report,folds,ranks=estimates(vals,rng,menu["bxl"])
        historical=read_gzip(root["previous"]["menu"])
        cases.append(dict(menu=menu,source=root["source"],estimates=report,fold_loss=folds,ordering=ranks,
                          keys=primary,excluded=excluded,historical=historical["scenarios"],
                          reliability=reliability_study(vals,rng,menu["bxl"])))
        if low:
            primary_map={r["scenario"]["key"]:r for r in primary}
            paired=[dict(primary_map[r["scenario"]["key"]],
                         scenario=primary_map[r["scenario"]["key"]]["scenario"]) for r in low
                    if r["scenario"]["key"] in primary_map]
            if len(low)==len(paired)==32:
                cases[-1]["actual"]=dict(estimate=estimates(matrix(low,8),rng,menu["bxl"])[0],
                                         same_key_full=estimates(matrix(paired,8),rng,menu["bxl"])[0],keys=low)
            else:
                cases[-1]["incomplete_actual"]=low
        if (menu["review_case"],menu["floor"])==("case-08",25):
            cases[-1]["F25"]=f25_trials(primary,read_gzip(root["previous"]["proof"]),rng)
            cases[-1]["F25"]["shuffle"]=shuffle_details(primary)
        print(menu["review_case"],menu["floor"],[round(v["L"]["mean"],2) for v in report["M"]["options"]],ranks["M"],flush=True)
    path=output()/"cases.json.gz"
    save(path,cases)
    gate=tactical_gate(cases)
    save(output()/"result.json",dict(witness=pin(main_ref),reserve=pin(reserve_ref) if reserve_ref else None,
         case_count=len(cases),bootstrap=REPEATS,tactics_gate=gate,cases=pin(path)))
    print("tactical_gate",[(r["index"],r["option"],r["condition"]) for r in gate],flush=True)


if __name__=="__main__":
    main()
