"""Matched portfolio ceilings, marginal diversity, and world-held-out routing."""
from collections import Counter
from itertools import combinations
from time import perf_counter

import numpy as np

from portfolio_paths import OUT, RAW, digest, pin, read, save
from analysis_search import cluster_interval

VALID={"victory","death"}
STAGES=("Hard","Natural","HardScreen","NaturalScreen")


class Panel:
    def __init__(self,name,root,canonical):
        self.name=name
        self.panel="Hard" if name.startswith("Hard") else "Natural"
        self.order=root["panels"][name]
        self.entries=[root["entries"][k] for k in self.order]
        self.base=np.array([r["entry"] for r in self.entries],dtype=float)
        self.world=np.array([r["job"]["seed"] for r in self.entries])
        self.rooms=np.array([r["job"]["room"] if r["job"]["room"] in ("Elite","Boss") else "Ordinary" for r in self.entries])
        self.enc=np.array([r["job"]["enc"] for r in self.entries])
        self.complete={}
        self.partial={}
        self.canonical=canonical
        self.hp={}
        self.win={}
        self.pot={}
        self.actions={}
        for model,val in canonical.items():
            raw=val["performance"].get(self.panel,{})
            pairs=val["expected"].get(self.panel,{})
            states=Counter(raw.get(key,{}).get("status","asset_missing" if key in pairs else "not_evaluated") for key in self.order)
            if len(self.order)!=states["victory"]+states["death"]:
                self.partial[model]=dict(states)
                continue
            self.complete[model]=dict(states)
            self.hp[model]=np.array([raw[k]["hp"] for k in self.order])
            self.win[model]=np.array([raw[k]["win"] for k in self.order])
            self.pot[model]=np.array([raw[k]["potions"] for k in self.order])
            self.actions[model]=np.array([raw[k]["tape"] for k in self.order])
        assert "J-B" in self.complete
        self.weights=np.full(len(self.order),1/len(self.order))
        if self.panel=="Hard":
            for room in ("Elite","Boss"):
                flag=self.rooms==room
                self.weights[flag]=0.5/flag.sum()

    def metric(self,hp,win,potions,mask=None,ci=False):
        sel=np.ones_like(self.world,dtype=bool) if mask is None else mask
        d=hp-self.hp["J-B"]
        baseline=self.win["J-B"]
        w=self.weights[sel]/self.weights[sel].sum()
        avg=lambda x: float(np.dot(w,x[sel]))
        out=dict(n=int(sel.sum()),worlds=int(len(np.unique(self.world[sel]))),loss=avg(self.base-hp),gain=avg(d),
                 pos=avg(d.clip(0)),neg=avg((-d).clip(0)),better=avg(d>0),worse=avg(d<0),ties=avg(d==0),
                 thresholds={str(x):[avg(d>=x),avg(d<=-x)] for x in (1,4,8,16)},
                 wins=int(win[sel].sum()),deaths=int((~win[sel]).sum()),potions=avg(potions),
                 rescue=int((~baseline[sel]&win[sel]).sum()),added=int((baseline[sel]&~win[sel]).sum()))
        if ci:
            pairs=[dict(seed=int(seed),room=room if self.panel=="Hard" else "all",gain=float(value))
                   for seed,room,value in zip(self.world[sel],self.rooms[sel],d[sel],strict=True)]
            _,interval=cluster_interval(pairs,reps=1800)
            out["ci95"]=interval
        return out

    def oracle(self,models,ci=False):
        m=np.array([self.hp[k] for k in models])
        i=m.argmax(0)
        pot=np.array([self.pot[k] for k in models])[i,np.arange(len(i))]
        win=np.any([self.win[k] for k in models],axis=0)
        fit=self.metric(m.max(0),win,pot,ci=ci)
        fit["source_wins"]=dict(Counter(models[j] for j in i))
        return fit

    def split_stats(self,models):
        result={}
        for k in models:
            yes={}
            for zone in tuple(sorted(set(self.rooms)))+tuple(sorted(set(self.enc))):
                m=(self.rooms==zone) | (self.enc==zone)
                yes[zone]=self.metric(self.hp[k],self.win[k],self.pot[k],m,ci=True)
            # Public entry context, with ranges frozen before seeing outcomes.
            lengths=np.array([len(q["deck"]) for q in self.entries])
            for field,mask in (("HP≤35",self.base<=35),("35<HP≤65",(self.base>35)&(self.base<=65)),
                 ("HP>65",self.base>65),("deck≤12",lengths<=12),("13–18 cards",(lengths>=13)&(lengths<=18)),
                 ("deck≥19",lengths>=19)):
                if mask.any():
                    yes[field]=self.metric(self.hp[k],self.win[k],self.pot[k],mask,ci=True)
            result[k]=yes
        return result

    def model(self,name,ci=True):
        out=self.metric(self.hp[name],self.win[name],self.pot[name],ci=ci)
        out["tape_change"]=float(np.dot(self.weights,self.actions[name]!=self.actions["J-B"]))
        return out


