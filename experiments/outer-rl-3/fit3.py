"""Orthogonalized linear menu regression with grouped out-of-fold diagnostics."""
from night import *
import gzip,orjson
import numpy as np
from collections import Counter,defaultdict
from effects import candidates,nuisance,KINDS
from harvest import history_names
from time import perf_counter

OUTPUT=["act1","reach2","victory","progress","boss1hp","boss2hp"]
TARGETS={"win":[0,0,1,0,0,0],"long":[.1,.15,.55,.2,0,0],"path":[.16,.12,.32,.25,.055,.095],
         "survive":[.2,.18,.12,.30,.08,.12]}
FOLDS=5

def paths(names):
    return [(name,read(JOB/f"samples/{name}.json.meta")["pin"]) for name in names]

def examples(sources):
    for name,ref in sources:
        for seed,y,menus in orjson.loads(gzip.decompress(open_pin(ref).read_bytes())):
            z=y[:6]
            z[3]*=.25
            for kind,ctx,items,i,b,p,t in menus:
                yield name,seed,kind,ctx,items,i,b,p,z

def vectors(rows,kind,xnames,unames):
    n=len(rows)
    offsets=np.cumsum([0]+[len(row[1]) for row in rows])
    X=np.zeros((offsets[-1],len(xnames)),dtype=np.float64)
    U=np.zeros((n,len(unames)),dtype=np.float64)
    for i,(u,opts,*_) in enumerate(rows):
        for k,v in u.items():
            U[i,unames[k]]=v
        for j,x in enumerate(opts,offsets[i]):
            for k,v in x.items():
                X[j,xnames[k]]=v
    prob=np.array([p for row in rows for p in row[4]])
    A=offsets[:-1]+np.array([r[2] for r in rows])
    B=offsets[:-1]+np.array([r[3] for r in rows])
    Y=np.array([r[5] for r in rows])
    mu=np.add.reduceat(X*prob[:,None],offsets[:-1],axis=0)
    mat=np.column_stack((X[A]-mu,U,Y))
    return mat,(X,mu,offsets,prob,A,B,Y)

def design(sources):
    xnames={k:{} for k in KINDS}
    unames={k:{} for k in KINDS}
    for name,seed,kind,ctx,items,i,b,p,y in examples(sources):
        xs=xnames[kind]
        us=unames[kind]
        for x in candidates(ctx,items,kind):
            for k in x:
                xs.setdefault(k,len(xs))
        for k in nuisance(ctx,items,kind):
            us.setdefault(k,len(us))
        us.setdefault("cohort/"+name,len(us))
    return xnames,unames

def batches(sources,xnames,unames):
    batch=defaultdict(list)
    for name,seed,kind,ctx,items,i,b,p,y in examples(sources):
        u=nuisance(ctx,items,kind)
        u["cohort/"+name]=1.
        opts=list(candidates(ctx,items,kind))
        subset=batch[kind,seed%FOLDS]
        subset.append((u,opts,i,b,p,y,seed))
        if len(subset)==512:
            yield kind,seed%FOLDS,subset
            subset.clear()
    for (kind,fold),subset in batch.items():
        if subset:
            yield kind,fold,subset

def moments(sources,xnames,unames):
    stats={}
    count=Counter()
    for kind,fold,rows in batches(sources,xnames,unames):
        a,_=vectors(rows,kind,xnames[kind],unames[kind])
        d=a.shape[1]
        if kind not in stats:
            stats[kind]=np.zeros((FOLDS,d,d))
        stats[kind][fold]+=a.T@a
        count[kind]+=len(rows)
    return stats,count

def regress(stat,xnames,lam):
    r=stat[:-6,:-6].copy()
    r[np.diag_indices_from(r)]+=np.where(np.arange(len(r))<len(xnames),lam,45.)
    beta=np.linalg.solve(r,stat[:-6,-6:])
    assert np.isfinite(beta).all()
    return beta

def export(stats,xnames,lam):
    result={}
    for kind,matrix in stats.items():
        beta=regress(matrix.sum(0),xnames[kind],lam)
        result[kind]={k:beta[i].tolist() for k,i in xnames[kind].items()}
    return result

def test(sources,stats,xnames,unames,lam):
    # Target: one switch, all later decisions follow the logging strategy.
    params={}
    effects=defaultdict(lambda:defaultdict(lambda:np.zeros(8)))
    for kind,fold,rows in batches(sources,xnames,unames):
        if (kind,fold) not in params:
            params[kind,fold]=regress(stats[kind].sum(0)-stats[kind][fold],xnames[kind],lam)
        beta=params[kind,fold]
        data,(X,mu,off,p,A,B,Y)=vectors(rows,kind,xnames[kind],unames[kind])
        residual=Y-data[:,:-6]@beta
        pred=X@beta[:len(xnames[kind])]
        for label,objective in TARGETS.items():
            v=pred@objective
            for j,r in enumerate(rows):
                a,b=A[j],B[j]
                best=off[j]+np.argmax(v[off[j]:off[j+1]])
                for margin in (0,.025,.05):
                    tally=effects[kind+"/"+label+"/"+str(margin)][r[6]]
                    tally[0]+=1
                    if v[best]-v[b]<=margin:
                        continue
                    tally[1]+=1
                    correction=((1. if best==a else 0.)-(1. if b==a else 0.))/p[a]
                    tally[2:]+=pred[best]-pred[b]+correction*residual[j]
    reports={}
    for label,d in effects.items():
        a=np.array(list(d.values()))
        totals=a.sum(0)
        delta=totals[2:]/totals[0]
        noise=((a[:,2:]-delta*a[:,0,None])**2).sum(0)**.5/totals[0]
        reports[label]=dict(ancestors=len(d),n=int(totals[0]),changes=int(totals[1]),
                            gain_per_menu=delta.tolist(),cluster_se=noise.tolist())
    return reports

def fit(tag,names,diagnose):
    active()
    dest=JOB/f"learn/{tag}.json"
    if dest.exists():
        assert read(dest)["panels"]==names
        return
    start=perf_counter()
    sources=paths(names)
    xs,us=design(sources)
    print(tag,{k:len(v) for k,v in xs.items()},"design",round(perf_counter()-start),flush=True)
    stats,count=moments(sources,xs,us)
    print(tag,count,"moments",round(perf_counter()-start),flush=True)
    weights={str(lam):export(stats,xs,lam) for lam in (60,240,960)}
    results=test(sources,stats,xs,us,240) if diagnose else {}
    save(dest,dict(panels=names,pins=sources,counts=count,fields=OUTPUT,objectives=TARGETS,
            weights=weights,oof=results,wall=perf_counter()-start))
    print(tag,"done",round(perf_counter()-start),flush=True)

if __name__=="__main__":
    from time import sleep
    names=history_names()
    for key in ("train","all"):
        blocks=[n for n in names if key=="all" or n.startswith("train-")]
        while not all((JOB/f"samples/{n}.json.meta").exists() for n in blocks):
            active()
            sleep(45)
        fit(key,blocks,key=="all")
