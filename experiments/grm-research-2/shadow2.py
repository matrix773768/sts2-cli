"""Behavior of pre-specified candidate adjustments on unaltered historical trajectories, before play."""
from decide2 import *
from menus2 import *
def prepare(n):
 t=time.monotonic();a=historic(n)
 for i,r in enumerate(sources()[:n]):
  z=read(V/r['path'])
  rows={v['step']:v for v in z['query']}
  assert a[i]['s']==z['seed']
  for x in a[i]['offers']:
   x['visible']=rows[x['t']]['boss']
   if x['a']==1:assert x['boss']==x['visible']
   else:assert x['boss']is None and x['visible']
  if i%512==511:update('shadow',i+1,n,t)
 put(U/f'shadow{n}.gz',[v['offers']for v in a])
def pick(x,plan,spec):
 p=plan.get(str(x['a']))
 if p is None:return x['base']
 prob=np.array(x['prob'])
 z=np.log(np.maximum(prob,1.e-7)/np.maximum(1-prob,1.e-7))
 s=(z-z[3])*p.get('raw',0)
 deck=Counter(k.rstrip('+')for k in x['deck'])
 for j,c in enumerate(x['card']):
  k=c.rstrip('+')
  if k not in spec:
   if j==x['base']:return j
   s[j]=-1.e6;continue
  s[j]+=p.get('take',0)
  for g,weight in p['weights'].items():
   a=spec[k][g];s[j]+=weight*(a['main']+a['up']*(c!=k)+a['dup']*p.get('repeat',0)*(k in deck)+a.get(x['visible'],0)*p.get('enemy',0))
  if p.get('pair'):s[j]+=p['pair']*sum(n*spec[k]['pair'].get(m,0.)for m,n in deck.items())
 b=x['base'];u=int(s.argmax())
 return u if s[u]>s[b]+p['margin']else b
def compare(n,plans):
 worlds=read(U/f'shadow{n}.gz');a=[]
 for kind,(strategy,coefficients)in plans.items():
  for act in (1,2):
   news=Counter();orig=Counter();q=Counter();out=Counter()
   for w in worlds:
    for x in w:
     if x['a']!=act:continue
     j=pick(x,strategy,coefficients);b=x['base']
     c=[s.rstrip('+')for s in x['card']]+['~']
     orig[c[b]]+=1;news[c[j]]+=1
     out[c[b],c[j]]+=1;q.update(n=1,switch=int(j!=b))
   d=Counter(news);d.subtract(orig)
   for k in sorted(d):a.append(dict(kind=kind,act=act,n=q['n'],change=q['switch'],card=k,base=orig[k],adjusted=news[k],net=d[k]))
   print(kind,act,dict(q),orig['~'],news['~'],d.most_common(6),d.most_common()[-6:])
 return a
if __name__=='__main__':
 with job():
  n=int(sys.argv[1])
  if not (U/f'shadow{n}.gz').exists():prepare(n)
  tab('proposals',compare(n,{k:design(k)for k in ('blend','lean','hinge')}))
