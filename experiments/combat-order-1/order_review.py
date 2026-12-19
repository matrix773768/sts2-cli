"""Cross-check the signed edges by grouping identical futures, not by the online pair comparator."""
import math,itertools,orjson
from collections import Counter,defaultdict
def pack(x):return orjson.dumps(x,option=orjson.OPT_SORT_KEYS)
def separate(o):
    a=o['end']
    if a.get('terminal') or a.get('choice') is not None or a['phase']!='PlayerTurnStart':return
    monsters=a['enemies']
    if not monsters or not 0<a['hp']<=a['max_hp'] or any(e['hp']<1 or e['hp']>e['max_hp'] for e in monsters):return
    if any(x in pack(monsters).decode() for x in 'SplitOn Rebirth Invincible Dormant Intangible Revive ModeShift'.split()):return
    health=[a['hp']]+[-e['hp'] for e in monsters]
    data=dict(a);del data['hp']
    data['enemies']=[dict(t,hp=0) for t in monsters]
    discard=data.pop('discard')
    low=tuple(a['hp']<=v for v in [1,5,12,a['max_hp']*.25,a['max_hp']/3,a['max_hp']*.5,a['max_hp']*.75])
    if {'LizardTail','RedSkull','MeatOnTheBone'}.intersection(t[0] for t in a['relics']):low=(a['hp'],)
    zone=pack(discard)
    if any(v in zone.decode() for v in 'Headbutt DrawTopDiscard TopOfDiscard Hologram Exhume'.split()):pile=zone
    else:pile=tuple(sorted(map(pack,discard)))
    return (pack(data),pile,low),health,zone
def edges(log,stats=None):
    menus=log['options'];scores=log.get('scores')
    groups=defaultdict(list);actions=set();states=set();expected=[]
    for j,x in enumerate(menus):
        u=tuple(x['actions'])
        if x['end'].get('terminal') or u in actions:continue
        actions.add(u)
        t=pack(x['end'])
        if t in states:continue
        states.add(t);info=separate(x)
        if info:groups[info[0]].append((j,*info[1:]))
    if stats is not None:
        assert len(states)==stats['unique'] and len(actions)==stats.get('complete',0)
        assert math.comb(len(states),2)==stats['pairs']
    touched=set()
    if scores and not log['pending_root']:
        for k,bucket in groups.items():
            for (i,x,s),(j,y,t) in itertools.permutations(bucket,2):
                if x!=y and all(m>=n for m,n in zip(x,y,strict=True)):
                    expected.append([i,j,'H' if s==t else 'M',sum(x[1:])-sum(y[1:]),x[0]-y[0],scores[i]-scores[j]])
                    touched.add(k)
    if stats is not None:
        assert len(expected)==stats.get('comparable',0)
        assert stats.get('front',len(states))==len(states)-len({v[1] for v in expected})
        assert stats['pairs']==sum(stats.get(k,0) for k in ('comparable','tie','public_or_threshold','barrier','trade','discard_risk','pending_pair','unscored_pair'))
    return sorted(expected),dict(groups=len(groups),signed_groups=len(touched),no_pair_groups=len(groups)-len(touched))
def independently_pick(log,arm):
    c=log['co'];detail=c.get('local')
    if not detail or not detail[2]:return
    start,last,meta=detail
    values=log['scores'];k=len(values)
    near=[i for i,z in enumerate(log['options']) if not z['end'].get('terminal') and z['end']['choice']==None and values[start%k]-values[i]<=.5]
    assert near==meta['eligible'] and len(near)>=2
    # Preserve duplicates here. R/ALL operate on the physical menu, census is de-duplicated.
    groups=defaultdict(list);signed=set()
    for i in near:
        info=separate(log['options'][i])
        if info:groups[info[0]].append((i,*info[1:]))
    for group in groups.values():
        for (i,x,s),(j,y,t) in itertools.permutations(group,2):
            if s==t and x!=y and all(m>=n for m,n in zip(x,y,strict=True)):signed.add((i,j))
    assert signed=={(near[i],near[j]) for i,j in meta['H']}
    best=[i for i in near if arm=='L' or i not in {j for u,j in signed}]
    if arm=='R':
        candidates=[i for i in best if (i,start%k) in signed]
        expect=max(candidates,key=lambda i:values[i],default=start%k)
    else:expect=max(best,key=lambda i:(meta['f'][near.index(i)],values[i]))
    assert expect==last%k==meta['new'] and meta['old']==start%k
def logprob(x):
    import numpy as np
    t=x-np.max(x);return t-np.log(np.exp(t).sum())
def routes(z,model):
    import numpy as np
    # Reference-corrected log probability of the complete suffix. Shared terms cancel.
    delta=np.subtract(model['actor'][1:],z['base'][1:])
    x={};entropy=[];kl=[];flips=[]
    for j,(ids,h,u,bind,mask,cap,path) in enumerate(z['menus']):
        assert mask not in ids and len(set(ids))==len(u)==len(h)==len(bind)
        a=logprob(np.array(u));b=logprob(np.array(u)+np.array(h)@delta)
        x[j]=(a,b-a)
        entropy.append(float(-np.exp(b)@b));kl.append(float(np.exp(a)@(a-b)))
        flips.append(bool(a.argmax()!=b.argmax()))
    base={};adjust={};paths={};cards={}
    for k,seq in z['paths'].items():
        j=int(k);base[j]=sum(x[m][0][i] for m,i in seq);adjust[j]=sum(x[m][1][i] for m,i in seq)
        paths[j]=[z['menus'][m][0][i] for m,i in seq]
        cards[j]=[z['menus'][m][3][i].get('card',z['menus'][m][3][i].get('kind')) for m,i in seq]
        for step,(m,i) in enumerate(seq):assert z['menus'][m][-1]==paths[j][:step]
    return base,adjust,paths,cards,dict(positions=len(kl),entropy=sum(entropy),kl=sum(kl),flips=sum(flips))
def style(x,y):
    if x==y:return 'same_cards'
    if Counter(x)==Counter(y):return 'reorder'
    if abs(len(x)-len(y))==1:
        a,b=sorted([x,y],key=len)
        if any(a==b[:k]+b[k+1:] for k in range(len(b))):return 'insert'
    return 'mixed'
