"""Exploratory leave-one-world-out absolute first-boss prediction. No screen/confirm labels."""
from collections import Counter,defaultdict
from math import exp
from statistics import fmean
from itertools import combinations
from rp_features3 import digest,metrics,mean
from rp_summary3 import interval

MIN_SEEDS=8
METHODS=("enemy","resources","mechanism")


def vector(row):
    x=row["public"]
    cards=x["cards"]
    # Enemy indexes a conditional target. Source, seed, checkpoints and trajectories are not features.
    tokens=Counter()
    for t in cards:
        tokens[("card",t["kind"])]+=1
        tokens[("version",digest(t))]+=1
        tokens[("role",digest([t[k] for k in ("card_type","cost","target","level","enchantments")]))]+=1
    for e in x["tinker_history"]:
        tokens[("event",e)]+=2
    for name,n,active in x["counters"]:
        tokens[("relic",name)]+=1
        tokens[("charge",name,n,active)]+=1
    for slot,b in x["potions"]:
        tokens[("bottle",slot,b)]+=1
    return dict(enemy=row["marks"][0]["enemy"],hp=x["hp"],cap=x["cap"],
        reserve=len(x["potions"]),revive=int(x["tail"])+int(x["fairy"]),density=len(cards),
        tokens=tokens,n=sum(tokens.values()))


def predict(x,populations):
    # Equal total mass for each donor world with the corresponding boss.
    fits=[]
    for train in populations:
        estimates=[(w,z) for w,z in train if x["enemy"]==w["enemy"]]
        if not estimates:
            continue
        numer=[0.,0.,0.]
        denom=[0.,0.,0.]
        for w,z in estimates:
            mass=sum(min(value,w["tokens"].get(k,0)) for k,value in x["tokens"].items())
            sim=2*mass/max(x["n"]+w["n"],1)
            cost=sum(abs(x[k]-w[k])/s for k,s in [
                       ("hp",22),("cap",28),("reserve",1.5),("revive",1.)])
            for k,weight in enumerate((1.,exp(-cost),exp(-cost+8*sim-abs(x["density"]-w["density"])/9))):
                numer[k]+=weight*z
                denom[k]+=weight
        fits.append([v/d for v,d in zip(numer,denom)])
    if not fits:
        return None
    return dict(donors=len(fits),**dict(zip(METHODS,map(fmean,zip(*fits)))))


def panel(owners,qualification):
    train=defaultdict(list)
    for key,t in owners.items():
        if t["meta"]["method"]!="R":
            continue
        rows=t["rows"]
        studies=defaultdict(list)
        for d in rows:
            q=d["assay"]
            if q and d["end"]<=t["meta"]["cap"]:
                assert all(v["tag"]=="rp3-search-main" for v in q["rows"])
                studies[q["owner"]].extend(q["rows"])
        for i,samples in studies.items():
            train[t["meta"]["seed"]].append((vector(rows[i]),metrics(samples)["z1"]))
    coverage={str(k):len(v) for k,v in train.items()}
    if len(train)<MIN_SEEDS:
        return dict(coverage=coverage,minimum=MIN_SEEDS,performed=False)
    results=[]
    pairs=[]
    for key,table in qualification.items():
        t=owners[key]
        if t["meta"]["method"] not in ("H","R"):
            continue
        seed=t["meta"]["seed"]
        group=[]
        for v in table.values():
            i=v["entry"]["index"]
            entry=t["rows"][i]
            assert all(x["tag"]=="rp3-qualify-main" for x in v["rows"])
            scores=predict(vector(entry),[train[s] for s in sorted(train) if s!=seed])
            item=dict(owner=key,index=i,seed=seed,target=v["metrics"]["z1"],estimates=scores)
            results.append(item)
            if scores:
                group.append(item)
        for a,b in combinations(group,2):
            delta=a["target"]-b["target"]
            if abs(delta)<.10:
                continue
            accuracy={}
            for method in METHODS:
                guess=a["estimates"][method]-b["estimates"][method]
                accuracy[method]=.5 if abs(guess)<1e-12 else float(guess*delta>0)
            pairs.append(dict(owner=key,seed=seed,index=[a["index"],b["index"]],delta=delta,accuracy=accuracy))
    stats={}
    for seed in sorted({v["seed"] for v in results}):
        items=[v for v in results if v["seed"]==seed and v["estimates"]]
        ranks=[v for v in pairs if v["seed"]==seed]
        if items:
            stats[str(seed)]=dict(n=len(items),pairs=len(ranks),
               mae={m:fmean(abs(v["target"]-v["estimates"][m]) for v in items) for m in METHODS},
               rank={m:mean(v["accuracy"][m] for v in ranks) for m in METHODS})
    scores={key:{m:mean(v[key][m] for v in stats.values() if v[key][m] is not None) for m in METHODS}
                  for key in ("mae","rank")}
    differences={key:interval([v[key]["mechanism"]-v[key]["resources"] for v in stats.values()
                              if v[key]["resources"] is not None]) for key in ("mae","rank")}
    return dict(performed=True,coverage=coverage,minimum=MIN_SEEDS,worlds=stats,scores=scores,
                differences=differences,examples=results,pairs=pairs)


if __name__=="__main__":
    from domain3 import HERE,JOB,read
    from rp_publish3 import write
    source=HERE/"results/main/owners"
    owners={p.name.split(".")[0]:read(p) for p in source.glob("*.json.gz")}
    qualification={}
    for part in ("first","second"):
        qualification.update(read(JOB/f"chain/main-{part}/qualify.json.gz"))
    assert len(owners)==len(qualification)==40
    report=panel(owners,qualification)
    write("learning/transfer.json.gz",report)
    print(report["coverage"],report.get("scores"),flush=True)
