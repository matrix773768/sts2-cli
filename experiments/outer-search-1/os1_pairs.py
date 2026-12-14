"""Residual co-occurrence hypotheses for persistent play. No future data at inference."""
from os1_fit import *
from itertools import combinations
from array import array


def pair_fit():
    dest=JOB/"fits/pair"
    source=JOB/"fits/complete/fitted.json"
    base=read(source)
    paths=[open_pin(p) for p in read(open_pin(base["inputs"]))]
    stats=np.load(open_pin(base['normal']))
    width=len(base["names"])
    gram=stats['gram']
    penalty=np.ones(len(gram))*120
    penalty[:width*3]=np.repeat([350.,130.,70.],width)
    penalty[width*3:width*6]=penalty[:width*3]
    beta=np.linalg.solve(gram+np.diag(penalty),stats['targets'])[:,0]
    del gram
    idx={k:i for i,k in enumerate(base["names"])}
    cardnames=sorted(k for k,n in base["chosen"].items() if n>=300 and k!='-')
    keys={k:i for i,k in enumerate(cardnames)}
    m=len(keys)
    items=array('I')
    offsets=[0]
    targets=[]
    memo={}
    seen=set()
    for group,seed,y,reach,first,menus in stream(paths):
        prev=-1
        for a,f,h,d,options,b,i,p in menus:
            # First menu after each preselected progress boundary. No dependence on the end of the run.
            stage=sum(f>=k for k in (6,11,16,21,26))
            if stage==0 or stage==prev:
                continue
            prev=stage
            token=(seed,stage,tuple(d))
            if token in seen:
                continue
            seen.add(token)
            members=sorted(keys[k] for k in d if k in keys)
            if len(members)<2:
                continue
            # De-duplicate repeats of the same pair inside a single public state.
            pairs={u*m+v for u,v in combinations(members,2)}
            if len(targets)%4096==0:
                active()
            items.extend(sorted(pairs))
            offsets.append(len(items))
            card,level=options[i]
            x=beta[6*width+min(f,31)]+beta[6*width+32+base["groups"][group]]*.75
            x=4*x+sum(b0*v for b0,v in zip(beta[-12:],[4*h,3*h*h,level,(a-1)*level,max(0,len(d)-12)/4,1,
                             (a-1)*h*4,(a-1)*h*h*3,(a-1)*len(d)/5,len(options),i==b,(a-1)*(i==b)]))
            if a not in memo:
                memo[a]=beta[:3*width]+.7*(a-1)*beta[width*3:width*6]
            weights=memo[a]
            x+=sum(weights[idx[k]] for k in d if k in idx)
            if card in idx:
                x+=weights[width+idx[card]]
            if p:
                x+=sum((int(j==i)-p[j])*weights[2*width+idx[k]] for j,(k,l) in enumerate(options) if k in idx)
            targets.append(y-x)
    ids=np.frombuffer(items,dtype=np.uint32).astype(np.intp)
    lengths=np.diff(offsets)
    group=np.repeat(np.arange(len(targets)),lengths)
    n=m*m
    y=np.asarray(targets)
    count=np.bincount(ids,minlength=n)
    def transpose(v):
        return np.bincount(ids,weights=v[group],minlength=n)
    def predict(w):
        return np.bincount(group,weights=w[ids],minlength=len(targets))
    lam=200.
    # Preconditioned conjugate gradients on sparse pair indicators.
    w=np.zeros(n)
    r=transpose(y)
    z=r/(lam+count)
    v=z.copy()
    history=[]
    init=np.linalg.norm(r)
    for j in range(45):
        av=transpose(predict(v))+lam*v
        step=(r@z)/(v@av)
        w+=step*v
        new=r-step*av
        history.append(float(np.linalg.norm(new)/init))
        if history[-1]<1.e-6:
            break
        zn=new/(lam+count)
        v=zn+v*((new@zn)/(r@z))
        r,z=new,zn
    assert np.isfinite(w).all()
    block={}
    for i,k in enumerate(cardnames):
        # Marginal change of presence pairs; diagonal activates on the second copy.
        for j,t in enumerate(cardnames[i:],i):
            e=i*m+j
            if count[e]>=32:
                block.setdefault(k,{})[t]=round(float(w[e]),7)
                block.setdefault(t,{})[k]=block[k][t]
    save(dest/"matrix.json",dict(table=block,n=len(targets),pairs=len(ids),count=count.tolist(),cardnames=cardnames,
        history=history,source=pin(source),ridge=lam))
    print('pairs',len(targets),len(ids),m,int((count>=32).sum()),history[-1],flush=True)


if __name__=="__main__":
    pair_fit()
