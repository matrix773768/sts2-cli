"""Second calculation. No calls to the summarizer, policy or battle driver."""
from common9 import OUT, DOC, LAB, D, HERE, EXE, csvread, load, store, hashfile, sha, raw, table
from fractions import Fraction as F
from collections import Counter, defaultdict
from statistics import mean
from random import Random
import sys, math

def fixed():
    old = {a['rank']:a for a in csvread(LAB/'MATCHED.csv') if a['free_ev']}
    prices = {a['rank']:F(a['actual']) for a in csvread(D/'FINAL-CERT.csv') if a['finite_certificate']=='1'}
    rows = csvread(DOC/'FIXED.csv')
    assert set(old) == {a['rank'] for a in rows} and len(old)==len(rows)
    final = {}
    stops = Counter()
    for a in rows:
        n = a['rank']
        assert F(a['old_ev']) == F(old[n]['free_ev'])
        assert abs(F(a['old_ev']) - F(a['final']) - F(a['saved'])) < F(1,10**10)
        p = next((OUT/k/(a['j']+'.gz') for k in ('lead','more') if (OUT/k/(a['j']+'.gz')).exists()))
        assert hashfile(p)==a['sha']
        z = load(p)
        snap = z['snap']
        # The final failed agenda lookup can emit the same state again on exit.
        if len(snap)>1 and snap[-1][0]==snap[-2][0]:
            assert snap[-1][:-1]==snap[-2][:-1] and snap[-1][-1]>=snap[-2][-1]
            snap=snap[:-1]
        assert int(a['new_U'])==snap[-1][3] and len(snap)==1+int(a['tries'])
        at = next((i for i,s in enumerate(snap) if s[3] <= z['lower'][0]+2*10**9),len(snap)-1)
        assert min(80,at)==int(a['old_at']) and len(z['edit'])==int(a['edits'])
        assert F(a['final']) <= F(snap[-1][3],10**9) < F(a['final'])+F(1,10**6)
        final[n] = F(a['final'])
        stops[a['reason']]+=1
    def diff(a,b):return float(sum(a[k]-b[k] for k in a)/len(a))
    start={k:F(r['free_ev']) for k,r in old.items()}
    items = csvread(DOC/'SMALL.csv')
    done = [x for x in items if x['status']=='exact']
    assert set(prices)=={x['rank'] for x in items}
    assert len(done)==len({x['rank'] for x in done})
    for x in items:assert x['hash']==hashfile(OUT/x['batch']/(x['j']+'.gz'))
    sums = {k:float(mean(F(x[k]) for x in done)) for k in ['base','one','two']}
    hits=[v for v in csvread(DOC/'JOINT.csv') if int(v['strict'])]
    for h in hits:
        assert F(h['only_A'])>F(h['base'])>F(h['both']) and F(h['only_B'])>F(h['base'])
        assert F(h['saved'])==F(h['base'])-F(h['both'])
    ex=load('independent.json')
    chosen=next(v for v in hits if v['rank']==ex['rank'] and v['rule']=='word' and v['second']=='1.1.5.0')
    # Check the observed predicate on every draw, including paths whose first
    # segment is shortened by a choice. The independent prices come from end8.
    from analyse9 import forest
    values,paths,starts,_,edges,_=forest(load('matrix/9.gz')['lines'])
    for t,b in enumerate(ex['phases']):
        idx=0 if not t else int(chosen['first'])
        assert starts[idx]==b['start']
        for reveal,(weight,menu) in zip(b['rows'],edges[idx],strict=True):
            original=paths[menu[0]]
            assert reveal['main'][:len(original)]==original and reveal['weight']==weight
            assert values[menu[0]]==F(reveal['base'])
            offers=[n for n in menu if paths[n]==[1,1,5,0]]
            assert bool(offers)==(reveal['alt'] is not None and reveal['hand'][4]==0)
            if offers:assert values[offers[0]]==F(reveal['alt'])
        assert sum(row['weight'] for row in b['rows'])==b['den']
        trigger = lambda row: not row['hand'][4] and row['alt'] is not None
        assert F(sum(row['weight'] for row in b['rows'] if trigger(row)),b['den'])==F(5,21)
        for edited,k in enumerate([('base','only_A')[t],('only_B','both')[t]]):
            bill = sum(F(row['alt' if edited and trigger(row) else 'base'])*row['weight'] for row in b['rows'])
            assert F(chosen[k]) == b['fee']+bill/b['den']
    store(DOC/'INDEPENDENT.json',(OUT/'independent.json').read_bytes())
    return dict(fixed=len(rows),saved=diff(start,final),vs_r=diff(prices,final),stop=stops,
                exact=len(done),open=len(prices)-len(done),menu=sums,strict=len(hits),
                improved=sum(F(a['two'])<F(a['one']) for a in done),witness=chosen['rank'])

def ci(data):
    # One donor per start, same percentile convention as locked, no choices() or weight objects.
    n=len(data)
    rng=Random(9677)
    samples=sorted(sum(data[int(n*rng.random())] for j in range(n)) for i in range(10000))
    return samples[249]/n,samples[9749]/n

