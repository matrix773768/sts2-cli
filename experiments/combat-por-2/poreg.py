"""Exclusion-only registry committed before any model tuning. No blind XL draws."""
from pobase import *
def fence(bits,n):
 for key in (513773,679843,1282133,1702567,7010231):
  v=n+key
  for shift,m in [(30,0xbf58476d1ce4e5b9),(27,0x94d049bb133111eb)]:v=((v^(v>>shift))*m)&((1<<64)-1)
  j=(v^(v>>31))&((1<<28)-1)
  if not(bits[j//8]&(128>>(j%8))):return False
 return True
def roster():
 from od_ids import canon
 from reader import Dataset
 gate=read(D/'live/occupancy.json');stream=read(U/'streams.json')
 assert gate==read(T/'live/occupancy.json')and gate['streams']==fh(U/'streams.json')
 assert gate['commitment']==stream['blindXL1'] and not gate['falseNegative']and gate['covered']==stream['after']==7061144
 bits=resolve(gate['file'],T).read_bytes()
 xl=load(read(Y/'partitions.json')['registry'],Y)
 assert xl['gate']==gate['file']['hash']and gate['streams']==xl['previous']and gate['covered']==xl['before']
 seen=set()
 for a in xl['worlds'].values():
  for v in a:
   z=(v['seed'],v['low32']);assert canon(v['seed'])==v and seen.isdisjoint(z)
   seen.update(z)
 assert len(seen)+xl['before']==xl['after']==7062200
 prev=read(ZD/'roster.gz')
 assert prev['previous']==fh(Y/'registry.gz') and prev['before']==xl['after']
 for role,arr in prev['worlds'].items():
  if role not in prev['oldRoles']:
   for v in arr:
    z=(v['seed'],v['low32'])
    assert canon(v['seed'])==v and seen.isdisjoint(z)
    seen.update(z)
 assert len(seen)+xl['before']==prev['after']
 last=read(P1D/'roster.gz')
 assert last['previous']==fh(ZD/'roster.gz') and last['before']==prev['after']
 for arr in last['worlds'].values():
  for v in arr:
   z=(v['seed'],v['low32'])
   assert canon(v['seed'])==v and seen.isdisjoint(z)
   seen.update(z)
 assert len(seen)+xl['before']==last['after']
 prev=last
 groups={};rejections=Counter()
 start=len(seen)
 for role,n in [('dev',640),('train',8192),('confirmCombat',1536),('confirmWorld',6144),('reserve',6144)]:
  rng=random.Random(int(sig(['COMBAT-POR-2',ZIPHASH,HEAD,role]),16));a=groups[role]=[]
  while len(a)<n:
   x=canon(rng.randrange(10**6,2**31));z=(x['seed'],x['low32'])
   if not all(z)or z[0]==z[1]or not seen.isdisjoint(z)or any(fence(bits,v)for v in z):
    rejections[role]+=1;continue
   assert z[1]==int(x['master'])%2**32 and x['canon']=='1NFRA3A'+str(z[0])
   a.append(x);seen.update(z)
 registry=dict(previous=fh(P1D/'roster.gz'),gate=gate['file']['hash'],after=prev['after']+len(seen)-start,before=prev['after'],blocked=rejections,worlds=groups,use='exclude all from learning and other confirmation; confirmCombat, confirmWorld and reserve sealed until freeze; no redraw')
 h=put(X/'roster.gz',registry);assert h==put(Q/'roster.gz',registry)
 put(Q/'allocation.json',dict(at=now(),digest=h,count=sum(map(len,groups.values())),roles={k:len(v)for k,v in groups.items()}))
 print('roster',registry['after'],rejections,h)
if __name__=='__main__':verify();roster()
