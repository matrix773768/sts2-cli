"""Frozen algorithm. It never receives second-panel combat outcomes."""
from entrance import *
import math
def calibrate(seq,universe):
    cells=[];fine=[];formal=True
    for boss in BOSSES:
        raw=[]
        for side in (0,1):
            rows=[x for x in seq if x['boss']==boss and x['side']==side]
            valid=[x['win'] for x in rows if x['win']!=None]
            raw.append(dict(boss=boss,side=side,assigned=len(rows),m=len(valid),w=sum(valid),
                population=sum(e['boss']==boss and e['side']==side for e in universe)))
        fine.extend(raw)
        if min(r['m'] for r in raw)<32:
            cur=[dict(boss=boss,side=-1,collapse='side below 32',**{k:sum(r[k] for r in raw) for k in ('assigned','m','w','population')})]
        else:cur=[dict(x,collapse='') for x in raw]
        if sum(r['m'] for r in raw)<32 or sum(r['m'] for r in raw)<0.9*sum(r['assigned'] for r in raw):formal=False
        for c in cur:
            p=(c['w']+1)/(c['m']+2)
            cells.append(dict(c,p=p,h=2*p*(1-p)))
    return cells,fine,formal
def probabilities(cells,ns):
    total=sum(ns);assert total
    q=[n/total for n in ns]
    aux=[a*c['h'] for a,c in zip(q,cells,strict=True)]
    norm=sum(aux)
    t=[.2*v+.8*a/norm for v,a in zip(q,aux)] if norm>0 else q.copy()
    assert math.isclose(sum(t),1.0) and all(y>=.2*x for x,y in zip(q,t))
    return dict(R=q,T=t)
def assign(v,cells):
    lists=[[] for _ in cells]
    for uid in v['pool']:
        x=envs()[uid]
        idx,=[j for j,c in enumerate(cells) if c['boss']==x['boss'] and c['side'] in (-1,x['side'])]
        lists[idx].append(uid)
    ns=[len(w) for w in lists];p=probabilities(cells,ns)
    def choose(prob):
        at=0.
        for j,u in enumerate(prob):
            at+=u
            if v['uniform']<at:
                assert lists[j]
                return j,lists[j][0]
        raise AssertionError(v)
    return dict(i=v['i'],group=v['group'],uniform=v['uniform'],n=ns,missing=ns.count(0),
                **{k:dict(prob=a,cell=choose(a)[0],env=choose(a)[1]) for k,a in p.items()})
def proposal(n):
    b=base();people=b['future'];result=[]
    for i in range(n):
        order=sorted(people[i::n],key=lambda uid:digest('inside',i,uid))
        result.append(dict(i=i,g=268+i,group=groups()[268+i]['group'],pool=order,
              uniform=int(digest('layer',i)[:13],16)/2**52,
              future=[int(digest('future-combat','two',i,k)[:16],16) for k in range(2)],
              search=int(digest('search','two',i,'common')[:8],16)))
    assert len(set(x for r in result for x in r['future']))==2*n
    assert sum(len(v['pool']) for v in result)==len(people)==len({u for v in result for u in v['pool']})
    return result
