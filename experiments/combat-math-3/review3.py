"""Reconcile frozen inputs, fresh authorization, support receipts and arithmetic without invoking a policy."""
from freeze3 import unlock3
from ctx3 import *
from fractions import Fraction
from statistics import mean
def authorization(z):
    assert hashfile(Z2/'exclude.json')==opening2()['protected_aliases_sha256']
    for k,v in read(Z2/'exclude.json').items():assert hashfile(W/k)==v
    avoid=init2.reserve()
    def aliases(s):
        rawkeys=[s]+[s*2048+k+i for k in (0,128)for i in (0,4,7,19)]
        return [a for v in rawkeys for a in (v,int(identity(v)['master']),identity(v)['low32'])]
    for values in read(Z2/'spaces.gz').values():
        for v in values:avoid.update(aliases(v))
    valid=[]
    for s in sorted(range(950000,1000000),key=lambda x:sha(('cm3/fresh/'+str(x)).encode())):
        a=aliases(s)
        if not set(a)&avoid and len(set(a))==27:
            valid.append([s,a]);avoid.update(a)
            if len(valid)==16:break
    assert valid==z['aliases']['seeds']
    return [s for s,_ in valid]
def checks(masters,z):
    plan=list(math3.read(D3/'PLAN.csv'));results=list(math3.read(D3/'RESULTS.csv'))
    assert len(results)==len(plan)==80 and [int(a['master'])for a in plan[::5]]==masters
    assert Counter(a['enc']for a in plan[::5])=={'7':8,'0':3,'4':3,'19':2}
    assert (D3/'RESULTS.csv').read_bytes()==(Z3/'results.csv').read_bytes()
    stats=read(D3/'MAIN.json')
    ref=math3.summarize(plan,results)
    assert stats['masters']==ref['masters']and stats['failure_rows']==ref['failure_rows']
    assert ref['exploratory_only'].keys()==stats['exploratory_only'].keys()
    for key,v in ref['exploratory_only'].items():
        assert all(stats['exploratory_only'][key][a]==b for a,b in v.items())
    counts=Counter();index={};refs=read(Z3/'done.json')['refs']
    for i,(p,r)in enumerate(zip(plan,results,strict=True)):
        a=read(Z3/f'cold/{i:02}.gz')
        assert a['r']==p=={k:r[k]for k in p}and r['status']=='ok'and a['verification']==r['verification']=='FULL'
        assert r['source']==f'check/{i:02}.gz'and hashfile(Z3/r['source'])==refs[r['source']]
        assert all(str(a[k])==r[k]for k in ('tape','steps','loss','init','dead','self_loss','wall'))
        assert int(r['cpu_ns'])==a['cpu']and a['loss']<=64 and (a['loss']==64)==bool(a['dead'])
        counts.update(rows=1,steps=a['steps'],raw_cpu=a['cpu'],loss=a['loss'],dead=a['dead'])
        if r['arm']=='X':
            c=a['artifacts'];assert c['compact_edges']==a['steps']
            counts.update(x_edges=c['compact_edges'],x_successors=c['successors'],x_retries=c['retries'])
        index[p['master'],p['deck'],p['arm']]=a
    assert len(index)==80
    for k,d in stats['exploratory_only'].items():
        deck,base=k.split('_')[:2];vals=[]
        for s in masters:
            a=index[str(s),deck,base];x=index[str(s),deck,'X'];assert a['init']==x['init']
            vals.append((a['r']['enc'],a['loss']-x['loss'],a['cpu'],x['cpu']))
        assert max(0,-min(v[1]for v in vals))==d['max_extra']
        assert mean(v[1]for v in vals)==d['complete']['saving']
        assert sum(v[3]for v in vals)/sum(v[2]for v in vals)==d['complete']['cpu_ratio']
        assert abs(mean(mean(v[1]for v in vals if v[0]==str(i))for i in ORDER)-d['four_enemy_equal_weight'])<1e-10
    return counts
def history():
    a=read(Z3/'open.json');assert a['history']==math3.history(D2)
    for k,h in a['files'].items():assert hashfile(W/k)==h
    for p in (Z3/'proof').glob('*.gz'):
        r=read(p);tag,s=p.stem.split('-')
        q=read(Z3/f'{tag}/{s}.gz')
        assert q['public']==r['root']
        opt=r['options'];values=[Fraction(l)for cost,l,h in opt.values()if h==l]
        assert len(values)==len(opt) and min(values)==Fraction(r['lo'])==Fraction(r['hi'])
        assert opt[' '.join(r['path'])][1]==r['lo']
    d=list(math3.read(D3/'DIAGNOSTIC.csv'))
    for x in d:
        if x['qstar_low']:
            assert x['qstar_low']==x['qstar_high']and x['vstar_low']==x['vstar_high']
            assert float(Fraction(x['qstar_low'])-Fraction(x['vstar_low']))==float(x['regret'])
    assert len([v for v in d if v['arm']=='reference'])==7
    return len(d)
def qa():
    stats=Counter()
    for p in (Z3/'qa').glob('*.gz'):
        v=read(p);assert len(v['path'])==len(v['log'])==len(v['tape'])
        for y in v['log']:
            assert y['action']in [k[0]for k in y['options']]
        stats.update(v['counts'])
    for j in range(6):
        c=read(Z3/f'cold/dev{j}.gz')
        v=read(Z3/f'pilot/{j}.gz')['validation'];assert sha(raw(v['tape']))==c['tape']and v['hp']==64-c['loss']
        assert read(Z3/f'bench/new{j}.gz')['delta']==0
    return stats
if __name__=='__main__':
    z=unlock3();masters=authorization(z);counts=checks(masters,z)
    obj=dict(at=now(),lock=hashfile(Z3/'freeze.json'),masters=len(masters),fresh=counts,diags=history(),witnesses=qa(),scripts=src3(),negative=math3.test())
    print(counts,obj['diags'],obj['witnesses'],put3(D3/'REVIEW.json',obj))
