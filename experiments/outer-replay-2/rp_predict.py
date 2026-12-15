"""Lightweight growth estimators with shared states and independent ancestor splits."""
from cradle import *
from rp_run import put,pin,open_pin,sig
from rp_kernel import np,encode,matrix,Readout
from collections import Counter,defaultdict
from statistics import fmean
from itertools import combinations

BASE=JOB/"segments"
OUTCOME=JOB/"learn"
GRID=(.025,.15,.9)
TARGETS=("resources","absolute","paired")


def collect(tags):
    result=[]
    for tag in tags:
        home=BASE/tag
        done=read(home/"complete.json")
        plan=read(open_pin(done["plan"]))
        assert plan["identity"]=="O96"
        for i,(case,files) in enumerate(zip(plan["items"],done["files"],strict=True)):
            points=[read(open_pin(p)) for p in files]
            assert len(points)==4
            for stage,enemy in case["enemies"]:
                labels=[]
                for p in points:
                    assert p["seed"]==case["seed"]
                    ix={a["label"]["index"]:a for a in p["records"]
                         if "label" in a and a["label"]["stage"]==stage}
                    labels.append(ix)
                common=sorted(set.intersection(*(set(ix) for ix in labels)))
                if not common:
                    continue
                for k,(p,ix) in enumerate(zip(points,labels,strict=True)):
                    obs=[ix[j]["label"] for j in common]
                    for j,x in zip(common,obs,strict=True):
                        initial=labels[0][j]["label"]
                        assert x["enemy"]==enemy and x["fold"]==plan["fold"] and x["hp"]=="full"
                        assert x["key"]==initial["key"] and x["actor"]==initial["actor"]
                        assert x["assigned"]==p["state"]["max"]
                    ys=[z["mark"]["z"] for z in obs]
                    result.append(dict(seed=case["seed"],route=tag+"/"+str(i),original=case["original"],
                        source=case["source"],split=case["split"],stage=stage,enemy=enemy,
                        point=k,step=case["steps"][k],floor=p["state"]["floor"],x=p["state"],
                        keys=[str(z["key"]) for z in obs],energies=[ix[j]["energy"] for j in common],
                        won=sum(z["win"] for z in obs),y=fmean(ys),ys=ys))
    return result


def pairs(rows,mode="local"):
    groups=defaultdict(list)
    for i,r in enumerate(rows):
        group=(r["seed"],r["enemy"],r["stage"],r["point"] if mode=="rank" else r["route"])
        groups[group].append(i)
    for items in groups.values():
        for i,j in combinations(items,2):
            p,q=rows[i],rows[j]
            delta=q["point"]-p["point"]
            if mode=="rank":
                if p["floor"]==q["floor"] and p["x"]!=q["x"]:
                    yield i,j
            elif delta==(1 if mode=="local" else 3):
                yield i,j


def features(t,kind):
    # Standardized target. Never use observations from starting a query, or the old path's outcome.
    s=t["x"]
    pot=len(s["potions"])
    relic=len(s["relics"])
    v=dict(offset=1.,level=(s["floor"]-40)/12,cap=(s["max"]-80)/40.,
        potions=pot*.47,relics=(relic-10)*.09,slots=len(s["potion_slots"])*.12)
    if kind=="resources":
        return v
    z=encode(dict(s,hp=s["max"]))
    z.update({"base/"+k:.27*a for k,a in v.items()})
    for name,counter,on in s["native_counters"]:
        if counter is not None:
            z["charge/"+name]=.14*max(-1.,min(1.,counter/8))
            z[f"tick/{name}/{min(counter,12)}"]=.09
        z["on/"+name]=.13*float(on)
    for name in s["potions"]:
        z["belt/"+name]=z.get("belt/"+name,0)+.16
    for c in s["deck"]:
        z["up/"+c["card_type"]]=z.get("up/"+c["card_type"],0.)+.025*min(c["level"],2)
    return z


def cross(X,Y,ex,ey,kind):
    similarity=X@Y.T
    same=np.asarray(ex)[:,None]==np.asarray(ey)[None,:]
    if kind=="resources":
        return similarity+same*.55
    return (.58+.42*same)*(.35*similarity+.65*similarity**2)+same*.18


