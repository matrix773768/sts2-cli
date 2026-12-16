"""Post-gate diagnostics. All flags here are descriptions, never training features or weights."""
from rp_trace8 import *
from metrics7 import groups
from collections import defaultdict

def diagnose(rows,obs,db):
    controls=[]
    crossed=[]
    records=[]
    for name in ('pilotA','pilotB'):
        for b in obs[name]:
            t=b['t']
            u=db[t['id']]
            for m in b['pairs']:
                j,k=m['a'],m['k']
                n,h=[next(r for r in b['rows'] if (r['a'],r['k'],r['h'])==(j,k,p)) for p in ('N','H')]
                risk=sensitive(u)
                ex=set(risk)-{'BurningBlood','BlackBlood'}
                if ex:
                    cut=bool(ex&{'Offering','Combust','Bloodletting','Brutality','Hemokinesis'})
                else:cut=False
                for s,ok in [('all',True),('starter-only flag',not ex),('additional marker',bool(ex)),('self-loss card present or offered',cut),
                        ('RedSkull','RedSkull' in ex),('Wuppy','Wuppy' in ex),('HP cap growth option','Feed' in ex)]:
                    if ok:
                        records.append(dict(group=s,id=t['id'],enemy=t['enemy'],seed=t['seed'],first=m['first'],
                            N=n['net'],H=h['net'],nwin=n['won'],hwin=h['won'],longest=h['n']))
    for (flag,),v in groups(records,['group']).items():
        subset={key(x) for x in v}
        cells=[r for r in rows if r['panel']=='pilot' and key(r) in subset]
        m=paired(cells,'vs_mean')
        controls.append(dict(flag=flag,worlds=m['worlds'],cells=len(cells),pairs=len(v),vs_mean=m['delta'],lo=m['lo'],hi=m['hi'],
            vs_pick=paired(cells,'vs_pick')['delta'],vs_normal=paired(cells,'vs_normal')['delta'],
            divergence=fmean(t['first'] is not None for t in v),first_action=fmean(t['first']==0 for t in v),
            median_first=statistics.median(t['first'] for t in v if t['first'] is not None),
            lower_H=fmean(t['H']<t['N'] for t in v),Nwin=fmean(t['nwin'] for t in v),Hwin=fmean(t['hwin'] for t in v),
            longest=max(t['longest'] for t in v)))
    # Distinguish censored N deaths from direction changes among wins on the same stream.
    for (name,e),v in groups([t for t in records if t['group']=='all'],['id','enemy']).items():
        survivors=[t for t in v if t['nwin'] and t['hwin']]
        crossed.append(dict(id=name,enemy=e,pairs=len(v),both_won=len(survivors),
          H_only=sum(t['hwin'] and not t['nwin'] for t in v),N_only=sum(t['nwin'] and not t['hwin'] for t in v),
          H_cost=mean(t['H']-t['N'] for t in survivors),abs_gap=mean(abs(t['H']-t['N']) for t in survivors),
          same_trace_prefix=sum(t['first'] is None for t in v),first_action=sum(t['first']==0 for t in v)))
    return controls,crossed

if __name__=='__main__':
    rows=fast(PASS)['rows']
    obs={g:[fast(open_pin(p)) for p in fast(donefile(g))['refs'].values() if p['path'].endswith('receipt')]
         for g in ['pilotA','pilotB']}
    db={r['id']:find(r['id']) for r in rows if r['panel']=='pilot'}
    controls,crossed=diagnose(rows,obs,db)
    write_csv(OUT/'mechanisms.csv',controls)
    write_csv(OUT/'same_keys.csv',crossed)
    print(controls[0],flush=True)
