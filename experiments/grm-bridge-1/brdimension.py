"""Post-lock diagnostic only. Never used for selection. Repeated formulas need not imply repeated behaviour."""
from brbase import *
from brmath import nodes,Engine
from brdata import sourcebank
def describe(a):
 a=np.nan_to_num(a,nan=0.)
 a-=a.mean(0)
 a/=np.linalg.norm(a,axis=0).clip(1e-9)
 g=a.T@a;np.fill_diagonal(g,0)
 z=np.linalg.svd(a,compute_uv=False)**2
 z/=z.sum().clip(1e-12)
 return dict(first=z[0],effective=1/max(1e-12,z@z),top5=np.sum(z[:5]),linked99=int((abs(g)>.99).any(0).sum()))
def analysis(k):
 lib=read(U/'library/fit.gz')
 if k=='menu':
  vs=[read(U/f'tasks/menu/{i:05d}.gz')['summary']['view']for i in range(1024)]
 else:vs=[x['view']for i,x in sourcebank(k)]
 rows=[]
 for name,items in lib.items():
  values=[]
  for j in range(0,len(vs),80):
   e=Engine(vs[j:j+80]);values.append(np.stack([e.result(p)for p in items],axis=-1))
  a=np.concatenate(values)
  used=sum(any(len(x)==5 and x[1]=='target'for x in nodes(p['expr']))for p in items)
  freq=Counter(raw(x).decode()for p in items for x in nodes(p['expr'])if len(x)==5)
  for channel,t in enumerate(['pre','post','delta','use','dependency','response']):
   z=a[:,:,channel,:].reshape(-1,96)
   rows.append(dict(set=k,library=name,channel=t,enemyPredicate=used,topAtom=freq.most_common(1)[0][0],uniqueAtoms=len(freq),coverage=np.isfinite(z).mean(),**describe(z)))
  print(name,rows[-4])
 tab('dimension-'+k,rows)
if __name__=='__main__':
 with job():analysis(sys.argv[1])
