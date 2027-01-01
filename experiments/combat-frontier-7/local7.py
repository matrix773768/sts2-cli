"""Local estimates condition on first differences and use a common continuation.
This file reports development results only. Keep recurrent entrances together."""
from scores7 import *
def estimator(rows,fields,draws=20000,seed=72819):
    donors=sorted({r['donor'] for r in rows})
    n=len(donors)
    a=np.zeros((n,1+len(fields)),dtype=float)
    for r in rows:a[donors.index(r['donor'])]+=[1.]+[float(r[k])for k in fields]
    b=np.random.default_rng(seed).multinomial(n,[1./n]*n,draws)@a
    return [(k,a[:,i].sum()/len(rows),*np.quantile(b[:,i]/b[:,0],[.025,.975]))for i,k in enumerate(fields,1)]
def run():
    marg=read('MARGINAL');cohort=read('FOUR_WAYS')
    assert len(marg)==len(cohort)==114
    registry=load(H/'combatPairs.json')['rows']
    trial=[];signal=[];cellular=[]
    for i,(a,b,r)in enumerate(zip(marg,cohort,registry,strict=True)):
        assert a['id']==b['id']==r['id']and a['idx']==str(i)
        assert a['beforeHP']==b['FF']and a['afterHP']==b['PP']
        assert int(b['realized'])==int(b['PP'])-int(b['FF'])==float(b['symmetricInitial'])+float(b['symmetricLater'])
        samples=load(W/'marginal'/f'{i:04}.gz')['samples']
        assert len(samples)==48
        mean=fmean(y['hp']-x['hp']for x,y in samples)
        assert mean==float(a['delta'])
        trial.append(dict(a,**{k:b[k]for k in ('donor','initIfF','initIfP','interaction','symmetricInitial','symmetricLater')},
            win=fmean(y['win']-x['win']for x,y in samples),observedWin=int(int(a['afterHP'])>0)-int(int(a['beforeHP'])>0)))
    data=load(H/'signalPairs.json')['rows']
    for r in read('SIGNAL'):
        r1=data[int(r['idx'])]
        assert r1['id']==r['id']and r['key']==r1['key']
        signal.append(dict(r,donor=r1['donor']))
    unique=list({r['key']:r for r in signal}.values())
    def emit(scope,rows,stats):
        for k,q,lo,hi in estimator(rows,stats):
            cellular.append(dict(scope=scope,n=len(rows),donors=len(set(r['donor']for r in rows)),field=k,
                avg=q,low=lo,high=hi,total=sum(float(r[k])for r in rows)))
        print(scope,len(rows),*[round(q['avg'],4)for q in cellular if q['scope']==scope])
    for scope in ['all',*HARD]:
        z=[q for q in trial if scope=='all'or q['cell']==scope]
        emit('initial_'+scope,z,('delta','win','realized','observedWin','initIfF','initIfP','symmetricInitial','symmetricLater','interaction'))
    emit('small_margin',[t for t in trial if t['threshold']=='True'],('delta','realized','symmetricInitial','symmetricLater'))
    emit('other_margin',[t for t in trial if t['threshold']!='True'],('delta','realized','symmetricInitial','symmetricLater'))
    emit('signal_unique',unique,('delta',))
    emit('signal_occurrences',signal,('delta','realized'))
    table('LOCAL',cellular)
if __name__=='__main__':run()
