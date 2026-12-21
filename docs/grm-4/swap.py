from predict import *
from truth import score
from pilot import teacher,Single
def run():
 assert read('prediction-lock.json')and (OUT/'metrics.npz').is_file()
 net=Frozen()
 out=[];slices=[]
 for k,(g,c)in enumerate(groups()):
  pairs,_=panel(g,c);q=path(k);y=read(q/'truth.gz');xx=read(q/'pred.gz')
  net.prepare(itertools.chain.from_iterable(pairs))
  ct=Counter();n=0
  # Actor replacement is evaluated even if the trace was censored by death.
  # Termination is public. Replacing the deterministic stopping rule with itself cannot affect the path.
  for i,(pair,t)in enumerate(zip(pairs,y)):
   for s,z in zip(pair,t):
    assert score(rollout(s,Single()),z)
   for j,api in enumerate(net.apis):
    p=row(xx[i],j);base=all(score(a,b)for a,b in zip(p,t))
    ct['baseline']+=base;ct['termination']+=base
    for s,z in zip(pair,p):
     v=next(v for v in s.units if v.slot==s.actor)
     ct['request_equal']+=teacher(v,s.skills)==z['act']
    for m in ('actor','responses'):
     v=[rollout(s,api,m,teacher)for s in pair]
     good=all(score(a,b)for a,b in zip(v,t));ct[m]+=good
     ct[m+'_fix']+=good and not base;ct[m+'_break']+=base and not good
    n+=1
  guard()
  out.append(dict(group=k,n=n,**ct))
  if k%16==0:print(k,now(),flush=True)
 tab('interventions',out)
if __name__=='__main__':
 with job('interventions'):run()
