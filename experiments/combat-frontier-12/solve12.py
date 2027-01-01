"""Multi-answer witnesses within a declared public prefix. Incomplete != impossible."""
from questions12 import *
from collections import Counter
import math,re
from functools import lru_cache
@lru_cache(None)
def index(s):return int(s.split('hand_idx: ')[1].split(',')[0])
def now(b):return sum(e['attack'][0]*e['attack'][1] for e in b['enemies']if alive(e) and e['attack'])
def hp_events(x):return [(v[1],v[2])for v in x.get('events',[])if v[0]=='rep9d_hp']
def current(b):return {x['kind']for x in b['hand']}
def payable(x):
    b=x['b']
    return {b['hand'][index(op)]['kind'] for i,op in enumerate(x['m'])
            if i!=x['masked'] and op.startswith('PlayCard')}
def expand(nodes):
    paths=[];used=[];lost=[];stops=[];legal={};plays=[]
    for i,x in enumerate(nodes):
        if i:
            p=x['p'];a=x['a'];old=nodes[p];op=old['m'][a]
            assert p<i and a!=old['masked']
            kind=old['b']['hand'][index(op)]['kind']if op.startswith('PlayCard')else ''
            paths.append((*paths[p],a));used.append((*used[p],kind) if kind else used[p])
            plays.append(plays[p]+bool(kind))
            lost.append(lost[p]+sum(max(0,u-v)for u,v in hp_events(x)))
            if not x.get('error') and not x.get('stop'):legal.setdefault(p,[]).append((a,i))
        else:paths.append(());used.append(());lost.append(0);plays.append(0)
        if 'b'in x and not x['b']['choice']:
            b=x['b']
            stops.append((i,b,current(b),payable(x),dict(b['powers'])))
    return paths,used,plays,lost,legal,stops
def evaluate(nodes,qs,trunc=0):
    b0=nodes[0]['b'];start=dict(b0['powers'])
    paths,used,plays,lost,legal,stops=expand(nodes)
    result=[]
    for q in qs:
        es=b0['enemies'];t=q.target;ok=t<len(es)and alive(es[t])
        if not ok:
            result.append(dict(status='absent',value=None,hits=[],best=None));continue
        ref=es[t]
        def damage(b):
            cur=b['enemies']
            if t>=len(cur) or cur[t]['kind']!=ref['kind']or cur[t]['hp']>=1000000:return None
            return ref['hp']-max(0,cur[t]['hp'])
        hits={}
        for i,b,hand,pay,pw in stops:
            if plays[i]>q.depth:continue
            dmg=damage(b)
            if q.family==5:
                if dmg is not None and dmg>=ref['hp']:hits[i]=now(b)if q.op=='pressure'else 1
                continue
            if b['block']<q.block or b['energy']<q.reserve:continue
            if q.damage and (dmg is None or dmg<q.damage):continue
            if q.forbid&1 and 'StrikeIronclad'in used[i] or q.forbid&2 and 'DefendIronclad'in used[i]:continue
            if q.family==3:
                subject=q.subject
                if q.op=='toTop':valid=bool(b['top'] and b['top'][0]['kind']==subject)
                elif q.op=='access':valid=subject in hand
                elif q.op=='use':valid=subject in used[i]
                else:valid=subject in pay
                if valid:hits[i]=1
            elif q.family==6:
                growth=pw.get(q.subject,0)-(start.get(q.subject,0)if q.op=='grow'else 0)
                if growth>0:hits[i]=growth
            elif q.op=='minPaid':hits[i]=lost[i]
            elif q.op=='maxDamage':
                if dmg is not None:hits[i]=max(0,dmg)
            else:hits[i]=b['block']
        if q.family==5:
            # Winning combat removes live targets, including departed minions.
            for i,x in enumerate(nodes):
                if x.get('end',0)>0 and plays[i]<=q.depth:hits[i]=int(q.op=='kill')
        fn=min if q.op in ('minPaid','pressure')else max
        value=fn(hits.values(),default=None)
        best=next((i for i,v in hits.items() if v==value),None)
        status=('lower_or_upper' if hits else 'unknown') if trunc else ('solved' if hits else 'impossible')
        result.append(dict(status=status,value=value,hits=list(hits),best=best))
    return result
def answer(q,row):
    v=(row['value'] or 0)/scale(q)
    return [int(bool(row['hits'])),v,v*v,int(row['status']in ('solved','impossible','lower_or_upper')),
        int(row['status']in ('solved','impossible'))]
def weighted(values):
    assert all(0<w<=1 for w,y,b in values)
    assert abs(math.fsum(w for w,y,b in values)-1)<1e-9
    unknown=math.fsum(w for w,y,b in values if y is None)
    moments=[math.fsum(w*b**k for w,y,b in values if y)for k in range(3)]
    return moments,[moments[0],moments[0]+unknown]
def common(success,weights,observations):
    """One action per information set. A revealed hand can refine the partition."""
    assert len(weights)==len(observations)==len(success)and abs(sum(weights)-1)<1e-9
    return sum(max(sum(w for w,x,group in zip(weights,success,observations)if group==g and a in x)
        for a in set.union(*success)) for g in set(observations))
def tests():
    (p,x,y),bounds=weighted([(.5,True,18),(.25,True,6),(.25,False,0)])
    assert (p,x,y,x/p,y/p-(x/p)**2)==(.75,10.5,171,14,32)
    assert weighted([(.5,True,1),(.5,None,0)])[1]==[.5,1.]
    assert [common([{0},{1}],[.5,.5],part) for part in [[0,0],[0,1]]]==[.5,1.]
    print('moments and information sets passed')
if __name__=='__main__':tests()
