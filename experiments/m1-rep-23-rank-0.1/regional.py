"""Evaluate paired regional card effects and sealed model readouts on the inherited inventory."""
from argparse import ArgumentParser
from collections import defaultdict
from time import perf_counter

import numpy as np
import torch

from run import RANK0, open_pin, output, pin, read, save
from rank_inventory import DEFENSE, read_gzip
from rank_model import ARMS, Panel
from rank_eval import scoring_checkpoints
from semantics import make_records

REGIONS = ("Overgrowth","Underdocks","HIVE")
STAGES = ("early","middle","late")
CONDITIONS = ("N","E","M")
METHODS = ("B-XL",*ARMS)
PAIRS = [("attack","skip"),("defense","skip"),("defense","attack"),("hybrid","skip"),("utility","skip")]
BOOT = 6000


def category(card):
    if card is None:
        return "skip"
    a=card["card_type"]=="Attack" or card["damage"]>0
    d=card["block"]>0 or card["kind"] in DEFENSE
    return "hybrid" if a and d else "attack" if a else "defense" if d else "utility"


def fee(card):
    value=card["cost"]
    return "variable" if value<0 else str(value) if value<2 else "2+"


def mechanisms(card):
    if card is None:
        return ()
    records,status,_=make_records(0,card["kind"],card)
    tags=set()
    if card["block"]>0:
        tags.add("base_block")
    if card["damage"]>0:
        tags.add("base_damage")
    effects={r[3] for r in records} if status=="audited_component" else set()
    for name in ("draw","energy","strength","dexterity","block","vulnerable","exhaust_self"):
        if name in effects:
            tags.add(name)
    return sorted(tags)

def samples(values,ancestors,seed=230151):
    values=np.asarray(values)
    unique,inverse=np.unique(ancestors,return_inverse=True)
    result=dict(menus=len(values),ancestors=len(unique))
    if not len(values):
        return result, None
    result["mean"]=float(values.mean())
    if len(unique)<2:
        return result,None
    sums=np.bincount(inverse,weights=values)
    counts=np.bincount(inverse)
    indices=np.random.default_rng(seed).integers(len(unique),size=(BOOT,len(unique)))
    draws=sums[indices].sum(1)/counts[indices].sum(1)
    result["ci"]=np.percentile(draws,[2.5,97.5]).tolist()
    return result,draws


def estimate(values,rows):
    return samples(values,[r["seed"] for r in rows])[0]


def read_panel(name,seal):
    report=RANK0/f"{name}-packed-v1"/"result.json"
    source=read(report)
    index=read_gzip(source["index"])
    if name=="train":
        packed=Panel(open_pin(source["panel"]),"cpu")
        all_scores,_=scoring_checkpoints(seal,packed)
        scores=[{a:all_scores[a][0][i].tolist() for a in ARMS} for i in range(len(index))]
        eval_ref=None
    else:
        eval_ref=RANK0/"confirm-eval-v1/result.json"
        reviewed=read_gzip(read(eval_ref)["details"])
        assert [r["id"] for r in reviewed]==[r["id"] for r in index]
        scores=[{a:r["scores"][a] for a in ARMS} for r in reviewed]
    rows=[]
    for index_row,s in zip(index,scores,strict=True):
        item=read_gzip(index_row["compact"])
        menu=item["menu"]
        orig=item["source"]
        labels=[r for r in item["scenarios"] if r["scenario"]["mode"]=="full"]
        assert orig["region"] in REGIONS and orig["region"]==index_row["region"]
        width=4 if name=="train" else 8
        expected_folds=1 if name=="train" else 2
        typed=np.empty((2,2,4))
        by_room={}
        for tier_number,tier in enumerate(("N","E")):
            chosen=[r for r in labels if r["scenario"]["tier"]==tier]
            ordered=sorted(chosen,key=lambda r:(r["scenario"]["fold"],r["scenario"]["index"]))
            assert len(ordered)==expected_folds*width
            assert len({r["scenario"]["key"] for r in ordered})==len(ordered)
            rooms={r["scenario"]["room"] for r in ordered}
            assert len(rooms)==1
            by_room[tier]=rooms.pop()
            typed[:,tier_number]=np.asarray([[x["L"] for x in r["options"]] for r in ordered]).reshape(2,-1,4).mean(1)
        fold=np.concatenate((typed,(2*typed[:,0:1]+typed[:,1:2])/3),axis=1)
        attacks=sum(category(c) in ("attack","hybrid") and c["kind"] not in ("StrikeIronclad","Bash") for c in orig["deck"])
        defense=menu["defense_count"]
        kinds=[category(card) for card in menu["cards"]]
        chosen={"B-XL":[menu["bxl"]]*3}
        for arm in ARMS:
            chosen[arm]=[max(range(4),key=lambda i:(v[i],i==menu["bxl"],-i)) for v in s[arm]]
        rows.append(dict(id=menu["id"],seed=menu["seed"],act=orig["act"],region=orig["region"],
                         cohort=menu["cohort"],stage=menu["stage"],room=by_room["N"],
                         cards=[card["kind"] if card else "Skip" for card in menu["cards"]],kind=kinds,
                         fees=[fee(c) if c else None for c in menu["cards"]],
                         mechanisms=[mechanisms(c) for c in menu["cards"]],attack_count=attacks,
                         defense_count=defense,damage_total=sum(c["damage"] for c in orig["deck"]),
                         block_total=sum(c["block"] for c in orig["deck"]),loss=fold.tolist(),
                         bxl=menu["bxl"],scores=s,selected=chosen,source=index_row["compact"]))
    return rows,dict(pack=pin(report),eval=pin(eval_ref) if eval_ref else None)


