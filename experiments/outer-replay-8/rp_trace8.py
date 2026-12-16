"""Condition-matched mechanics diagnostics. Keep selection folds distinct from readout folds."""
from rp_pilot8 import *
from metrics7 import write_csv
from metrics8 import key,sgn,argmin
from collections import defaultdict

def results(rows,obs,db):
    first=[]
    reversals=[]
    count=Counter()
    for g in ['pilotA','pilotB']:
        for b in obs[g]:
            t=b['t']
            u=db[t['id']]
            for m in b['pairs']:
                j,k=m['a'],m['k']
                n,h=[next(v for v in b['rows'] if (v['a'],v['k'],v['h'])==(j,k,name)) for name in 'NH']
                assert n['key']==h['key'] and n['actor']==h['actor'] and n['cache']!=h['cache']
                a=next((v for kind,v,_ in u['start']['native_counters'] if kind=='Wuppy'),None)
                first.append(dict(group=g,id=t['id'],enemy=t['enemy'],seed=t['seed'],risk=sensitive(u),
                    wuppy=a,N=n['net'],H=h['net'],nw=n['won'],hw=h['won'],n_steps=n['n'],h_steps=h['n'],
                    nrevive=n['revive'],hrevive=h['revive'],**m))
                count.update(total=1,diff=int(m['first'] is not None),opening=int(m['first']==0),
                    N_only=n['won']*(1-h['won']),H_only=h['won']*(1-n['won']),
                    opening_other=int(bool(m['entered'] or set(m['board'])-{'max_hp'} or set(m['initial'])-{'run'})))
    for r in rows:
        if r['panel']!='pilot':continue
        u=db[r['id']]
        p=u['menus'][0]['offers']+[['Skip',False]]
        for i,j in PAIRS:
            x,y,n,m=[r[k][i]-r[k][j] for k in ('A','B','NA','NB')]
            stable=(x*y>0 and n*m>0)
            count.update(pairs=1,both_stable=int(stable),reverse=int(stable and x*n<0))
            if stable and x*n<0:
                reversals.append(dict(id=r['id'],enemy=r['enemy'],seed=r['seed'],i=i,j=j,options=[p[i],p[j]],
                    H_A=x,H_B=y,N_A=n,N_B=m,risk=sensitive(u),max_hp=u['start']['max'],
                    deck=[v['kind'] for v in u['start']['deck']],relics=u['start']['native_counters']))
    return dict(totals=dict(count),reversals=reversals,first=first)

def trace():
    rows=fast(PASS)['rows']
    obs={g:[fast(open_pin(p)) for p in fast(donefile(g))['refs'].values() if p['path'].endswith('receipt')]
         for g in ['pilotA','pilotB']}
    db={r['id']:find(r['id']) for r in rows if r['panel']=='pilot'}
    out=results(rows,obs,db)
    print(out['totals'])
    OUT.mkdir(exist_ok=True)
    put5(DES/'trace.json.gz',out)
    write_csv(OUT/'first.csv',out['first'])
    if out['reversals']:
        write_csv(OUT/'reversals.csv',out['reversals'])
    write_csv(OUT/'trend.csv',[{k:r.get(k) for k in sorted(set().union(*(v.keys() for v in rows)))} for r in rows])
if __name__=='__main__':
    trace()
