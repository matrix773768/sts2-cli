"""Bounded requests. 0=inherit F8, 100+k=event strata, k=ordinary rank grid."""
from f9 import *
import public8 as p
wire=p.w
EXE=W/'bin/q3.exe'
OFF=(0,0,0,0)
def config(raw,draw=OFF,wake=(0,)):
    if draw==OFF and wake==(0,):return raw
    return raw.rstrip()+'|'+' '.join(map(str,draw+tuple(wake)))+'\n'
class Client(p.Pipe):
    def __init__(self,exe=EXE):
        t=time.perf_counter_ns()
        super().__init__(exe)
        self.ask(wire.line([wire.Card(1,6)],[(1,0,0,0,0)],(1,0),1,1))
        self.cold=time.perf_counter_ns()-t
        self.n=self.ns=self.calls=0;self.memo.clear()
    def ask(self,s):
        self.calls+=1
        if s in self.memo:return self.memo[s]
        t=time.perf_counter_ns()
        self.proc.stdin.write(s.encode());self.proc.stdin.flush()
        d=self.proc.stdout.readline().split()
        if not d:raise RuntimeError((s,self.proc.stderr.read()[:500]))
        assert d[0]==b'V' and len(d)==11 and self.proc.stdout.readline()==b'.\n',d
        out=(None if d[2]==b'true' else float(d[1]),*map(int,d[3:]))
        if len(self.memo)>=4096:self.memo.clear()
        self.memo[s]=out
        self.n+=1;self.ns+=time.perf_counter_ns()-t
        return out
def estimate(pipe,y,draw=OFF,enemy='off',limit=40000):
    if y['hp']is not None:return dict(score=y['hp'],terminal=True)
    b=y['bound']
    try:
        q,first,loss=p.decode(b)
        plan=p.scenario(q,first,4);wake=(0,);info=[]
        if enemy!='off':
            from demand9 import forecast
            plan,wake,info=forecast(b,plan,enemy)
        s=config(wire.line(pressure=plan,**q,samples=2,limit=limit,tail=.16,fixed=0),draw,wake)
    except p.Outside as ex:return dict(score=None,reason=str(ex))
    hit=s in pipe.memo
    value,n,trials,memo,distinct,hands,cache,exact,approx=pipe.ask(s)
    return dict(score=b['hp']-value if value is not None else None,reason='limit' if value is None else '',
        due=value,states=n,plans=trials,cache=memo,hit=hit,distinct=distinct,laws=hands,memoHits=cache,exact=exact,reduced=approx,
        gap=loss,wire=hashlib.sha256(s.encode()).hexdigest(),calendar=plan,wake=wake,method=info)
def strata(*k):return tuple(100+a for a in k)
def pilot(name,enemy='off'):
    from lock8 import f4
    opt={'Off':OFF,'U3':(3,3,3,2),'U4':(4,4,4,2),'Rich':strata(16,4,2,4),'Mid':strata(10,3,2,3),
      'Low':strata(5,2,2,2),'Small':strata(3,2,2,2),'Flat':strata(2,2,2,2)}
    sample=rows(D.parent/'combat-frontier-7/HAND.csv')[::13]+[rows(D.parent/'combat-frontier-7/HAND.csv')[256]]
    data=[]
    for o in get(U/'roots-lab.json')['rows']:
        z=get(U/'labObs/Plan'/(o['id']+'.gz'))
        data.append((o,z['capture'][str(o['step'])]))
    out=[]
    with closing(Client())as pipe:
        for key,d in opt.items():
            errors=[]
            for r in sample:
                a,b=[pipe.ask(config(f4(r,i,2),d))[0]for i in (1,0)]
                errors.append(abs(b-a-float(r['truth'])))
            for limit in (6000,40000):
                pipe.memo.clear()
                good=0;states=[];total=0;ts=time.perf_counter()
                for o,cap in data:
                    entries=[estimate(pipe,v,d,enemy,limit)for row in cap[:2 if limit==6000 else None]for v in row]
                    good+=all(v['score']is not None for v in entries)
                    states.extend([v['states']for v in entries if 'states'in v])
                    total+=sum(v['score']is not None for v in entries)
                z=dict(arm=key,limit=limit,n=len(sample),mae=st.mean(errors),good=good,priced=total,median=st.median(states),ms=round((time.perf_counter()-ts)*1000,1))
                print(*[round(v,4)if isinstance(v,float)else v for v in z.values()],flush=True);out.append(z)
            guard()
    table(name,out)
if __name__=='__main__':pilot(*sys.argv[1:])
