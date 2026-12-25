from fight4 import *
from statistics import mean,median
def p95(x):return sorted(x)[math.ceil(.95*len(x))-1]
def boot(i,order0):
    import numpy as np
    rng=np.random.Generator(np.random.PCG64(44000+i))
    indices=[]
    for g in roots(i):
        idx=[j for j,row in enumerate(order0)if row[2]==rid(g)]
        assert len(idx)*len(roots(i))==len(order0)
        indices.append(rng.choice(idx,(5000,len(idx)),replace=True))
    return np.hstack(indices)
def stats(arr,idx):
    import numpy as np
    v=np.array(arr);m=v[idx].mean(1)
    lo,hi=np.quantile(m,[.025,.975])
    return dict(mean=float(v.mean()),lo=float(lo),hi=float(hi))
def summary():
    design=read(K/'design.json')['paired'];assert len({p[0]for p in design})==len(design)
    panel=[];pairs=[];balances=[];traces=[]
    for i in order:
        people=[r for r in design if r[1]==i]
        idx=boot(i,people);n=len(people)
        cells={};costs={}
        for a in g2:
            x=[read(dst(s,i,a))for s,j,k,h in people]
            for (s,j,k,h),row in zip(people,x,strict=True):
                ck=read(dst(s,i,a,'cold'))
                for arm in 'PW':
                    w=row[arm]
                    assert ck[arm][:3]==[w['digest'],w['history'],w['loss']]
                    assert w['k']==k and w['n']==seed(s,i,a)
                    traces.append(dict(i=i,a=a,arm=arm,s=s,root=k,loss=w['loss'],win=w['win'],wall_s=w['time']['wall'],cpu_s=w['time']['cpu']/1e9,turns=w['c'].get('E',0)+w['win'],digest=w['digest']))
            for arm in 'PW':
                rows=[v[arm]for v in x];d=[v['loss']for v in rows];dead=sum(1-v['win']for v in rows)
                wall=[v['time']['wall']for v in rows];cpu=[v['time']['cpu']/1e9 for v in rows]
                cells[a,arm]=d;costs[a,arm]=dead
                panel.append(dict(i=i,a=a,deck=DECKS[a],arm=arm,masters=n,per_root=n//len(roots(i)),deaths=dead,unknown=0,scope='censored'if dead else 'all won',**stats(d,idx),wall_s=sum(wall),med_ms=1000*median(wall),p95_ms=1000*p95(wall),cpu_s=sum(cpu),turns=mean(v['c'].get('E',0)+v['win']for v in rows)))
            diff=[p-q for p,q in zip(cells[a,'P'],cells[a,'W'])]
            balances.append(dict(i=i,a=a,n=n,same_replay=sum(r['P']['digest']==r['W']['digest']for r in x),P_lower=sum(t<0 for t in diff),W_lower=sum(t>0 for t in diff),scope='censored'if any(costs[a,arm]for arm in 'PW')else 'all won',**stats(diff,idx)))
        for b,a in combinations(g2,2):
            for arm in 'PW':
                diff=[p-q for p,q in zip(cells[b,arm],cells[a,arm])]
                tot=costs[b,arm]+costs[a,arm]
                pairs.append(dict(i=i,before=b,after=a,arm=arm,masters=n,scope='censored'if tot else 'all won',before_dead=costs[b,arm],after_dead=costs[a,arm],**stats(diff,idx)))
    return dict(POLICY=panel,PAIRS=pairs,ARMS=balances,NATIVE=traces)
if __name__=='__main__':
    for k,v in summary().items():table(k,v);print(k,len(v))
