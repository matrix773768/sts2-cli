"""Interventions independent of the post-draw budget. Keep Fast available by construction."""
import statistics as stat
from math import sqrt
import menus7 as make
from horizon7 import Wave,plus
from passage7 import Watch,supply,hint,profile,choose

def params(name):
    a=name.split('_')
    if a[0]=='U':
        _,base,seed,n=a
        return dict(design='panel',policy=int(base),boost=2,roll=int(n),key=613473110+int(seed)*18000009281,
            samples=4,restore=2,order='cash',weight=.6,confirm=0,depth=0,all=True,abstain=0)
    if a[0]=='L':
        _,menu,policy,roll=a
        return dict(design='supply',menu=menu,policy=int(policy),boost=2,roll=int(roll),
            samples=4,restore=2,order='cash',weight=.6,confirm=0,depth=0,all=True,abstain=0)
    from decision7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='panel':return Wave(q,cfg,plan,lane)
    if cfg['design']=='supply':return Market(q,cfg,plan,lane)
    from decision7 import dispatch
    return dispatch(q,cfg,plan,lane)
def extend(q,rows,scores,offer,mode,n=2):
    paths=q['routes']
    if not rows or len(offer['words'])==16:return offer
    a=[];seen=set();present=set(map(tuple,offer['words']))
    def state(i):
        b=rows[i]['end']
        if b.get('terminal')or b['phase']!='PlayerTurnStart':return None
        p=supply.native(b)
        if p is None:return None
        return b['hp'],p
    for i,path in enumerate(paths):
        if tuple(path)in present:seen.add(state(i))
    for i in sorted(range(len(rows)),key=lambda j:(-scores[j],j)):
        if tuple(paths[i])in present or make.is_discard(q,paths[i]):continue
        r=state(i)
        if r is None or r in seen:continue
        seen.add(r)
        hp,s=r
        # Each eligibility candidate is an already executed path in the player's
        # original search. The forecast simply requests further investigation.
        if mode=='score':e=None;value=scores[i]
        else:
            e=hint(s,mode,3)
            value=.25*scores[i]+.75*(hp-e['loss'])
        a.append([value,i,e,profile(s)])
    a.sort(key=lambda x:(-x[0],x[1]))
    for row in a[:min(n,16-len(offer['words']))]:
        offer['kinds'].append('supply')
        offer['witness'].append(row)
        offer['words'].append(rows[row[1]]['actions'])
    if a:offer['eligible7']=len(a)
    return offer
class Market(Wave):
    def candidates(self):
        return extend(self.q,self.rows,self.scores,super().candidates(),self.cfg['menu'])