def inspect(label):
    k=load(label+'/lock.json')
    arms=k['arms']
    transfer=label in ('test','extra','stress')
    assert k==load(DOC/(label.upper()+'-LOCK.json'))
    assert hashfile(EXE)==k['binary']
    old={t['donor']for t in csvread(D/'FINAL-CERT.csv')}
    roster=k['sample'][1:]
    ids={v['donor']for v in roster}
    if transfer:
        assert not ids&old and len(ids)==len(roster)
        if label in ('stress','extra'):
            ext=load(label+'/one.json')
            assert ext==load(DOC/(label.upper()+'-ONE.json'))
            assert ext['driver']==hashfile(HERE/'once9.py') and ext['protocol']==hashfile(DOC/'FOLLOWUP.md')
            assert ext['first']['V']==ext['first']['N'] and ext['following']['V']==ext['first']['T']
            assert ext['ranks']==[v['rank'] for v in roster]
            prev=load('test/lock.json')['sample'][1:]
            if label=='stress':
                if ext['old']=='7e2413cf1b72de48174373ebe9af109e2333b73eafc0849e580fbb4f22d45276':
                    assert ext['ranks']==[v['rank'] for i,v in enumerate(prev,1)if 'repeat' in load(f'test/{i}.gz')]
                assert ext['ranks']==[prev[i-1]['rank']for i in (14,19,95)]
            else:assert not ids.intersection(v['donor'] for v in prev)
        if label=='test':assert Counter(v['room']for v in roster)=={'Normal':88,'Weak':16}
        assert not set(t['rank'] for t in roster)&{'5786','24978','24986'}
        if label!='stress':
            factor=2 if label=='test' else 1
            assert all(sum(v['enemy']==e for v in roster)==factor*(2 if r=='Normal' else 1)
                       for r,e in {(t['room'],t['enemy']) for t in roster})
    else:assert ids <= old
    summary={(v['room'],v['arm']):v for v in csvread(DOC/(label.upper()+'-SUMMARY.csv'))}
    records={(v['rank'],v['arm']):v for v in csvread(DOC/(label.upper()+'-PAIRS.csv'))}
    assert len(records)==len(arms)*len(roster)
    open_set={v['rank']for v in csvread(LAB/'MATCHED.csv') if v['free_status']=='open'}
    assert len(open_set)==134
    audit=Counter()
    pairs=defaultdict(list)
    phases=[]
    for i,unit in enumerate(roster,1):
        rank=unit['rank']
        path=OUT/label/f'{i}.gz'
        d=load(path)
        cold=load('cold/'+label+f'/{i}.gz')
        assert cold['sha']==hashfile(path) and d['key']==unit['key']==cold['key']
        assert d['order']==arms[i%len(arms):]+arms[:i%len(arms)]
        p=d['results']['P']['clock']['wall']
        times=[v['clock']for v in d['results'].values()]
        anomaly=any(t['wall']>=15*p or (t['wall']>10**8 and t['wall']-t['cpu']>max(8*10**7,.40*t['wall']))for t in times)
        assert ('repeat'in d)==(transfer and (p<20000000 or anomaly))
        for wave in ['results','repeat']:
            if wave not in d:continue
            run=d[wave]
            assert set(run)==set(arms)==set(cold[wave])
            ref=run['r']
            if 'V' in run:
                assert {k:t for k,t in run['V']['quotes'][0].items()if k!='ns'}=={k:t for k,t in run['N']['quotes'][0].items()if k!='ns'}
                assert all(t['k']==1 for t in run['V']['quotes'][1:])
            clock=run['P']['clock']['wall']
            for arm in arms:
                z=run[arm]
                witness=cold[wave][arm]
                assert 'error' not in z and witness['ok']
                assert witness['tape']==sha(raw(z['tape'])) and witness['loss']==sum(z['bills'])==z['loss']
                assert z['hashes'][0]==ref['hashes'][0] and bool(z['death'])==(witness['settled']==0)
                tm=z['clock']
                for j,name in enumerate(('wall','cpu')):assert tm[name]==tm['end'][j]-tm['start'][j]
                audit[wave]+=1
                audit['actions']+=len(z['tape'])
                audit['recomputed']+=witness.get('calls',{}).get('computed',0)
                audit['sides']+=int(bool(witness.get('side')))
                if arm!='P':
                    q=z['quotes']
                    assert not z['off'] and [n for a in q for n in a['path']]==z['codes']
                    assert z['paid']==z['bills'] and z['full']['loss']==z['loss']
                    if transfer and wave=='results':assert len(q)==witness['calls']['computed']
                ratio=tm['wall']/clock
                if wave=='repeat':
                    prior=d['results'][arm]
                    assert all(z[c]==prior[c] for c in ('tape','hashes','loss','drink','death','bills'))
                    pairs[arm][-1]['again']=ratio
                    continue
                v=records[rank,arm]
                assert int(v['saved'])==sum(ref['bills'])-sum(z['bills'])
                assert int(v['elapsed'])==tm['wall'] and float(v['overP'])==ratio
                hit=arm not in 'Pr'
                ch=[u for u in q if u['winner']!=u['anchor']] if hit else []
                diag=witness.get('diagnostics',[])
                assert len(ch)==len(diag)
                for a,h in zip(ch,diag):
                    assert q[h['stage']]==a and a['before']-a['after']==h['fit']
                    phases.append(dict(rank=rank,arm=arm,stage=h['stage'],room=unit['room'],
                         phase=int(a['phase']),to=a['chosen_phase'],k=a['k'],predicted=h['fit']/h['n'],
                         new1=h['rerun'][0]/h['n'],new2=h['rerun'][1]/h['n'],saved=int(v['saved'])))
                pairs[arm].append(dict(rank=rank,room=unit['room'],op=rank in open_set,wall=tm['wall'],
                    cpu=tm['cpu'],ratio=ratio,loss=z['loss'],death=int(z['death']),potions=z['drink'],
                    saved=int(v['saved']),tape=z['tape'],alternatives=int(hit and any(u['k']>1 for u in q)),
                    changes=len(ch),root=int(hit and q[0]['anchor']!=q[0]['winner']),
                    alternate_first=int(arm!='P' and q[0]['path']!=ref['quotes'][0]['path']),
                    any_fit=int(hit and any(u['edits']for u in q)),shift=sum(min(h['rerun'])>0 for h in diag)))
    return summary,pairs,phases,dict(roster=len(roster),donors=len(ids),old_donors=len(old),audit=audit)

