"""Public pre-decision observation, identities and FP64 rules. No world identifiers in prediction."""
from bv import *
from math import fsum,isfinite
from collections import Counter
from functools import lru_cache
from OuterRoute.policy import P2
def region(p):return p['region'] if p['act']==1 else 'Hive'
@lru_cache(1)
def pool():return P2().pools
def targets(p):
    table=pool().names[region(p)]
    assert p['boss'] in table['Boss'] and len(table['Elite'])==3
    return [ordinary(p),*table['Elite'],p['boss']]
def ordinary(p):
    return 'Weak' if p['monster_visits']<(3 if p['act']==1 else 2) else 'Normal'
def first_mixture(p,seen):
    m=pool().mixture(p,seen)
    law=(m['Weak'] or m['Normal'])[0]
    assert abs(fsum(x for _,x in law)-1)<1e-10
    return law
def progress(p,nodes):
    roots=[b for x,k,b in nodes if k=='Ancient' and b]
    assert len(roots)==1
    lo=min(nodes[j][0][1] for j in roots[0])
    ends={i for i,(x,k,b) in enumerate(nodes) if k=='Boss'}
    hi=max(x[1] for x,_,edges in nodes if ends.intersection(edges))
    assert lo<hi and (lo,hi)==(1,16-p['act']),(lo,hi)
    y=p['pos'][1] if p['pos'] is not None else 0
    return max(0.,min(1.,(y-lo)/(hi-lo)))
def weights(t):
    if not 0<=t<=1:raise ValueError('progress')
    u=2*t if t<=.5 else 2*(1-t)
    end=(.60,.30,.10) if t<=.5 else (0.,0.,1.)
    return tuple(fsum([(1-u)*x,u*y]) for x,y in zip(end,(.30,.35,.35)))
def select(values,ids,skip,legacy,t,arm):
    assert len(values)==len(set(ids))==len(ids)==4 and skip in ids and legacy in ids
    if not all(len(r)==3 and all(map(isfinite,r)) for r in values):raise ValueError('non-finite model')
    coeff={'P':weights(t),'T':weights(t),'F':(0.,.5,.5),'M':(.30,.35,.35)}[arm]
    scores=[fsum(a*b for a,b in zip(r,coeff)) for r in values]
    best=min(scores)
    tied=[n for n,v in zip(ids,scores) if v==best]
    pick=legacy if legacy in tied else next((n for n in tied if n!=skip),skip)
    if arm=='T' and scores[ids.index(skip)]-best<.5:pick=skip
    return pick,scores

def history(w,t):
    return [[f['floor'],f['room'],f['enc']] for f in w['settled'] if f['entry_step']<t]
def query(w,r,v):
    t=r['step'];o=r['offers']
    return dict(step=t,public=r['ov_pre'],decision=r['ov'],legal=r['menu'],mask=r['mask'],
        nodes=w['maps'][r['pre']['map']],boss=v['boss'],after=v['after'],rest=o['rest'],
        seen=history(w,t),offers=o['cards'],bundle=o['bundles'],enchant=o['enchant'])
def candidates(a):
    w=a['world']
    lookup={z['step']:z for z in a['model_requests'] if z['reason']=='candidate'}
    for r in w['rows']:
        if r['step'] in lookup:yield r
def builds(p,opts):
    return [dict(p,**v['projection']) for v in opts]
def fingerprint(p):
    return sig([sorted(map(sig,p['deck'])),sorted(map(sig,p['native_counters']))])
def resource(p):
    return sig([p[k] for k in ('hp','max','gold','potions','potion_slots','belt')])
def edit(a,b):
    x,y=[Counter(map(sig,p['deck'])) for p in (a,b)]
    return max(sum((x-y).values()),sum((y-x).values()))
def post(r):
    return builds(r['ov_pre'],r['ov']['candidates'])
def visible(q):
    assert not q['after'] and q['boss'] and q['public']['boss'] in (None,q['boss'])
    return dict(q['public'],boss=q['boss'])
def decision(q):
    p=visible(q)
    return progress(p,q['nodes']),targets(p)
