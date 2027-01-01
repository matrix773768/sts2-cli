"""Independent tabular cross-check. Read raw runs and rational invoices without
importing the policy, original offline pricing code or its statistics."""
from lab8 import *
import orjson
def get(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def same(x,y):assert abs(float(x)-float(y))<1e-9,(x,y)
def control():
    a={(r['a'],r['hp']):(F(r['opt']),F(r['regret']))for r in rows(REF)if r['method']=='D21'}
    f={(r['a'],r['hp']):F(r['cost'])for r in rows(D/'RECOUNT.csv')}
    b={(r['a'],r['hp']):F(r['cost'])for r in rows(D/'LONG.csv')}
    assert set(a)==set(f) and f==b and len(f)==252
    result=get(D/'SCORE.json')
    allreg={k:f[k]-a[k][0]for k in f}
    same(result['mean_regret'],sum(allreg.values())/252)
    for r in result['per_build']:
        keys=[k for k in f if int(k[0])==r['a']]
        assert len(keys)==12
        same(r['regret'],sum(allreg[k]for k in keys)/12)
        same(r['delta'],sum(allreg[k]-a[k][1]for k in keys)/12)
    v=rows(D/'M2.csv');s=rows(D/'ABLATE.csv')
    for row in v:
        xs=[r for r in s if r['method']==row['arm']]
        same(st.mean(F(x['cost'])-a[x['a'],x['hp']][0]for x in xs),row['regret'])
    for r in rows(D/'EXCHANGE.csv'):
        same(sum(F(r[k])for k in ['today','d1','d2','d3','d4']),F(r['total']))
        sample=[s for s in rows(D/'ARRIVALS.csv')if s['n']==r['n']]
        assert sum(F(x['prob'])for x in sample)==1
        same(sum(F(x['prob'])*F(x['gap'])for x in sample),F(r['total']))
    assert max(abs(float(x['loss'])-float(F(x['cost'])-F(x['opt'])))for x in rows(D/'PINS.csv'))<1e-12
    return dict(complete=len(a),worst=float(max(allreg.values())),hasActive=get(D/'ACTIVE.json')['draw'])
def matched():
    verified=0
    for family in ['F','T48','T']:
        book=defaultdict(list)
        for p in (W/'paired'/family).glob('*.gz'):
            q=get(p);best=q['plan']['best']
            for u in q['trials']:
                verified+=1
                key=(q['plan']['o']['n'],u['key'])
                for m,i in best.items():
                    if i==u['a']:book[m].append((key,u['hp']))
        for r in rows(D/'LOCAL.csv'):
            if r['family']!=family:continue
            x,y=[dict(book[r[k]])for k in ('arm','base')]
            assert x.keys()==y.keys()
            same(r['delta'],st.mean(x.values())-st.mean(y.values()))
            assert sum(v>0 and not y[k]for k,v in x.items())==int(r['rescue'])
            assert sum(v>0 and not x[k]for k,v in y.items())==int(r['lost'])
    assert verified==3952
    return verified
def late():
    from random import Random
    rounds=get(H/'confirm.gz');v=rows(D/'FIGHTS.csv');by=defaultdict(list);clock=Counter()
    for r,b in rounds:
        z=get(W/'review'/(r['id']+'.gz'))
        for item in z['rows']:
            m=item['mode'];identity=(r['cell'],m,r['donor'])
            by[identity].append(item['hp'])
            y,=[q for q in v if q['id']==r['id']and q['method']==m]
            assert y['id']==item['id'] and int(y['hp'])==item['hp']
            for d,tag in enumerate(['forward','backward']):
                t=get(W/tag/m/(r['id']+'.gz'))
                fee=t['control']['whole']if 'control'in t else t['result']['outer7']
                same(fee/1e9,y['s'+str(1+d)]);clock[m]+=fee
    donors=sorted({x['donor']for x,b in rounds});avg={k:st.fmean(l)for k,l in by.items()}
    assert len(rounds)==154 and len(donors)==51
    def value(m,k):
        return st.fmean(st.fmean(avg[c,m,u]for u in k if (c,m,u) in avg)for c in CELLS)
    values={}
    for r in rows(D/'STRATA.csv'):
        if r['cell']!='equal':continue
        m=r['method'];values[m]=value(m,donors);same(r['hp'],values[m])
    for r in rows(D/'RESIDENT.csv'):
        if r['order']=='seconds':same(r['sum'],clock[r['method']]/2.e9)
    scores=[]
    for r in rows(D/'PAIRED.csv'):
        m,b=r['arm'],r['ref']
        same(r['delta'],values[m]-values[b])
        drop=min(value(m,[u for u in donors if u!=t])-value(b,[u for u in donors if u!=t])for t in donors)
        same(r['drop'],drop)
    # Independent random generator and separate percentile implementation.
    gen=Random(90537)
    for _ in range(6000):
        sample=gen.choices(donors,k=len(donors))
        if not all(any((c,'T',t)in avg for t in sample)for c in CELLS):continue
        scores.append(value('Joint',sample)-value('T',sample))
    scores.sort()
    return dict(arms=values,replicas=len(scores),jointT=[scores[int(p*len(scores))]for p in (.025,.975)])
if __name__=='__main__':
    guard()
    x=dict(control=control(),replayed=matched(),late=late())
    print(x);log(D/'CROSS.json',x)
