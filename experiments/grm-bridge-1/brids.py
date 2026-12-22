"""Read-only reconstruction of the cross-project alias union."""
from brbase import *
def union():
 import bv,reserve9,order9
 bv.protect()
 seen=reserve9.past().copy()
 previous=None;chain=[]
 for i in range(-1,15):
  p=B/('trial' if i<0 else f'G{i:04d}')/'reservation.json'
  r=read(p);assert fh(B/r['path'])==r['sha'];z=read(B/r['path'])
  assert z['previous']==previous and z['before']==len(seen)
  previous=fh(p);chain.append(previous)
  for v in z['worlds'].values():
   for x in v:seen.update((x['seed'],x['low32']))
  for v in z['keys'].values():
   for s,k,l in v:seen.update((s,k%2**32,l))
  assert z['after']==len(seen)
 assert not (B/'G0015/reservation.json').exists()
 return seen,chain,order9.binaries()
def reserve():
 from od_ids import canon
 s=snap();assert s['head']==HEAD
 assert fh(V/'inventory.json.gz')==read(V/'closed.json')['inventory'] and fh(V/'closed.json')==fh(EXP/'outer-bv-8/results/closed.json')
 seen,chain,eng=union();n=len(seen);blocked=0
 worlds={};keys={}
 for ks,d in [(False,dict(pilot=72,practice=8,fit=2800,discovery=768,development=400,menu=1408,growth=2000,natural=1024)),(True,dict(pilot=3000,practice=1000,fit=24000,discovery=6000,development=3000,menu=8000,growth=18000,local=1024))]:
  for name,m in d.items():
   rs=random.Random(seed('streams',HEAD,name,ks))
   rows=[]
   while len(rows)<m:
    i=rs.randrange(1000000,2**31);v=canon(i);k=rs.getrandbits(64)
    ids=[i,v['low32']]+([k%2**32]if ks else [])
    if not all(ids)or len(set(ids))<len(ids)or not seen.isdisjoint(ids):blocked+=1;continue
    seen.update(ids);rows.append([i,k,v['low32']]if ks else v)
   (keys if ks else worlds)[name]=rows
 p=U/'pool.gz';put(p,dict(worlds=worlds,keys=keys))
 put(U/'build.json',(V/'build.json').read_bytes());put(X/'baseline.json',s)
 tag('streams',dict(files=files('baseline.json'),head=HEAD,chain=chain,blocked=blocked,before=n,after=len(seen),engines=eng,pool=bind(p),worlds={k:len(v)for k,v in worlds.items()},keys={k:len(v)for k,v in keys.items()}))
 put(U/'start.json',dict(**CLOCK,base=HEAD,streams=fh(X/'streams.json')))
 print(n,len(seen),blocked,now())
if __name__=='__main__':
 with job():reserve()
