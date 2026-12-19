"""Public partial order and last-mile local decision. No access to outcomes, deck order, seed or hidden world."""
from collections import Counter
from itertools import combinations
import math,orjson,numpy as np
from order_reference import pick,margin
def wire(x):return orjson.dumps(x,option=orjson.OPT_SORT_KEYS)
def token(b):
    if b.get('terminal') or b.get('choice') is not None or b.get('phase')!='PlayerTurnStart':return None
    es=b['enemies']
    if not es or not (0<b['hp']<=b['max_hp']) or any(not (0<e['hp']<=e['max_hp']) for e in es):return None
    # No asserted monotonicity at phase boundaries, HP triggers or unknown zone contents.
    if any(x in wire(es) for x in (b'Rebirth',b'Revive',b'SplitOn',b'Invincible',b'Intangible',b'ModeShift',b'Dormant')):return None
    c=dict(b);del c['hp']
    c['enemies']=[{k:v for k,v in e.items() if k!='hp'} for e in es]
    z=c.pop('discard')
    strict=wire(z);bag=tuple(sorted(wire(x) for x in z))
    ids={r[0] for r in b['relics']}
    counts=tuple((p,b['hp']<=p*b['max_hp']) for p in (.25,.3333333333333333,.5,.75))
    flags=tuple((i,b['hp']<=i) for i in (1,5,12))
    if 'RedSkull' in ids or 'MeatOnTheBone' in ids:counts+=(('threshold',b['hp']*2<=b['max_hp']),)
    if any(t in ids for t in ('LizardTail','RedSkull','MeatOnTheBone')):flags+=((0,b['hp']),)
    # Order changes are only approximate. Require identical card instances' public properties.
    safe=not any(x in strict for x in (b'DrawTopDiscard',b'TopOfDiscard',b'Headbutt',b'Hologram',b'Exhume'))
    return (wire(c),bag,counts,flags),strict,safe,(b['hp'],*[-v['hp'] for v in es])
def orient(a,b):
    if a is None or b is None:return 'barrier'
    if a[0]!=b[0]:return 'public_or_threshold'
    if a[1]!=b[1] and not(a[2] and b[2]):return 'discard_risk'
    x=a[3];y=b[3]
    if x==y:return 'tie'
    d=[u-v for u,v in zip(x,y,strict=True)]
    if max(d)>0 and min(d)<0:return 'trade'
    return (1 if min(d)>=0 else -1,'H' if a[1]==b[1] else 'M',abs(sum(d[1:])),abs(d[0]))
def census(l):
    options=l['options'];vals=l.get('scores');stats=Counter()
    stats['roots']=1;stats['raw']=len(options);stats['prefixes']=len(l.get('prefixes',[]))
    stats['pending']=int(l['pending_root']);seen=set();unique={};cols={}
    for i,x in enumerate(options):
        p=tuple(x['actions']);b=x['end']
        if p in seen:stats['duplicate_path']+=1;continue
        seen.add(p)
        if b.get('terminal'):stats['terminal']+=1;continue
        stats['complete']+=1
        sig=wire(b)
        if sig in unique:stats['duplicate_C']+=1;continue
        unique[sig]=i;cols[i]=token(b)
    stats['unique']=len(cols);stats['pairs']=len(cols)*(len(cols)-1)//2
    deploy=l.get('chosen',l.get('chance_override'))
    if l['pending_root'] or not vals:
        stats['pending_pair' if l['pending_root'] else 'unscored_pair']=stats['pairs'];return stats,[]
    edges=[];down=set();best=max(vals[i] for i in cols) if cols else None
    stats['deployable']=int(deploy in cols and vals[deploy]==best)
    for i,j in combinations(cols,2):
        p=orient(cols[i],cols[j])
        if isinstance(p,str):stats[p]+=1;continue
        direction,grade,d,h=p;u,v=(i,j) if direction==1 else (j,i)
        gap=vals[u]-vals[v]
        down.add(v);stats[grade]+=1;stats['comparable']+=1
        stats['correct' if gap>0 else 'equal' if gap==0 else 'reversed']+=1
        stats['conflict']+=int(gap < -1)
        stats['near_bad']+=int(-.5<=gap<=0);stats['deep_reversed']+=int(gap<0 and best-vals[v]>.5)
        stats['dominated_choice']|=int(deploy==v)
        stats['near_H_action']|=int(deploy==v and best==vals[v] and gap>=-.5 and grade=='H')
        edges.append([u,v,grade,d,h,gap])
    stats['front']=len(cols)-len(down)
    stats['with_pairs']=int(bool(edges))
    return stats,edges
def local_features(ends,hidden):
    x=np.asarray(hidden,dtype='f4')
    assert x.shape==(len(ends),40) and np.isfinite(x).all()
    return np.hstack((x,np.array([[b['hp']/5,*([-e['hp']/6 for e in b['enemies']]+[0]*6)[:6]] for b in ends],dtype='f4')))
def select(arm,options,scores,answer,pending,score):
    n=len(options);i=answer%n
    if arm in ('W','A') or pending or options[i]['end'].get('terminal'):return answer,None
    live=[j for j,o in enumerate(options) if not o['end'].get('terminal') and o['end'].get('choice') is None]
    if i not in live or scores[i]!=max(scores[j] for j in live):return answer,None
    near=[j for j in live if scores[i]-scores[j]<=.5]
    if len(near)<2:return answer,None
    ends=[options[j]['end'] for j in near];tags=[token(b) for b in ends]
    edges=[]
    for a,b in combinations(range(len(near)),2):
        e=orient(tags[a],tags[b])
        if isinstance(e,tuple) and e[1]=='H':edges.append((a,b) if e[0]>0 else (b,a))
    w=[scores[j] for j in near]
    f=score(near,ends) if arm!='R' else [0.]*len(w)
    t=pick(w,f,edges,near.index(i),arm)
    change=near[t]
    relation=orient(tags[t],tags[near.index(i)]) if change!=i else 'same'
    return change+(answer-i),dict(old=i,new=change,eligible=near,H=[list(z) for z in edges],f=f,
           link=list(relation) if isinstance(relation,tuple) else relation,
           potions=ends[t]['potions']!=options[i]['end']['potions'])
