"""Re-evaluate every instruction tape with second interpreter, independently score rules over bitmask subsets."""
from lab import *
from audit_exam import replay
from api import EMPTY,LOOK
from tournament import setup
from numbers_io import forms
from integer_check import truth,execute
from challenge_verify import expr
OUT=D/'compose'
def construct():
    x,p,a,y=setup()
    allocation=js(OUT/'allocation.json')
    assert np.array_equal(np.random.default_rng(981774).permutation(720),np.ravel(allocation))
    rows=[];target=[]
    for group,samples in zip(allocation,unpack(OUT/'frames.gz'),strict=True):
        for (s,e,t,_,cards),tasks in samples:
            n=len(cards)
            m=np.array([[int(k>>j&1) for j in range(n)]for k in range(1,2**n)])
            u=np.asarray(cards).T
            items=np.array([truth(forms(x[k][0])[x[k][2]],p[k],u)for k in group]+[np.zeros(n,np.int64)])
            for name,q,obs,(i,j,k,r,g,d,f)in tasks:
                z,b=items[i],items[j]
                v=(z,z+b,z-b,np.clip(z-b,0,None),z,[b,z][obs])[r]
                pick=(m.sum(1)>=1 if d else m.sum(1)==1)
                if g in [1,3]:pick&=m@u[16]<=e
                if g>=2:pick&=m@items[k]>=t
                def reduce(values):
                    vec=m[pick]@values
                    return int((np.max,np.min,np.sum,np.ptp)[f](vec))
                score=EMPTY if not pick.any()else reduce(v)-(reduce(b) if r==4 else 0)
                target.append(score);rows.append(([s,e,t,obs,cards],tuple(q),r==5))
    return np.array(target),rows,a.astype(np.int64),y,allocation
def recheck(key,path,a,y,order):
    mode,rule,step=key.split('-')
    d=D/'tournament'/mode
    if rule=='short':
        refs=[]
        for j in range(0,720,48):
            for z in unpack(d/'final'/f'{j}.gz')['rows']:
                refs.append(expr(z['stages'][step][2][0],a[len(refs)]))
        refs=np.array(refs)
    else:refs=execute(get_np(d/(step+'.npz'))['warm'],a,True)[0]
    def val(term,w):
        if isinstance(term,int):return w[order[term]]
        t,l,r=term
        lhs,rhs=val(l,w),val(r,w)
        return [lhs+rhs,lhs*rhs,np.maximum(lhs-rhs,0)][t]
    mapped=np.stack([val(term,w)for term,w in zip(path,a,strict=True)])
    assert np.array_equal(refs,mapped)
    return (refs[:,192:]==y[:,192:]).all(1)
def audit():
    z=js('composition-account.json');t,rows,a,y,groups=construct()
    assert z['oracle']==fh(OUT/'upper.npz')
    v=get_np(OUT/'upper.npz')
    assert np.array_equal(t,v['target'])and (v['meters'][:,1]==0).all()and np.array_equal(t,v['meters'][:,0])
    assert z['submitted']==fh(OUT/'submitted.json') and z['report']==fh('tables/composition-results.csv')
    assert z['contrasts']==fh('tables/composition-contrasts.csv')
    assert z['lock']==fh('composition-lock.json')
    order=js(D/'weak/evidence-map.json')['column']
    results=readtab('composition-results')
    match={};checks=0;extra=[]
    for r in js(OUT/'submitted.json')['receipts']:
        key='{mode}-{rule}-{n}'.format(**r)
        f=OUT/'actions'/(key+'.gz')
        assert fh(f)==r['actions'] and r['former']==3408
        item=unpack(f);known=recheck(key,item['models'],a,y,order)
        seen={};meters=[]
        for j,((w,q,flag),code)in enumerate(zip(rows,item['codes'],strict=True)):
            assert flag==(code[:1]==[LOOK])
            instance=(j//90,q,w[3] if flag else None)
            assert seen.setdefault(instance,code)==code
            meters.append(replay(code,w))
        checks+=len(meters)
        f=OUT/'evaluated'/(key+'.npz')
        assert fh(f)==z['scores'][key]
        m=np.array(meters)
        assert np.array_equal(m,get_np(f)['meters'])
        win=(m[:,0]==t)&(m[:,1]==0)
        strict=win.reshape(240,18,5)[:,:,2:].all((1,2))
        knowledge=known[groups].sum(1)
        for j in range(4):
            keep=knowledge==j
            extra.append(dict(method=key,solved=j,n=keep.sum(),three_perfect=strict[keep].sum(),all_perfect=win.reshape(240,90)[keep].all(1).sum()))
        match[key]=win.reshape(240,18,5)[:,:,2:]
        for row in [r for r in results if r['method']==key]:
            take=[j for j in range(len(rows))if j%5 in dict(single={0},double={1},together={2},switch={3,4},three={2,3,4},all=set(range(5)))[row['section']]]
            d=m[take];ok=win[take]
            fields=dict(n=len(d),correct=ok.sum(),invalid=np.count_nonzero(d[:,1]),empty=(t[take]==EMPTY).sum(),empty_ok=np.sum(ok&(t[take]==EMPTY)),all_ok=ok.reshape(240,-1).all(1).sum(),steps=d[:,2].sum(),reads=d[:,3].sum(),cells=d[:,4].sum(),work=d[:,5].sum())
            assert all(int(row[k])==u for k,u in fields.items())
        safety()
    for row in readtab('composition-contrasts'):
        a,b=[match[row[k]]for k in ('first','second')]
        fn=np.all if row['metric']=='strict'else np.mean
        delta=fn(a,(1,2)).astype(float)-fn(b,(1,2))
        assert abs(delta.mean()-float(row['estimate']))<1e-12
        assert (delta>0).sum()==int(row['benefit'])and (delta<0).sum()==int(row['loss'])
    assert len(match)==36 and checks==777600
    print(put('composition-verified.json',dict(ledger=fh('composition-account.json'),replay=checks,projections=720*36,truth=len(t),joint=table('composition-joint',extra))))
if __name__=='__main__':
    with job('compose-check'):audit()
