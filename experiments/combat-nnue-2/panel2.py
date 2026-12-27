"""Independent DEV clusters. Only public construction can affect eligibility."""
from env2 import *

def pool():
    guard()
    t=base()
    v=t.access.load_dev()
    taken=t.owners()
    prior=set()
    for f in sorted(t.OUT.glob('*/lock.json')):
        z=read(f)
        prior.update(z.get('ids',[]))
        prior.update(x['rank'] for x in z.get('sample',[]))
    prior.update(i for g in t.roots('plan').values() for i in g)
    taken.update(t.donor(x) for x in t.get(sorted(prior)))
    prior1={r['donor'] for r in t.csvread(ROOT/'docs/combat-nnue-1/EXEC.csv')}
    assert len(prior1)==26 and prior1<=taken
    start=set(taken)
    ids=t.bucket('nnue2-dev-v1',11,7,taken)
    idx=dict(zip(ids,range(len(ids))))
    assert len(idx)==len(ids)
    rows=[]
    for r,q,_ in t.verify_all(set(ids)):
        t.access.require_dev(v,r['entry'],r['donor'])
        assert t.donor(r) not in start and q.x[121]==q.init[124]
        if q.x[121]: continue
        rows.append(dict(**t.info([r])[0],code=list(q.code),state=list(q.init),hp=q.hp if hasattr(q,'hp') else r['start'][2],
               multi=sum(q.x[k]>0 for k in (0,1,2,57,233))>1,cards=r['cards'],pots=r['pots']))
    rows.sort(key=lambda x:idx[x['rank']])
    assert len(rows)==len({r['donor'] for r in rows})
    print(len(start),len(ids),len(rows),Counter(r['room'] for r in rows),min(Counter(r['enemy'] for r in rows).values()))
    stages={}
    # Stratified in public encounter order. S used for engineering only.
    for name,n,w in [('S',3,2),('M',22,8),('L',88,24),('R',44,8)]:
        part=[]
        for room,k in [('Normal',n),('Weak',w)]:
            pool=[r for r in rows if r['room']==room]
            if name=='S':pool.sort(key=lambda x:number('S',x['key']))
            part.extend(pool[:k])
            assert len(pool)>=k
        for r in part:rows.remove(r)
        stages[name]=part
    save('dev.gz',dict(frame=ids,excluded=sorted(start),groups=stages))
    print({k:len(v) for k,v in stages.items()})
if __name__=='__main__':pool()
