"""Recount and recheck selected answers using independent vector operations."""
import csv,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from itertools import combinations
import numpy as np
root=Path(sys.argv[1] if len(sys.argv)>1 else 'first')
data=json.loads((root/'env.json').read_text())
keys=data['atoms']
assert len(keys)==140
q=[(i,j,s) for i,j in combinations(range(140),2) if len(set(keys[i][:2]+keys[j][:2]))==4 for s in range(5)]
assert len(q)==26250
def calc(x,y,k):
    if k==0:return x+y
    if k==1:return x*y
    if k==2:return np.minimum(x,y)
    if k==3:return (x-y).clip(0)
    return (y-x).clip(0)
def label(x,p):
    def atom(a):
        i,j,k=keys[a]
        return calc(x[i],x[j],k)
    i,j,k=q[p];return calc(atom(i),atom(j),k)
names='fixed random10 library corr library_corr net library_net'.split()
if data['seed']==20261252:names+=['rotate_corr','rotate_net']
res={}
with (root/'runs.csv').open() as f:
    for a,k,i,name,g,p,r,y in list(csv.reader(f))[1:]:
        key=(int(a),int(k),int(i),name)
        assert key not in res and name in names
        res[key]=tuple(map(int,(g,p,r,y)))
assert len(res)==16*3*32*len(names)
for e in data['envs']:
    a=e['env']; rng=np.random.default_rng(data['seed']+a)
    while True:
        hidden=rng.choice(140,10,replace=False)
        layer=np.array([int(i in hidden)+int(j in hidden) for i,j,_ in q])
        if min(np.bincount(layer,minlength=3))>=32:break
    assert list(hidden)==e['hidden']
    pairs=[(i,j,op) for i in range(140) for j in range(8) if j not in keys[i][:2] for op in range(5)]
    width=len(pairs)
    I,J,O=np.array(pairs).T
    freqs=Counter()
    for h in hidden:
        for v in rng.choice(np.flatnonzero(I==h),20,replace=False):
            x=rng.integers(0,10,(8,56))
            z=np.array([calc(x[i],x[j],op) for i,j,op in keys])
            target=calc(z[h],x[J[v]],O[v])
            live=np.arange(width)
            for l,r in [(0,3),(3,56)]:
                ok=[]
                for op in range(5):
                    group=live[O[live]==op]
                    check=calc(z[I[group],l:r],x[J[group],l:r],op)
                    ok.extend(group[np.all(check==target[l:r],axis=1)])
                live=np.array(ok,dtype=int)
            if len(set(I[live]))==1:
                freqs[int(h)]+=1
                rng.choice(139,12,replace=False)
    assert freqs==Counter({int(k):v for k,v in e['frequencies'].items()})
    rng.permutation(140)
    assert list(rng.choice(140,10,replace=False))==e['random']
    fixed=rng.permutation(len(q))
    for k in (2,1,0):
        for i,g in enumerate(rng.choice(np.flatnonzero(layer==k),32,replace=False)):
            x=rng.integers(0,10,(8,152));gold=label(x,g)
            for name in names:
                gi,p,r,score=res[a,k,i,name]
                assert gi==g and 0<=r<=512
                if r:
                    assert p>=0 and (name!='fixed' or fixed[r-1]==p)
                    pred=label(x,p)
                    assert np.array_equal(gold[:24],pred[:24])
                    assert np.array_equal(gold[24:],pred[24:])==bool(score)
                else:assert p==-1 and score==0
print('Rechecked 3200 teaching cases and',len(res),'selected-result records.')
def val(k,name,b):
    return np.array([sum(y and 0<r<=b for (g,p,r,y) in (res[a,k,i,name] for i in range(32))) for a in range(16)])
rng=np.random.default_rng(78173);ix=rng.integers(0,16,(10000,16))
for k in (2,1,0):
    for m in names:
        print(k,m,*(val(k,m,b).sum() for b in (8,32,128,512)), 'wrong32',sum(not y and 0<r<=32 for (a,l,i,n),(g,p,r,y) in res.items() if l==k and n==m))
    for n,m in [('library','random10'),('library_net','library_corr'),('net','corr'),('library_net','net'),('library_net','library')]:
        d=(val(k,n,32)-val(k,m,32))*100/32
        print(k,n,m,'diff pp',round(d.mean(),2),'95%',np.round(np.quantile(d[ix].mean(1),[.025,.975]),2),'positive/negative',(d>0).sum(),(d<0).sum())

if 'rotate_net' in names:
    for n,m in [('rotate_net','net'),('rotate_net','library_net'),('rotate_net','rotate_corr')]:
        for k in [[2],[1],[0],[2,1,0]]:
            d=np.mean([val(j,n,32)-val(j,m,32) for j in k],axis=0)*100/32
            print(k,n,m,'diff pp',round(d.mean(),2),'95%',np.round(np.quantile(d[ix].mean(1),[.025,.975]),2),'positive/negative',(d>0).sum(),(d<0).sum())