def loss_for(rows,cond,a,b,price=None):
    qualified=[]
    effects=[]
    for r in rows:
        a_ids=[i for i,g in enumerate(r["kind"]) if g==a and (price is None or r["fees"][i]==price)]
        b_ids=[i for i,g in enumerate(r["kind"]) if g==b]
        if a_ids and b_ids:
            loss=np.asarray(r["loss"])[:,cond].mean(0)
            effects.append(float(loss[b_ids].mean()-loss[a_ids].mean()))
            qualified.append(r)
    return qualified,effects


def pick_quality(rows,cond):
    report={}
    for method in METHODS:
        gains=[]
        classes=[]
        m_gains=[]
        # Revealed B-XL comparisons only involve its actual choice.
        by_seed=defaultdict(list)
        clear_pairs=0
        exposed_pairs=0
        for r in rows:
            fold=np.asarray(r["loss"])[:,cond]
            loss=fold.mean(0)
            selected=r["selected"][method][cond]
            chosen_m=r["selected"][method][2]
            gains.append(float(loss[r["bxl"]]-loss[selected]))
            m_gains.append(float(loss[r["bxl"]]-loss[chosen_m]))
            classes.append(r["kind"][selected])
            defense=[i for i,k in enumerate(r["kind"]) if k=="defense"]
            attack=[i for i,k in enumerate(r["kind"]) if k=="attack"]
            for a in defense:
                for b in attack:
                    diff=fold[:,b]-fold[:,a]
                    if not ((diff>1).all() or (diff<-1).all()):
                        continue
                    clear_pairs+=1
                    if method=="B-XL":
                        if selected not in (a,b):
                            continue
                        prefer=1 if selected==a else -1
                    else:
                        scores=r["scores"][method][cond]
                        prefer=np.sign(scores[a]-scores[b])
                    exposed_pairs+=1
                    by_seed[r["seed"]].append(prefer==np.sign(diff[0]))
        occurrence={n:classes.count(n) for n in ("attack","defense","hybrid","utility","skip")}
        acc=(samples([float(v) for bucket in by_seed.values() for v in bucket],
                     [seed for seed,bucket in by_seed.items() for _ in bucket],230154)[0] if by_seed else {})
        report[method]=dict(gain_vs_bxl=estimate(gains,rows),deployed_m_gain=estimate(m_gains,rows),pick=occurrence,
                            clear_pairs=clear_pairs,covered_pairs=exposed_pairs,accuracy=acc)
    return report


def strata(rows):
    tables={"all":rows}
    confirmation=any(r["cohort"]=="confirm-random" for r in rows)
    for region in REGIONS:
        group=[r for r in rows if r["region"]==region]
        tables[region]=group
        for stage in STAGES:
            tables[f"{region}/{stage}"]=[r for r in group if r["stage"]==stage]
        for field,bound in (("defense_count",2),("attack_count",3)):
            tables[f"{region}/{field}<={bound}"]=[r for r in group if r[field]<=bound]
            tables[f"{region}/{field}>{bound}"]=[r for r in group if r[field]>bound]
        for room in ("Weak","Normal"):
            tables[f"{region}/{room}"]=[r for r in group if r["room"]==room]
        if confirmation:
            tables[f"{region}/confirm-random"]=[r for r in group if r["cohort"]=="confirm-random"]
    if confirmation:
        tables["confirm-random"]=[r for r in rows if r["cohort"]=="confirm-random"]
        tables["confirm-defense"]=[r for r in rows if r["cohort"]=="confirm-defense"]
    for stage in STAGES:
        tables[f"stage/{stage}"]=[r for r in rows if r["stage"]==stage]
    return tables


def card_rows(rows):
    groups=defaultdict(list)
    for r in rows:
        for i,card in enumerate(r["cards"][:3]):
            groups[card,r["region"],r["stage"]].append((r,i))
            groups[card,r["region"],"all"].append((r,i))
    answer={}
    for key,entries in groups.items():
        seeds=[r["seed"] for r,_ in entries]
        opportunities=len({r["id"] for r,_ in entries})
        payoff=[float(np.asarray(r["loss"])[:,2,3].mean()-np.asarray(r["loss"])[:,2,i].mean())
                for r,i in entries]
        selections={a:sum(r["selected"][a][2]==i for r,i in entries) for a in METHODS}
        answer["/".join(key)]=dict(menu_opportunities=opportunities,option_opportunities=len(entries),
                                 ancestors=len(set(seeds)),gain_vs_skip=samples(payoff,seeds)[0] if opportunities>=5 else
                                 dict(mean=float(np.mean(payoff))),selection=selections)
    return answer


