"""Paired effects for the registry. Ratios of sums with original ancestor resampling."""
from pobase import *
import numpy as np
def paired(g,key,idx=None,ref='L'):
 by={(s['seed'],s.get('id',-1),s['arm']):s for s in g}
 assert len(by)==len(g)
 return [(a,by[a['seed'],a.get('id',-1),key])for a in g if a['arm']==ref and (a['seed'],a.get('id',-1),key)in by and(not idx or idx(a))]
def rows(tag,*,partial=False):
 t=Q/'runs'/tag
 if partial:r=[z for p in (t/'rows').glob('*.gz')for z in read(p)]
 else:
  assert fh(t/'data.gz')==read(t/'done.json')['hash']
  r=read(t/'data.gz')
 return [dict(d,arm=v['arm'])for v in r for d in v.get('duels',[v])]
def cluster(pairs,keys,seed=261224,draws=2999):
 if not pairs:return {}
 g=defaultdict(list)
 for a,b in pairs:
  assert a['seed']==b['seed']
  g[a['seed']].append([b[k]-a[k] for k in keys])
 a=np.asarray([[len(g[s]),*np.sum(g[s],0)]for s in sorted(g)],float)
 rng=np.random.default_rng(seed);u=[]
 for _ in range(0,draws,48):
  idx=rng.integers(0,len(a),(min(draws-_,48),len(a)))
  w=a[idx].sum(1);u.append(w[:,1:]/w[:,:1])
 lo,hi=np.quantile(np.concatenate(u),[.025,.975],axis=0)
 avg=a[:,1:].sum(0)/len(pairs)
 return {k:[round(float(v),6)for v in (d,l,h)]for k,d,l,h in zip(keys,avg,lo,hi)}
def result(g,k,cond=None,ref='L',draws=999):
 q=paired(g,k,cond,ref);p=[(a,b)for a,b in q if a['ok'] and b['ok']]
 if not p:return dict(n=0,arm=k)
 fields=['win','hp','potions','policy','gen','cpu','stepsOpen','fights']
 stats=cluster(p,fields,draws=draws)
 return dict(arm=k,n=len(p),all=len(q),ancestors=len({a['seed']for a,b in p}),gain=sum(b['win']>a['win']for a,b in p),
   harm=sum(b['win']<a['win']for a,b in p),wins=sum(b['win']for a,b in p),ctrl=sum(a['win']for a,b in p),
   tape=sum(a['tape']==b['tape']for a,b in p),**stats)
def screen(g,ref='L'):
 for k in sorted(set(r['arm']for r in g)-{ref}):
  for name in ['all','weak+normal','Elite','Boss']:
   q=result(g,k,lambda a:name=='all'or (a['room']not in ('Elite','Boss')if name=='weak+normal'else a['room']==name),ref)
   if q['n']:print(k,name,q['n'],'hp',q['hp'],'wins',q['gain'],-q['harm'],'pot',q['potions'][0],'cpu',q['policy'][0],'same',q['tape'])
if __name__=='__main__':screen(rows(sys.argv[1],partial='-p'in sys.argv))
