"""Public leaf adapter. No training sources, label builder, replay or witness calls."""
import isolate12
from bridge12 import *
import evidence12 as ev
import unit11
import numpy as np
from contracts12 import Book
class Revised(net.Quotes):
    def __init__(self,m,mode='both'):
        self.mode=mode
        self.beta=np.asarray(read(W/'evidence/beta.json')['modes'][mode+'_residual'])
        super().__init__(m)
    def reset(self):
        super().reset();self.trials={};self.history=[];self.solved={};self.ledger=Book()
    def prices(self,bs,deck,depth):
        if depth!=1:return super().prices(bs,deck,depth)
        base=super().prices(bs,deck,depth);start=time.perf_counter_ns()
        ks=[hashboard(b) for b in bs]
        new=[i for i,k in enumerate(ks) if k not in self.solved and not bs[i]['terminal']]
        if new:
            scores=ev.features(self.m,[bs[i] for i in new],deck)
            for i,vals in zip(new,scores):
                b=bs[i];k=ks[i]
                if k in self.solved:continue
                p=ev.forecast(b)if self.mode in ('both','planning','metadata') else None
                if p:p['state']=k
                s=self.trials.get(k)if self.mode in ('both','simulation','metadata') else None
                assert abs(float(vals[0])-base[i])<.0002
                inp=ev.design(b,base[i],float(vals[1]),float(vals[2]),p,s,self.mode,'residual')
                r0=np.array([base[i],vals[1]])
                r=ev.calc(r0,inp,self.beta,'residual')
                assert np.isfinite(r).all()
                if p:self.ledger.spend(('plan',k),'plan','process+hp')
                if s:self.ledger.spend(('sim',k,s['key']),'sim','process+hp')
                info=dict(state=k,before=r0.tolist(),after=r.tolist(),sim=s,features=inp,
                    plan=None if not p else {name:p[name]for name in ('prob','moment','strict','payment','den')})
                self.history.append(info)
                self.solved[k]=float(r[0])
                self.counts.update(planning=bool(p),simulation=bool(s),joint=bool(s and p),changed=bool(r[0]!=r0[0]),
                       process=bool(r[1]!=r0[1]),strict=bool(p and p['strict']),missing=inp is None)
        self.counts['e_cache']+=len(ks)-len(new)
        self.counts['evidence_ns']+=time.perf_counter_ns()-start
        return [self.solved.get(k,y)for k,y in zip(ks,base)]
def init(arms):
    if 'F11KB'in arms:a.engines['F11KB']=unit11.restore()
    if set(arms)&{'B12','PNew12','PlanAll12','NB','BN','E12','BOnly','SimOnly'}:
        m=ev.load()
        a.engines['KB']=net.Quotes(m)
        if 'E12'in arms:a.engines['E12']=Revised(m)
        if 'BOnly'in arms:a.engines['BOnly']=Revised(m,'planning')
        if 'SimOnly'in arms:a.engines['SimOnly']=Revised(m,'simulation')
    for arm in ('KA','K0','noP4','mean'):
        if arm in arms:a.engines[arm]=net.Quotes(ev.load(arm+'_120_full'))
def alias(arm):return {'PNew12':'PNew','PlanAll12':'All','B12':'KB'}.get(arm,arm)
def cfg(arm):
    if arm.startswith('Extra'):return dict(a.config('Adapter'),roll=6+int(arm[5:]))
    if arm in ('E12','SimOnly'):return dict(a.config(arm),f12sim=True)
    return a.config(alias(arm))
def play(host,b,arm,offline=None):
    a.start(alias(arm))
    x=host.run(b,cfg(arm),offline)
    x.update(f11=dict(a.stats),models11={k:dict(v.counts)for k,v in a.engines.items()if v.counts})
    if arm in ('E12','BOnly','SimOnly'):x['updates']=a.engines[arm].history
    return x
def scout(label='smoke',arms='Plan,B12',limit='3'):
    guard()
    cases=a.cases('pilot')[:int(limit)]
    arms=arms.split(',');init(arms)
    logs=[]
    with closing(connect()) as host:
        for j,(r,b)in enumerate(cases):
            for arm in arms[::1-2*(j%2)]:
                t=time.perf_counter()
                x=play(host,b,arm)
                info=dict(r=r,arm=arm,elapsed=time.perf_counter()-t,wall=x['wall'],hp=x['world']['settled'][0]['hp'],
                       tape=x['world']['tape'],m=x['models11'],stats=x['f11'],uses=x.get('updates',[]))
                logs.append(info)
                print(j,arm,round(info['elapsed'],3),info['hp'],x['f11'].get('C1'),len(info['uses']),flush=True)
            guard(False)
        assert not host.identity()['denied']
    save(W/f'pilot/{label}.gz',logs)
if __name__=='__main__':scout(*sys.argv[1:])

