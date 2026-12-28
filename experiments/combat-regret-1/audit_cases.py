"""Read high-budget and legacy interventions through the alternate interval reconstruction."""
from reconcile import *
def raw_interval(q,v):
    return audit_values(q['idx'],v['RC'][-q['n']:],v['RS'][-1])
def join(q,v,w):
    n=q['n'];a=v['RC'][-n:];b=w['RC'][-n:]
    root=v['RS'][-1][:];r=w['RS'][-1]
    root[3:5]=[max(root[3],r[3]),min(root[4],r[4])]
    price=[u[:5]+[max(u[5],y[5]),min(u[6],y[6]),max(u[7],y[7]),min(u[8],y[8])]+u[9:]for u,y in zip(a,b)]
    return audit_values(q['idx'],price,root)
def same(row,check):
    for k,x in check.items():equal(row[k],x/Q if x!=INF else INF)
def verify():
    pins();pop=rows('panel');prior=tab('HISTORICAL.csv')
    z=get('lock.json');counts=Counter()
    for s in prior:
        ix,h=int(s['ix']),int(s['h']);q=read('hist',ix)[1][h]
        test=raw_interval(q,get(f'bridge/old/{ix}.gz'))
        equal(s['lower'],test['reg']/Q)
        assert F(s['combined'])>=max(F(test['reg'],Q),F(s['prior']))
        counts['prior_recognized']+=test['reg']>0
    for ix,h,n in [(189,2,125),(88,3,54)]:
        raw0=get(f'cases/full/{ix}.gz')
        assert len(raw0['all'])==n
        q=read('panel',ix)[1][h]
        assert raw0['old']==[list(a[19].to_bytes(a[20],'little'))for a in q['a']]
        v=raw0['solutions'];idx=v['RS'][-1][3]
        assert [a[0]for a,b in zip(raw0['all'],v['RC'][-n:])if b[6]==idx]==raw0['winners']
        counts['prefixes']+=n
    a=get('cases/fog.gz');u=get('cases/extra/13-1.gz');m=len(a['menu'])
    assert m==55 and len(a['all21'])==36 and len(a['attained'])==6
    assert all(k not in a['menu'][:20]for k in a['attained'])
    for i,stamp in enumerate(a['raw']['RS']):
        assert stamp[:17]==u['RS'][i][:17]and a['raw']['RC'][i*m:i*m+20]==u['RC'][i*20:i*20+20]
    for i,line in enumerate([[1,21,17],[21,17]]):
        cases=[c for c in get('cases/ink.gz')if c['route']==line]
        values=[];assert sum(c['law']for c in cases)==8
        for c in cases:
            v=c['cert'];p=v['RS'][-1]
            assert min(y[6]for y in v['RC'][-len(c['legal']):])==p[3]
            values.append(F(c['law']*p[3],Q*8))
        assert sum(values)==[F(37,14),F(171,70)][i]
    for i in [0,6]:
        x=get(f'heavy/b-g-{i}.gz');y=get(f'heavy/c-g-{i}.gz')
        for v,w in zip(x['RS'][:6],y['RS'][:6]):assert v[:22]==w[:22]
        assert x['RC'][:len(y['RC'])*6//10]==y['RC'][:len(y['RC'])*6//10]
    markers={int(s['ix']):s for s in tab('WIDE.csv')}
    d={int(y['ix']):y for y in tab('DUAL.csv')}
    credit=[F(),F()];waste=F();remaining=F();tot=Counter()
    cases=[];allpoints=get('readout/points.gz')
    for a in tab('FOCUS.csv'):
        ix,h=int(a['ix']),int(a['h']);q=read('panel',ix)[1][h]
        point=next(w for w in allpoints if w['ix']==ix and w['h']==h)
        v=get(f"more/{point['s']}.gz" if point['level']==1000000 else f"main/{point['s']}.gz")
        if not point['exact']:
            u=get(f'cases/extra/{ix}-{h}.gz')
            assert v['RC']==u['RC'][:len(v['RC'])]
            assert all(t[:22]==s[:22]for t,s in zip(v['RS'],u['RS']))
            v=u
        calc=raw_interval(q,v);same(a,calc);assert calc['reg']>0
        if ix in markers:
            calc=join(q,v,get(f'cases/wide/{ix}.gz'))
            same(markers[ix],calc)
        assert calc['cap']!=INF
        if ix in d:
            hit=d[ix];val=F(hit['witness']);assert int(hit['h'])==h
            lo=max(F(calc['B'],Q),F(hit['optimal_commitment']))-val
            hi=F(calc['H'],Q)-val
            if hit['old']:hi=min(hi,F(hit['old'])-val)
            assert F(hit['strict'])<=lo<=hi
            assert F(calc['L'],Q)<=val
            credit[0]+=lo;credit[1]+=hi;waste+=max(F(),val-F(calc['U'],Q))
        else:remaining+=F(calc['reg'],Q)
        tot.update(calc);counts.update(errors=1,sel=calc['sl']>0,gen=calc['gl']>0,exact=calc['reg']==calc['cap'],
            narrow=(calc['cap']-calc['reg'])*10**9<=Q,hit=int(ix in d))
        cases.append(dict(ix=ix,h=h,enc=a['enc'],intervention=int(ix in d),**{k:x/Q for k,x in calc.items()}))
    assert len(cases)==13==count_errors(allpoints)
    ix=3105;h=1;v=get(f'bridge/old/{ix}.gz')
    a=join(read('hist',ix)[1][h],v,get(f'cases/wide/{ix}.gz'))
    same(markers[ix],a)
    stats=dict(counts=counts,totals={k:y/Q for k,y in tot.items()},credited=[float(y)for y in credit],
         remaining_min=float(remaining),hit_residual_min=float(waste),
         lower_in_13=float(credit[0]*Q/tot['cap']),maximum=str(credit[1]/(credit[1]+remaining+waste)),
         ceiling=float(credit[1]/(credit[1]+remaining+waste)))
    assert stats['ceiling']<=float(tab('SHARE.csv')[-1]['max_fraction'])+1e-12
    table('CERTIFIED.csv',cases);save('qa/cases.json',stats);print(stats)
def count_errors(v):return sum(p['reg']>0 for p in v)
if __name__=='__main__':verify()
