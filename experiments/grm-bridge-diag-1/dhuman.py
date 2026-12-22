"""Separate, prospective human benchmark. Never imported by the pool/ranking jobs."""
from db import *
import brmath as bm
AST=[['tail','hasBlock','one',5,1],['tail','hasDamage','one',5,1],['tail','cost2+','one',5,2],['tail','cost0','one',5,1],['tail','Power','one',7,1],['mean','all','block',0,0],['mean','all','damage',0,0],['sample','hasBlock','block',5,3]]
NAMES=['block','damage','twoExpensive','zero','power','meanBlock','meanDamage','greedyBlock','position','absent','demand','extraDamage','pFeasible','conditionalDamage']
H0=[bm.program(z,'human')for z in AST]
def hands(v,stream):
 def tokens(d):
  c=Counter();l=[]
  for p in d:
   k=bm.identity(p);l.append((k,c[k]));c[k]+=1
  return l
 rows=[s['deck']for s in [v['pre'],*v['states']]]
 ids=[tokens(d)for d in rows];pool=sorted(set(itertools.chain(*ids)),key=sig)
 r=rng('hand',stream,sorted(map(sig,ids[0])))
 h=r.random((128,len(pool)))
 lookup={z:i for i,z in enumerate(pool)}
 for d,c in zip(rows,ids):
  a=np.array([[k['cost'],k['damage'],k['block'],int(k['card_type']=='Power')]for k in d],np.int32)
  yield a,h[:,[lookup[x]for x in c]].argsort(kind='stable')[:,:5]
M=((np.arange(32)[:,None]>>np.arange(5))&1).astype(np.int32)
def values(a,ix):
 n=len(a);k=a[:,3].sum();pos=(n+1)/(k+1)
 if n<5:return [pos,float(k==0),*[np.nan]*4]
 # Count exactly, cap fixed non-negative demand at four. Drawing an X cost contributes zero.
 w=[Counter()for _ in range(6)];w[0][0]=1
 for x in a[:,0].tolist():
  for j in range(5,0,-1):
   for t,m in w[j-1].items():w[j][min(4,t+max(0,x))]+=m
 cards=a[ix,:3].copy();cards[:,:,0][cards[:,:,0]<0]=6
 cost,dmg,blk=(M@cards).transpose(2,0,1)
 z=np.where(cost<=3,dmg,0).max(1)
 q=(np.where(cost<=4,dmg,0).max(1)-z).mean()
 b=(cost<=3)&(blk>=10);f=b.any(1)
 return [pos,float(k==0),w[5][4]/math.comb(n,5),q,f.mean(),np.where(b,dmg,0).max(1)[f].mean()if f.any()else np.nan]
def measure(vs,stream='online'):
 e=bm.Engine(vs,stream)
 y=np.stack([e.result(p)for p in H0],axis=2)
 h=np.array([[values(a,q)for a,q in hands(v,stream)]for v in vs])
 b=h[:,1:];z=np.stack([np.broadcast_to(h[:,:1],b.shape),b,b-b[:,3:]],-1)
 return y,z
def pilot():
 import brmirror
 sys.path.insert(0,str(H/'reference'));import human
 vs=[read(U/f'tasks/pilot/{i:05d}.gz')['summary']['view']for i in range(12)]
 st=time.perf_counter();y,z=measure(vs);sec=time.perf_counter()-st
 a,b=measure(vs,'repeat')
 count=0
 for i,v in enumerate(vs):
  t=brmirror.independent_table(v,H0).transpose(1,0,2)
  np.testing.assert_allclose(t,y[i],atol=1e-12,equal_nan=True)
  for j,(deck,ix)in enumerate(hands(v,'online')):
   cards=list(map(tuple,deck.tolist()));s=human.static(cards)
   assert abs(float(s['no_positive_block'])+y[i,3 if not j else j-1,0,int(j>0)]-1)<1e-12
   out=np.asarray([human.values([cards[l]for l in hand],3,10)for hand in ix]);count+=len(out)
   m=out[:,1].astype(bool)
   target=[float(s['first_power_position_or_n_plus_one']),int(not any(deck[:,3])),float(s['excess_fixed_demand']),out[:,0].mean(),m.mean(),out[m,2].mean()if m.any()else np.nan]
   np.testing.assert_allclose(target,z[i,0 if not j else j-1,:,int(j>0)],atol=1e-12,equal_nan=True)
 tag('human-pilot',dict(asts=[p['id']for p in H0],n=len(vs),hands=count,sec=sec,repeat=np.nanmean(abs(z-b)),missing=np.isnan(z).sum(),rss=health(),formula=fh(HERE/'dhuman.py')))
 print(count,sec)
if __name__=='__main__':
 with job():pilot()
