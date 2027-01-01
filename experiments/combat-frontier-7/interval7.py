"""Sensitivity on a fixed candidate pair. The unit of resampling is the entire donor."""
from hub7 import *
import numpy as np
def estimate(record,scope,who,seed=710032):
    group=[r for r in record if scope=='all'or r['scope']==scope]
    rows=sorted(set(who[r['id']]for r in group));n=len(rows)
    items=np.zeros((n,10))
    for r in group:
        t=float(r['truth'])
        regret=lambda m:max(0.,t)-float(float(r[m])>1.e-5)*t
        items[rows.index(who[r['id']])]+=np.asarray([1.,*[regret(m)for m in ('R0','R14','Mix0','Mix14','R6','Mix6','D0','C0')],
            abs(float(r['replica1'])-float(r['replica2']))])
    rng=np.random.default_rng(seed)
    boot=rng.multinomial(n,[1/n]*n,20000)@items
    result=[]
    for k,arm,base in [('attack','R14','R0'),('blend','Mix14','Mix0'),('control','Mix0','R0'),
        ('setup','R6','R0'),('controlSetup','Mix6','Mix0'),('deep','D0','Mix0'),('recovered','Mix0','C0')]:
        names=['weight','R0','R14','Mix0','Mix14','R6','Mix6','D0','C0']
        def diff(v):return (v[...,names.index(base)]-v[...,names.index(arm)])/v[...,0]
        d=diff(items.sum(axis=0))
        lower,upper=np.quantile(diff(boot),[.025,.975])
        ca=sum(float(x[arm+'_ns'])for x in group);cb=sum(float(x[base+'_ns'])for x in group)
        result.append(dict(scope=scope,method=arm,base=base,n=len(group),donors=n,gain=float(d),lo=float(lower),hi=float(upper),
            relative=ca/cb,near=int(max(ca,cb)<=1.10*min(ca,cb)),referenceMs=st.fmean(float(r['strong_ns'])for r in group)/1.e6,
            splitMAE=items[:,9].sum()/len(group)))
    return result
def insurance():
    assert get(H/'jobs/checkextraOracle.json')['states']['samples']==249*160
    who={r['id']:r['donor'] for r,b in panel('hard')}
    observed=read('CANDIDATES')
    assert len(observed)==249
    reports=[v for name in ['ordinary','extra','all']for v in estimate(observed,name,who)]
    table('PAIR_CI',reports)
    for r in reports:
        if r['scope']=='all' or r['method']=='Mix14':
            print(r['scope'],r['method'],r['base'],*(round(r[k],4)for k in ('gain','lo','hi','relative')))
    stamp('PHASE3B',dict(verdict='No demonstrated gain at matched cost of replacing combo by attack/deadline/setup. Keep conditional neural + combo. Initial Mix14 advantage did not carry over.',
         orientation='positive means lower regret than base, in conditional HP for a single pair. 20k donor resamples, PC teacher approximate.',
         changes='Zero change to scoring. Two RAM interruptions retained. ExtraOracle completed in fixed chunks before aggregation.'),
         extra=[H/'memory.json',H/'secondMemory.json',H/'jobs/checkextraOracle.json',D/'CANDIDATES.csv',D/'PRICE.csv',D/'PAIR_CI.csv'],
         modules=['interval7.py','reopen7.py','resume7.py'])
if __name__=='__main__':insurance()
