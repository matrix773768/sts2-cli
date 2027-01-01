"""Compare paired terminal estimates with C on the common anchor scale.
Use conservative precision weighting for *differences*, never the variance of absolute HP."""
from adaptive7 import rank
from passage7 import Watch,agenda,error,gaps
from statistics import fmean
import math
def params(name):
    a=name.split('_')
    if a[0]=='B':
        _,recipe,margin,seed=a
        assert recipe in ('shrink','fixed','switch','paired','D2','vote','usual','pulse')
        return dict(design='paired',key=613473110+int(seed)*18000009281,recipe=recipe,
                    margin=int(margin)/10.,restore=2,order='cash',policy=0,boost=2,roll=6)
    from pathway7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='paired':return Blend(q,cfg,plan,lane)
    from pathway7 import dispatch
    return dispatch(q,cfg,plan,lane)
def profile(recipe):
    return {'switch':[(0,0,3),(0,14,3)],'paired':[(0,0,3),(0,14,3)],
      'D2':[(2,0,3)],'vote':[(0,0,4),(2,0,2)],'pulse':[(0,0,6),(2,0,3)]}.get(recipe,[(0,0,6)])
def budget(recipe,x,y):
    if recipe in ('usual','paired'):return .6
    if recipe=='fixed':return .4
    # In the pilot, high-variance R gaps were much less reliable. Use a floor
    # because a flat short sample can be misleading. This is a heuristic,
    # not a claim that neural errors have a known sampling distribution.
    c=min(x*x,10.)
    return max(.2,min(.68,(6.+c)/(10.+c+.66*y*y)))
def merge(steps,recipe):
    first=steps[0]
    nets=first['values'];order=steps[1]['job']['indices']
    assert 0==order[0]and all(x['job']['indices']==order for x in steps[1:])
    result=[None]*len(nets)
    values=[None]*len(nets)
    records=[None]*len(nets)
    uncertainty=[None]*len(nets)
    for k,i in enumerate(order):
        a=[x['values'][k]for x in steps[1:]]
        if None in a:continue
        records[i]=[r for x in steps[1:]for r in x['evidence'][k]]
        values[i]=fmean(t['score']for t in records[i])
    if values[0]is not None:
        anchor=.4*nets[0]+.6*values[0]
        for i in agenda(values):
            c=nets[i]-nets[0];y=values[i]-values[0]
            se0=error(gaps(first['evidence'],i,0))
            se=error(gaps(records,i,0))
            w=budget(recipe,se0,se)
            uncertainty[i]=[se0,se,w]
            result[i]=anchor+(1.-w)*c+w*y
    return result,values,records,uncertainty
class Blend(Watch):
    def proceed(self,x):
        n=len(self.steps);recipe=self.cfg['recipe']
        if n==1:
            self.net=x['values']
            self.firstpick=rank(self.net,self.cfg['margin'])[1]
            if self.net[0]is None:return self.end(0,values=self.net,reason='incomplete')
            if any(all(r.get('hp')and r['hp']>0 for r in col)for col in x['evidence']):
                return self.end(self.firstpick,values=self.net,reason='win')
            self.valid=agenda(self.net)
            if len(self.valid)<2:return self.end(0,values=self.net,reason='none')
            self.program=profile(recipe)
        if n<=len(self.program):
            depth,policy,k=self.program[n-1]
            return self.more(self.valid,k,depth,n,policy,224,1)
        self.pooled,self.rollout,records,self.se=merge(self.steps,recipe)
        if self.pooled[0]is None or len(agenda(self.pooled))<2:
            return self.end(self.firstpick,values=self.net,initial=self.firstpick,reason='limit')
        self.provisional=rank(self.pooled,self.cfg['margin'])[1]
        return self.resolve(records)
    def resolve(self,records):
        return self.end(self.provisional,values=self.pooled,initial=self.firstpick,weights=self.se)
