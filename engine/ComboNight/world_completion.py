"""Report unresolved whole-run attempts separately and bound their effect on the observed clear rate."""
from identity import *
from itertools import combinations

def audit():
    import numpy as np
    rows=read(LOG/"final-runs-paired-worlds.json.gz");keys=read(OUT/"final-seal.json")["run"]
    n=len(rows);assert n>0
    contributing=[world for world,r in rows if all(r[k]["resolved"] for k in keys)]
    complete=set(contributing);arms={};pairs={}
    for k in keys:
        clears=sum(r[k]["clear"] for w,r in rows);unresolved=[w for w,r in rows if not r[k]["resolved"]]
        assert all(not r[k]["clear"] for w,r in rows if not r[k]["resolved"])
        arms[k]=dict(clears=clears,resolved=n-len(unresolved),unresolved=unresolved,possible_rate=[clears/n,(clears+len(unresolved))/n])
    for a,b in combinations(keys,2):
        x,y=arms[b],arms[a];d=np.asarray([int(r[b]["clear"])-int(r[a]["clear"]) for w,r in rows if w in complete])
        allclear=dict(n=len(d),mean=float(d.mean()) if len(d) else None,ci95=None)
        if len(d):
            rng=np.random.default_rng(12122)
            boot=np.concatenate([d[rng.integers(len(d),size=(50,len(d)))].mean(1) for _ in range(60)])
            allclear["ci95"]=np.quantile(boot,[.025,.975]).tolist()
        pairs[b+"-"+a]=dict(complete_worlds=allclear,possible_difference=[x["possible_rate"][0]-y["possible_rate"][1],
                               x["possible_rate"][1]-y["possible_rate"][0]])
    write(OUT/"final-world-completion.json",dict(registered_and_matched=n,all_arms_resolved=len(complete),arms=arms,pairs=pairs,
          rule="Primary observed clear rates retain every matched world. Bounds allow either eventual result for each unresolved arm. Common resolved worlds are a descriptive outcome-conditioned sensitivity analysis."))

if __name__=="__main__":audit()
