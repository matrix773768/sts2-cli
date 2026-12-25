from replay1 import *
import host,gc
from ref import Reference
from plan import Plan,pack
from bridge import Solver
BEN=OUT/'bench'
def micro():
    p=Lab('v2');st=Buffered()
    ss=0;acts=['S0','S0','D','E']
    a=st(seed=ss,init=True,actions=acts);assert a==p(seed=ss,init=True,actions=acts)
    replay(a,Counter());f=a[0];g=opening(f);h=counts(f['board']['hand'])
    assert tuple(acts) in [u for u,*_ in routes(g,h)]
    values=[]
    for n in [1,len(acts)]:
        indices=[v['index']for v in a[1:n+1]]
        def native_batch(rep):
            t=tick(p.p);ns=p(seed=ss,micro=rep,actions=indices)
            return dict(inner=ns,n=rep,num=n,**elapsed(t,p.p))
        def math_batch(rep):
            t=tick()
            for _ in range(rep):
                y=g;e=3;d=0;hand=h
                for x in acts[:n]:
                    if x=='E':v=finish(y,d)
                    else:y,e,d,_=hit(y,e,d,x);hand=remove(hand,x)
            z=elapsed(t)
            return dict(inner=z['wall'],n=rep,num=n,**z)
        for j in range(9):
            order=[('native',native_batch,1000 if n==1 else 250),('primitive',math_batch,40000 if n==1 else 10000)]
            for k,fn,b in order[::(-1)**j]:
                a1=fn(b);values.append(dict(arm=k,rep=j,**a1))
    st.close();p.close();return values
def root():
    q=Solver();g=state(0,(58,));expected=F(read(OUT/'proof/0.gz')['summary'][ident(g)][0])
    log=[]
    for j in range(6):
        seq=['ref','plan','off','dp']
        for arm in seq[j%4:]+seq[:j%4]:
            gc.collect();p=q.p if arm in ('off','dp')else None
            n={'ref':1,'plan':2,'off':4,'dp':64}[arm]
            s=tick(p)
            for _ in range(n):
                if arm=='ref':
                    y=Reference();l,u=y.pre(8,g,BASE);stats=y.stats()
                elif arm=='plan':
                    y=Plan();l,u=map(F,pack(y.pre(8,g,BASE),8));stats=y.stats()
                else:
                    lo,hi,_,_,_,stats=q(1 if arm=='dp'else 2,8,g);l,u=F(lo),F(hi)
                assert l==u==expected
            log.append(dict(arm=arm,rep=j,n=n,stats=stats,**elapsed(s,p)))
    q.close();return log
def bench():
    import itertools
    depth=[read(OUT/f'proof/{i}.gz')['t']for i in range(7)]
    host.boot(BEN/'service');lab=Buffered();dp=Solver();sample=read(K/'design/speed.json')
    def once(arm,s):
        if arm=='math':
            v=tick(dp.p)
            a=online(s,lab,dp,depth[s%8]);b=elapsed(v,dp.p)
            return dict(a,broad=b,peak=meter(dp.p)[1],hostPeak=meter()[1])
        w,z=host.play(s,arm)
        assert w['status']=='BattleVictory'
        f=lab(seed=s,init=True,actions=w['tape']);c=Counter();loss,h=replay(f,c)
        assert c['win'] and w['settled'][0]['hp']==f[-1]['settled']
        return dict(seed=s,loss=loss,tape=w['tape'],wall=round(z['wall']*1e9),cpu=z['ns'],peak=meter(host.engine.bridge.proc)[1],hostPeak=meter()[1],
            nodes=sum(b['stats']['steps']for b in w['search_log']),options=sum(b['count']for b in w['search_log']))
    order=['math','W','P']
    for arm in order:once(arm,0);once(arm,6)
    det={};log=[]
    for j in range(6):
        for k,(s,_,_,sh) in enumerate(sample):
            assert sha(raw(lab.start(s)))==sh
            a=(j+k)%3
            for arm in (order[a:]+order[:a])[::(-1)**(j//3)]:
                r=once(arm,s);assert det.setdefault((arm,s),r['tape'])==r['tape']
                log.append(dict(arm=arm,rep=j,**r))
        print(now(),'timing',j,flush=True)
    dp.close();lab.close();return log
if __name__=='__main__':
    put(BEN/'micro.json',micro())
    put(BEN/'root.json',root())
    put(BEN/'online.gz',bench())
