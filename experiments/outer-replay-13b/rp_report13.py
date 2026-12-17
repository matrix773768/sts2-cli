"""Reconstruct full tensors using only locked decisions and double-read, FULL native results."""
from lab13b import *
from rp_table12 import table,emit,array,RES
from rp_native12 import done,files
from rp_second12 import dest
from collections import Counter
import numpy as np
import stats13b as analysis
from reference.replay13b_check import measure as reference,paired_gain
def panel(phase,depth):
    extent=4**depth
    b=fast(done(phase))
    a=fast(dest(phase))
    f=fast(files(phase))
    assert b['complete'] and a['source']==pin(done(phase)) and b['lock']==pin(files(phase))
    assert f['info']['predictions']==pin(JOB/'model/predictions.json.gz')
    output={};miss=[]
    for t,ref,v in zip(f['tasks'],b['refs'],a['results'],strict=True):
        x=output.setdefault((t['id'],t['enemy']),np.full((extent,4,2),np.nan))
        assert t['n']==4 and t['arms']=='N'
        blob=fast(open_pin(ref))
        if v[0] is None:
            assert ref['path'].endswith('.missing')
            miss.append(dict(id=t['id'],enemy=t['enemy'],phase=phase,count=blob['n'],reason=blob['reason']))
            continue
        assert t==blob['t']
        for row,label in zip(blob['rows'],v[0],strict=True):
            i=sum(z*4**j for j,z in enumerate(t['moves'][row['a']][::-1]))
            j=row['k']
            assert np.isnan(x[i,j]).all() and label==[row['net'],1-row['won']]
            x[i,j]=label
    return output,miss
def pack(kind,arms):
    tree=kind=='transfer'
    depth=3 if tree else 1
    z=fast(JOB/'model/predictions.json.gz')
    r=z['predicted']
    indices={v['q']['id']+'|'+(v['q']['enemy'] if tree else ''):v for v in r['data'][kind]['rows']}
    folds=[];miss=[]
    for g in (['TA','TB'] if tree else ['A','B']):
        q,m=panel(g,depth)
        folds.append(q);miss+=m
    roots=read(OUT/'roots.json.gz')[kind]
    assert len(set(u['seed'] for u in roots))==len(roots)
    records=[];score=[];eligible=[];evidence=[]
    for u in sorted(roots,key=lambda v:v['seed']):
        i=u['id'];foes=u['enemies']
        obs=np.stack([[k.pop((i,e)) for e in foes] for k in folds])
        ok=bool(np.isfinite(obs).all())
        for j,e in enumerate(foes):
            counts=np.isfinite(obs[:,j,:,:,0]).sum((1,2)).tolist()
            evidence.append(dict(panel=kind,id=i,seed=u['seed'],act=u['act'],enemy=e,A=counts[0],B=counts[1],included=int(ok)))
        if tree:
            a=[indices.pop(i+'|'+e) for e in foes]
            values=np.array([[v['hp'][name] for name in arms] for v in a]).transpose(1,2,0,3)
            for j,v in enumerate(a):
                assert v['q']['digest']==u['inputs']
                for h,m in enumerate(arms):
                    for k,action in enumerate(v['actions'][m]):
                        q=values[h,k,j]
                        assert action['X']==q[20:].argmin() and action['G']==analysis.greedy(q)
        else:
            v=indices.pop(i+'|')
            assert v['q']['digest']==u['inputs'] and v['q']['enemies']==foes
            values=np.array([v['hp'][name] for name in arms])
            for h,m in enumerate(arms):
                for k,action in enumerate(v['actions'][m]):
                    assert action['common']==values[h,k].mean(0).argmin()
                    assert action['separate']==values[h,k].argmin(1).tolist()
        if not ok:continue
        records.append(obs);score.append(values);eligible.append(u)
    assert all(not k for k in folds) and not indices
    data=np.stack(records)
    assert np.array_equal(data,np.rint(data)) and abs(data).max()<32000
    assert np.isin(data[...,1],[0,1]).all()
    y=data[...,0].astype('int16');dead=data[...,1].astype('uint8')
    p=np.stack(score)
    assert p.shape==(len(eligible),len(arms),3,2,84 if tree else 4)
    assert y.shape==(len(eligible),2,2,4**depth,4)
    assert np.isfinite(p).all()
    return dict(models=np.array(arms),pred=p,world=np.array([u['seed'] for u in eligible]),loss=y,dead=dead),eligible,evidence,miss
def denominator():
    z=fast(JOB/'design/unscored.json.gz')
    rows=[]
    for q in sorted(z['slots'],key=lambda t:t['pos']):
        reason='accepted' if q['accepted'] else ('technical' if q['technical'] else
                 'act_absent' if q['reached']<q['assigned'] else 'ended_before_window' if q['floor']<q['intervals'][q['window']][0] else
                 'no_eligible_reward' if not q['tries'] else 'rejected')
        rows.append(dict(panel='held',position=q['pos'],seed=q['seed'],assigned=q['assigned'],slot=q['window'],
            status=reason,eligible=q['accepted'],reached=q.get('reached'),floor=q.get('floor'),attempts=q['tries']))
    for q in sorted(z['triple_meta'],key=lambda t:t['pos']):
        rows.append(dict(panel='transfer',position=q['pos'],seed=q['seed'],assigned=q.get('preferred'),status=q['status'],
           eligible=int(q['status']=='accepted'),act=q.get('act'),region=q.get('region')))
    return rows
def study():
    gate(0,False)
    assert RES==OUT
    rules=read(RULE)
    for k,h in rules['scripts'].items():assert sha(DIR/k)==h
    ordered=fast(JOB/'training/ordered.json.gz')
    sizes=[str(4*n) for n in ordered['sizes']]
    arms=sizes+['V7','Natural-Card','Mix-Card']
    assert all(fast(done(g))['complete'] for g in rules['phases'])
    training_ok=ordered['eligible'] and len(ordered['items'])>=rules['sizes'][-1]*.95
    stats={};coverage=[];failed=[];tabs=analysis.defaultdict(list)
    doses=denominator()
    for kind,extent in [('held',4),('transfer',64)]:
        values,rows,seen,miss=pack(kind,arms)
        coverage.extend(seen);failed.extend(miss)
        refs=reference(values['pred'][...,-extent:],values['loss'],values['world'])
        d=analysis.report(kind,values,rows,sizes,tabs)
        high=len(sizes)-1
        vals=refs['mse'] if extent==4 else -refs['X_saving']
        test=paired_gain(vals,high-1,high)
        np.testing.assert_allclose(test,d['estimate'],rtol=0,atol=1e-9)
        d.update(slots=sum(t['panel']==kind for t in doses),locked=len(seen)//2,failures=len(miss))
        assert d['locked']==sum(t['eligible'] for t in doses if t['panel']==kind)
        if extent==4:
            good=d['worlds']>=64 and min(d['act1'],d['act2'])>=16 and min(d['folds'])>0 and d['estimate'][1]>0
            d['confirmed']=bool(training_ok and good)
        stats[kind]=d
        print(kind,d,flush=True)
        array(kind+'.npz',values)
    stats.update(labels=list(map(int,sizes)),tier=rules['tier'],rule=sha(RULE),policy=sha(POLICY),
                 predictions=sha(JOB/'model/predictions.json.gz'),technical=failed,adequate=bool(training_ok))
    for name,rows in tabs.items():
        if rows:table(name+'.csv',rows)
    table('denominators.csv',doses)
    table('missing.csv',coverage)
    emit('summary.json',stats)
if __name__=='__main__':study()
