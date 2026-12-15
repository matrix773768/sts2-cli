"""Extract auditable per-enemy labels, fit on development ancestors, evaluate only on new worlds."""
from rp_env import *
from rp_run import put
from rp_readback import decode, validate_labels
from rp_model import encode,apply
from collections import Counter,defaultdict
from statistics import fmean
import numpy as np


def dataset(name,arms):
    # The unit of supervision is an original build entrance. All its enemies stay together.
    home=JOB/"panels"/name
    plan=decode(read(home/"complete.json")["plan"])
    panels=read(JOB/"partitions.json")["groups"][plan["split"]]
    assert [r["seed"] for r in panels]==plan["seeds"]
    unique={}
    audit=JOB/"audit"/(name+".json.gz")
    if audit.exists():
        release=read(audit)
        assert release["manifest"]==pin(home/"complete.json") and release["config"]==plan
        for g in release["groups"]:
            if g["arm"] not in arms:
                continue
            for item in g["rows"]:
                if "test" in item and item["inside"]:
                    row=item["training"]
                    assert row["seed"]==g["seed"] and len(row["labels"])==4
                    assert unique.setdefault(row["id"],row)==row
        return list(unique.values())
    for seed in plan["seeds"]:
        for arm in arms:
            for ref in read(home/arm/str(seed)/"result.json")["receipts"]:
                d=decode(ref)
                if not d["inside"] or not d["profile"]:
                    continue
                raw=decode(d["file"])
                validate_labels(raw,d)
                p=d["profile"]
                w=raw["record"]["world"]
                state=next(r["ov_pre"] for r in w["rows"] if r["step"]==p["step"])
                x=encode(state,p["act"])
                key=sig([seed,w["tape"][:p["step"]]])
                labels={t["enemy"]:[t["exit"]/t["assigned"],float(t["win"])] for t in p["labels"]}
                assert len(labels)==len(p["labels"])==4
                row=dict(seed=seed,id=key,features=x,labels=labels,act=p["act"],floor=p["floor"])
                assert unique.setdefault(key,row)==row
    return list(unique.values())


def regression(rows,targets,names,penalty):
    # Each ancestor has the same total mass within a fit. Two targets share the linear solve.
    counts=Counter(r["seed"] for r in rows)
    weight=np.array([len(rows)/(len(counts)*counts[r["seed"]]) for r in rows])
    x=np.array([[r["features"].get(k,0.) for k in names] for r in rows],dtype=float)
    xt=x.T*weight
    diag=np.full(len(names),penalty,dtype=float)
    diag[names.index("1")]=.001
    beta=np.linalg.solve(xt@x+np.diag(diag),xt@np.array(targets))
    assert np.isfinite(beta).all()
    return [{k:v for k,v in zip(names,vec.tolist())} for vec in beta.T]


def fit(rows):
    mass=defaultdict(set)
    for r in rows:
        for key in r["features"]:
            mass[key].add(r["seed"])
    names=sorted(k for k,v in mass.items() if len(v)>=2)
    targets=np.array([list(r["labels"].values()) for r in rows]).mean(axis=1)
    common=regression(rows,targets,names,32.)
    model={key:dict(common=common[i],residual={},mean={}) for i,key in enumerate(("hp","win"))}
    population=Counter(r["seed"] for r in rows)
    pools=defaultdict(list)
    for r in rows:
        for e in r["labels"]:
            pools[e].append(r)
    for e,sub in sorted(pools.items()):
        truth=np.array([r["labels"][e] for r in sub])
        residual=truth-np.array([[sum(v*coef.get(k,0.) for k,v in r["features"].items()) for coef in common] for r in sub])
        by_enemy=regression(sub,residual,names,64.) if len({r["seed"] for r in sub})>=3 else [{},{}]
        for i,key in enumerate(("hp","win")):
            model[key]["residual"][e]=by_enemy[i]
            model[key]["mean"][e]=float(truth[:,i].mean())
    model.update(ancestors=len(population),counts={str(k):v for k,v in population.items()},
                 builds=len(rows),features=len(names),enemy_counts={e:len(b) for e,b in pools.items()})
    return model


def evaluate(rows,model):
    assert set(map(str,(r["seed"] for r in rows))).isdisjoint(model["counts"])
    by_seed=defaultdict(list)
    for r in rows:
        by_seed[r["seed"]].append(r)
    stats=[]
    for seed,group in by_seed.items():
        values=[]
        errors=defaultdict(list)
        for r in group:
            actual=[]
            scored=[]
            baseline=[]
            for enemy,label in r["labels"].items():
                for n,task in enumerate(("hp","win")):
                    p=apply(model,r["features"],enemy,task)
                    prior=model[task]["mean"].get(enemy,.5)
                    errors[task+"_mse"].append((p-label[n])**2)
                    errors[task+"_mean_mse"].append((prior-label[n])**2)
                    if task=="hp":
                        actual.append(label[n])
                        scored.append(p)
                        baseline.append(prior)
            worst=min(range(len(scored)),key=scored.__getitem__)
            if max(actual)-min(actual)>=.25:
                errors["weakness_hit"].append(float(actual[worst]==min(actual)))
                common=min(range(len(baseline)),key=baseline.__getitem__)
                errors["weakness_mean_hit"].append(float(actual[common]==min(actual)))
            values.append([r["act"],fmean(actual),apply(model,r["features"])])
        for i,(stage,y,pred) in enumerate(values):
            for a,other,p in values[:i]:
                if a==stage and abs(y-other)>=.20:
                    errors["order"].append(.5 if pred==p else float((y-other)*(pred-p)>0))
        stats.append(dict(seed=seed,builds=len(group),pairs=len(errors.get("order",[])),
                          weak_builds=len(errors.get("weakness_hit",[])),
                          **{k:fmean(v) for k,v in errors.items() if v}))
    aggregate={k:fmean(r[k] for r in stats if k in r) for k in set().union(*stats)-{"seed","builds","pairs","weak_builds"}}
    return dict(stats=stats,aggregate=aggregate)


def train(name,tag):
    check()
    t=JOB/"models"/tag
    rows=dataset(name,["D","E"])
    assert len(rows)>=128 and len({r["seed"] for r in rows})>=8
    labels=put(t/"train.json.gz",rows)
    model=fit(rows)
    model.update(data=labels,source=pin(JOB/"panels"/name/"complete.json"),time=now().isoformat())
    print(model["ancestors"],model["builds"],model["features"])
    print(put(t/"weights.json.gz",model))


if __name__=="__main__":
    if sys.argv[1]=="train":
        train(*sys.argv[2:])
    elif sys.argv[1]=="test":
        name,arm,tag=sys.argv[2:]
        test=dataset(name,[arm])
        out=JOB/"models"/tag
        weight=out/"weights.json.gz"
        ref=put(out/"test.json.gz",test)
        print(put(out/"evaluation.json",dict(weights=pin(weight),test=ref,**evaluate(test,read(weight)))))
    else:
        raise ValueError(sys.argv)
