"""Dev forecasts, within-menu observed contrasts and paired natural policy evaluation."""
import collections,itertools,math
import numpy as np
import pickle
import torch
from learning import CACHE, OUT, MODELS, Value, dev_panel, loss, predict_panel, save
from produce import DATA,assets,zipped,CONF
def metrics(y,p):
    y=np.asarray(y);p=np.asarray(p)
    if not len(y):return dict(n=0)
    bins=[];ece=0
    for i in range(10):
        keep=(p>=i/10)&((p<(i+1)/10) if i<9 else (p<=1))
        if keep.any():
            rate=float(y[keep].mean());pred=float(p[keep].mean());ece+=float(keep.mean())*abs(rate-pred)
            bins.append(dict(low=i/10,n=int(keep.sum()),observed=rate,predicted=pred))
    return dict(n=len(y),bce=float(loss(y,p).mean()),brier=float(((y-p)**2).mean()),observed=float(y.mean()),
                predicted=float(p.mean()),ece=ece,bins=bins)
def differences(values):
    x=np.array(values,dtype=float)
    if not len(x):return dict(n=0)
    mean=float(x.mean());se=float(x.std(ddof=1)/math.sqrt(len(x))) if len(x)>1 else 0
    return dict(n=len(x),mean=mean,ci95=[mean-1.96*se,mean+1.96*se],
                gains=int((x>0).sum()),losses=int((x<0).sum()))
def offline():
    dev=[]
    for p in sorted(CACHE.glob("*.pkl")):
        with p.open("rb") as f:dev.extend(x for x in pickle.load(f) if x[1]=="dev")
    panel=dev_panel(dev);ns,labels,cs,groups=panel;out={}
    for arm in "BC":
        model=Value();model.load_state_dict(torch.load(MODELS/(arm+"-best.pt"),map_location="cpu",weights_only=False)["model"])
        pn,pc,bn,bc=predict_panel(model,panel,"cpu")
        by=collections.defaultdict(list);bycf=collections.defaultdict(list);records=[];pairloss=[];ranks=[];micro=[];wins=[];basewin=[];pairdiff=[]
        for i,(w,boss,f,h,y) in enumerate(labels):
            for k in ["all","boss/"+boss,"floor/"+("0-5" if f<5.5 else "6-10" if f<10.5 else "11+"),"hp/"+("low" if h<.4 else "mid" if h<.75 else "high")]:by[k].append((y,pn[i]))
        for w,b,i,ys,base,site in groups:
            ps=pc[i:i+len(ys)];top=int(np.argmax(ps));scores=[];errors=[];deltas=[]
            for a,y in enumerate(ys):
                if y is not None:bycf["all"].append((y,ps[a]))
            for a,k in itertools.combinations(range(len(ys)),2):
                if ys[a] is None or ys[k] is None:continue
                obs=ys[a]-ys[k];pred=float(ps[a]-ps[k]);errors.append((obs-pred)**2)
                deltas.append([a,k,obs,pred])
                if obs:scores.append(1. if pred*obs>0 else .5 if pred==0 else 0.)
            if errors:pairloss.append(np.mean(errors))
            if scores:ranks.append(np.mean(scores));micro+=scores
            wins.append(int(ys[top]==1));basewin.append(int(ys[base]==1))
            pairdiff.append(wins[-1]-basewin[-1]);records.append(dict(world=w,boss=b,step=site,y=ys,p=ps.tolist(),top=top,base=base,deltas=deltas))
        out[arm]=dict(natural={k:metrics(*zip(*v)) for k,v in by.items()},cf=metrics(*zip(*bycf["all"])),
            group_bce=bc,pair_rmse=float(np.sqrt(np.mean(pairloss))),discordant_pairs=len(micro),discordant_groups=len(ranks),
            pair_accuracy=float(np.mean(micro)),group_accuracy=float(np.mean(ranks)),top_clear=float(np.mean(wins)),
            baseline_clear=float(np.mean(basewin)),paired=differences(pairdiff))
        p=DATA/f"dev-predictions-{arm}.json.gz";save(p,dict(natural=[[*row,float(pred)] for row,pred in zip(labels,pn)],groups=records))
        out[arm]["predictions"]=assets.entry(p)
    save(OUT/"development-predictions.json",out)
