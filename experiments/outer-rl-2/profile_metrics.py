"""Held-ancestor enemy comparisons and cross-condition targeted growth."""
from collections import defaultdict,Counter
from itertools import combinations
from time import perf_counter
import numpy as np
from profile_pack import DEST,read,save,open_pin,pin

MODELS=("Enemy","Stage","ADD","Ridge","ABS","DIFF","RANK")
FIELDS=("target","others","overall","worst","boss")


def summary(x):
    x=np.asarray(x)
    return dict(n=int(x.size),mean=float(x.mean()) if x.size else None)


def interval(x):
    x=np.asarray(x,dtype=float)
    rng=np.random.default_rng(39861)
    return dict(n=len(x),mean=x.mean(0).tolist(),
        ci95=np.percentile(x[rng.integers(len(x),size=(3000,len(x)))].mean(1),[2.5,97.5],axis=0).tolist())


def refs(rows):
    means=defaultdict(list)
    for r in rows:
        for e,c in r["cells"].items():
            value=np.mean(c["loss"])
            means[e].append(value)
            means[e,r["menu"]["act"],r["menu"]["coverage"]["stage"]].append(value)
    return {k:float(np.mean(v)) for k,v in means.items()}


def additive(cells,pred):
    # Closed-form check against slow SGD learning of individual enemy offsets.
    vocab=sorted({e for r in cells["train"] for e in r["cells"]})
    cards=sorted({k for r in cells["train"] for k in r["menu"]["permanent_cards"]})
    def matrix(rows):
        result=[]
        for r in rows:
            m=r["menu"]
            for offer in m["cards"]:
                deck=Counter(m["permanent_cards"])
                if offer:
                    deck[offer["kind"]]+=1
                x=[1,m["floor"]/10,m["act"],m["max_hp"]/50,*[deck[k] for k in cards]]
                for e in r["cells"]:
                    result.append(x+[e==t for t in vocab])
        return np.array(result)
    x=matrix(cells["train"])
    y=np.concatenate([measures(r)[0].flatten() for r in cells["train"]])
    coeff=np.linalg.solve(x.T@x+5*np.eye(x.shape[1]),x.T@y)
    for role,rows in cells.items():
        values=(x if role=="train" else matrix(rows))@coeff
        out=np.zeros_like(pred["ABS_"+role],dtype=float)
        pos=0
        for i,r in enumerate(rows):
            n=len(r["cells"])
            out[i,:,:n]=values[pos:pos+4*n].reshape(4,n)
            pos+=4*n
        pred["Ridge_"+role]=out


def measures(r):
    y,folds=[],[]
    for c in r["cells"].values():
        x=np.array(c["loss"])
        y.append(x.mean(0))
        folds.append([x[np.array(c["folds"])==f].mean(0) if f in c["folds"] else np.full(4,np.nan) for f in [0,1]])
    return np.array(y).T,np.array(folds).transpose(1,2,0)


def scores(name,i,r,prior,pred):
    enemy=np.array([prior[e] for e in r["cells"]])
    m=r["menu"]
    controls=np.array([prior.get((e,m["act"],m["coverage"]["stage"]),prior[e]) for e in r["cells"]])
    return dict(Enemy=np.tile(enemy,(4,1)),Stage=np.tile(controls,(4,1)),
                **{key:pred[key+"_"+name][i,:,:len(enemy)] for key in MODELS[2:]})


def order(y,p):
    return (1+np.sign(y)*np.sign(p))*.5


