"""Post-pilot follow-up, never used to select or train. Independent 8-key N/H audit of all natural cells."""
from rp_trace8 import *
from metrics8 import sgn,key
from metrics7 import paired,groups
EXTRA8=DES/'retest.json.gz'
def freeze():
    assert not (DATA/'retest').exists()
    cases=fast(DES/'trace.json.gz')
    tasks=[dict(t,g='retest',tag='vital8/retest/'+t['id'],n=8) for t in fast(PACK)['units']['pilotA']]
    assert len(tasks)==80 and len(cases['reversals'])==17
    print(put5(EXTRA8,dict(at=now().isoformat(),prior=pin(PASS),cases=cases['reversals'],tasks=tasks,
        scope='All 80 natural pilot roots x enemy, both protocols on 8 new common keys. No fit, checkpoint or primary use.',
        criterion='Replicate both signed gaps for the 17 previously found pairs. Separately combine old and new as two independent 8-key folds.')))

def followup(obs,catalog,cases):
    sample={g:{key(b['t']):b for b in obs[g]} for g in ['pilotA','pilotB','retest']}
    rows=[]
    reverse=[]
    for k,r in sample['retest'].items():
        if any(k not in sample[g] for g in ('pilotA','pilotB')):continue
        left,right=[sample[g][k] for g in ['pilotA','pilotB']]
        # Pair each original fold with a disjoint four-key half of fresh conditions.
        def combined(orig,lo):
            return dict(t=orig['t'],rows=orig['rows']+[x for x in r['rows'] if lo<=x['k']<lo+4])
        desc=row(catalog[k[0]],combined(left,0),combined(right,4),None)
        old=row(catalog[k[0]],left,right,None)
        n,h=averages(r,'N'),averages(r,'H')
        scores=[]
        for a,b in PAIRS:
            if any(v[a]==v[b] for v in [n,h]):continue
            scores.append(sgn(n[a]-n[b])*sgn(h[a]-h[b]))
        p=[(x+y)/2 for x,y in zip(old['A'],old['B'])]
        q=[(x+y)/2 for x,y in zip(old['NA'],old['NB'])]
        desc.update(fresh_N=n,fresh_H=h,early_H_on_new_N=fmean(n)-choose(p,n),
            early_N_on_new_N=fmean(n)-choose(q,n),cross_reversal=scores.count(-1),both_distinct=len(scores))
        rows.append(desc)
        for z in cases:
            if key(z)!=k:continue
            a,b=z['i'],z['j']
            nh,nn=h[a]-h[b],n[a]-n[b]
            reverse.append(dict(**z,H_new=nh,N_new=nn,H_same=int(nh*z['H_A']>0),
                    N_same=int(nn*z['N_A']>0),both=int(nh*z['H_A']>0 and nn*z['N_A']>0),
                    reverse_new=int(nh*nn<0)))
    out={g:dict(n=len(v),**diagnostic(v,['top','vs_mean','vs_pick','vs_normal','early_H_on_new_N','early_N_on_new_N']))
        for g,v in [('all',rows)]+[(k[0],v) for k,v in groups(rows,['tier']).items()] if v}
    sub=[r for r in rows if {'Offering','Combust','Bloodletting','Brutality','Hemokinesis'}&set(r['risk'])]
    if sub:
        out['self_loss']=dict(n=len(sub),**diagnostic(sub,[
            'vs_mean','vs_pick','vs_normal','early_H_on_new_N','early_N_on_new_N']))
    return dict(summary=out,rows=rows,rechecked=reverse)

if __name__=='__main__':freeze()
