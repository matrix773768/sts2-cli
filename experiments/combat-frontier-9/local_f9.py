from supply9 import *
from lock_f9 import MAIN
ARMS={'D0E0':(OFF,'off'),'D1E0':(MAIN,'off'),'D0E1':(OFF,'both'),'D1E1':(MAIN,'both'),
      'attack':(OFF,'attack'),'shield':(OFF,'shield'),'U4E1':((4,4,4,2),'both')}
def choose(o,cap,pipe,draw,enemy):
    start=time.perf_counter_ns()
    data=[[estimate(pipe,v,draw,enemy)for v in row]for row in cap]
    values=[st.fmean(y['score']for y in s)if all(y['score']is not None for y in s)else None for s in zip(*data)]
    ok=all(values[i]!=None for i in o['ix'])
    best=max(o['ix'],key=lambda i:(round(values[i],7),-i))if ok else o['base']
    return dict(best=best,supported=ok,values=values,worlds=data,ns=time.perf_counter_ns()-start)
def main():
    assert list(MAIN)==verify('RANK')['draw']
    group=get(U/'roots-reserve.json')['rows']
    out=[];rec=[];summary=[]
    assert len(group)==96
    with ExitStack() as ctx:
        pipes={m:ctx.enter_context(closing(Client()))for m in ARMS}
        for o in group:
            i=o['n'];path=U/'measure/Plan'/(o['id']+'.gz')
            assert digest(path)==o['source']
            cap=get(path)['capture'][str(o['step'])]
            names=list(ARMS);names=names[i%len(names):]+names[:i%len(names)]
            save=W/'fixed'/f'{i}.gz'
            if save.exists():v=get(save)
            else:
                v={k:choose(o,cap,pipes[k],*ARMS[k])for k in names}
                log(save,v)
            old=get(U/'fixed'/save.name)
            b=v['D0E0']
            assert b['best']==old['best']['full'] and b['supported']==old['supported']
            for q,w in zip(b['worlds'],old['results']['full'],strict=True):
                for a,c in zip(q,w,strict=True):
                    for key in ('score','due','wire','states','reason'):assert a.get(key)==c.get(key),(key,i)
            best={k:v[k]['best']for k in ARMS}
            best.update(plan=o['plan'],fast=o['base'])
            supports={k:v[k]['supported'] for k in ARMS}
            out.append(dict(o=o,test=sorted(set(best.values())),best=best,ok=supports,sha=digest(save)))
            for k in ARMS:
                z=v[k];u=[row[j] for row in z['worlds'] for j in o['ix']]
                valid=[y for y in u if 'states'in y]
                reasons=Counter(y['reason']for y in u if y['score']is None)
                partial=Counter(why for y in valid for why in y['method']if why not in ('cycle','threshold'))
                summary.append(dict(n=i,id=o['id'],turn=o['turn'],arm=k,ok=int(z['supported']),choice=z['best'],ms=z['ns']/1e6,
                    nraw=len(u),projected=len(valid),externalHits=sum(y['hit']for y in valid),reasons=json.dumps(reasons),partial=json.dumps(partial),
                    **{w:sum(y[w]for y in valid)for w in ('states','plans','cache','distinct','laws','memoHits','exact','reduced')}))
                for j in o['ix']:
                    rec.append(dict(n=i,arm=k,ix=j,tape=' '.join(map(str,o['words'][j])),score=z['values'][j],pick=int(z['best']==j),supported=int(z['supported'])))
            tick('rank9')
    assert sum(r['ok']['D0E0']for r in out)==69 and len(rec)==3500
    table('REQUESTS',summary);table('OFFERS',rec);log(W/'picks.json',out)
    pin('PAIRS',dict(sample=16,keys='75181*10^10 + n*10^6 + u*7919',arms=list(ARMS),tapes=sum(len(r['test'])for r in out)),
        [D/'RANK.json',W/'picks.json',D/'REQUESTS.csv',D/'OFFERS.csv',X/'teacher8.py',E/'pairs_f9.py'])
    for k in ARMS:
        print(k,sum(t['ok'][k]for t in out),sum(t['best'][k]!=t['o']['base']for t in out),round(sum(r['ms']for r in summary if r['arm']==k)))
    print(sum(len(t['test'])for t in out))
if __name__=='__main__':
    from contextlib import ExitStack
    main()