def assess(name,rows,prior,pred):
    dst={k:defaultdict(list) for k in MODELS}
    paired=[]
    repeated=defaultdict(list)
    reliability=defaultdict(list)
    ties=0
    for i,r in enumerate(rows):
        y,fold=measures(r)
        menus=scores(name,i,r,prior,pred)
        stage=menus["Stage"]
        enemies=list(r["cells"])
        a,b=np.triu_indices(len(enemies),1)
        tiers=np.array([c["tier"] for c in r["cells"].values()])
        gap=y[:,a]-y[:,b]
        excess=gap-(stage[:,a]-stage[:,b])
        same=tiers[a]==tiers[b]
        dif=fold[:,:,a]-fold[:,:,b]
        valid=np.isfinite(dif).all(0)
        both=valid&(dif[0]!=0)&(dif[1]!=0)
        reliability["both"].extend(order(*dif)[both])
        reliability["including_ties"].extend(order(*dif)[valid])
        reliability["within"].extend(order(*dif)[both&same])
        reliability["cell_abs"].extend(np.abs(fold[0]-fold[1])[np.isfinite(fold[0]+fold[1])])
        ties+=int((gap==0).sum())
        metrics=[]
        for model,p in menus.items():
            v=dst[model]
            err=p-y
            pg=p[:,a]-p[:,b]
            acc=order(gap,pg)
            use=gap!=0
            v["absolute"].extend(abs(err).flatten())
            v["squared"].extend((err**2).flatten())
            v["difference"].extend(abs(pg-gap).flatten())
            v["pair"].extend(acc[use])
            v["within"].extend(acc[use&same])
            v["excess"].extend(order(excess,pg-(stage[:,a]-stage[:,b]))[excess!=0])
            v["excess_mae"].extend(abs(err-err.mean(1,keepdims=True)).flatten())
            v["both_folds"].extend(acc[use&valid])
            for lo,hi in [(0,5),(5,15),(15,1e6)]:
                mask=use&(abs(gap)>lo)&(abs(gap)<=hi)
                v["gap_"+str(lo)].extend(acc[mask])
            for tag in ["act"+str(r["menu"]["act"]),"def"+str(int(bool(r["menu"]["defense"]))),
                        "size"+("big" if len(r["menu"]["permanent_cards"])>=20 else "small")]:
                v[tag].extend(acc[use])
            top=p.argsort(1)[:,-3:]
            kth=np.sort(y,axis=1)[:,-3]
            v["top3"].extend((np.take_along_axis(y,top,axis=1)>=kth[:,None]).mean(1))
            selected=np.take_along_axis(y,p.argmax(1)[:,None],axis=1)[:,0]
            v["top1"].extend(selected==y.max(1))
            v["regret"].extend(y.max(1)-selected)
            metrics.append([abs(err).mean(),abs(pg-gap).mean(),acc[use].mean(),acc[use&same].mean()])
        if name=="confirm":
            paired.append(metrics)
            # Only unmodified (skip) builds; one per independent ancestor.
            for k,(u,w) in enumerate(zip(a,b)):
                if not gap[3,k]:
                    continue
                e,f=enemies[u],enemies[w]
                sign=1 if e<f else -1
                repeated[tuple(sorted((e,f)))].append([sign*gap[3,k],*[
                    sign*(p[3,u]-p[3,w]) for p in menus.values()]])
    out={k:{tag:summary(x) for tag,x in d.items()} for k,d in dst.items()}
    extra={}
    if name=="confirm":
        x=np.asarray(paired)
        base=x[:,MODELS.index("ABS")]
        extra["vs_abs"]={m:interval(x[:,i]-base) for i,m in enumerate(MODELS)}
        extra["paired_fields"]=["absolute","difference","pair","within"]
        flips=[]
        total=0
        for observations in repeated.values():
            for l,r in combinations(np.array(observations),2):
                total+=1
                if l[0]*r[0]<0:
                    gain=order(l[0]-r[0],np.round(l[1:]-r[1:],4))
                    flips.append([gain,(order(l[0],l[1:])+order(r[0],r[1:]))*.5,
                                  (l[0]*l[1:]>0)&(r[0]*r[1:]>0)])
        extra["flips"]=dict(eligible=total,opposite=len(flips),models=MODELS,fields=[
            "between_build_gap_direction","pair_accuracy","both_correct"],rates=np.mean(flips,axis=0).tolist())
    return dict(metrics=out,fold={k:summary(v) for k,v in reliability.items()},ties=ties,**extra)


def growth(rows,prior,pred):
    changes=Counter()
    realized=defaultdict(list)
    choices=[]
    for i,r in enumerate(rows):
        m=r["menu"]
        _,fold=measures(r)
        valid=np.isfinite(fold).all((0,1))
        boss=np.array([c["tier"]=="Boss" for c in r["cells"].values()])[valid]
        assert boss.sum()==1 and valid.sum()>=4
        fold=fold[:,:,valid]
        p=scores("confirm",i,r,prior,pred)["ABS"][:,valid]
        b=m["bxl"]
        def choose(loss):
            return b if loss[b]==loss.min() else int(loss.argmin())
        both=[]
        for f in (0,1):
            train,test=fold[f],fold[1-f]
            hard=np.argsort(p[3])[-3:]
            other=np.setdiff1d(np.arange(len(boss)),hard)
            options=dict(BXL=b,skip=3,overall=choose(p.mean(1)),target=choose(p[:,hard].mean(1)),
                         label_overall=choose(train.mean(1)),label_target=choose(train[:,hard].mean(1)))
            def risk(y):
                return np.array([y[hard].mean(),y[other].mean(),y.mean(),y.max(),y[boss].mean()])
            both.append({k:risk(test[b])-risk(test[v]) for k,v in options.items()})
            changes.update({k:int(v!=b) for k,v in options.items()})
            choices.append(dict(seed=m["seed"],fold=f,options=options,
                hard=np.array(list(r["cells"]))[valid][hard].tolist(),gain={k:x.tolist() for k,x in both[-1].items()}))
        for k in both[0]:
            realized[k].append((both[0][k]+both[1][k])/2)
    save(DEST/"growth-choices.json.gz",choices)
    comparisons={k:interval(x) for k,x in realized.items()}
    for l,r in [("target","overall"),("label_target","label_overall"),("target","skip"),("overall","skip")]:
        comparisons[l+"-"+r]=interval(np.array(realized[l])-np.array(realized[r]))
    return dict(fields=FIELDS,changed_over_128=changes,improvement=comparisons,choices=pin(DEST/"growth-choices.json.gz"))


def main():
    start=perf_counter()
    cells=read(open_pin(read(DEST/"coverage.json")["cells"]))
    prior=refs(cells["train"])
    with np.load(open_pin(read(DEST/"inference.json")["scores"])) as f:
        pred=dict(f)
    additive(cells,pred)
    results={k:assess(k,rows,prior,pred) for k,rows in cells.items()}
    results["growth"]=growth(cells["confirm"],prior,pred)
    results["wall"]=perf_counter()-start
    save(DEST/"metrics.json",results)
    print(results["confirm"]["fold"],results["confirm"]["flips"],flush=True)


if __name__=="__main__":
    main()