def describe(rows):
    groups={}
    for label,rs in strata(rows).items():
        if not rs:
            continue
        filters=(("N",0),) if label.endswith(("/Normal","/Weak")) else tuple((c,i) for i,c in enumerate(CONDITIONS))
        data=dict(menus=len(rs),ancestors=len({r["seed"] for r in rs}),defense_opportunities=sum("defense" in r["kind"] for r in rs),
                  attack_opportunities=sum("attack" in r["kind"] for r in rs),outcomes={})
        for condition,i in filters:
            data["outcomes"][condition]=dict(
                comparisons={f"{a}-vs-{b}":estimate(effects,qualified) for a,b in PAIRS
                             for qualified,effects in [loss_for(rs,i,a,b)]},
                model=pick_quality(rs,i))
        groups[label]=data
    costs={}
    for region in (*REGIONS,"all"):
        group=[r for r in rows if region=="all" or r["region"]==region]
        for price in ("0","1","2+","variable"):
            costs[f"{region}/{price}"]={f"{kind}-vs-skip":estimate(effects,qualified)
                                  for kind in ("attack","defense","hybrid","utility")
                                  for qualified,effects in [loss_for(group,2,kind,"skip",price)]}
    contrasts={}
    slices=("all",*STAGES) + (("confirm-random",) if any(r["cohort"]=="confirm-random" for r in rows) else ())
    for stage in slices:
        for a,b in PAIRS[:3]:
            for cond,i in enumerate(CONDITIONS):
                pieces=[]
                for j,region in enumerate(REGIONS[:2]):
                    subset=[r for r in rows if r["region"]==region
                            and (stage=="all" or r["stage"]==stage or r["cohort"]==stage)]
                    chosen,effect=loss_for(subset,cond,a,b)
                    pieces.append(samples(effect,[r["seed"] for r in chosen],230170+j))
                (over,x),(under,y)=pieces
                if x is not None and y is not None:
                    contrasts[f"{stage}/{CONDITIONS[cond]}/{a}-vs-{b}"]=dict(Overgrowth=over,Underdocks=under,
                        over_minus_under=over["mean"]-under["mean"],ci=np.percentile(x-y,[2.5,97.5]).tolist())
    mechanism_groups={}
    tags=sorted({tag for r in rows for candidate in r["mechanisms"] for tag in candidate})
    for region in (*REGIONS,"all"):
        group=[r for r in rows if region=="all" or r["region"]==region]
        for tag in tags:
            qualified=[]
            effects=[]
            for r in group:
                names=[i for i,item in enumerate(r["mechanisms"]) if tag in item]
                if names:
                    loss=np.asarray(r["loss"])[:,2].mean(0)
                    effects.append(float(loss[3]-loss[names].mean()))
                    qualified.append(r)
            mechanism_groups[f"{region}/{tag}"]=estimate(effects,qualified)
    split={}
    for name,i in enumerate(CONDITIONS):
        loss=np.asarray([r["loss"] for r in rows])[:,:,name,:]
        diff=loss[:,:,np.array([0,0,0,1,1,2])]-loss[:,:,np.array([1,2,3,2,3,3])]
        signs=np.sign(diff)
        comparable=(signs!=0).all(1)
        split[i]=dict(non_ties=int(comparable.sum()),agree=float((signs[:,0]==signs[:,1])[comparable].mean()),
                      rms_half_difference=float(np.sqrt(np.mean((diff[:,0]-diff[:,1])**2))))
    return dict(groups=groups,cost=costs,mechanisms=mechanism_groups,
                regional_contrasts=contrasts,cards=card_rows(rows),split_noise=split)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.parse_args()
    start=perf_counter()
    torch.set_num_threads(1)
    seal_ref=RANK0/"models-v1/result.json"
    seal=read(seal_ref)
    train,train_ref=read_panel("train",seal)
    confirm,confirm_ref=read_panel("confirm",seal)
    assert len(train)==1022 and len(confirm)==63
    assert set(r["seed"] for r in train).isdisjoint(r["seed"] for r in confirm)
    path=output()/"labeled-regions.json.gz"
    save(path,dict(train=train,confirm=confirm))
    train_diagnostics=describe(train)
    confirm_diagnostics=describe(confirm)
    save(output()/"result.json",dict(seal=pin(seal_ref),train_ref=train_ref,confirm_ref=confirm_ref,
         inventory=pin(path),train=train_diagnostics,confirm=confirm_diagnostics,bootstrap=BOOT,
         seconds=perf_counter()-start))
    for name,result in (("train",train_diagnostics),("confirm",confirm_diagnostics)):
        print(name,{r:(result["groups"][r]["menus"],result["groups"][r]["ancestors"]) for r in REGIONS},flush=True)


if __name__=="__main__":
    main()
