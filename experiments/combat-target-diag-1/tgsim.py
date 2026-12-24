"""Make a union exclusion ledger and recheck the precommitted world and low-bit filters."""
from pobase import *
import tgsupply
def run():
 from od_ids import canon
 sources=[PD/'roster.gz',P1D/'roster.gz',ZD/'roster.gz',Y/'registry.gz']
 z=read(X/'roster.gz')['worlds'];m={};previous=set();master=set();low=set()
 def add(x):
  y=canon(x['seed']);assert x==y
  assert m.setdefault(x['seed'],x)==x
  return y
 def block(v):
  x=add(v);previous.add(x['seed']);master.add(x['master']);low.add(x['low32'])
 for f in sources:
  for group in read(f)['worlds'].values():
   for t in group:block(t)
 for name in ('n8192','pilot','development'):
  ds=tgsupply.Dataset(name)
  for i in range(len(ds)):block(canon(ds.record(i)['seed']))
 for item in read(PD/'trigger.json'):block(canon(item['s']))
 for u in read(X/'third-builds.json'):block(canon(u['seed']))
 for u in z['probes']:block(u)
 old=len(m)
 for t in z['screen']:
  assert t['seed']not in previous and t['master']not in master and t['low32']not in low
  block(t)
 assert len(m)==old+len(z['screen'])
 seen={t['seed']for t in z['confirm']};assert len(seen)==1024
 assert seen<={t['seed'] for t in z['screen']}
 assert seen.isdisjoint({t['seed']for t in read(Q/'local-lock.gz')['cases']})
 assert seen.isdisjoint({t['seed']for t in read(X/'first-divergence.json')})
 content=dict(status='exclude from independent DEEP',columns=['seed','master','low32'],rows=[[v['seed'],int(v['master']),v['low32']]for k,v in sorted(m.items())],
     scan=fh(X/'scan-lock.json'),this=fh(X/'roster.gz'),prior=[fh(f)for f in sources],third=fh(X/'third-builds.json'))
 put(X/'deep-exclude.gz',content)
 print('excluded',len(m),len(low),len(master))
