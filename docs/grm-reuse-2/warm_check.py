"""Repeat the registered timing cases after explicit warm-up. Retain initial complete measurements."""
from timing import *
from teach import local_fit,records,prior
def recheck():
 cases=names('main')[:4];models=locked(1);measure(cases[:1],'E',models)
 def redo(c):
  t=load(path('support',c));a,m=access(c);start=time.perf_counter()
  net,(first,fit)=local_fit(t['lx'],t['ly'],int(t['local']))
  tt=time.perf_counter();r=records(t['mx'],t['my'],True)[0]
  net.update({'big_'+k:v for k,v in r.items()});net.update(prior(r));t2=time.perf_counter()
  memory(net);ties(a);end=time.perf_counter()
  assert m.keys()==net.keys()and all(np.array_equal(m[k],v)for k,v in net.items())
  return dict(env=c,first=first,mlp=fit,second=t2-tt,setup=end-t2,all_in=end-start)
 redo(cases[0])
 z=[redo(c)for c in cases]
 hot=measure(cases,'warm',models);cpu=block_cpu(cases,models)
 table('warm-check',hot);table('cpu-check',cpu);table('support-check',z)
 print('teaching ms',[round(np.mean([v[k]for v in z])*1000,2) for k in z[0]if k!='env'])
 for arm in ARMS:
  w=[v for v in hot if v['arm']==arm];ms=[v['total_ns']/1e6 for v in w]
  print(arm,np.round([np.mean(ms),np.median(ms),sum(v['cpu']for v in cpu if v['arm']==arm),sum(v['good']for v in w)],3))
if __name__=='__main__':
 with job('warm-recheck'):recheck()
