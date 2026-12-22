"""Only re-read training identities here. No held-out menus."""
from db import *
import brids
from dphysical import root,play_all
def reserve():
 from od_ids import canon
 s=snap();assert s['head']==HEAD and not U.exists()
 seen,chain,eng=brids.union();v=old.lock('streams');assert eng==v['engines'] and v['before']==len(seen)
 for a in old.registry()['worlds'].values():
  for r in a:seen.update([r['seed'],r['low32']])
 for a in old.registry()['keys'].values():
  for i,k,l in a:seen.update([i,k%2**32,l])
 n=len(seen);assert n==v['after']
 keys={};blocked=0
 for name,m in dict(menu=1408,growth=1024,strength=96).items():
  rs=random.Random(seed(HEAD,name));keys[name]=[]
  while len(keys[name])<m:
   i=rs.randrange(1000000,2**31);l=canon(i)['low32'];k=rs.getrandbits(64)
   u=[i,l,k%2**32]
   if not all(u) or len(set(u))!=3 or not seen.isdisjoint(u):blocked+=1;continue
   seen.update(u);keys[name].append([i,k,l])
 p=U/'pool.gz';put(p,dict(keys=keys));put(U/'build.json',(V/'build.json').read_bytes());put(X/'baseline.json',s)
 tag('streams',dict(files=files('baseline.json'),head=HEAD,chain=chain,blocked=blocked,before=n,after=len(seen),engines=eng,pool=bind(p),keys={k:len(v)for k,v in keys.items()}))
 print(n,len(seen),blocked,now())
def pilot():
 k='pilot';a=[('fit',j) for j in range(8)]+[('fitGrowth',j) for j in range(4)]
 for i,(s,j) in enumerate(a):put(root(k,i,'tasks'),read(P/f'tasks/{s}/{j:05d}.gz'))
 play_all(k,len(a),6,12)
 stats=[]
 for i,(s,j) in enumerate(a):
  b=read(P/f'fights/{s}/{j:05d}.gz');c=read(root(k,i))
  for x,y in zip(b['rows'],c['rows'],strict=True):
   for z in 'req board initial net end win spent mask boundary proof tape'.split():assert x[z]==y[z],(i,z)
  stats.append(dict(src=s,id=j,n=len(c['rows']),cpu=c['cpu'],seconds=c['seconds'],bytes=sum(root(k,i,z).stat().st_size for z in ('tasks','fights','proof'))))
 print(stats[-1],sum(x['n']for x in stats));tab('pilot',stats)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='reserve':reserve()
  else:pilot()
