"""Root-weighted scores, conditional reference uncertainty and paired family bootstrap."""
import sys
import time
from collections import Counter,defaultdict
import numpy as np
from fit import E, encode, Distribution, Point, SUPPORT, labels, torch, read, save

def group(root):
    s=root["spec"]
    return s["encounter"],s["hp"]//20

def empirical(train,tag,test):
    ix,y,_=labels(tag);counts=defaultdict(lambda:np.zeros(193));prior=np.ones(193)*.01
    for i,k in zip(ix.tolist(),y.tolist()):
        counts[group(train[i])][k]+=1;prior[k]+=1
    prior/=prior.sum()
    h=np.stack([counts[group(r)]+16*prior for r in test])
    return h/h.sum(1,keepdims=True)

def histograms(tag,n):
    ix,y,_=labels(tag)
    h=np.zeros((n,193),int);half=h.copy()
    seen=Counter()
    for i,k in zip(ix.tolist(),y.tolist()):
        h[i,k]+=1
        if seen[i]%2==0:half[i,k]+=1
        seen[i]+=1
    return h,half

def qtile(cdf,q):
    return SUPPORT[(cdf>=q).argmax(1)]

def score(p,h):
    valid=h.sum(1)>0
    obs=h/np.maximum(1,h.sum(1,keepdims=True))
    d=obs[:,0];pd=np.clip(p[:,0],1e-12,1-1e-12)
    s=obs[:,1:]/np.maximum(1e-300,1-d[:,None]);v=p[:,1:]/np.maximum(1e-300,p[:,1:].sum(1,keepdims=True))
    # Avoid extrapolating quantiles from a handful of survivors.
    cf=s.cumsum(1);pf=v.cumsum(1)
    se=d+obs[:,1:][:,SUPPORT>=20].sum(1);pv=pd+p[:,1:][:,SUPPORT>=20].sum(1)
    sv=h[:,1:].sum(1)>=10
    rows=dict(nll=-(np.log(p.clip(1e-30))*obs).sum(1),
              death_brier=(pd-d)**2+d*(1-d),death_logloss=-d*np.log(pd)-(1-d)*np.log1p(-pd),
              death_mae=abs(pd-d),severe_mae=abs(se-pv),tv=.5*abs(obs-p).sum(1))
    continuous=dict(w1=abs(cf-pf).sum(1),crps=((cf-pf)**2+cf*(1-cf)).sum(1),
                    mean_mae=abs((s-v)@SUPPORT),median_mae=abs(qtile(cf,.5)-qtile(pf,.5)),
                    q90_mae=abs(qtile(cf,.9)-qtile(pf,.9)),surv_severe_mae=abs(s[:,SUPPORT>=20].sum(1)-v[:,SUPPORT>=20].sum(1)))
    rows.update({k:np.where(sv,z,np.nan) for k,z in continuous.items()})
    return {k:np.where(valid,z,np.nan) for k,z in rows.items()}

def stats(rows,idx):
    def avg(x):
        x=x[idx];return float(np.nanmean(x)) if np.isfinite(x).any() else None
    return {k:avg(x) for k,x in rows.items()}

def partitions(roots,h):
    g=defaultdict(list)
    for i,r in enumerate(roots):
        s=r["spec"];risk=h[i,0]/max(1,h[i].sum())
        tier="boss" if s["encounter"].endswith("BOSS") else "elite" if s["encounter"].endswith("ELITE") else "normal"
        for k in [f"act{s['act']}",r["source"],r["theme"],s["encounter"],tier,
                  "risk-low" if risk<.2 else "risk-high" if risk>=.8 else "risk-mid"]:
            g[k].append(i)
    return g

def bootstrap(roots,rows):
    rng=np.random.default_rng(73142)
    groups=defaultdict(list)
    for i,r in enumerate(roots):groups[r["family"]].append(i)
    blocks=list(groups.values())
    samples=defaultdict(list)
    for _ in range(1000):
        ix=np.concatenate([blocks[j] for j in rng.integers(len(blocks),size=len(blocks))])
        for k,v in rows.items():
            vals=v[ix]
            if np.isfinite(vals).any():samples[k].append(np.nanmean(vals))
    return {k:np.quantile(v,[.025,.975]).tolist() for k,v in samples.items()}

