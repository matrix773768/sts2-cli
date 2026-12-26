"""Read-only evidence checks. No imports from the planner or writers."""
import csv,json,gzip,hashlib,sys
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from statistics import mean,median
H=Path(__file__).resolve().parent;R=H.parents[1];W=R.parent;D=R/'docs/combat-solve-1'
Z=W/'sts2-assets/experiment-logs/combat-solve-1/run01'
def read(p):
    with (gzip.open if p.suffix=='.gz'else open)(p,'rb')as f:return json.load(f)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for piece in iter(lambda:f.read(262144),b''):h.update(piece)
    return h.hexdigest()
def rows(n):
    with (D/(n+'.csv')).open(encoding='utf8',newline='')as f:yield from csv.DictReader(f)
def validate():
    assert __debug__
    tally=Counter()
    for f in ['open','lock']:
        assert digest(Z/(f+'.json'))==digest(D/(f.upper()+'.json'))
        v=read(Z/(f+'.json'))
        for k,h in v['source'if f=='open'else 'src'].items():assert digest(H/k)==h
    o=read(Z/'open.json');lock=read(Z/'lock.json')
    assert digest(Z/'build/curve/roll.exe')==lock['version'] and digest(Z/'open.json')==lock['open']
    assert digest(Z/'reserve.gz')==o['reserve']and digest(Z/'dev.gz')==o['dev']
    for k,h in lock['dev'].items():assert digest(Z/'curve'/k)==h
    for k,h in o['parents'].items():assert digest(W/k)==h
    ids=read(Z/'reserve.gz')['seeds']
    assert len(ids)==12 and len(set(x for _,v in ids for x in v))==324
    assert [s for s,v in ids]==[r['s']for r in o['held']]
    new=read(Z/'new.gz');dev=read(Z/'dev.gz')
    assert len(new)==12 and len(dev)==28
    for r,plan in zip(new,o['held'],strict=True):assert all(r[k]==v for k,v in plan.items())
    states={r['name']:r for r in dev+new}
    assert len(states)==40 and not any(n.startswith('F')for n in states)
    def key(r):return (r['mask'],r['hp'],str(r['st']))
    prior={key(v):v['name']for v in dev}
    assert len(prior)==28
    for r,v in zip(rows('OVERLAP'),new,strict=True):
        assert r['same']==prior.get(key(v),'')and r['id']==v['name']
        assert bool(r['same'])==bool(int(r['novel'])==0)
        prior[key(v)]=r['id']
    tally.update(unique=len(prior),new_common=sum(int(x['common_new'])for x in rows('OVERLAP')))
    with (R/'docs/combat-math-5/ROOTS.csv').open(encoding='utf8')as f:
        refs={x['id']:x for x in csv.DictReader(f)if x['arm']=='C1'}
    details=list(rows('ROOTS'));D0={}
    for r in details:
        n,k=r['id'],r['arm'];assert (n,k)not in D0;D0[n,k]=r
        v=read(Z/('chance'if k=='T8'else 'curve')/f'{n}-{k}.gz')
        assert v['public']==states[n]['public']and v['arm']==k and v['program']=='curve'
        assert v['cfg']==([4,8,50,1]if k=='T8'else lock['cfg'][k])
        f=read(Z/f'curve/{n}-full.gz')['cold']
        if not n.startswith('U'):
            assert float(F(refs[n]['Vlo']))-1e-8<=f['estimate']<=float(F(refs[n]['Vhi']))+1e-8
        a=v['cold'];q=v['check']
        assert r['first']==a['path']==q['path']and abs(float(r['firstQ'])-f['menu'][a['path']])<1e-10
        assert abs(float(r['first_regret'])-f['menu'][a['path']]+f['estimate'])<1e-9
        assert f['estimate']==float(r['full'])and a['estimate']==q['estimate']
        assert float(r['unfinished'])==q['unresolved']and q['policy']==float(r['paid_prefix'])
        if q['unresolved']:
            proof=read(Z/f'law/{n}-{k}.gz')
            assert not r['regret']and not r['policy']and abs(float(F(proof['unfinished']))-q['unresolved'])<1e-20
            tally['open']+=1
        else:
            assert abs(q['policy']-f['estimate']-float(r['regret']))<1e-9
            assert q['policy']>=f['menu'][a['path']]-1e-8
        assert float(r['cold_ns'])==median(v['reps'])and int(r['states'])==a['states']
        for t in ['time','both']:
            b=v[t];delta=[x-y for x,y in zip(b['after'],b['before'])]
            assert min(delta)>=0 and b['cpu']==sum(delta[1:4])
        tally['rows']+=1
    assert len(D0)==28*11+12*9
    clean={v['id']for v in rows('OVERLAP')if int(v['novel'])}
    clean-={v['id']for v in details if float(v['unfinished'])}
    for r in rows('NOVEL'):
        scores=[float(v['regret'])for v in details if v['id']in clean and v['arm']==r['arm']and r['living']in ('0',v['living'])]
        assert len(scores)==int(r['common'])and abs(mean(scores)-float(r['avg']))<1e-10
    for r in rows('SUMMARY'):
        group=[x for x in details if x['group']==r['group']and r['living']in ('0',x['living'])]
        bad={x['id']for x in group if x['unfinished']and float(x['unfinished'])}
        group=[x for x in group if x['arm']==r['arm']]
        valid=[float(x['regret'])for x in group if x['id']not in bad]
        assert len(group)==int(r['n'])and len(valid)==int(r['common'])
        assert abs(mean(valid)-float(r['mean']))<1e-10 and max(valid)==float(r['max'])
        assert sum(float(z['cold_ns'])for z in group)==float(r['cold_ns'])
    for r in rows('PILOT'):
        assert int(r['segment_equal'])and abs(float(r['value_delta']))<1e-8 and abs(float(r['estimate_delta']))<1e-8
        tally['cpp_rows']+=1
    for z in read(Z/'certificates.gz'):
        assert sum(w*(hi-lo)for h,w,hi,lo in z['contribution'])==z['num']
        assert F(z['num'],z['den'])>z['paid_atk']-z['paid_def']
        assert z['net']+1e-8>=z['guarantee']>0
        tally['certs']+=1
    for r in rows('STRICT'):
        assert int(r['full_states'])-int(r['strict_states'])==int(r['fewer'])
        tally.update(cuts=int(r['removed']),fewer=int(r['fewer']))
    for p in (Z/'law').glob('*.gz'):
        r=read(p);z=D0[r['id'],r['arm']]
        assert abs(float(F(r['paid']))-float(z['paid_prefix']))<1e-8
        assert abs(float(F(r['unfinished']))-float(z['unfinished']))<1e-20
        tally.update(repriced=1,decisions=r['actions'])
    for j,r in enumerate(rows('PAIRS')):
        z=read(Z/f'physical/{j}.gz')
        assert z['name']==r['id']==new[j]['name']and r['status']=='FULL'
        for k in ['J','T1']:
            y=z['runs'][k];trace=y['row']
            assert trace['tape'][:trace['start']]==new[j]['tape']
            assert y['suffix']==int(r[k+'_paid'])==sum(e['c']for e in trace['edges'])
            assert len(trace['parts'])==int(r[k+'_quotes'])
            assert y['cpu']==int(r[k+'_cpu'])and not y['potions']and y['dead']==int(r[k+'_dead'])
            tally.update(native=1,steps=len(trace['edges']),quotes=len(trace['parts']))
    assert tally['cpp_rows']==168 and tally['native']==16 and tally['certs']==24
    return dict(counts=tally,lock=digest(Z/'lock.json'),csv={p.name:digest(p)for p in sorted(D.glob('*.csv'))})
if __name__=='__main__':
    q=validate()
    print(q['counts'])
    if '--save'in sys.argv:
        with (D/'REVIEW.json').open('x',encoding='utf8',newline='')as f:json.dump(q,f,sort_keys=True,indent=2);f.write('\n')
    else:assert q==read(D/'REVIEW.json')