def overlap(a,b):
    count=np.count_nonzero(a&b)
    union=np.count_nonzero(a|b)
    return [int(count),int(union),float(count/union) if union else None]


def pairwise(panel,models):
    overall=[]
    for a,b in combinations(models,2):
        da=panel.hp[a]-panel.hp["J-B"]
        db=panel.hp[b]-panel.hp["J-B"]
        base=panel.win["J-B"]
        corr=float(np.corrcoef(da,db)[0,1]) if da.std() and db.std() else None
        overall.append(dict(a=a,b=b,surplus_correlation=corr,rescues=overlap(~base&panel.win[a],~base&panel.win[b]),
                            positive=overlap(da>0,db>0),changed_tapes=int((panel.actions[a]!=panel.actions[b]).sum()),
                            equal_HP=int((panel.hp[a]==panel.hp[b]).sum()),
                            equal_HP_different_tape=int(((panel.hp[a]==panel.hp[b])&(panel.actions[a]!=panel.actions[b])).sum())))
    return overall


def property_rank(pan,models,picked):
    present=np.max([pan.hp[k] for k in picked],axis=0)
    win_before=np.any([pan.win[k] for k in picked],axis=0)
    def order(k):
        extra=np.maximum(pan.hp[k]-present,0)
        rescues=int((~win_before&pan.win[k]).sum())
        return (-float(np.dot(pan.weights,extra)),-rescues,k)
    return min(models,key=order)


def curve(pan,models,stats):
    caps=sorted({n for n in (1,2,3,5,8,12,len(models)) if n<=len(models)})
    sorted_fixed=["J-B"]+sorted((x for x in models if x!="J-B"),key=lambda k:(-stats[k]["gain"],k))
    greed=["J-B"]
    rest=set(models)-set(greed)
    while rest:
        choice=property_rank(pan,rest,greed)
        greed.append(choice)
        rest.remove(choice)
    random=np.random.default_rng(1515)
    raw=np.array([pan.hp[k] for k in models])
    random_gain=lambda ix: float(np.dot(pan.weights,raw[ix].max(axis=0)-pan.hp["J-B"]))
    baseline=models.index("J-B")
    remaining=[i for i in range(len(models)) if i!=baseline]
    data=[]
    for n in caps:
        values=[random_gain([baseline,*random.choice(remaining,n-1,replace=False)]) for _ in range(160)]
        data.append(dict(K=n,by_global_rank=pan.oracle(sorted_fixed[:n]),
                         diversity=pan.oracle(greed[:n]),random_mean=float(np.mean(values)),
                         random_p5_p95=np.quantile(values,[.05,.95]).tolist()))
    return dict(global_rank=sorted_fixed,diversity=greed,curve=data)


def eligible(pan,k,mask):
    r=pan.metric(pan.hp[k],pan.win[k],pan.pot[k],mask)
    ordinary=mask&(pan.rooms=="Ordinary")
    stable=(not pan.canonical[k]["known_termination"] and r["gain"]>=-.5 and
            r["added"]-r["rescue"]<=r["n"]*.01)
    if ordinary.sum()>=24:
        stable=stable and pan.metric(pan.hp[k],pan.win[k],pan.pot[k],ordinary)["gain"]>=-.25
    return stable


def routes(pan,models,full_gate):
    folds=np.array([int(digest(["portfolio-route-v1",int(seed)])[:8],16)%4 for seed in pan.world])
    result={}
    for label,groups in (("global",np.full(len(folds),"*")),("room",pan.rooms),("encounter",pan.enc)):
        chosen=np.full(len(folds),"J-B",dtype=object)
        maps=[]
        for fold in range(4):
            train=folds!=fold
            fold_models=[k for k in models if eligible(pan,k,train)]
            rules={}
            for key in sorted(set(groups)):
                available=train&(groups==key)
                n=int(available.sum())
                worlds=int(len(np.unique(pan.world[available])))
                pick="J-B"
                if n>=24 and worlds>=16:
                    pick=min(fold_models,key=lambda k:(-float(np.dot(pan.weights[available],pan.hp[k][available])),
                                                       k!="J-B",k))
                test=(~train)&(groups==key)
                chosen[test]=pick
                gain=pan.hp[pick]-pan.hp["J-B"]
                rules[key]=dict(pick=pick,train_n=n,train_worlds=worlds,test_n=int(test.sum()),
                    train_gain=float(np.average(gain[available],weights=pan.weights[available])) if n else None,
                    test_gain=float(np.average(gain[test],weights=pan.weights[test])) if test.any() else None)
            maps.append(dict(fold=fold,eligible=fold_models,rules=rules))
        h=np.array([pan.hp[k][i] for i,k in enumerate(chosen)])
        w=np.array([pan.win[k][i] for i,k in enumerate(chosen)])
        p=np.array([pan.pot[k][i] for i,k in enumerate(chosen)])
        out=pan.metric(h,w,p,ci=True)
        out["by_group"]={k:pan.metric(h,w,p,groups==k,ci=True) for k in sorted(set(groups))}
        same={}
        all_fold_pick=np.full(len(folds),"J-B",dtype=object)
        for key in sorted(set(groups)):
            mask=groups==key
            support=int(mask.sum())>=24 and len(np.unique(pan.world[mask]))>=16
            best=min(full_gate,key=lambda k:(-float(np.dot(pan.weights[mask],pan.hp[k][mask])),
                                             k!="J-B",k)) if support else "J-B"
            all_fold_pick[mask]=best
            same[key]=best
        h=np.array([pan.hp[k][i] for i,k in enumerate(all_fold_pick)])
        w=np.array([pan.win[k][i] for i,k in enumerate(all_fold_pick)])
        p=np.array([pan.pot[k][i] for i,k in enumerate(all_fold_pick)])
        result[label]=dict(cv=out,mappings=maps,in_sample=pan.metric(h,w,p,ci=True),in_sample_map=same,
                           fold_membership={key:int(folds[i]) for i,key in enumerate(pan.order)})
    return result


