"""A separate two-opportunity finite policy game.

D1 uses the deterministic minimum rule for the D1 damage deadline. D2 sees
the hand, then optimizes among pass and every payable basic defense followed
by EndTurn. For this class only the multiset matters. Enumerate every
five-subset with physical multiplicity. Salts retrieve witnesses, never
probabilities. Reject a support hole, shuffles, hand triggers or RNG in
either settlement. Do not interpret this as unrestricted two-turn control.
"""
from pay121 import *
from itertools import combinations
def hand(cards):
    return tuple(sorted((c['kind'],c['level'],c['base_cost'])for c in cards))
def support(c):
    if c['top']or c['bottom']or c['hand']or c['choice']:return {}
    if any(k not in ('Strength','Dexterity','Vulnerable','Frail','Weak','Plating','Thorns')for k,n in c['powers']):return {}
    if any(k in ('SneckoEye','RunicPyramid','Toolbox','RingOfTheSnake','UnceasingTop','BagOfPreparation','RingOfTheSerpent','GamblingChip')for k,_ in c['relics']):return {}
    pile=[t for t,n in c['bag']for _ in range(n)]
    if not 5<=len(pile)<=8:return {}
    if any(u['affliction']!='None'or u['enchantments']or u['cost_modifiers'] or u['kind']in ('Void','Dazed','Burn','Wound','Decay','Regret','Doubt','Shame') for u in pile):return {}
    if len({sig(v)for v in pile})!=len(set(hand(pile))):return {}
    return Counter(hand(x)for x in combinations(pile,5))
def defense(x):
    n=x['nodes'];d=n[0];b=d['b']
    if x['unresolved']or b['choice']:return None
    actions=[None]+[i for i,a in enumerate(d['m']) if i!=d['masked']and a.startswith('PlayCard')and
        b['hand'][int(a.split('hand_idx: ')[1].split(',')[0])]['kind']=='DefendIronclad']
    rows=[]
    for a in actions:
        if a is None:i=0
        else:i=next((j for j,r in enumerate(n)if r.get('p')==0 and r['a']==a),None)
        if i is None or 'b'not in n[i] or n[i]['b']['choice']:return None
        j=next((j for j,r in enumerate(n)if r.get('p')==i and r['pass']),None)
        if j is None:return None
        y=n[j]
        if not y.get('c') and not y.get('end'):return None
        path=branch(n,j);ev=[e for t in path for e in t['events']]
        if not any(e[0]=='launch121'for e in ev):return None
        paid,heal=flow(ev)
        assert b['hp']-paid+heal==(y['c']['hp']if y.get('c')else y['end'])
        rows.append([paid,heal,moves(n,j),ev,sig(y.get('c'))])
    return sorted(rows,key=lambda r:(r[0],len(r[2]),r[2]))
def solve(pr,r,v,first,serial):
    if first['end'] is not None or not any(e[0]=='launch121'for e in first['events']):return 'no first opportunity'
    seq=r['prefix']+v['side']
    at=len(seq);sq=seq+first['tape'];fork=[r['step'],v['key']];k=r['id']
    cut=pr(k,sq,fork=fork,trace=True)['trail'][-1]['cuts'][0][0]
    assert sig(cut)==first['c']
    req=support(cut)
    if not req:return 'outside simple five-draw domain'
    branches={};reads=0
    for t in range(300):
        salt=1305000000000000+serial*1000+t
        x=pr(k,sq,fork=fork,fork2=[at,salt],trace=True)
        reads+=1
        if not x.get('nodes'):return 'early terminal'
        c=x['trail'][-1]['cuts'][0][0];after=x['trail'][-1]['events']
        if c!=cut or flow(after)!=(0,0) or after:return 'changed settlement or trigger'
        d=x['nodes'][0]['b'];hh=hand(d['hand'])
        if hh not in req or d['hp']!=c['hp'] or d['choice']:return 'support mismatch'
        if hh in branches:continue
        y=pr(k,sq,fork=fork,fork2=[at,salt],depth=1,pay=True)
        assert y['nodes'][0]['b']==d
        opts=defense(y)
        if not opts:return 'open defense settlement'
        tape=sq+opts[0][2]
        check=pr(k,tape,fork=fork,fork2=[at,salt],trace=True)
        events=[]
        for s in check['trail'][len(sq):]:
            if s['cuts']:events.extend(s['cuts'][0][1]);break
            events.extend(s['events'])
        assert events==opts[0][3]
        branches[hh]=dict(hand=hh,mass=req[hh],seed=salt,d=d,options=opts,proof=sig(check))
        if len(branches)==len(req):break
    if set(branches)!=set(req):return 'incomplete support'
    return dict(deck=cut,first=first,branches=list(branches.values()),read=reads,den=sum(req.values()),
        num=sum(x['mass']*(x['options'][0][0]+first['paid'])for x in branches.values()))
def run():
    guard()
    jobs=read(W/'planning/double.gz')
    plan=[r[:3]for r in jobs if min(x[0]for x in r[3])>=5 and max(x[0]for x in r[3])<=8]
    save(W/'rosters/double.json',dict(plan=plan,code=digest(Path(__file__)),support='C2 hypergeometric 5, 300 retrieval keys, no missed mass'))
    t=time.monotonic();count=Counter()
    with closing(Probe())as pr:
        for i,(folder,root,k)in enumerate(plan):
            guard(False)
            p=W/f'double/{root}.gz'
            if not p.exists():
                raw=read(W/f'paid/{folder}/{root}.gz');r=raw['r'];rows=[]
                for j,(_,s)in enumerate(raw['result']):
                    x=solve(pr,r,raw['sides'][j//2],s,i*4+j)
                    rows.append(x)
                    if type(x)==str:break
                save(p,dict(r=r,cells=rows,origin=folder))
            a=read(p)['cells'];count[a[-1]if type(a[-1])==str else 'complete']+=1
            print(i,k,count,round(time.monotonic()-t,1),flush=True)
if __name__=='__main__':run()
