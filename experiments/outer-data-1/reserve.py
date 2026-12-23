"""Append-only reservations. The two paths must match as sets, not just counts."""
from foundation import *
def add(pool,z):
 for entries in z.get('worlds',{}).values():
  for a in entries:pool.update((a['seed'],a['low32']))
 for entries in z['keys'].values():
  for i,k,l in entries:pool.update((i,k%2**32,l))
def manual():
 import numpy as np
 files=[]
 def take(p):
  files.append(bind(p,W))
  return read(p)
 d=L/'combat-order-1/main/reserved.json.gz'
 seen=set(take(d))
 for p in ('prior.json','reservation.json'):
  r=take(V/p)
  if p=='reservation.json':assert r['history']==files[0]['hash']and r['append']==files[1]['hash']
  seen.update(j for v in r['reserved']for j in (v['low32'],v['seed']))
 for t in range(2017100000,2021100001,1000000):seen.update(range(t,t+310000))
 seen.update(range(2111100000,2111101000))
 seen.update(i&0xffffffff for i in range(8800320321,8800320421))
 files.append(bind(V/'conditions.npy',W))
 seen.update(map(int,np.load(V/'conditions.npy',allow_pickle=False).astype(np.uint32).ravel()))
 diag=take(E/'bv-diag-1/results/keys.json.gz')
 assert len(seen)==diag['before'],(len(seen),diag['before'])
 add(seen,dict(keys=diag['pairs']));assert len(seen)==diag['after']
 last=None
 for folder in ['trial']+[f'G{i:04}'for i in range(15)]:
  record=B/folder/'reservation.json';ref=take(record);p=B/ref['path']
  assert p==record.parent/'reserve.gz'and fh(p)==ref['sha']
  z=take(p);assert z['previous']==last and len(seen)==z['before']
  last=fh(record);add(seen,z);assert len(seen)==z['after']
 assert not (B/'G0015').exists()
 for root in [P,D,G]:
  r=take(R/'docs'/root.parent.name/'streams.json')
  assert len(seen)==r['before']
  pool=take(resolve(r['pool'],root))
  prev=len(seen)
  for group in pool.get('worlds',{}).values():
   for v in group:seen.add(int(v['master']) & 0xffffffff);seen.add(v['seed'])
  seen.update(x for group in pool['keys'].values()for s,k,t in group for x in (s,t,k&0xffffffff))
  assert len(seen)==r['after']==prev+sum((3 if kind=='keys'else 2)*len(g)for kind,groups in pool.items()for g in groups.values())
 return seen,files
def reference():
 sys.path.insert(0,str(E/'grm-research-2'))
 import reserve2
 temps()
 a,c,e=reserve2.prior();assert len(a)==5252120
 add(a,read(G/'pool.gz'))
 assert len(a)==6954520
 return a
def reject(seen,r):
 s,t=r['seed'],r['low32']
 return not s or not t or s==t or s in seen or t in seen
def verify(pool,seen):
 from od_ids import canon
 for role,rows in pool['worlds'].items():
  for v in rows:
   assert canon(v['seed'])==v and not reject(seen,v)and int(v['master'])%2**32==v['low32']
   seen.update((v['seed'],v['low32']))
def reserve():
 verify_pins()
 c=dict(pilot=64,training=36864,blindXL1=16384)
 rule=dict(order='BV8-original index [0,3584) fixed dev only; [3584,11776) training after exclusions, in original order, no alternate paths. Fresh stream then reserve tail in order.',goal=TARGET,block=BATCH,nested=CUTS,
  deny='later dev/discovery incl BRIDGE spares and diagnostic pairs, acceptance, inadequately sourced/non-natural/batch selected, identity conflicts. No filters on outcome, duration, menu, Boss, label, HP, card or agreement.',
  admit='natural P2/L full terminal Death or Boss2Clear only, proof and independent replay, public rows recoverable, all three events decidable. ActionLimit or native failures kept unresolved. No replacement or backend switching.',
  allocation='SHA256([task,head,role,zip]) seeded MT19937 randrange [1e6,2^31), reject collisions incl low32. All tails reserved.',counts=c,blind='OUTER-XL-1 future evaluation only. Commitment only. No trajectory, no labels.',code=fh(HERE/'reserve.py'))
 old=read(U/'rule.json');assert sig(dict(old,code=rule['code']))==sig(rule)
 version='rule-'+rule['code'][:8]+'.json';put(U/version,dict(rule,initial=bind(U/'rule.json')))
 seen,files=manual();print('rebuilt',len(seen),now())
 other=reference();assert other==seen
 del other
 from od_ids import canon
 pool={};blocks=Counter();n=len(seen)
 for role,count in c.items():
  stream=random.Random(int(sig(['OUTER-DATA-1',HEAD,role,ZIPHASH]),16))
  rows=pool[role]=[]
  while len(rows)<count:
   v=canon(stream.randrange(1000000,2**31))
   if reject(seen,v):blocks[role]+=1;continue
   seen.update([v['seed'],v['low32']]);rows.append(v)
 put(U/'pool.gz',dict(worlds=pool,keys={}))
 checkset,compare=manual();verify(read(U/'pool.gz'),checkset)
 assert seen==checkset and files==compare
 result=dict(identity=fh(U/'identity.json'),rule=bind(U/version),pool=bind(U/'pool.gz'),inputs=files,before=n,after=len(seen),counts=c,discard=blocks,blindXL1=sig(pool['blindXL1']),reference='reserve2.prior + all GRM-RESEARCH-2 dispositions, exactly equal')
 put(U/'streams.json',result)
 print(n,len(seen),blocks,now())
if __name__=='__main__':
 with writer():reserve()
