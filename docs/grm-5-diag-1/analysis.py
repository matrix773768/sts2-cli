"""Predeclared paired estimands for this diagnostic. Rows have seed, world, then fixed matched dimensions."""
from core import *
from summarize import interval
def group(z):return z['hit'].reshape(7,-1,4).all(2)
def transition(b,h):
 assert b.shape==h.shape and b.dtype==h.dtype==bool
 old=int(b.sum());new=int(h.sum());kept=int((b&h).sum())
 return dict(n=b.size,base=old,current=new,kept=kept,lost=old-kept,gained=new-kept,both_wrong=int((~b&~h).sum()),retention=kept/old if old else None,rate=new/b.size,delta=(new-old)/b.size,unresolved=0,rate_lower=new/b.size,rate_upper=new/b.size)
def primary(b,h):
 d=h.astype(int)-b
 return dict(**transition(b,h),dropping_seeds=(d.sum(1)<0).sum(),**dict(zip(['low','high'],interval(d))))
def stats(z):
 v=z['status']==0
 return dict(single=z['hit'].sum(),total=v.size,accuracy=z['hit'].mean(),legal=v.mean(),legal4=v.reshape(7,-1,4).all(2).mean(),calls=z['paid'].mean())
def joint(h):
 assert h.shape==(7,512,5,3,2)
 return h[:,:,:,:2,:].all(3)
def con(h,b):return (h.astype(float)-b).mean((0,2))
def grid_ci(pairs):
 # one set of complete worlds used jointly across goals, reductions, thresholds, models and seeds
 rng=np.random.default_rng(500513)
 weights=np.zeros((5000,512),np.float64)
 for j in range(0,5000,100):
  s=rng.integers(512,size=(100,512))
  np.add.at(weights[j:j+100],(np.arange(100)[:,None],s),1/512)
 result=[]
 for idx in range(0,len(pairs),128):
  part=pairs[idx:idx+128];a=np.stack([v for k,v in part],1);assert a.shape[0]==512
  ci=np.quantile(weights@a,[.025,.975],axis=0)
  for j,(info,v)in enumerate(part):result.append(dict(**info,n=512,estimate=v.mean(),low=ci[0,j],high=ci[1,j]))
 return result
def nudge(b,h):
 return dict(rescued=(~b&h).sum(),spoiled=(b&~h).sum(),still_wrong=(~b&~h).sum(),net=int(h.sum())-int(b.sum()))
def successors(a):
 return np.where(np.isin(a,['max','min','sum','sumSubset','neural','return']),a,np.where(np.isin(a,['amount','act','level','respond','cost']),'read','other'))
def masks(z):
 return dict(submit=z['status']==0,exhausted=z['status']==1,timeout=z['status']==9,cycle=z['status']==10,illegal=np.isin(z['status'],[2,3,4,5,6,7,8]))
def proof(g):
 return {5:'AD',6:'BR',7:'DP',8:'AD+BR',18:'BDR'}[g]
def multiply(a,b):
 return ''.join(sorted(a+b))if a and b and a+b==''.join(c for c in a+b if c in 'ADBRP')and len(a+b)<=4 else ''
def combine(op,a,b):
 if op=='*':return multiply(a,b)
 if op=='+'and sorted([a,b])==['AD','BR']:return 'AD+BR'
 if op=='+power'and b=='A':return 'P'
 return ''
def classify(hit,code,end,correct_col,submission,reduced,wrong,missing,wrong_input):
 # Only assign operational errors with a downstream witness. Never indict a different order by itself.
 if hit:return 'correct'
 if code:return 'execution'
 if end=='neural':return 'neural'
 if reduced:return 'post_answer'
 if wrong:return 'wrong_reduction'
 if wrong_input:return 'wrong_operand'
 if missing:return 'missing_at_stop'
 return 'unlocated'
