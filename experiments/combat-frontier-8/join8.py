"""One reversible intervention at final comparison, ordinary extra budget for control."""
from native8 import *
from public8 import Pipe,one
from contextlib import ExitStack
import public7
SERVICE=None
def cfg(name):
    return f7.version(name)if name in ('Fast','Plan')else dict(f7.version('Plan'),test8=name)
def combine(v,base,rows):
    ids=[i for i,x in enumerate(v)if x is not None]
    assert base in ids
    projected={i:st.fmean(r[str(i)]['score']for r in rows)for i in ids if all(r[str(i)]['score']is not None for r in rows)}
    if set(projected)!=set(ids):return base,{}
    gaps={str(i):.85*(v[i]-v[base])+.15*max(-5.,min(5.,projected[i]-projected[base]))for i in ids}
    winner=max(ids,key=lambda i:round(gaps[str(i)],6))
    return (winner if round(gaps[str(winner)],6)>.25 else base),gaps
class Joint(f7.PhaseAware):
    def update(self,msg):
        if not self.steps:self.boards=msg['columns']
        return super().update(msg)
    def plan(self):
        v=super().plan()
        if self.cfg.get('test8')=='Extra':
            d,s,n=v[0];v[0]=(d,s,n+1)
        return v
    def final(self,pick,scores,reason):
        a=super().final(pick,scores,reason)
        if self.cfg.get('test8')!='Joint' or self.special:return a
        ids=[i for i,v in enumerate(scores)if v is not None]
        if len(ids)<2:return a
        data=[{str(i):one(SERVICE,col[i],'full',samples=2,limit=6000,horizon=4)for i in ids}for col in self.boards[:2]]
        win,d=combine(scores,pick,data)
        a['done'].update(pick=win,join8=dict(previous=pick,columns=data,differences=d))
        return a
def route(q,cfg,plan,lane):
    if cfg.get('test8'):
        assert cfg['test8']in ('Joint','Extra')and cfg.get('forecast_guard')
        return Joint(q,cfg,plan,lane)
    return f7.dispatch(q,cfg,plan,lane)
def attach(ctx):
    global SERVICE
    SERVICE=ctx.enter_context(closing(Pipe(W/'bin/proto.exe')))
    e=ctx.enter_context(closing(start()))
    public7.dispatch=route
    return e
def pilot(tag):
    import truth7
    rows=ordered_lab()
    plans={m:cfg(m)for m in ('Plan','Joint','Extra')}
    prior={r['id']:get(W/'labObs/Plan'/(r['id']+'.gz'))['sha']for r,b in rows}
    scores=Counter();flips=Counter();gates=Counter();n=0
    with ExitStack()as ctx:
        e=attach(ctx)
        for i,(r,b)in enumerate(rows):
            guard()
            for m in list(plans)[::1-2*(i%2)]:
                SERVICE.memo.clear()
                x=e.run(b,plans[m])
                d=dict(case=r,b=b,mode=m,cfg=e.opts,result=x,offline=None)
                if m=='Plan':assert h.sig(truth7.semantic(d))==prior[r['id']]
                h.log(W/tag/m/(r['id']+'.gz'),d)
                scores[m]+=x['wall']
                for l in x['world']['search_log']:
                    a=l['f6'].get('result7',{})
                    if 'join8'in a:
                        n+=1;gates[m]+=bool(a['join8']['differences']);flips[m]+=int(a['pick']!=a['join8']['previous'])
            print(i,n,gates['Joint'],flips['Joint'],[round(v,3)for v in scores.values()],flush=True)
        assert not e.identity()['denied']
        h.log(H/(tag+'.json'),dict(wall=scores,flip=flips,gate=gates,tried=n,identity=e.identity(),when=guard()))
def ordered_lab():
    return [v for c in CELLS for v in [q for q in subset('lab') if q[0]['cell']==c][:3]]
if __name__=='__main__':pilot(sys.argv[1])
