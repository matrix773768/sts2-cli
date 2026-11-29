"""Calibration and proper scores on individual reached C states."""
import numpy as np
from data import E,read,save
from collections import defaultdict

def main():
    a=read(E/"v2-c.gz");centers=np.array(a["centers"]);rows=a["rows"]
    p=np.array([r["p"] for r in rows]);dead=np.array([r["dead"] for r in rows])
    delta=np.array([r["c"]["hp"]-r["end"] for r in rows])
    pd=p[:,0].clip(1e-15,1-1e-15)
    sp=pd+p[:,1:][:,centers>=20].sum(1)
    # Integrate CDF squared error on the unequally spaced historical support,
    # using historical nearest-center targets for both NLL and ordinal scores.
    cdf=(p[:,1:]/p[:,1:].sum(1,keepdims=True)).cumsum(1)
    labels=np.array([r["label"] for r in rows]);real=np.arange(len(centers))>=labels[:,None]-1
    crps=(((cdf-real)**2)[:,:-1]*np.diff(centers)).sum(1)
    s=dict(nll=-np.log(p[np.arange(len(p)),labels].clip(1e-30)),brier=(pd-dead)**2,
           death_logloss=-np.where(dead,np.log(pd),np.log1p(-pd)),
           severe_brier=(sp-(dead|(delta>=20)))**2,survival_crps=np.where(dead,np.nan,crps))
    family=np.array([int(r["family"])%4 for r in rows]);rng=np.random.default_rng(729)
    stats=defaultdict(list)
    for _ in range(1000):
        ix=np.concatenate([np.flatnonzero(family==k) for k in rng.integers(4,size=4)])
        for k,v in s.items():stats[k].append(np.nanmean(v[ix]))
    bins=[]
    for k in range(10):
        ix=(pd*10).astype(int)==k
        if ix.any():bins.append(dict(bin=k,n=int(ix.sum()),observed=dead[ix].mean(),predicted=pd[ix].mean()))
    save("v2-c-metrics.json",dict(means={k:float(np.nanmean(v)) for k,v in s.items()},
         four_family_percentiles={k:np.quantile(v,[.025,.975]).tolist() for k,v in stats.items()},calibration=bins))
if __name__=="__main__":main()