def totals(label):
    summary,data,shifts,out=inspect(label)
    changes=[];direct=[]
    transfer=label in ('test','extra','stress')
    groups=['Normal','Weak','All'] if transfer else ['Normal','Open']
    if label=='stress':groups=['Normal']
    for group in groups:
        def keep(x):return x['room']==group or group=='All' or (group=='Open' and x['op'])
        rows={arm:[v for v in values if keep(v)]for arm,values in data.items()}
        for arm,items in rows.items():
            v=summary[group,arm]
            def col(name):return [r[name]for r in items]
            delta=col('saved')
            rates=col('ratio')+[r['again']for r in items if 'again' in r]
            assert len(items)==int(v['count'])
            for name,vals in [('loss','loss'),('saved','saved'),('deaths','death'),('potions','potions')]:
                assert int(v[name])==sum(col(vals))
            assert sum(x>0 for x in delta)==int(v['better'])
            assert sum(x<0 for x in delta)==int(v['worse'])
            assert int(v['violations'])==sum(t>20 for t in rates)
            assert int(v['worst'])==min(delta) and max(rates)==float(v['max_ratio'])
            assert sum(col('wall'))/1e6==float(v['ms']) and sum(col('cpu'))/1e6==float(v['cpu_ms'])
            if transfer:assert ci(delta)==(float(v['lo']),float(v['hi']))
            if arm in 'Pr':continue
            assert sum(col('changes'))==int(v['selected'])
            changes.append(dict(group=group,arm=arm,starts=len(items),offered=sum(col('alternatives')),
                 any_fit=sum(col('any_fit')),revised=sum(n>0 for n in col('changes')),
                 first=sum(col('root')),vs_r_first=sum(col('alternate_first')),revisions=sum(col('changes')),
                 both_positive=sum(col('shift')),saved=sum(delta)))
        tests=['rJ','rA','rB','JA','AB','JB','BC','DC','rL','rE','LE','rM','NM','rN','rQ','rO','rT','rV','TV','VN']
        for source,target in tests:
            if source not in rows or target not in rows:continue
            samples=list(zip(rows[source],rows[target],strict=True))
            assert all(a['rank']==b['rank'] for a,b in samples)
            change=[a['loss']-b['loss'] for a,b in samples]
            a=sum(i['wall'] for i,j in samples)
            b=sum(j['wall'] for i,j in samples)
            lo,hi=ci(change) if transfer else ('','')
            direct.append(dict(group=group,ref=source,arm=target,count=len(change),saved=sum(change),
                mean=mean(change),lo=lo,hi=hi,win=sum(t>0 for t in change),loss=sum(t<0 for t in change),
                different=sum(i['tape']!=j['tape']for i,j in samples),ratio=b/a,
                ref_max_P=summary[group,source]['max_ratio'],arm_max_P=summary[group,target]['max_ratio']))
    table(label.upper()+'-ACTIONS.csv',changes)
    table(label.upper()+'-DIRECT.csv',direct)
    if shifts:table(label.upper()+'-DETAIL.csv',shifts)
    print(label,out)
    return out

if __name__=='__main__':
    assert __debug__
    summary=dict(fixed=fixed())
    print(summary)
    for label in sys.argv[1:]:summary[label]=totals(label)
    if set(sys.argv[1:])=={'second','test'}:
        store(DOC/'REVIEW.json',summary)
    if set(sys.argv[1:])=={'stress','extra'}:
        store(DOC/'FOLLOW-REVIEW.json',summary)
