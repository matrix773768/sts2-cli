"""Replay conditioned diagnostics on the separate native process; reblind a full action stream."""
from journey3 import *
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
def bind_all(lane):
    count=0;actions=0;repeated=0;pinned=0
    with fac.closing(Planner('bridge',W/f'bound3-{lane}-{time.time_ns()}.log'))as h:
        for n,q in enumerate(get(D/'OFFLINE-LOCK.json')['plan']['groups']):
            if n%3!=lane:continue
            for i,w in enumerate(q['paths']):
                for k in range(16):
                    guard()
                    a,b=[get(W/f"recheck/{q['j']}-{k}-{i}-{m}.gz")for m in 'TF']
                    assert a['verified']==b['verified']and a['world']==b['world']
                    for d in (a,b):
                        y=d['result']
                        assert y['tape'][:len(w)]==w
                        u=h.ask(dict(**port.req(q['r']),at=0,ticket=d['world'],force=y['tape'],save=True))
                        assert all(u[t]==y[t]for t in ['tape','settled','won'])
                        assert [p['state'][1][j]for p,j in zip(u['log'],y['tape'],strict=True)]==y['moves']
                        for ix,t in enumerate(u['log']):
                            if ix:
                                prev=u['log'][ix-1]['state'][0];curr=t['state'][0]
                                if (prev['top'] or prev['bottom'])and curr['top']==prev['top']and curr['bottom']==prev['bottom']and sum(r[1]for r in curr['bag'])>sum(r[1]for r in prev['bag']):pinned+=1
                        if d['tag']=='F':
                            assert [p['state']for p in u['log']]==[p['state']for p in y['log']]
                            repeated+=len(y['tape'])
                        count+=1;actions+=len(y['tape'])
    return Counter(receipts=count,actions=actions,states=repeated,alerts=pinned)
def binding():
    with ThreadPoolExecutor(3)as pool:
        x=sum(pool.map(bind_all,range(3)),Counter())
    assert x['receipts']==576;print(x)
    record(W/'review/binding.json',x)
def hidden(lane):
    total=Counter();samples=[]
    with fac.closing(Planner('bridge',W/f'check3-{lane}-{time.time_ns()}.log'))as h:
        for j in range(lane,12,3):
            f=W/f'screen/k-{j}.gz';q=get(f)
            y=q['result'];z=measure(h,dict(**port.req(q['r']),options=q['cfg'],save=True,check=True))
            assert z['tape']==y['tape']and z['settled']==y['settled']and z['checks']==len(y['tape'])
            assert all([p[k] for k in ('state','work','a','rank')]==[t[k]for k in ('state','work','a','rank')]for p,t in zip(z['log'],y['log'],strict=True))
            total.update(roots=1,steps=z['checks'],quoted=sum(len(p['rank'])for p in y['log']))
            samples.append(dict(j=j,sha=digest(f),checks=z['checks'],steps=len(z['tape'])))
    return total,samples
def audit():
    with ThreadPoolExecutor(3)as pool:r=list(pool.map(hidden,range(3)))
    x=sum((v[0]for v in r),Counter());assert x['roots']==12
    print(x);record(W/'review/hidden.json',dict(total=x,checked=[v[1]for v in r]))
if __name__=='__main__':
    if sys.argv[1]=='hidden':audit()
    else:binding()
