"""Recompute comparison means from per-entry tables; separate restart and bootstrap units."""
from measure11 import *
def run():
    verify('S');verify('M');verify('PICKS');verify('CONFIRM');verify('DIAG')
    official=read(H/'checker.json');hard=rows(D/'FIGHTS.csv')
    for a,b in [('KB','Plan'),('KB','KA'),('PNew','Compat')]:
        r=next(x for x in rows(D/'PAIRS.csv')if x['a']==a and x['b']==b)
        ref=official[a+'-'+b]
        for k,v in [('hp','delta_hp'),('pp','delta_win_pp'),('saved','rescues'),('lost','reversals')]:
            assert abs(float(r[k])-ref[v])<1e-8
    group={r['id']:r for r in rows(D/'CROSS.csv')};v=defaultdict(dict)
    for u in hard:
        if u['method']in ('KB','Plan'):v[u['id']][u['method']]=float(u['hp'])
    for k,x in group.items():
        assert float(x['net'])==v[k]['KB']-v[k]['Plan']==float(x['first'])+float(x['later'])
    # Independently check every binary counter against the stage roll-up.
    cases=[];timings=[]
    for g,prefix in [('hard',''),('short','SHORT_')]:
        counts={x['method']:x for x in rows(D/(prefix+'COST.csv'))}
        for x in rows(D/'BATCHES.csv'):
            if x['group']!=g:continue
            k=x['arm'];q=counts[k]
            if k in ('KA','KB','K0','PlanE','All'):
                assert x['C1']==q['rows1'] and x['D3']==q['rows3']
            if k in ('All','PNew'):assert q['prior']==q['rows0']
            assert not int(q['outsideFallback'])and not int(q['truncated'])
        for a in counts:
            r=[q for q in rows(D/(prefix+'FIGHTS.csv')) if q['method']==a]
            assert len(r)==len(set(q['id']for q in r))==(154 if g=='hard'else 64)
            timings.append(dict(group=g,arm=a,**{k:sum(float(z[k])for z in r)for k in ['forward','backward','seconds']}))
    table('ORDER',timings)
    for k in set(r['donor']for r in group.values()):
        cell=[]
        for c in CELLS:
            # one instance per donor per cell on this panel
            h=[r for r in group.values() if r['cell']==c and r['donor']!=k]
            assert len(h)==len(set(v['donor']for v in h))
            cell.append(st.fmean(int(r['net'])for r in h))
        cases.append(dict(excluded=k,delta=st.fmean(cell)))
    table('JACKKNIFE',sorted(cases,key=lambda z:z['delta']))
    fixed=rows(D/'FIX_ROOTS.csv')
    h=[]
    for a,b in [('KB','Plan'),('KB','KA'),('KA','K0')]:
        x=[r for r in rows(D/'FIX_DELTA.csv') if r['a']==a and r['b']==b]
        y=defaultdict(list)
        for q,r in zip(x,fixed,strict=True):
            assert q['root']==r['root']and float(q['gain'])==float(r[a+'HP'])-float(r[b+'HP'])
            y[q['donor']].append(float(q['gain']))
        n=len(y);s=np.array([[sum(y[k]),len(y[k])] for k in sorted(y)])
        bts=np.random.default_rng(11021).multinomial(n,[1/n]*n,size=10000)@s
        h.append(dict(a=a,b=b,rootmean=s[:,0].sum()/s[:,1].sum(),lo=np.quantile(bts[:,0]/bts[:,1],.025),hi=np.quantile(bts[:,0]/bts[:,1],.975)))
    table('FIX_CLUSTER',h)
    # Headroom of the developer pilot, indicative only
    pilots=read(H/'matches/development/order.json')['order'];by=defaultdict(dict)
    for *_,a in pilots:by[a[0]][a[1]]=a[3]
    ids=[r for r,b in read(H/'panel-pilot.gz')if r['cell']in CELLS]
    u=defaultdict(list)
    for r in ids:u[r['donor']].append(by[r['id']]['KB']-by[r['id']]['Plan'])
    d=[st.fmean(v)for v in u.values()]
    print('dev',len(d),st.stdev(d),math.ceil((2.80*st.stdev(d)/.5)**2))
    print('range',min(r['delta']for r in cases),max(r['delta']for r in cases),h)
    print('signed',len(read(D/'CONFIRM.json')['inputs']))
    t=[read(p) for p in (H/'clock').glob('*.json')];print('min GB',min(r['free']for r in t)*1e-9,min(r['ram']for r in t)*1.e-9,len(t))
if __name__=='__main__':run()
