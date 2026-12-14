"""Learn paired terminal and progression differences on the same public menu."""
from resume_job import *
from pairs import PAST,LABELS
from collections import defaultdict,Counter
from effects import candidates
import numpy as np
from math import sqrt
import orjson,gzip

OBJECTIVES={"win":[1,0,0,0,0],"horizon":[.55,.16,.10,.16,.03],"survival":[.25,.25,.2,.25,.05]}
PENALTY={"route":42.,"rest":24.,"card":38.,"smith":38.}
FOLDS=5


def vectors(ctx,items,k):
    a,f,l,h,m,g,p,r,deck,n,e=ctx
    for item,x in zip(items,candidates(ctx,items,k),strict=True):
        if k=="route":
            room,summary=item
            x["pressure/"+room]=max(0,.6-h)*2
            x["boss/"+room]=float(l>=11)
            x["a2path/"+room]=float(a==2)*(l-8)/8
            x["thin/"+room]=min(1.,(len(deck)-10)/18)
            x["money/"+room]=min(1.2,g/220)
        elif k=="rest" and x:
            x.update(end_hp=(h-.65)*(1 if l>=11 else 0),second_hp=(h-.65)*(a-1),
                     end_act=(a-1)*float(l>=11),middle=max(0.,.3-abs(.6-h))*2)
        elif k=="card" and item:
            x["damage_stage"]=float(a==2)*min(1.,max(0.,item[4])/12)
            x["extra/"+item[0]]=.2*int(sum(t[0]==item[0] for t in deck)>0)
        yield x


def load_sets(names):
    data=defaultdict(list)
    used=set()
    refs=[]
    for name in names:
        meta=read(JOB/f"pairs/{name}.meta.json")
        refs.append(meta["file"])
        seeds=set(read(open_pin(meta["plan"]))["seeds"])
        assert not (used&seeds)
        used.update(seeds)
        for row in orjson.loads(gzip.decompress(open_pin(meta["file"]).read_bytes())):
            assert row[0] in seeds
            data[row[2]].append(row)
    return data,refs,used


def matrix(rows):
    names={}
    diffs=[]
    for seed,t,k,ctx,items,b,j,y,z,teacher in rows:
        v=list(vectors(ctx,items,k))
        x=Counter(v[j])
        x.subtract(v[b])
        for feature in sorted(x):
            names.setdefault(feature,len(names))
        diffs.append(x)
    design=np.zeros((len(rows),len(names)))
    for i,x in enumerate(diffs):
        for key,value in x.items():
            design[i,names[key]]=value
    y=np.array([r[8] for r in rows])-np.array([r[7] for r in rows])
    return names,design,y


def ridge(x,y,lam):
    cross=x.T@x
    cross[np.diag_indices_from(cross)]+=lam
    b=np.linalg.solve(cross,x.T@y)
    assert np.isfinite(b).all()
    return b


def stats(selected,y,seeds):
    gains=y[:,0]*selected
    clusters=np.bincount(seeds,weights=gains)
    n=len(np.unique(seeds))
    delta=y[selected].sum(0)
    return dict(n=len(y),selected=int(selected.sum()),saved=int((gains>0).sum()),lost=int((gains<0).sum()),
        net=delta.tolist(),cluster_error=float(clusters.std()*sqrt(n)))


def fit(names,label):
    active()
    data,refs,used=load_sets(names)
    model=dict(objectives=OBJECTIVES,labels=LABELS,folds=FOLDS,penalty=PENALTY,sources=names,files=refs,assigned=len(used),kinds={})
    for k,rows in data.items():
        names,x,y=matrix(rows)
        seeds=np.array([r[0] for r in rows])
        groups=np.unique(seeds,return_inverse=True)[1]
        folds=seeds%FOLDS
        lam=PENALTY[k]
        full=ridge(x,y,lam)
        parts=[]
        oof=np.zeros_like(y)
        for f in range(FOLDS):
            mask=folds==f
            sub=ridge(x[~mask],y[~mask],lam)
            parts.append(sub.tolist())
            oof[mask]=x[mask]@sub
        cross={"random":stats(np.ones(len(y),bool),y,groups)}
        for target,coef in OBJECTIVES.items():
            for gate in (0.,.015,.04):
                cross[target+"/"+str(gate)]=stats(oof@coef>gate,y,groups)
        model["kinds"][k]=dict(n=len(rows),ancestors=len(set(seeds)),variables=list(names),
            full=full.tolist(),parts=parts,held_out=cross,mse=np.mean((oof-y)**2,axis=0).tolist())
        print(k,len(rows),[(t,c["selected"],c["saved"]-c["lost"],round(c["cluster_error"],2))
            for t,c in cross.items() if t=="random" or t.endswith("/0.015")],flush=True)
    dest=JOB/f"learn/{label}.json"
    fixed(dest,model)
    return pin(dest)


if __name__=="__main__":
    fit(PAST+sys.argv[2:],sys.argv[1])
