"""Exploratory decomposition of the complete 4x4x4 terminal cube.
No candidate is selected here. Inputs are frozen, depth-three leaves only.
"""
from metrics10 import *

def components(y):
    x=np.array([y[p] for p in LEAVES],dtype=np.float64).reshape(4,4,4)
    x-=x.mean()
    main=sum(x.mean(axis=tuple(i for i in range(3) if i!=j),keepdims=True) for j in range(3))
    residual=x-main
    assert abs(float((main*residual).mean()))<1.e-8
    return {'all':x,'additive':main,'remainder':residual}

def energy(a,b):
    # Dot products of the centered scores. Do not truncate negative estimates.
    return float((a*b).mean())

def split_check():
    additive={p:p[0]+3*p[1]-5*p[2] for p in LEAVES}
    product={p:(p[0]-1.5)*(p[1]-1.5) for p in LEAVES}
    s=components(additive);r=components(product)
    assert not s['remainder'].any() and not r['additive'].any()
    assert energy(r['all'],r['all'])>0 and energy(s['all'],r['all'])==0
    assert energy(s['all'],-s['all'])<0

def shape_tables(ctx):
    split_check()
    rows=[];summary=[]
    for meta,_,models,a,b in ctx:
        v,w=components(values(a)),components(values(b))
        for k,x in v.items():
            y=w[k]
            shared=energy(x,y)
            noise=energy(x-y,x-y)/4
            observed=energy((x+y)/2,(x+y)/2)
            assert abs(observed-shared-noise)<1.e-8
            rows.append(dict(**meta,arm='measured',run=0,part=k,observed=observed,
                shared=shared,noise=noise,share=None))
        for m in models:
            f=components(dict(zip(TREE,m['values'][:84],strict=True)))
            total=energy(f['all'],f['all'])
            for k,x in f.items():
                val=energy(x,x)
                rows.append(dict(**meta,arm=m['arm'],run=m['run'],part=k,observed=val,
                    shared=None,noise=None,share=val/total if total>0 else None))
    for (arm,k),r in groups(rows,['arm','part']).items():
        for s,q in scope(r):
            field='shared' if arm=='measured' else 'share'
            summary.append(dict(arm=arm,part=k,scope=s,metric=field,**summarize(q,field),
                observed=wa(q,'observed'),noise=wa(q,'noise')))
    return dict(cube=rows,cube_summary=summary)
