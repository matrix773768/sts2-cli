"""Fit causal action contrasts using single-action native interventions."""
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import numpy as np
import orjson

from orl_job import JOB, open_pin, pin, read, save
from orl_rank import features


def families(name):
    path = JOB/"panels"/name
    report = read(path/"result.json")
    assert report["plan"]==pin(path/"plan.json")
    plan = read(path/"plan.json")
    assert report["families"]==len(plan["seeds"])
    for seed in plan["seeds"]:
        receipt = read(path/f"{seed}.receipt.json")
        assert receipt["seed"]==seed and receipt["spec"]==plan["spec"]
        record = orjson.loads(gzip.decompress(open_pin(receipt["file"]).read_bytes()))
        assert record["seed"]==seed and record["spec"]==plan["spec"]
        assert receipt["full"]==sum(w["full"] for w in record["worlds"])
        for w in record["worlds"]:
            assert w["seed"]==seed
            if not w["full"]:
                assert not w["resolved"] and open_pin(w["quarantine"]).is_file()
        yield record,receipt["file"]["sha256"]


def outcomes(world):
    m = world["metrics"]
    return np.array([m["clear2"],m.get("reach2",0),m["clear1"],world["ledger"]["F"]])


def contrast_data(panels):
    examples = defaultdict(list)
    seen = set()
    digest = sha256()
    unresolved = []
    for name in panels:
        for item,fingerprint in families(name):
            digest.update(bytes.fromhex(fingerprint))
            seed = item["seed"]
            assert seed not in seen
            seen.add(seed)
            original = item["worlds"][0]
            if not all(w["full"] and w["resolved"] for w in item["worlds"]):
                unresolved.append([seed,None])
                continue
            for alt in item["worlds"][1:]:
                fork = alt["intervention"]
                t = fork["step"]
                assert alt["tape"][:t]==original["tape"][:t]
                assert alt["tape"][t]==fork["action"]!=fork["original"]==original["tape"][t]
                req = item["inputs"][str(t)]
                assert sha256(orjson.dumps(req,option=orjson.OPT_SORT_KEYS)).hexdigest()==fork["root"]
                if not original["resolved"] or not alt["resolved"]:
                    unresolved.append([seed,t])
                    continue
                opts = {o["id"]:o for o in req["decision"]["candidates"]}
                x = Counter(features(req,opts[fork["action"]]))
                x.subtract(features(req,opts[fork["original"]]))
                delta = outcomes(alt)-outcomes(original)
                examples[fork["kind"]].append((seed,fork["act"],x,delta,t))
    return examples,dict(families=len(seen),experience_sha256=digest.hexdigest(),
                         panels=panels,excluded=unresolved)


def solve(x,y,lam):
    return np.linalg.solve(x.T@x+lam*np.eye(x.shape[1]),x.T@y)


def fit(panels,tag,targets=(1.,.25,.15,.10),penalty=None):
    examples,source = contrast_data(panels)
    weights = {}
    diagnostics = {}
    penalty = penalty or dict(route=32.,card=48.,rest=20.)
    for kind,rows in examples.items():
        columns = sorted({k for _,_,x,_,_ in rows for k in x})
        x = np.array([[a[k] for k in columns] for _,_,a,_,_ in rows],dtype=float)
        delta = np.stack([row[3] for row in rows])
        y = delta@targets
        lam = penalty[kind]
        theta = solve(x,y,lam)
        assert np.isfinite(theta).all()
        weights[kind] = dict(zip(columns,theta.tolist()))
        folds = np.array([r[0]%5 for r in rows])
        predictions = np.zeros_like(y)
        for fold in range(5):
            test = folds==fold
            predictions[test] = x[test]@solve(x[~test],y[~test],lam)
        stats = {}
        for act in (1,2):
            mask = np.array([r[1]==act for r in rows])
            if not mask.any():
                continue
            picked = mask & (predictions>.02)
            d = delta[mask]
            stats[str(act)] = dict(n=int(mask.sum()),gained=int(sum(d[:,0]>0)),lost=int(sum(d[:,0]<0)),
                gain_mean=d.mean(0).tolist(),changed_score=int(sum(y[mask]!=0)),
                cv_selected=int(picked.sum()),cv_gain=int(delta[picked,0].sum()),
                cv_mean=float(y[picked].mean()) if picked.any() else None,
                cv_rmse=float(np.sqrt(np.mean((predictions[mask]-y[mask])**2))),
                zero_rmse=float(np.sqrt(np.mean(y[mask]**2))))
        diagnostics[kind] = stats
    model = dict(weights=weights,scope=sorted(weights),targets=list(targets),penalty=penalty,
                 margin=dict(route=.012,card=.055,rest=.04),source=source,diagnostics=diagnostics)
    save(JOB/"models"/(tag+".json"),model)
    print(tag,source,diagnostics,flush=True)
    return model


def variant(base,name,**params):
    source = JOB/"models"/(base+".json")
    result = dict(read(source),parent=pin(source))
    result.update(params)
    path = JOB/"models"/(name+".json")
    if path.exists():
        assert read(path)==result
    else:
        save(path,result)
    return result