def describe(a):
    a=np.asarray(a)
    return dict(mean=float(a.mean()),p10_p50_p90=np.quantile(a,[.1,.5,.9]).tolist())
def live(kind):
    shards=[];by=collections.defaultdict(dict)
    for p in sorted((DATA/kind).glob("*.gz")):
        raw=zipped(p);shards.append(assets.entry(p)|dict(seconds=raw["seconds"]))
        for r in raw["rows"]:
            w=r["world"]
            assert w not in by[r["arm"]] and r["fork"] is None
            by[r["arm"]][w]=r
    worlds=sorted(by["A"]);assert all(set(by[arm])==set(worlds) for arm in "ABC")
    if kind=="confirm":assert worlds==list(range(CONF,CONF+4096))
    arms={};paired={}
    for arm in "ABC":
        rows=list(by[arm].values());groups=collections.defaultdict(list);picks=[]
        for r in rows:
            groups[r["boss"]].append(r);picks.extend(r["picks"])
        def result(group):
            counts=collections.Counter(r["status"] for r in group);n=len(group)
            return dict(n=n,status=counts,rate=counts["Boss1Clear"]/n,not_reached=sum(not r["reached"] for r in group)/n)
        arms[arm]=result(rows)|dict(boss={k:result(v) for k,v in groups.items()},eligible=len(picks),
            changed=sum(x[1]!=x[2] for x in picks)/len(picks),skip=sum(x[3] for x in picks)/len(picks),
            unsupported=sum(x["unsupported"] for x in rows),resources={key:describe([r["end"][key] for r in rows]) for key in rows[0]["end"]},
            inference_ms_per_menu=sum(r["inference_ns"] for r in rows)/1e6/max(1,len(picks)))
        if all("all_card_picks" in r for r in rows):
            all_picks=[x for r in rows for x in r["all_card_picks"]]
            cards=collections.Counter()
            relics=collections.Counter();potions=collections.Counter()
            for r in rows:
                inv=r["terminal_inventory"]
                cards.update(name+("+"+str(level) if level else "") for name,level in inv["deck"])
                relics.update(k for k,counter in inv["relics"]);potions.update(inv["potions"])
            arms[arm].update(all_card_choices=len(all_picks),all_changed=sum(x[1]!=x[2] for x in all_picks)/len(all_picks),
                 all_skip=sum(x[3] for x in all_picks)/len(all_picks),coverage=len(picks)/len(all_picks),
                 terminal_card_copies=dict(cards),terminal_relics=dict(relics),terminal_potions=dict(potions),
                 terminal_hp=describe([0 if r["status"]=="Death" else r["end"]["hp"] for r in rows]),
                 per_world_inference_ms=describe([r["inference_ns"]/1e6 for r in rows]))
    for a,b in [("B","A"),("C","A"),("C","B")]:
        paired[a+"-"+b]=differences([int(by[a][w]["status"]=="Boss1Clear")-int(by[b][w]["status"]=="Boss1Clear") for w in worlds])
        per_boss={}
        for boss in arms[a]["boss"]:
            selected=[w for w in worlds if by[a][w]["boss"]==boss]
            assert all(by[b][w]["boss"]==boss for w in selected)
            per_boss[boss]=differences([int(by[a][w]["status"]=="Boss1Clear")-int(by[b][w]["status"]=="Boss1Clear") for w in selected])
        paired[a+"-"+b]["by_boss"]=per_boss
    save(OUT/(kind+".json"),dict(n=len(worlds),range=[min(worlds),max(worlds)],arms=arms,paired=paired,shards=shards))
if __name__=="__main__":
    import sys
    if "offline" in sys.argv:offline()
    for kind in ("devlive","confirm"):
        if kind in sys.argv:live(kind)
