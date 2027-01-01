"""Evidence is bound to one public C. No W, root ID, ticket ID, or real successor."""
from net11 import *
import time
def forecast(b):
    import supply7
    if any(e['hp']>=1000000 for e in b['enemies']):return None
    x=supply7.native(b)
    if x is None:return None
    # Pure two-window stress forecast. 2nd demand is fixed to 18 by F7.
    return supply7.schedule(*x,2,0.,110741)
def columns(h,mu,process,predbo,obs):
    # The last two regressors are defined only for available planning evidence.
    if obs is None:return None
    return [1.,(h-mu)/20,process/20,(obs['loss']-process)/20,obs['kill'],obs['hold'],obs['both']-predbo]
def revise(mu,x,weight):
    if x is None:return mu
    return mu+max(-5.,min(5.,sum(w*v for w,v in zip(weight,x))))
class Correct(Quotes):
    def __init__(self,net,weight):
        self.weight=weight
        super().__init__(net)
    def reset(self):
        super().reset();self.fixed={}
    @torch.inference_mode()
    def prices(self,bs,deck,depth):
        if depth!=1:return super().prices(bs,deck,depth)
        base=super().prices(bs,deck,depth)
        t=time.perf_counter_ns()
        kk=[orjson.dumps(b,option=orjson.OPT_SORT_KEYS)for b in bs]
        new=[i for i,k in enumerate(kk)if k not in self.fixed]
        if new:
            out=online(self.m,*pack([bs[i]for i in new]))
            for i,z,f in zip(new,out[2][:,4]*25,out[4][:,0,0]):
                b=bs[i];obs=forecast(b)
                x=columns(b['hp'],base[i],float(z),float(f),obs)
                v=revise(base[i],x,self.weight)
                self.counts['asks']+=1;self.counts['used']+=x is not None
                self.counts['changed']+=v!=base[i]
                self.fixed[kk[i]]=v
                if self.audit is not None:self.audit.append(('query',b,obs,x,base[i],v))
        self.counts['evidence_ns']+=time.perf_counter_ns()-t
        return [self.fixed[k]for k in kk]
