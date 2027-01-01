"""Fixed menus only. No estimator is allowed to see its confirmation."""
from native8 import *
import supply7 as legacy,passage7,public8 as p
from time import perf_counter
def old(y):
    if y['hp']is not None:return dict(score=y['hp'],terminal=True)
    b=y['bound']
    if max((e['hp']for e in b['enemies']),default=0)>=10**6:return dict(score=None,reason='phase')
    t=legacy.native(b)
    if t is None:return dict(score=None,reason='unsupported')
    u=passage7.hint(t,'full')
    return dict(score=b['hp']-u['loss'],evidence=u)
def prefer(values,ix):return max(ix,key=lambda i:(round(values[i],7),-i))
def decision(o,pipe,source,config):
    j=o['step'];q=W/source/'Plan'/(o['id']+'.gz')
    assert digest(q)==o['source']
    d=get(q);w=d['doc']['result']['world'];a=next(x['f6']['result7']for x in w['search_log']if x['step']==j)
    cap=d['capture'][str(j)];ix=o['ix']
    data={};price={};use={};clock={};columns=len(cap)
    net=a['steps'][0]
    prices=dict(C=net['values'],fast=a['prior'],plan=a['values'])
    for m in ('old','full','shared','blur'):
        t=perf_counter()
        data[m]=[[old(y)if m=='old'else p.one(pipe,y,m,**config) for y in z]for z in cap]
        clock[m]=perf_counter()-t
        price[m]=[st.fmean(y['score']for y in s)if all(y['score']is not None for y in s)else None for s in zip(*data[m])]
        use[m]=all(price[m][i]is not None for i in ix)
    # Common support at root is all candidates and all paired worlds. Fail closed.
    supported=all(use.values());fast=o['base']
    best={m:prefer(v,ix)if supported else fast for m,v in price.items()}
    best.update(fast=fast,plan=o['plan'])
    tested=sorted(set(best.values()))
    return dict(o=o,supported=supported,use=use,clocks=clock,best=best,test=tested,prices=prices,price=price,results=data,n=columns)
def work(tag,part,samples='2',horizon='4',limit='1200'):
    cfg=dict(samples=int(samples),horizon=int(horizon),limit=int(limit))
    if part=='reserve':assert verify('RANK')['cfg']==cfg
    guard();x=get(W/('roots-'+part+'.json'))['rows'];out=[]
    source='labObs'if part=='lab'else 'measure'
    with closing(p.Pipe(W/'bin/proto.exe'))as pipe:
        for o in x:
            z=decision(o,pipe,source,cfg)
            log(W/tag/(str(o['n'])+'.gz'),z);out.append(z)
            tick(tag)
    print(tag,len(out),sum(z['supported']for z in out),Counter(len(z['test'])for z in out),pipe.calls,pipe.n,round(pipe.ns/1e9,4))
    for m in out[0]['use']:
        print(m,sum(z['use'][m]for z in out),sum(z['best'][m]!=z['best']['fast']for z in out),round(sum(z['clocks'][m]for z in out),4),
           Counter(u['reason']for z in out for y in z['results'][m]for u in y if u['score']is None))
    log(H/(tag+'.json'),dict(cfg=cfg,tag=tag,part=part,n=len(out),calls=pipe.calls,runs=pipe.n,ns=pipe.ns,when=guard()))
if __name__=='__main__':work(*sys.argv[1:])
