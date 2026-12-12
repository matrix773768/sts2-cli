"""How much of the per-card effect and the ranking reversal survives resampling?"""
from profile_metrics import DEST,open_pin,read,save,pin,measures,order,summary,interval
from collections import defaultdict
import numpy as np


def metrics(rows,profile,heldout):
    cells=defaultdict(list)
    flips=[]
    for i,r in enumerate(rows):
        y,f=measures(r)
        p=profile[i,:,:y.shape[1]]
        for tier in ("N","E","Boss","All"):
            use=np.array([tier in (v["tier"],"All") for v in r["cells"].values()])
            use &= np.isfinite(f).all((0,1))
            if not use.any():
                continue
            d=y[3,use]-y[:3,use]
            q=p[3,use]-p[:3,use]
            a=f[0,3,use]-f[0,:3][:,use]
            b=f[1,3,use]-f[1,:3][:,use]
            cells[tier].append(np.stack([d,q,a,b],-1).reshape(-1,4))
        if not heldout:
            continue
        # Reliability without conditioning the headline result on agreeing folds.
        u,v=np.triu_indices(y.shape[-1],1)
        g=f[:,:,u]-f[:,:,v]
        use=np.isfinite(g).all(0)&(g[0]!=0)&(g[1]!=0)
        flips.append([np.mean(order(*g)[use]),np.mean((abs(g[0]-g[1]))[use])])
    results={}
    for tier,items in cells.items():
        d,q,a,b=np.concatenate(items,axis=0).T
        use=(a!=0)&(b!=0)
        results[tier]=dict(n=len(d),nonzero=int((d!=0).sum()),both_nonzero=int(use.sum()),
            sign=summary(order(d,q)[d!=0]),large=summary(order(d,q)[abs(d)>=5]),
            small=summary(order(d,q)[(abs(d)<5)&(d!=0)]),
            fold_sign=summary(order(a,b)[use]),all_fold=summary(order(a,b)),
            fold_corr=float(np.corrcoef(a,b)[0,1]),corr=float(np.corrcoef(d,q)[0,1]),
            mae=float(abs(d-q).mean()),zero_mae=float(abs(d).mean()),bias=float((q-d).mean()))
    if heldout:
        results["order_reliability"]=interval(flips)
    return results


def main():
    rows=read(open_pin(read(DEST/"coverage.json")["cells"]))
    scores=np.load(open_pin(read(DEST/"inference.json")["scores"]))
    result={}
    for role in ("train","dev","confirm"):
        result[role]={arm:metrics(rows[role],scores[arm+"_"+role],role=="confirm") for arm in ("ABS","DIFF","RANK")}
    save(DEST/"delta.json",result)
    print(result["confirm"]["ABS"]["All"])


if __name__=="__main__":
    main()
