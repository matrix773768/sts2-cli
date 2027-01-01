"""Diagnostic after results. Fixed public observations and menus only, never
loaded by a runner. Rebuild original allocation first; treat each alternate
budget decision as missing further prices. Never credit it with any HP."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
from typing import NamedTuple
from math import isclose
import sys
import supply7 as s
from scores7 import H,W,D,load,table,read,HARD
from clock7 import pulse
ORIGINAL=976413
class Slot(NamedTuple):
    raw:s.Card
    extra:int
def project(c):
    base=s.project_card(c)
    name=c['kind']
    enhanced=-1 if name=='Dismantle'else (2+int(c['level']>0)if name=='SwordBoomerang'else 0)
    return Slot(base,enhanced)
def stocks(b,comparison):
    stock,u,needs=s.native(b)
    enemies=[e for e in b['enemies']if e['hp']>0]
    if len(enemies)!=1:return (stock,u,needs),False
    tagged=s.Stock(tuple(map(project,b['top'])),tuple(sorted(project(c)for c,n in b['bag']for _ in range(n))),
        tuple(map(project,reversed(b['bottom']))),tuple(sorted(map(project,b['discard']))))
    assert stock==s.Stock(*(tuple(x.raw for x in items)for items in tagged))
    extra=any(x.extra!=0 for items in tagged for x in items)
    return (tagged if comparison and extra else stock,u,needs),extra
@lru_cache(32768)
def expanded(hand,energy,exposed,power,weak,dex,frail):
    # The same affordable subset recurrence; use vulnerability *at play time*.
    # Restrict the change to two attack multiplicities on single-enemy boards.
    options={(0,0,exposed,power,0,0):0}
    for i,t in enumerate(hand):
        c=t.raw
        if c.cost>energy or i and hand[i-1]==t:continue
        repeat=c.hits+(int(exposed>0)if t.extra<0 else t.extra)
        hit=0
        if c.hit>0:hit=max(c.hit+power,0)*(3 if weak else 4)*(3 if exposed>0 else 2)//8*repeat
        g=max(0,c.guard+dex)*(3 if frail else 4)//4 if c.guard else 0
        sub=expanded(hand[:i]+hand[i+1:],energy-c.cost,exposed+c.expose,power+c.gain,weak,dex,frail)
        for a,b,e,t,d,expiry,bill in sub:
            k=(a+hit,b+g,e,t,d+c.delay,expiry+c.expires)
            v=c.bill+bill
            if k not in options or v<options[k]:options[k]=v
    return tuple((*k,v)for k,v in options.items())
normal=s.build
def build(hand,u,need):
    if not hand or type(hand[0])is s.Card:return normal(hand,u,need)
    return expanded(hand,need.energy,u.exposed,u.strength,u.weak>0,u.dex,u.frail>0)
def effect(a,first,hints,verify=False):
    priorities={};uplift={}
    preferred=a['base']
    for j,val in enumerate(a['prior']):
        if val is None or j==preferred:continue
        row=a['priority'][str(j)]
        g,d,m,sd=row[:4]
        score=(1+sd+.22*min(20,abs(d-m)))/(1+max(0,-g))
        if j in hints:
            x=hints[j];y=hints[preferred]
            delta=first[j]['player']-first[preferred]['player']+y['loss']-x['loss']
            uplift[j]=delta
            shock=2*abs(x['avoid']-y['avoid'])+abs(x['extend']-y['extend'])
            score+=(.38*min(12,max(0,delta))+.15*min(8,abs(d-delta))+shock)/(1+.45*abs(g))
            if verify:assert abs(row[5]-delta)<1e-10
        if verify:assert abs(row[4]-score)<1e-10
        priorities[j]=score
    gate=preferred!=0 or a['initial']!=preferred or any(
        a['priority'][str(j)][3]>.5 and score>1 or a['priority'][str(j)][1]>1 for j,score in priorities.items())
    rank=sorted(priorities,key=priorities.get,reverse=True)
    focus=list(dict.fromkeys([preferred,0]+rank))[:3]
    if verify:
        assert focus==a['focus'] and gate==(len(a['steps'])>2)
        assert a['reason']==('contest'if gate else'hold')
    return gate,frozenset(focus),uplift
def measure(a,d):
    raw={int(k):v[1]for k,v in a['windows'].items()}
    first=d['first']
    ref=effect(a,first,raw,True)
    eligible=0
    base={};multi={}
    for i,v in raw.items():
        board=first[i]['boundary']
        base[i],present=stocks(board,False)
        multi[i],_=stocks(board,True)
        eligible+=int(present)
    pre={}
    def price(h,key,samples):
        if (h,key,samples) not in pre:pre[h,key,samples]=s.schedule(*h,samples,.13,key)
        return pre[h,key,samples]
    # Float fields have crossed a Rust/Python JSON round trip. Reproduce the
    # actual gate and membership both before and after this round trip.
    repeated={i:price(t,ORIGINAL,2)for i,t in base.items()}
    assert all(isclose(raw[i][k],v,abs_tol=1.e-11,rel_tol=1.e-14)
               for i,h in repeated.items() for k,v in h.items())
    ref=effect(a,first,repeated,True)
    raw=repeated
    def compare(scores):
        gate,chosen,shift=effect(a,first,scores)
        delta=[abs(shift[i]-v)for i,v in ref[2].items()if i in shift]
        bumped=sum(abs(v['loss']-raw[i]['loss'])>1e-8 for i,v in scores.items())
        lethal=sum(abs(v['kill']-raw[i]['kill'])>1e-8 for i,v in scores.items())
        return [bumped,lethal,sum(x>1e-8 for x in delta),max(delta,default=0),
             int(gate!=ref[0]),int(gate and ref[0]and chosen!=ref[1])]
    corrected={i:price(t,ORIGINAL,2)for i,t in multi.items()}
    above=compare(corrected)
    assert not any(above)or eligible
    alt=[compare({i:price(t,ORIGINAL+j*81371,2)for i,t in base.items()})for j in range(1,9)]
    # Independent draws for the same projection describe repeatability, not truth.
    return dict(n=len(raw),eligible=eligible,compared=len(ref[2]),changed=above[0],kill=above[1],relative=above[2],
        largest=above[3],gate=above[4],budget=above[5],offgate=compare({})[4],offbudget=compare({})[5],
        other=sum(r[0]for r in alt),otherKill=sum(r[1]for r in alt),otherRel=sum(r[2]for r in alt),
        otherOver1=sum(r[3]>1 for r in alt),otherGate=sum(r[4]for r in alt),otherBudget=sum(r[5]for r in alt))
def run(folder):
    assert folder in ('readPlanPilot','readPlanFinal')
    complete=folder=='readPlanFinal'
    n=157 if complete else 4
    s.build=build
    saved=load(H/'jobs'/(folder+'.json'))
    assert saved['n']==n
    truth=load(H/'jobs/nativeFinal_0_0.json')
    dig={r['id']:r['digest']for r in truth['results']if r['mode']=='Plan'}
    rows=[]
    for j,(r,b)in enumerate(load(H/'safety.gz')[:n]):
        note=load(W/folder/(r['id']+'.gz'))
        assert note['sha']==dig[r['id']]
        game=load(W/'final/Plan'/(r['id']+'.gz'))
        logs={l['step']:l for l in game['result']['world']['search_log']}
        for d in note['data']:
            a=logs[d['j']]['f6']['result7']
            out=measure(a,d)
            rows.append(dict(id=r['id'],cell=r['cell'],step=d['j'],reason=a['reason'],switch=int(a['base']!=a['pick']),**out))
        if j%16==0:
            print(j,len(rows),flush=True)
            s.reset();expanded.cache_clear();pulse('readHints')
    assert len(rows)==saved['roots']
    print(len(rows),Counter({k:sum(r[k]for r in rows)for k in rows[0]if type(rows[0][k])is int}))
    if complete:table('READBACK',rows)
if __name__=='__main__':run(sys.argv[1])
