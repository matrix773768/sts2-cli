"""Batched reference for synthetic TRAINING and sealed evaluation only.
Never import into the solver. In public data, expose only X, y and allowed edges.
A valid formula is one row [family, a,b,c,d, op0,op1,op2, threshold].
Uses no global RNG. Cases 3 and 4 are reserved for independent evaluation.
"""
import numpy as np
PREFIX = (1,2,4,8,16,24,32,64,128)

def draw(rng,n,family):
    if family not in range(5) or n<1:
        raise ValueError("family or batch")
    cols=rng.random((n,8)).argsort(axis=1)[:,:4]
    ops=rng.integers(0,5,(n,3))
    t=rng.integers(1,9,n)
    if family==1:
        repeat=rng.random(n)<.25
        cols[repeat,3]=cols[repeat,0]
    return np.column_stack((np.full(n,family),cols,ops,t)).astype(np.int64)

def _op(a,b,k):
    return np.choose(k,(a+b,a*b,np.minimum(a,b),np.maximum(0,a-b),np.maximum(0,b-a)))

def evaluate(f,x):
    f=np.asarray(f,dtype=np.int64)
    x=np.asarray(x,dtype=np.int64)
    if x.ndim!=3 or x.shape[-1]!=8 or f.shape!=(len(x),9):
        raise ValueError("expected (B,9) and (B,M,8)")
    if (x<0).any() or (x>9).any() or (f[:,0]<0).any() or (f[:,0]>4).any():
        raise ValueError("out of range")
    if (f[:,1:5]<0).any() or (f[:,1:5]>7).any() or (f[:,8]<1).any() or (f[:,8]>8).any():
        raise ValueError("column or threshold")
    a,b,c,d=np.take_along_axis(x,f[:,None,1:5],axis=2).transpose(2,0,1)
    k,i,j,l,t=[f[:,s,None] for s in (0,5,6,7,8)]
    ab=_op(a,b,i)
    return np.choose(k,(
        ab,
        _op(_op(ab,c,j),d,l),
        np.where(d>=t,ab,c+t),
        _op(ab,_op(c,d,j),l),
        a//(b+1)+c))

def observations(rng,n,mode,m=128):
    """Rows apply to every family. Parent and changed column both -1 if unknown."""
    if mode not in ('R','I','M') or not 1<=m<=128:
        raise ValueError("mode or length")
    x=rng.integers(0,10,(n,m,8))
    parent=np.full((n,m),-1,dtype=np.int64)
    col=parent.copy()
    if mode=='R':return x,parent,col
    # Each 4-row block has one background and three distinct one-column changes.
    groups=(m+3)//4
    use=np.ones((n,groups),dtype=bool) if mode=='I' else rng.random((n,groups))<.5
    choices=rng.random((n,groups,8)).argsort(axis=2)[:,:,:3]
    for off in (1,2,3):
        i,j=np.nonzero(use)
        keep=(4*j+off)<m
        i,j=i[keep],j[keep]
        r=4*j+off
        h=choices[i,j,off-1]
        x[i,r]=x[i,4*j]
        x[i,r,h]=(x[i,r,h]+rng.integers(1,10,len(i)))%10
        parent[i,r]=4*j
        col[i,r]=h
    return x,parent,col

def interventions(rng,f,q=8):
    """Public queries only: background, which columns and their proposed values.
    Independent label side: f00, f10, f01, f11, delta_i, delta_j, interaction.
    """
    n=len(f)
    x=rng.integers(0,10,(n,q,8))
    ids=rng.random((n,q,8)).argsort(axis=2)[:,:,:2]
    new=(np.take_along_axis(x,ids,axis=2)+rng.integers(1,10,ids.shape))%10
    variants=[]
    for mask in (0,1,2,3):
        z=x.copy()
        for j in (0,1):
            if mask & (1<<j):
                np.put_along_axis(z,ids[:,:,j:j+1],new[:,:,j:j+1],axis=2)
        variants.append(evaluate(f,z))
    a,b,c,d=variants
    labels=np.stack([a,b,c,d,b-a,c-a,d-b-c+a],axis=2)
    return (x,ids,new),labels

def compare(f,x,y,i,j,h):
    """Ordered pairs of observed rows. h is a candidate column for each pair.
    Returns changed mask, forward and reverse comparison errors, both effects.
    """
    i,j,h=[np.asarray(v) for v in (i,j,h)]
    if not (i.shape==j.shape==h.shape and i.ndim==2 and len(i)==len(f)):
        raise ValueError("expected three arrays with shape B x pairs")
    if (h<0).any() or (h>7).any() or any((v<0).any() or (v>=x.shape[1]).any() for v in (i,j)):
        raise ValueError("invalid row or column")
    idx=np.arange(len(f))[:,None]
    a=x[idx,i].copy()
    b=x[idx,j].copy()
    aa=x[idx,i,h]
    bb=x[idx,j,h]
    np.put_along_axis(a,h[...,None],bb[...,None],axis=2)
    np.put_along_axis(b,h[...,None],aa[...,None],axis=2)
    ya=y[idx,i]
    yb=y[idx,j]
    fa=evaluate(f,a)
    fb=evaluate(f,b)
    return aa!=bb,np.abs(yb-fa),np.abs(ya-fb),fa-ya,fb-yb
