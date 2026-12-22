"""Isolated, certified v2 diagnostic. No modification of the source binaries or P2."""
from brbase import *
import brplay as play
def revised(mode):
 import order9
 order9.active();order9.install_world()
 play.boot(mode)
def enter():
 import bv
 ids0=ids('pilot')[:4]
 case=read(next((U/'incidents').glob('2021135738-L-*.json')))['args']
 with ProcessPoolExecutor(2,initializer=revised,initargs=(None,))as p,ProcessPoolExecutor(1,initializer=play.replay,initargs=(None,))as v:
  parity=list(p.map(play.launch,[['v2-parity',s,'L',None]for s in ids0]))
  for r in parity:
   a=read(U/r[2]);b=read(U/f'parity/{r[0]}-L.gz')
   for k in ('tape','ov_end','od_entries','settled','rows'):assert a['world'][k]==b['world'][k],k
   assert a['signature']==b['signature']
  checks=list(v.map(play.independent,parity));put(U/'v2-parity.json',dict(refs=parity,reads=checks))
  print('matched',len(checks),now())
  x=p.submit(play.launch,['v2-retry',*case[1:]]).result()
  r=v.submit(play.independent,x).result()
  put(U/'repaired.json',dict(ref=x,receipt=r,task=case))
  print(x[:2],r['verification'],now())
if __name__=='__main__':
 with job():enter()
