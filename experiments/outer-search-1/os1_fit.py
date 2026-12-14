"""Propose stationary continuation policies, never grade them on their own fits.

A ridge model separates pre-existing deck composition, the card just selected
and a randomized-action contrast. These are predictive hypotheses, not
unconfounded card effects. Only subsequent natural policy tests can rank them.
"""
from os1_env import *
from collections import Counter
import numpy as np
import gzip


def stream(files):
    for path in files:
        payload=orjson.loads(gzip.decompress(path.read_bytes()))
        for seed,y,reach,first,menus in payload["rows"]:
            if menus:
                yield path.stem.split(".")[0],seed,y,reach,first,menus


def loadset(version):
    ready=sorted((JOB/"history").glob("*.json.gz"))
    if version=="early":
        paths=[p for p in ready if p.name.startswith(("det-","extra-","live-","rep0-"))]
        assert len(paths)==20,len(paths)
    else:
        paths=ready
        assert len(paths)==len(read(JOB/"history/inputs.json")["plans"])
    return paths


def fit(version):
    active()
    paths=loadset(version)
    dest=JOB/"fits"/version
    refs=[pin(p) for p in paths]
    fixed(dest/"input.json",refs)
    counter=Counter()
    groups={}
    n=0
    seeds=set()
    worlds=0
    for group,seed,y,reach,first,menus in stream(paths):
        groups.setdefault(group,len(groups))
        worlds+=1
        seeds.add(seed)
        n+=len(menus)
        for act,f,h,d,options,base,index,p in menus:
            counter.update(d)
            counter.update(c[0] for c in options)
    names=sorted(k for k,v in counter.items() if v>15 or k=="-")
    idx={k:i for i,k in enumerate(names)}
    width=len(idx)
    # One shared effect plus shrunken Act II deviations.
    D=width*6+32+len(groups)+12
    print(version,n,worlds,len(seeds),width,D,flush=True)
    gram=np.zeros((D,D))
    targets=np.zeros((D,3))
    buf=np.zeros((2048,D),np.float32)
    out=np.zeros((2048,3),np.float32)
    def finish():
        # Retain the pilot's original single precision block products exactly.
        if version=="early":
            gram[:]+=buf.T@buf
            targets[:]+=buf.T@out
            buf.fill(0)
            out.fill(0)
            return
        # Defer structurally empty columns of each block (many rare card IDs).
        cols=np.flatnonzero(buf.any(axis=0))
        features=buf[:,cols].astype(np.float64)
        gram[np.ix_(cols,cols)]+=features.T@features
        targets[cols,:]+=features.T@out
        buf.fill(0)
        out.fill(0)
    total=0
    chosen=Counter()
    rand=0
    for group,seed,y,reach,first,menus in stream(paths):
        for act,f,h,d,options,base,i,p in menus:
            m=total%len(buf)
            total+=1
            row=buf[m]
            out[m]=[y,reach,first]
            if m==0:
                active()
            card,level=options[i]
            chosen[card]+=1
            for k in d:
                j=idx.get(k)
                if j is not None:
                    row[j]+=1
            if card in idx:
                row[width+idx[card]]=1
            if p is not None:
                rand+=1
                for j,(k,lv) in enumerate(options):
                    if k in idx:
                        row[2*width+idx[k]]+=float(j==i)-p[j]
            if act==2:
                row[3*width:6*width]=.7*row[:3*width]
            row[6*width+min(31,f)]=4.
            row[6*width+32+groups[group]]=3.
            row[-12:]=[h*4,h*h*3,level,int(act==2)*level,max(0,len(d)-12)/4,1,
                        (act-1)*h*4,(act-1)*h*h*3,(act-1)*len(d)/5, len(options),i==base,(act-1)*(i==base)]
            if m==len(buf)-1:
                finish()
    finish()
    assert total==n
    # Keep all sufficient statistics for later diagnostic variants.
    target=dest/"normal.npz"
    if not target.exists():
        with target.with_suffix(".tmp").open("wb") as fh:
            np.savez_compressed(fh,gram=gram,targets=targets)
        target.with_suffix(".tmp").replace(target)
    penalty=np.ones(D)*120
    penalty[:width*3]=np.repeat([350.,130.,70.],width)
    penalty[width*3:width*6]=penalty[:width*3]
    coeff=np.linalg.solve(gram+np.diag(penalty),targets)
    assert np.isfinite(coeff).all()
    matrix={}
    for j,k in enumerate(names):
        item=[]
        for a in (0,1):
            cardcoef=[coeff[j+r*width]+a*.7*coeff[j+(r+3)*width] for r in range(3)]
            item.append(np.stack(cardcoef).tolist())
        matrix[k]=item
    fixed(dest/"fitted.json",dict(names=names,groups=groups,chosen=chosen,coefficient=matrix,
        worlds=worlds,ancestors=len(seeds),menus=n,randomized=rand,
        normal=pin(target),inputs=pin(dest/"input.json"),time=now().isoformat()))
    print(version,"completed",total,rand,flush=True)


def table(version,variant="blend",skip=0.,margin=.015,up=.005):
    path=JOB/"fits"/version/"fitted.json"
    fit=read(path)
    matrix=fit["coefficient"]
    method=dict(blend=[.55,.45,.10],deck=[1,0,0],pick=[0,1,0],contrast=[0,1,1])[variant]
    t={}
    for k,v in matrix.items():
        if k=="-":
            continue
        t[k]=[]
        for a in range(2):
            z=np.asarray(v[a])
            skip_value=np.asarray(matrix["-"][a])
            # '-' never exists in the pre-action deck.
            diff=np.asarray(method)@(z-skip_value)
            t[k].append(round(float(diff[0]),7))
    t["-"]=[skip]*2
    return dict(method="table",version=version,variant=variant,fit=pin(path),margin=margin,table=t,up=up)


if __name__=="__main__":
    if sys.argv[1]=="after-history":
        while len(list((JOB/"history").glob("*.json.gz")))<len(read(JOB/"history/inputs.json")["plans"]):
            active()
            time.sleep(30)
        job("os1_fit",["complete"],"fit-complete")
    else:
        fit(sys.argv[1])