def train(rows,kind,lam):
    f=[features(t,kind) for t in rows]
    vocab={k:i for i,k in enumerate(sorted(set().union(*(m.keys() for m in f))))}
    x=matrix(f,vocab)
    enemies=[r["enemy"] for r in rows]
    y=np.array([r["y"] for r in rows])
    counts=Counter(t["seed"] for t in rows)
    w=np.array([len(rows)/len(counts)/counts[t["seed"]] for t in rows])
    mid=float(np.average(y,weights=w))
    gram=cross(x,x,enemies,enemies,kind)
    # D^T W D. Absolute component makes the loss matrix positive definite.
    loss=np.diag(w)
    if kind=="paired":
        for i,j in pairs(rows):
            penalty=2.0*w[i]
            loss[i,i]+=penalty
            loss[j,j]+=penalty
            loss[i,j]-=penalty
            loss[j,i]-=penalty
    a=np.linalg.solve(loss@gram+lam*np.eye(len(rows)),loss@(y-mid))
    assert np.isfinite(a).all()
    return dict(weights=a.tolist(),matrix=x.tolist(),mean=mid,kind=kind,lam=lam,vocab=vocab,enemies=enemies)


def predict(model,rows):
    x=matrix([features(t,model["kind"]) for t in rows],model["vocab"])
    k=cross(x,np.array(model["matrix"]),[r["enemy"] for r in rows],model["enemies"],model["kind"])
    return np.clip(model["mean"]+k@np.array(model["weights"]),0.,1.).tolist()


def macro(items):
    bins=defaultdict(list)
    for seed,n in items:
        bins[seed].append(n)
    return fmean(fmean(v) for v in bins.values()) if bins else None


def errors(rows,preds):
    mae=macro((r["seed"],abs(p-r["y"])) for r,p in zip(rows,preds,strict=True))
    delta=macro((rows[i]["seed"],abs((preds[j]-preds[i])-(rows[j]["y"]-rows[i]["y"]))) for i,j in pairs(rows))
    return dict(mae=mae,growth=delta,selection=mae+delta)


def freeze():
    then=time.process_time()
    rows=collect(["train"])
    fit,dev=([t for t in rows if t["split"]==k] for k in ("fit","dev"))
    assert {t["seed"] for t in dev}.isdisjoint(t["seed"] for t in fit)
    tests={}
    models={}
    for kind in TARGETS:
        tests[kind]=[dict(lam=a,**errors(dev,predict(train(fit,kind,a),dev))) for a in GRID]
        best=min(tests[kind],key=lambda t:t["selection"])
        print(kind,best,flush=True)
        models[kind]=put(OUTCOME/(kind+".json.gz"),train(rows,kind,best["lam"]))
    means={e:macro((t["seed"],t["y"]) for t in rows if t["enemy"]==e) for e in sorted(set(t["enemy"] for t in rows))}
    old=read(ONE/"results/search/model.json")["fit"]["weights"]
    print(put(OUTCOME/"locked.json",dict(source=sha(HERE/"rp_predict.py"),references=pin(BASE/"train/complete.json"),
        old=old,tests=tests,models=models,means=means,time=now().isoformat(),n=len(rows),
        development=sorted({t["seed"] for t in dev}),train=sorted({t["seed"] for t in fit}),
        cpu=time.process_time()-then,rule="min macro MAE + macro adjacent MAE on dev, refit train+dev per kind")))


def evaluate(tags):
    then=time.process_time()
    lock=read(OUTCOME/"locked.json")
    assert lock["source"]==sha(HERE/"rp_predict.py")
    rows=collect(tags)
    assert rows and set(lock["train"]+lock["development"]).isdisjoint(t["seed"] for t in rows)
    old=Readout(read(open_pin(lock["old"])))
    for r in rows:
        s=r["x"]
        val=old.predict([dict(s,hp=s["max"])],r["enemy"])[0]
        r["pred"]=dict(enemy=lock["means"].get(r["enemy"],fmean(lock["means"].values())),legacy=min(1.,max(0.,val)))
    for kind,path in lock["models"].items():
        for r,v in zip(rows,predict(read(open_pin(path)),rows),strict=True):
            r["pred"][kind]=v
    print(put(OUTCOME/"external.json.gz",dict(rows=rows,lock=pin(OUTCOME/"locked.json"),
        sources=[pin(BASE/tag/"complete.json") for tag in tags],cpu=time.process_time()-then)))


if __name__=="__main__":
    check()
    if sys.argv[1]=="fit":
        freeze()
    else:
        evaluate(sys.argv[1:])