def evaluate(split):
    roots=read(E/(split+"-roots.gz"));train=read(E/"train-roots.gz");features=encode(roots)
    h,half=histograms(split,len(roots))
    parts=partitions(roots,h);all_ix=np.arange(len(h));results={};pred={};raw={}
    prot=read(E/"freeze.json")
    d=h[:,0]/h.sum(1)
    for arm in ("broad","mixed","repeated"):
        with torch.no_grad():
            point=Point();point.load_state_dict(torch.load(E/(arm+"-11-point.pt"),weights_only=True))
            z=point(*features)
            pd=z[:,0].sigmoid().numpy();mu=z[:,1].numpy()*40
            surv=h[:,1:].sum(1)>=10
            results[arm+"-point"]=dict(death_brier=float(np.mean((pd-d)**2+d*(1-d))),
                mean_mae=float(abs(mu[surv]-(h[surv,1:]@SUPPORT)/h[surv,1:].sum(1)).mean()))
        versions={arm+"-group":empirical(train,arm,roots)}
        for key in [arm+"-"+str(s) for s in prot["fit_seeds"]]+[arm+"-11-cost"]:
            model=Distribution()
            model.load_state_dict(torch.load(E/(key+".pt"),weights_only=True))
            with torch.no_grad():versions[key]=model(*features).double().exp().numpy()
        for key,p in versions.items():
            assert np.allclose(p.sum(1),1,atol=1e-6)
            rows=score(p,h);raw[key]=rows;pred[key]=p.tolist()
            summary=stats(rows,all_ix)
            bins=[]
            for k in range(10):
                ix=np.flatnonzero(np.minimum(9,(p[:,0]*10).astype(int))==k)
                if len(ix):bins.append(dict(bin=k,n=len(ix),pred=p[ix,0].mean(),obs=d[ix].mean()))
            results[key]=dict(total=summary,calibration=bins,strata={k:dict(n=len(ix),**stats(rows,ix)) for k,ix in parts.items()})
            if key.endswith("-11"):
                results[key]["ci"]=bootstrap(roots,rows)
    comparisons={}
    for other in ("mixed-11","repeated-11","broad-group"):
        comparisons[other]=bootstrap(roots,{k:v-raw[other][k] for k,v in raw["broad-11"].items()})
    # Independent reference halves for the same root. Also resample each full
    # histogram for conditional Monte Carlo uncertainty at fixed test families.
    comp=h-half;half_p=half/np.maximum(1,half.sum(1,keepdims=True))
    paired=(half[:,1:].sum(1)>=10)&(comp[:,1:].sum(1)>=10)
    ref=stats(score(half_p,comp),np.flatnonzero(paired))
    rng=np.random.default_rng(9180);mc=defaultdict(list)
    p=np.array(pred["broad-11"])
    for _ in range(300):
        sample=np.stack([rng.multinomial(r.sum(),r/r.sum()) for r in h])
        s=stats(score(p,sample),all_ix)
        for k in ("death_mae","severe_mae","w1","nll"):mc[k].append(s[k])
    ref.update(half_eligible=int(paired.sum()),death_half_gap=float(abs(half_p[:,0]-comp[:,0]/comp.sum(1)).mean()))
    save(split+"-predictions.gz",dict(hist=h.tolist(),probs=pred,support=SUPPORT.tolist()))
    save(split+"-metrics.gz",dict(roots=len(h),families=len({r["family"] for r in roots}),survival_eligible=int((h[:,1:].sum(1)>=10).sum()),
         zero_survival=int((h[:,1:].sum(1)==0).sum()),results=results,broad_minus=comparisons,split_half=ref,
         reference_mc={k:np.quantile(v,[.025,.975]).tolist() for k,v in mc.items()}))
if __name__=="__main__":
    start=time.perf_counter()
    for split in ("dev","confirm","ood"):evaluate(split)
    save("scoring-cost.json",dict(seconds=time.perf_counter()-start))
