"""An alternative learner from archived stochastic training menus only."""
from hashlib import sha256
import gzip
import orjson
import numpy as np
from orl_job import ASSET, OLD, JOB, open_pin, pin, read, save, exclusive
from orl_rank import features

OLD_JOB = ASSET/read(OLD/"archive.json")["root"]


def extract(tag):
    ckpt = read(OLD/"checkpoints.json")[tag]
    folder = OLD_JOB/"panels"/ckpt["block"]
    out = JOB/"historical"/(tag+".json.gz")
    if out.exists():
        assert read(out)["experience"]==ckpt["experience"]
        return
    plan = read(folder/"plan.json")
    assert plan["spec"]["mode"]=="sample" and ckpt["parent"]==plan["spec"]["checkpoint"]
    digest = sha256()
    rows = []
    for seed in plan["seeds"]:
        item = read(folder/f"{seed}.receipt.json")
        assert item["full"] and item["seed"]==seed and item["spec"]==plan["spec"]
        digest.update(bytes.fromhex(item["file"]["sha256"]))
        if not item["resolved"]:
            continue
        record = orjson.loads(gzip.decompress(open_pin(item["file"]).read_bytes()))
        assert record["verified"] and record["reward_replayed"]
        world = record["world"]
        by_step = {r["step"]:r for r in world["rows"]}
        y = float(record["status"]=="Boss2Clear")
        reach = float(any(f["boss"]==2 for f in world["settled"]))
        progress = record["reward"]["F"]
        for dec in record["model_requests"]:
            if dec["reason"]!="sample" or dec["kind"]!="card":
                continue
            row = by_step[dec["step"]]
            if not any("None" in v for v in row["menu"]):
                continue
            opts = row["ov"]["candidates"]
            s = row["ov_pre"]
            if any(o["projection"] is None for o in opts):
                continue
            req = dict(public=s,decision=row["ov"])
            x = [features(req,o) for o in opts]
            i = dec["index"]
            probs = dec["probs"]
            assert opts[i]["id"]==row["action"] and abs(probs[i]-dec["behavior_p"])<1e-7
            assert abs(sum(probs)-1)<1e-5 and min(probs)>0
            rows.append([seed,s["act"],s["floor"],s["hp"]/s["max"],dec["old_v"],
                         x,i,probs,y,reach,progress])
    assert digest.hexdigest()==ckpt["experience"]
    save(out,dict(experience=digest.hexdigest(),rows=rows))
    print(tag,len(rows),flush=True)


def fit_logged():
    from fit_contrasts import solve
    panels = sorted((JOB/"historical").glob("*.json.gz"))
    rows = [r for f in panels for r in read(f)["rows"]]
    names = sorted(set(k for row in rows for x in row[5] for k in x))
    matrix = np.zeros((len(rows),len(names)))
    # Conditional covariance aggregates all options, including those rarely chosen.
    covariance = np.zeros((len(names),len(names)))
    for i,(_,_,_,_,_,x,a,p,*_) in enumerate(rows):
        options = np.array([[v.get(k,0) for k in names] for v in x])
        centered = options-np.average(options,axis=0,weights=p)
        matrix[i] = centered[a]
        covariance += centered.T@(centered*np.asarray(p)[:,None])
    state = np.array([[1,act-1,floor/30,hp,hp**2,v,v**2,floor*v/30] for _,act,floor,hp,v,*_ in rows])
    y = np.array([win+.2*reach+.1*f for *_,win,reach,f in rows])
    folds = np.array([r[0]%5 for r in rows])
    residual = np.zeros_like(y)
    for fold in range(5):
        test = folds==fold
        coefficient = solve(state[~test],y[~test],.5)
        residual[test] = y[test]-state[test]@coefficient
    theta = np.linalg.solve(covariance+24*np.eye(len(names)),matrix.T@residual)
    assert np.isfinite(theta).all()
    save(JOB/"models/logged.json",dict(scope=["card"],weights={"card":dict(zip(names,theta.tolist()))},
        margin={"card":.045},rows=len(rows),families=len({r[0] for r in rows}),
        source=[pin(f) for f in panels],rmse=float(np.sqrt(np.mean(residual**2)))))


if __name__=="__main__":
    with exclusive("historical"):
        for tag in ("P1","P2","P3","P4"):
            extract(tag)
        fit_logged()
