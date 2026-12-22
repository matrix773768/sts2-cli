"""Falsification using a nonadaptive, paid prefix. No scoring of models under unrequested counterfactuals."""
from lab import *
import sum_acquire as task
from itertools import combinations
RULES=('plain','clip','pairs','position','offset')
def score(y,requests,rule):
    values=y[:,requests]
    s=values.sum(-1)
    if rule=='plain':return s
    if rule=='clip':return s.clip(max=30)
    if rule=='pairs':
        k=(values>0).sum(-1)
        return s+3*k*(k-1)//2
    if rule=='position':return s+values[:,:,0]
    if rule=='offset':return s+4
    raise ValueError(rule)
def experiment():
    c,p,x,y,n=task.dataset(*task.SETTINGS)
    assert task.meta(c,p,x,y,n)==js('sum-lock.json')['meta']
    q=task.TOP/'44017-passive/receipt.npz'
    assert fh(q)==js(q.with_name('complete.json'))['receipt']
    prefix=get_np(q)
    cmd=prefix['queries'][0,:16].astype(int)
    assert np.all(prefix['queries'][:,:16]==cmd)
    raw=y[:,:16].astype('int64');blank=raw.shape[0]
    assert np.array_equal(score(raw,cmd,'plain'),prefix['answers'][:,:16])
    rng=np.random.default_rng(719477)
    # 16 additional tuples, all different as sets; variation in order and anchors.
    extra=[];used={tuple(sorted(z))for z in cmd}
    while len(extra)<16:
        a=rng.choice(16,4,False).tolist()
        f=tuple(sorted(a))
        if f not in used:extra.append(a);used.add(f)
    checks=np.array(extra)
    full=np.array(list(combinations(range(16),4)))
    # All choices in the first 16 rows except those already queried, in both forward and reverse order.
    test=np.array([a for a in full if tuple(a)not in used])
    audit=np.concatenate((test,test[:,::-1]))
    rows=[];examples={};asset={}
    for rule in RULES:
        b=score(raw,cmd,rule)
        first=b[:,:5].sum(1,keepdims=True)
        recovered=first-4*b[:,:5]
        inferred=np.column_stack((recovered,4*b[:,5:]-recovered[:,:3].sum(1,keepdims=True)))
        assert np.all(inferred[:,cmd].sum(2)==4*b)
        integer=(inferred%4==0).all(1)
        positive=(inferred>=0).all(1)
        exact=(inferred==4*raw).all(1)
        probe=score(raw,checks,rule)
        obj=inferred[:,checks].sum(-1)==4*probe
        # Physical vector may not be unique, even when all aggregations pass.
        prediction=(inferred[:,audit].sum(-1)==4*score(raw,audit,rule)).all(-1)
        asset[rule]=dict(support=b.tolist(),check=probe.tolist(),correct=prediction.tolist(),recovered4=inferred.tolist())
        for n in (0,1,4,16):
            accept=integer&positive&obj[:,:n].all(1)
            rows.append(dict(rule=rule,extra=n,n=blank,integer=integer.sum(),nonnegative=positive.sum(),accept=accept.sum(),true_atomic=exact.sum(),accepted_bad_atom=(accept&~exact).sum(),accepted_bad_aggregate=(accept&~prediction).sum(),accepted_ok_aggregate=(accept&prediction).sum(),correct_rejected=(exact&~accept).sum()))
            bad=np.where(accept&~exact)[0]
            if n==16 and bad.size:
                i=int(bad[0]);examples[rule]=dict(id=i,form=c[i],atom=raw[i].tolist(),recovered=(inferred[i]//4).tolist(),other_aggregate_correct=bool(prediction[i]))
        if rule=='plain':assert accept.all()and exact.all() and prediction.all()
        if rule=='offset':assert accept.all()and not exact.any()and prediction.all()
        safety()
    print(table('superposition',rows))
    h=put(D/'superposition/inputs.gz',asset)
    print(put('superposition.json',dict(data=fh('sum-lock.json'),receipt=fh(q),code=fh('superposition.py'),requests=cmd.tolist(),probe=extra,audit=len(audit),examples=examples,evidence=h)))
    for r in rows:print(r['rule'],r['extra'],r['accept'],r['accepted_bad_atom'],r['accepted_bad_aggregate'])
if __name__=='__main__':
    with job('aggregate-falsification'):experiment()
