"""Pooled supplemental behavior; intervals resample paired whole ancestors."""
from rl2_env import JOB,read,save
from collections import Counter
import numpy as np
import orjson
import gzip

OUT=JOB/"audit"
FIELDS=["progress","weak","defense","growth","ordinary","elite","used","D","act1_death","early_death","U","N"]


def features(r):
    m=r["metrics"]
    return [*r["ledger"]["R"],len(r["ordinary"]),m["a1_elite"]+m["a2_elite"],m["potions"],
        r["ledger"]["D"],1-m["clear1"],int(bool(r["death"]) and r["death"][1]<=8),r["ledger"]["U"],r["ledger"]["N"]]


def pooled(items,key):
    tags=set(k for r in items for k in r[key])
    result={}
    for tag in tags:
        rows=[r[key][tag] for r in items if tag in r[key]]
        n=sum(r["n"] for r in rows)
        result[tag]=dict(n=n,mean=(sum(np.asarray(r["mean"])*r["n"] for r in rows)/n).tolist())
    return result


def main():
    totals={}
    vectors={}
    for label in ("legacy","A0","B0","A","B","C","D","flatA","flatD"):
        reports=[read(OUT/f"rep{i}-{label}.json") for i in range(2)]
        rows=[r for i in range(2) for r in orjson.loads(gzip.decompress(
              (OUT/f"rep{i}-{label}.json.gz").read_bytes())) if r["resolved"]]
        vectors[label]={r["seed"]:features(r) for r in rows}
        events=[x[2] for r in rows for x in r["ordinary"]]
        picks=Counter()
        exposure=Counter()
        for r in reports:
            for k,(n,p,_) in r["categories"].items():
                picks[k]+=p
                exposure[k]+=n
        totals[label]=dict(n=len(rows),categories={k:[v,picks[k],picks[k]/v] for k,v in exposure.items()},
            probabilities=pooled(reports,"policies"),rest=pooled(reports,"rest_heal"),by_floor=pooled(reports,"by_death"),
            entrance=pooled(reports,"act_boss"),means=np.mean(list(vectors[label].values()),0).tolist(),
            loss=[float((np.array(events)>k).mean()) for k in (.15,.3,.5)])
    pairs={}
    for l,r in [("B","C"),("C","D"),("A","B"),("A0","A"),("B0","D")]:
        joint=sorted(vectors[l].keys()&vectors[r].keys())
        diff=np.array([vectors[r][k] for k in joint])-np.array([vectors[l][k] for k in joint])
        rng=np.random.default_rng(448)
        boot=np.vstack([diff[rng.integers(len(joint),size=(100,len(joint)))].mean(1) for _ in range(30)])
        pairs[r+"~"+l]=dict(mean=diff.mean(0).tolist(),ci95=np.percentile(boot,[2.5,97.5],axis=0).tolist())
    save(JOB/"replication/focus.json",dict(fields=FIELDS,arms=totals,paired=pairs))


if __name__=="__main__":
    main()
