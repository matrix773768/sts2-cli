"""Synthetic checks and a disjoint split of the engineering fold only."""
from rp_pack10 import *
from diagnostics10 import *
from copy import deepcopy

def independent(ctx,contrasts):
    indices=defaultdict(list)
    for t in contrasts:indices[question(t)].append(t)
    n=0
    for meta,hist,models,a,b in ctx:
        tested=indices[question(meta)]
        for m in models:
            result=evaluate_root(dict(zip(TREE,m['values'][:84])),values(a),values(b),hist)
            for method,control,f in [('D3','D1','model_gain'),('X','G','measured_gain'),
                ('X','D3','measured_vs_model'),('D3','history','vs_history')]:
                match=[t for t in tested if t['method']==method and t['control']==control and
                    ((method,control)==('X','G') or (t['run'],t['arm'])==(m['run'],m['arm']))]
                assert len(match)==2 and abs(fmean(t['delta'] for t in match)-result[f])<1.e-10
            for d in ('D1','D2','D3'):
                assert list(result['picks'][d])==m['picks']['3'][d]['path']
            n+=1
    return n

def split10():
    source=observe('PN')
    parts=[]
    for j,g in enumerate(['A','B']):
        x=deepcopy(source)
        x['g']=g
        for block in x['blocks']:
            for sub in block['shards']:
                sub['rows']=[r for r in sub['rows'] if r['k']//2==j]
                for r in sub['rows']:r['k']%=2
                sub['task']['n']=2
        parts.append(x)
    return parts
def test_tables():
    data=setup('pilot')
    a,b=split10()
    test=test10()
    ctx=list(context(data,a,b))
    da=discovery(a,[1,2]);db=discovery(b,[1,2])
    names=['A','B']
    out=measured_tables(ctx,da+db,names,[1,2])
    n=independent(ctx,out['comparisons'])
    assert n==36
    trend=diag_tables(ctx,names,da+db,2,'N')
    assert all(abs(r['total']-r['gain_first']-r['gain_after_first'])<1.e-8 for r in trend['suffix'])
    noise=noise_tables(ctx,data,frozen('scales.json'),109701)
    w=next(r for r in noise['noise_summary'] if r['test']=='both' and r['arm']=='M999-N' and
           not r['rate'] and r['scope']=='all')
    v=next(r for r in out['paired'] if r['arm']=='M999-N' and r['method']=='D3' and r['control']=='D1' and
            r['test']=='both' and r['scope']=='all' and r['run']=='mean')
    assert abs(w['delta']-v['delta'])<1.e-9
    # Permute the test-fold leaf values without changing a single discovery action.
    permuted=deepcopy(b)
    for block in permuted['blocks']:
        for sub in block['shards']:
            labs=[r['net'] for r in sub['rows']][::-1]
            for row,y in zip(sub['rows'],labs):row['net']=y
    assert db!=discovery(permuted,[1,2])
    changed=list(context(data,a,permuted))
    _,cmp=pick_rows(changed,da+discovery(permuted,[1,2]),names,2)
    def encoded(x):return [(r['path'],r['ref']) for r in x if r['test']=='B']
    assert encoded(cmp)==encoded(out['comparisons'])
    bad=deepcopy(a)
    bad['blocks'][0]['audit']['ok']=False
    assert len(list(context(data,bad,b)))==3
    bad=deepcopy(a)
    bad['blocks'][0]['shards'].pop()
    try:table(bad)
    except AssertionError:pass
    else:raise AssertionError('incomplete table accepted')
    assert rank([1,2,3],[3,2,1])['direction']==0 and rank([1]*4,[0,1,2,3])['direction']==.5
    assert sum(1 for k in seq(3) if k[0]==0)==16
    return dict(unit=test,reference=n,split='old dev PN, keys 0-1 vs 2-3 only',controlled=True,quarantine=True,
                world_delta=v['delta'],sensitivity=w['delta'])
if __name__=='__main__':
    gate(100000000,False)
    report=test_tables()
    put('checks.json',report)
    print(report)
