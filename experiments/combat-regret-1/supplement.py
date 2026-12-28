"""Additional measurements. No refitting or selection using the realized future."""
from aggregate import *
def one():
    from deviate import records,ARMS
    tasks=records()
    gains=defaultdict(dict);counts=Counter()
    for j,t in enumerate(tasks):
        v=get(f'ones/data/{j}.gz')
        assert t['sig']==v['sig']and v['j']==j and v['paths'][0]==t['ref']
        assert len(v['groups'])==4 and len(v['paths'])==len(v['groups'][0])
        for group in v['groups']:
            counts['plays']+=len(group)
            for m,q in zip(v['paths'],group,strict=True):
                assert q['X'][0][:2]==m and old.check(q)
                counts['moves']+=sum(x[2]for x in q.get('T',[]))+m[1]
        for label,seq in t['alts'].items():
            idx=v['paths'].index(seq);diffs=[g[0]['B'][0][0]-g[idx]['B'][0][0]for g in v['groups']]
            gains[label][t['ix'],t['h']]=(t['turn'],diffs)
    report=[]
    for name in ARMS:
        items=gains[name]
        for where in ['first','from_turn2','entry','all_changes']:
            values=defaultdict(list)
            for (ix,h),(turn,diffs)in items.items():
                if (where=='from_turn2'and turn==1)or(where=='entry'and h):continue
                if where!='all_changes'and values[ix]:continue
                values[ix].append(diffs)
            raw=[x for u in values.values()for line in u for x in line]
            v=[sum(sum(l)for l in values[ix])/4 for ix in range(512)]
            m=[mean(v[i::128])for i in range(128)]
            report.append(dict(policy=name,group=where,n=len(raw)//4,plus_runs=sum(c>0 for c in raw),minus_runs=sum(c<0 for c in raw),
                 total=sum(raw),**interval(m)))
    assert counts['plays']==6664
    table('ONCE.csv',report);save('ones/counts.json',counts);print(counts)
    for t in report:
        if t['group']=='first':print(t)
def legacy():
    pins();archive=hist('closed.json');keys=['E-C','J51-B','J173-B','L-B','E-D'];gains=defaultdict(list)
    seen=Counter()
    for ix in range(4096):
        f=f'transfer/{ix}.gz';a=hist(f)['games'];d,qs=read('hist',ix)
        assert digest(R7/f)==archive['private'][f][1]
        assert old.tape(d['v'])==old.tape(a['E-B']) and d['v']['B'][0][:3]==a['E-B']['B'][0][:3]
        seen.update(games=1,decisions=len(qs),candidates=len(d['v']['A']),paid=d['v']['B'][0][0])
        for key in keys:
            assert old.check(a[key]);gains[key].append(d['v']['B'][0][0]-a[key]['B'][0][0])
    assert all(v==get('inputs/hist-0-32.json')[k]for k,v in seen.items())
    report=[]
    for k in keys:
        costs=gains[k];m=[mean(costs[i::128])for i in range(128)]
        report.append(dict(name=k,arm=hist('lock.json')['program'][k][1],n=len(costs),total=sum(costs),
             improved=sum(x>0 for x in costs),harmed=sum(x<0 for x in costs),**interval(m)))
        print(k,sum(costs),report[-1]['low'],report[-1]['high'])
    table('LEGACY.csv',report);save('qa/history.json',seen)
def share():
    # W is the cost of the certified takeover including its continuation. Compare only the commitment
    # debit at this very point. Never treat several suffix gaps on one path as additive gains.
    intercept={(int(d['ix']),int(d['h'])):d for d in tab('DUAL.csv')}
    pts=get('readout/points.gz')
    focus={(int(d['ix']),int(d['h'])):d for d in tab('FOCUS.csv')}
    result=[];pieces=[];updated=[]
    for tag in ['locked','extended_cases']:
        credited_lo=credited_hi=residual=miss=F();matches=observed=covered=0
        for a in pts:
            ix,h=a['ix'],a['h'];k=ix,h
            if tag=='extended_cases'and k in focus and not a['exact']:
                q=read('panel',ix)[1][h]
                a=dict(a,**point(q,get(f'cases/extra/{ix}-{h}.gz')))
            observed+=a['mistake']
            if tag=='extended_cases'and a['mistake']:updated.append(a)
            if k not in intercept:
                miss+=F(a['reg'],Q)
                continue
            s=intercept[k]
            assert s['src']in ['6','1']
            new=F(s['witness'])
            lower=max(F(a['B'],Q),F(s['optimal_commitment']))-new
            upper=min(([F(a['H'],Q)]if a['H']!=INF else [])+([F(s['old'])]if s['old']else []))-new
            waste=max(F(),new-F(a['U'],Q))if a['U']!=INF else F()
            assert upper>=lower>=F(s['strict'])>0 and F(a['L'],Q)<=new
            pieces.append(dict(group=tag,ix=ix,h=h,earlier=s['strict'],lo=str(lower),hi=str(upper),residual=str(waste)))
            credited_lo+=lower;credited_hi+=upper;residual+=waste
            matches+=a['mistake'];covered+=1
        bound=credited_hi/(credited_hi+residual+miss)
        result.append(dict(group=tag,proved=observed,hit=matches,interventions=covered,credited_lo=float(credited_lo),
              credited_hi=float(credited_hi),gap_after_min=float(residual),others_min=float(miss),
              max_fraction=float(bound),rational=str(bound)))
        print(result[-1])
    table('CREDIT.csv',pieces);table('SHARE.csv',result)
    print('extra',summary('improved',updated))
if __name__=='__main__':
    for op in sys.argv[1:]:globals()[op]()
