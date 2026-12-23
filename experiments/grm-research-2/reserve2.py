"""Commit to independent RNG streams before reading development outcomes."""
from base2 import *
def prior():
 import brids
 seen,chain,eng=brids.union();assert old.lock('streams')['engines']==eng
 for z in [old.registry(),read(PD/'pool.gz')]:
  for a in z.get('worlds',{}).values():
   for r in a:seen.update([r['seed'],r['low32']])
  for a in z['keys'].values():
   for i,k,l in a:seen.update([i,l,k%2**32])
 last=read(DD/'streams.json')
 assert len(seen)==last['after']and fh(PD/'pool.gz')==last['pool']['hash']
 return seen,chain,eng
def reserve():
 assert not U.exists()
 s=snap();assert s['head']==HEAD
 seen,chain,eng=prior()
 from od_ids import canon
 b=read(R/'configs/rep-battle-official.json');o=read(R/'configs/rep-outer-official.json')
 assert o['id']=='P2'and o['battle_sha256']==fh(R/'configs/rep-battle-official.json')
 for ref in [o['actor'],o['value'],o['collector'],b['engine'],b['jb'],b['b40'],*b['outside'].values()]:assert fh(A/ref['path'])==ref['sha256']
 n=len(seen);blocked=0;worlds={};keys={}
 for ks,arr in [(False,dict(final=16384,finalDiag=8192,pilot=256,training=12288,dev=16384,devDiag=8192)),(True,dict(final=131072,finalDiag=131072,pilot=2048,dev=131072,training=131072))]:
  for name,count in arr.items():
   gen=random.Random(seed('allocation',HEAD,ks,name));v=[]
   while len(v)<count:
    i=gen.randrange(1000000,2**31);c=canon(i);k=gen.getrandbits(64)
    check=[i,c['low32']]+([k%2**32]if ks else [])
    if not all(check)or len(set(check))!=len(check)or not seen.isdisjoint(check):blocked+=1;continue
    seen.update(check);v.append([i,k,c['low32']]if ks else c)
   (keys if ks else worlds)[name]=v
 p=U/'pool.gz';put(p,dict(worlds=worlds,keys=keys))
 put(U/'build.json',(V/'build.json').read_bytes());put(X/'baseline.json',s)
 tag('streams',dict(allocated=now(),head=HEAD,before=n,after=len(seen),rejected=blocked,chain=chain,engines=eng,original=read(V/'build.json')['binary'],pool=bind(p),rule='final and finalDiag: withhold every source, trajectory, label and descendant until confirm; no replacement. Preallocated capacities not doses. Reserved all aliases even if unused.',keys={k:len(v)for k,v in keys.items()},worlds={k:len(v)for k,v in worlds.items()},resources=health(),files=files('FIRST.md baseline.json clock.json')))
 print(n,len(seen),blocked,health(),left())
def verify():
 seen,chain,eng=prior();v=registry();from od_ids import canon
 for kind,sets in v.items():
  for k,a in sets.items():
   for r in a:
    if kind=='worlds':assert canon(r['seed'])==r;items=[r['seed'],r['low32']]
    else:
     i,key,l=r;assert canon(i)['low32']==l;items=[i,l,key%2**32]
    assert seen.isdisjoint(items);seen.update(items)
 assert len(seen)==lock('streams')['after']
 print('independent',len(seen))
if __name__=='__main__':
 with job():(reserve if sys.argv[1]=='reserve'else verify)()
