"""All-world summaries and paired pointwise intervals, including zero-event panels."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
import math
import numpy as np
from common import *

def measures(rows):
    n=len(rows); counts=Counter(r["status"] for r in rows)
    seen=[sum(i in r["boss"] for r in rows) for i in range(1,5)]
    passed=[sum(i in r["pass"] for r in rows) for i in range(1,5)]
    return dict(n=n,status=counts,wins=counts["Victory"],win_rate=counts["Victory"]/n,
        reach=[sum(r["act"]>=i for r in rows) for i in (1,2,3)],
        mean_floor=sum(r["floor"] for r in rows)/n,seen=seen,passed=passed,seen_rate=[v/n for v in seen],
        conditional=[p/s if s else None for p,s in zip(passed,seen)],unconditional=[v/n for v in passed],
        death=counts["Death"]/n,trunc=counts["Truncated"]/n,navigation=counts["PolicyNavigationLoop"]/n,
        unresolved=sum(v for k,v in counts.items() if k.startswith("Unresolved"))/n)
def dev_rows(d):
    return [dict(zip(("seed","status","floor","act","boss","pass","steps","hash"),x)) for x in d["episodes"]]

@lru_cache(None)
def cp_interval(x,n,alpha=.05):
    if not n:return (0.,1.)
    def invert(k,q):
        j=np.arange(k+1)
        logc=np.array([math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1) for i in range(k+1)])
        lo,hi=0.,1.
        for _ in range(52):
            m=(lo+hi)/2
            cdf=np.exp(logc+j*math.log(m)+(n-j)*math.log1p(-m)).sum()
            if cdf>q:lo=m
            else:hi=m
        return (lo+hi)/2
    return [0. if x==0 else invert(x-1,1-alpha/2),1. if x==n else invert(x,alpha/2)]

def binary_diff(a,b):
    # Paired risk difference equals the two mutually exclusive discordant probabilities' difference.
    d=a.astype(int)-b.astype(int); n=len(d)
    plus=int((d>0).sum());minus=int((d<0).sum())
    l1,u1=cp_interval(plus,n,.025);l2,u2=cp_interval(minus,n,.025)
    return dict(delta=d.mean(),ci=[l1-u2,u1-l2],discordant=[plus,minus])

def fields(rs):
    return dict(win=np.array([r["status"]=="Victory" for r in rs]),act2=np.array([r["act"]>=2 for r in rs]),
                act3=np.array([r["act"]>=3 for r in rs]),death=np.array([r["status"]=="Death" for r in rs]),
                trunc=np.array([r["status"]=="Truncated" for r in rs]),
                unresolved=np.array([r["status"].startswith("Unresolved") for r in rs]),
                navigation=np.array([r["status"]=="PolicyNavigationLoop" for r in rs]),
                **{f"{f}{i}":np.array([i in r[f] for r in rs]) for f in ("boss","pass") for i in range(1,5)})

def main():
    lock=read(HERE/"selection-lock.json")
    summaries={};pairs={}
    for mode,(first,n) in lock["panels"].items():
        runs={}; summaries[mode]={};pairs[mode]={}
        for label in lock["models"]:
            data=json.loads(gzip.decompress((HERE/f"confirm-{label}-{mode}.json.gz").read_bytes()))
            assert data["lock"]==sha(HERE/"selection-lock.json")
            rs=data["episodes"]
            assert [r["seed"] for r in rs]==list(range(first,first+n))
            assert all(r["rng"]==r["seed"]+43810 and r["task"]=="A" for r in rs)
            m=measures(rs)
            m.update(win_ci=cp_interval(m["wins"],n),world_steps=sum(r["steps"] for r in rs),wall_s=data["wall"])
            summaries[mode][label]=m;runs[label]=rs
        for base,new in combinations(runs,2):
            a,b=runs[new],runs[base]; fa,fb=fields(a),fields(b)
            p={k:binary_diff(fa[k],fb[k]) for k in fa}
            rng=np.random.default_rng(89411)
            diff=np.array([x["floor"]-y["floor"] for x,y in zip(a,b)])
            sims=np.concatenate([diff[rng.integers(n,size=(100,n))].mean(1) for _ in range(100)])
            p["floor"]=dict(delta=diff.mean(),ci=np.quantile(sims,[.025,.975]).tolist())
            for i in range(1,5):
                # Score is undefined without exposure. For exposed arms provide a simultaneous-marginal
                # exact interval (valid under pairing), alongside the paired-world bootstrap interval.
                a_s,b_s=fa[f"boss{i}"],fb[f"boss{i}"];a_p,b_p=fa[f"pass{i}"],fb[f"pass{i}"]
                if not (a_s.any() and b_s.any()):
                    p[f"conditional{i}"]=None
                    continue
                la,ua=cp_interval(int(a_p.sum()),int(a_s.sum()),.025)
                lb,ub=cp_interval(int(b_p.sum()),int(b_s.sum()),.025)
                sims=[]
                for _ in range(100):
                    ix=rng.integers(n,size=(100,n));na=a_s[ix].sum(1);nb=b_s[ix].sum(1)
                    ok=(na>0)&(nb>0)
                    sims.extend(a_p[ix].sum(1)[ok]/na[ok]-b_p[ix].sum(1)[ok]/nb[ok])
                p[f"conditional{i}"]=dict(delta=a_p.sum()/a_s.sum()-b_p.sum()/b_s.sum(),ci=[la-ub,ua-lb],
                    paired_bootstrap=np.quantile(sims,[.025,.975]).tolist(),defined_resamples=len(sims))
            pairs[mode][new+" minus "+base]=p
    save(HERE/"confirmation.json",dict(summaries=summaries,pairs=pairs))
if __name__=="__main__":main()
