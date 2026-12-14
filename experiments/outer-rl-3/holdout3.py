"""Exploratory one-decision IPS on frozen rep0 data. No new rollouts or fits."""
from night import *
from replay3 import history, get, publish
from fit3 import examples, paths
from series import deployment
from bandit import prepare,rate,distribution
from collections import defaultdict, Counter
import numpy as np
import orjson


def verify(sources,index):
    seeds=set()
    n=0
    for name,ref in sources:
        meta=read(JOB/f"samples/{name}.json.meta")
        folder=HISTORY/"panels"/name
        assert meta["source"]==get(index,folder/"result.json") and meta["pin"]==ref
        result=read(open_pin(meta["source"]))
        plan=read(open_pin(result["plan"]))
        assert plan["spec"]["name"]==name
        digests=[get(index,folder/f"{s}.json.gz")["sha256"] for s in plan["seeds"]]
        assert sha256(orjson.dumps(digests)).hexdigest()==meta["sha"]
        data=read(open_pin(ref))
        valid={r[0] for r in data}
        assert valid.issubset(plan["seeds"]) and len(data)==len(valid)==result["effective"]==meta["valid"]
        assert Counter(row[0] for r in data for row in r[2])==meta["events"]
        seeds.update(plan["seeds"])
        n+=len(valid)
    return seeds,n


def measure(sources,policy):
    prepare(policy)
    strata=defaultdict(lambda:defaultdict(lambda:np.zeros(9)))
    for name,seed,k,ctx,items,i,b,p,z in examples(sources):
        rule=policy["rules"][k]
        values=rate(k,ctx,items,rule)
        best,random=distribution(values,b,items,rule,k,ctx[0])
        assert random is None and len(values)==len(p) and abs(1-sum(p))<1.e-8 and min(p)>0
        row=strata[k][seed]
        row[0]+=1
        if best==b:
            continue
        row[1]+=1
        row[2]+=i==best
        row[3]+=i==b
        w=((i==best)-(i==b))/p[i]
        row[4:]+=np.array([z[0]-.6,z[1]-.3,z[2]-.08,z[2],1.])*w
    result={}
    for k,clusters in strata.items():
        a=np.stack(list(clusters.values()))
        t=a.sum(0)
        estimate=t[4:]/t[0]
        se=np.sqrt(np.sum((a[:,4:]-a[:,0,None]*estimate)**2,axis=0))/t[0]
        result[k]=dict(seeds=len(a),menus=int(t[0]),changes=int(t[1]),hit=int(t[2]),base=int(t[3]),
                       estimate=estimate.tolist(),cluster_se=se.tolist())
    return result


def main():
    index=history()
    fit=read(JOB/"learn/train.json")
    train=fit["pins"]
    names=sorted(p.name.split(".")[0] for p in (JOB/"samples").glob("rep0-*.json.meta"))
    assert len(names)==8 and len(train)==10 and all(n.startswith("train-") for n,_ in train)
    test=paths(names)
    ancestors,n=verify(train,index)
    held,m=verify(test,index)
    assert not ancestors.intersection(held)
    policy=deployment("train")["smith"]
    print("train",n,len(ancestors),"test",m,len(held),flush=True)
    results=measure(test,policy)
    report=dict(train=fit["panels"],test=names,train_games=n,test_games=m,
        train_seeds=len(ancestors),test_seeds=len(held),train_menus=fit["counts"],policy=policy,
        estimands=["act1_centered","reach2_centered","win_centered","win_raw","constant"],
        baselines=[.6,.3,.08,0,0],results=results)
    publish("holdout.json",report)
    for k,r in results.items():
        print(k,r["menus"],r["changes"],r["estimate"][2:4],r["cluster_se"][2],flush=True)


if __name__=="__main__":
    main()