def study(pan):
    model={k:pan.model(k) for k in pan.complete}
    c_only=[n for n in pan.complete if pan.canonical[n]["compatible"] and pan.canonical[n]["restorable"]]
    external=[n for n in pan.complete if pan.canonical[n]["restorable"]]
    main=[k for k in c_only if eligible(pan,k,np.ones_like(pan.world,dtype=bool))]
    c_only=["J-B",*sorted(set(c_only)-{"J-B"})]
    main=["J-B",*sorted(set(main)-{"J-B"})]
    external=["J-B",*sorted(set(external)-{"J-B"})]
    library=dict(main=main,compatible_expanded=c_only,system_expanded=external)
    ceilings={k:pan.oracle(v,ci=True) for k,v in library.items()}
    winners=pan.split_stats(external)
    best=min(c_only,key=lambda k:(-model[k]["gain"],k!="J-B",k))
    untreated={}
    rescued={}
    losses_extra={}
    for i,pid in enumerate(pan.order):
        if not pan.win["J-B"][i]:
            row={k:dict(hp=int(pan.hp[k][i]),win=bool(pan.win[k][i]),potions=int(pan.pot[k][i])) for k in external}
            obj=dict(success=[k for k in external if row[k]["win"]],strategies=row,entry=pan.entries[i])
            (rescued if obj["success"] else untreated)[pid]=obj
        else:
            extra=[k for k in external if not pan.win[k][i]]
            if extra:
                losses_extra[pid]=extra
    chosen=curve(pan,main,model)
    safe_five=chosen["diversity"][:5]
    return dict(n=len(pan.order),worlds=int(len(set(pan.world))),complete=pan.complete,partial=pan.partial,
                coverage=Counter(pan.enc),model=model,library=library,ceilings=ceilings,best_global=best,
                encounter=winners,curves={key:curve(pan,val,model) for key,val in library.items()},
                safe_five=safe_five,five=pan.oracle(safe_five,True),
                unresolved_count=len(untreated),rescued_count=len(rescued),death_risk_rows=len(losses_extra),
                routing=routes(pan,c_only,main)),dict(untreated=untreated,rescued=rescued,
                losses_extra=losses_extra,pairs=pairwise(pan,external))


def main():
    started=perf_counter()
    catalog=read(OUT/"catalog.json")
    from portfolio_paths import checked
    path,_=checked(catalog["matrix"])
    data=read(path)
    canonical={k:p for k,p in data["policies"].items() if k==p["canonical"]}
    result={}
    for name in STAGES:
        pan=Panel(name,data,canonical)
        piece,detail=study(pan)
        asset=RAW/f"{name}-complementarity.json.gz"
        save(asset,detail)
        result[name]=dict(piece,detail=pin(asset))
        save(OUT/"analysis.json",dict(panels=result,elapsed=perf_counter()-started))
        print(name,piece["n"],"models",len(piece["complete"]),"main",len(piece["library"]["main"]),
              "Hard loss gain",piece["ceilings"]["compatible_expanded"]["gain"],flush=True)
    shortlist=result["Hard"]["safe_five"]
    same_five={}
    for name in STAGES:
        pan=Panel(name,data,canonical)
        if all(k in pan.complete for k in shortlist):
            same_five[name]=pan.oracle(shortlist,ci=True)
    save(OUT/"analysis.json",dict(panels=result,elapsed=perf_counter()-started,
                                 candidate_shortlist=shortlist,fixed_shortlist=same_five))


if __name__=="__main__":
    main()
