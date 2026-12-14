"""Cross-fit relative value models at each previously verified first fork."""
from os1_effects import *
from os1_audit import load
from os1_policy import act
from os1_branch import features,arm,predict,MODES


def collect():
    active()
    sealed=read(JOB/"main-sealed.json")
    for ref in sealed['refs']:
        open_pin(ref)
    main=read(JOB/"locksheets/main.json")
    p=read(open_pin(main["policy"]))
    assert p["method"] in ("stage","table","adapter")
    data=read(JOB/"comparisons/main-pairs.json.gz")
    assert data["labels"]==["raw","first","later","all"]
    gs=read(JOB/"forks/main.json.gz")["gates"]
    roster=[]
    ys=[]
    xs=[[],[],[]]
    for seed,y,exposed in zip(data["seeds"],data["clear2"],data["fork"],strict=True):
        if not exposed or -1 in y:
            continue
        if len(roster)%256==0:
            active()
        g=gs[str(seed)]
        w,_,_=load(main["raw"],seed)
        root=next(m for m in w["menus"] if m["step"]==g["first"])
        assert sig(root)==g["root"] and act(root,p)[0]==g["alt"]!=g["base"]
        roster.append(seed)
        for level in range(3):
            xs[level].append(features(root,g["alt"],level))
        ys.append(y)
    assert len(ys)==read(JOB/"comparisons/main.json")["exposed"]["n"]
    return p,roster,np.asarray(ys,float),xs


def fits(x,y,fold,ridge):
    # Each seed belongs to exactly one held-out fold. Center the treatment vector per seed.
    targets=y-y.mean(axis=1,keepdims=True)
    gram=x.T@x
    gram.flat[::len(gram)+1]+=ridge
    xy=x.T@targets
    out=np.zeros_like(targets)
    for k in range(5):
        test=fold==k
        z=x[test]
        coef=np.linalg.solve(gram-z.T@z,xy-z.T@targets[test])
        out[test]=z@coef
    return out,np.linalg.solve(gram,xy)


def train():
    rule,seeds,y,blocks=collect()
    fold=np.array([int(sig(["OS1/branch",s])[:8],16)%5 for s in seeds])
    n=len(y)
    assert n>=100 and all((fold==i).sum()>0 for i in range(5))
    results=[]
    policies={}
    chosen={}
    for level,items in enumerate(blocks):
        index={k:i for i,k in enumerate(sorted({k for r in items for k in r}))}
        x=np.zeros((n,len(index)))
        for i,r in enumerate(items):
            for k,v in r.items():
                x[i,index[k]]=v
        print(level,x.shape,flush=True)
        for ridge in (40,250):
            oof,weights=fits(x,y,fold,ridge)
            assert np.isfinite(oof).all() and np.isfinite(weights).all()
            lookup={k:weights[i].tolist() for k,i in index.items()}
            for variant in ("full","additive","binary"):
                for threshold in (0.,.01):
                    label=f"{level}-{ridge}-{variant}-{int(threshold*100)}"
                    vote=np.array([arm(r,variant,threshold) for r in oof])
                    tally=np.bincount(vote,minlength=4)
                    eligible=(n-int(max(tally[0],tally[3])))>=.15*n
                    d=y[np.arange(n),vote]-y[:,0]
                    results.append(dict(name=label,counts=tally.tolist(),n=n,eligible=eligible,
                        gain=int((d>0).sum()),loss=int((d<0).sum()),net=int(d.sum()),switch=int((vote!=0).sum())))
                    policies[label]=dict(name=label,method="branch",level=level,ridge=ridge,variant=variant,
                        threshold=threshold,weights=lookup,rule=rule)
                    chosen[label]=vote.tolist()
    assert len(results)==36
    results.sort(key=lambda r:(not r["eligible"],-r["net"],r["switch"],r["name"]))
    name=results[0]["name"] if results[0]["eligible"] else "1-250-full-0"
    policy=policies[name]
    out=JOB/"branch"
    fixed(out/"oof.json.gz",dict(seeds=seeds,fold=fold.tolist(),outcomes=y.astype(int).tolist(),votes=chosen))
    fixed(out/"policy.json",policy)
    fixed(out/"ranking.json",dict(time=now().isoformat(),winner=name,results=results,training=pin(JOB/"main-sealed.json"),
        votes=pin(out/"oof.json.gz"),policy=pin(out/"policy.json"),protocol=pin(JOB/"relearn.json")))
    print("winner",name,results[:2],flush=True)


if __name__=="__main__":
    train()
