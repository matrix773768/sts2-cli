"""One V8 ensemble, four policies. Only the current standardized direct loss enters scoring."""
from bv import *
import model8 as m,public8 as pub
import numpy as np
from labels8 import features
from model8 import torch
class Reader:
    def __init__(self,model):
        m.configure()
        p=U/'models'/model/'frozen.json'
        ref=load(p)
        self.identity=digest(p)
        assert [r['seed'] for r in ref['nets']]==list(m.SEEDS)
        self.nets=[m.cold(r) for r in ref['nets']]
    @torch.inference_mode()
    def estimate(self,xs,targets):
        builder=m.Builder()
        for true in [False,True]:
            for x in xs:builder.add(x,true,targets)
        pack=m.Pack(builder.arrays())
        feed=pack.get(torch.arange(len(xs)*2))
        current=[];future=[]
        for net in self.nets:
            h=net.hidden(*feed)
            current.append(m.unpack_current(net.current(h)))
            future.append(m.unpack_future(net.suffix(h[len(xs):,-1])))
        c,f=[torch.stack(b).double().numpy() for b in [current,future]]
        if not np.isfinite(c).all() or not np.isfinite(f).all():raise ArithmeticError('invalid inference')
        return c[:,:len(xs),:,:3],c[:,len(xs):],f
    def choose(self,q,arm):
        p=pub.visible(q)
        t,targets=pub.decision(q)
        opts=q['decision']['candidates'];legacy=q['decision']['base']
        ids=[x['id'] for x in opts];skip=ids[-1]
        assert opts[-1]['action']=='PickCardReward { idx: None }'
        xs=[features(state,t,q['seen']) for state in pub.builds(p,opts)]
        n,r,f=self.estimate(xs,targets)
        means=n[...,0].mean(axis=0,dtype=np.float64)
        values=[[v[0],sum(v[1:4])/3.,v[4]] for v in means]
        scores={};picks={}
        for name in 'FPTM':picks[name],scores[name]=pub.select(values,ids,skip,legacy,t,name)
        future=f.mean(axis=0,dtype=np.float64)
        return dict(ids=ids,t=t,targets=targets,raw=n.tolist(),real=r.tolist(),future=f.tolist(),
            future_delta=(future-future[-1]).tolist(),scores=scores,picks=picks,
            choice=legacy if arm=='L' else picks[arm],model=self.identity)
