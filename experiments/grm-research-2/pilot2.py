"""Permanent P2/ALL96 runtime, distinct native tape replay pool. No parent jobs."""
from base2 import *
def boot(mode):
 global ww
 import bv,world as ww,prefix8
 ww.U=prefix8.U=U;ww.safe=guard
 ww.start()
 if mode:
  from brpolicy import Player
  ww.loaded=Player(mode)
def replay(mode,old=False):
 global rw
 import bv,read_world as rw
 rw.U=V if old else U;rw.start()
 if mode:
  from brpolicy import Cold
  rw.score=Cold(mode).check
def launch(j):return ww.one(j)
def independent(r):return rw.read_one(r)
def official(s):
 import bv,world
 world.U=U;return world.baseline(s)
def block(name,index):return U/'accepted'/name/f'{index:04d}.gz'
def result(name):
 for p in sorted((U/'accepted'/name).glob('*.gz')):
  b=read(p)
  for r,v in zip(b['refs'],b['reads'],strict=True):
   assert v['hash']==r[3]and v['path']==r[2]
   yield r,v
def produce(name,tasks,mode=None,workers=7,n=32,readers=2):
 t=time.monotonic()
 with ProcessPoolExecutor(workers,initializer=boot,initargs=(mode,))as pool,ProcessPoolExecutor(readers,initializer=replay,initargs=(mode,))as rp:
  for i in range(0,len(tasks),n):
   a=tasks[i:i+n];p=block(name,i//n)
   if p.exists():
    z=read(p);assert z['tasks']==a and z['mode']==mode
    for r in z['refs']:assert fh(U/r[2])==r[3]
    continue
   h=guard();ts=time.monotonic()
   js={pool.submit(launch,j):k for k,j in enumerate(a)}
   rr=[None]*len(a);rx=rr.copy()
   for f in as_completed(js):
    k=js[f];rr[k]=f.result();rx[k]=rp.submit(independent,rr[k])
   mid=time.monotonic();v=[x.result()for x in rx]
   put(p,dict(tasks=a,refs=rr,reads=v,mode=mode,h=h,seconds=mid-ts,extra=time.monotonic()-mid))
   update(name,i+len(a),len(tasks),t,battles=sum(x['battles']for x in v))
def parity():
 a=ids('pilot')[:48]
 produce('parity',[['parity',s,'L',None]for s in a],workers=8,n=24)
 with ProcessPoolExecutor(2)as pr:
  out=list(pr.map(official,a[:4]))
 put(X/'parity.json',out)
 print('parity',len(out),now())
if __name__=='__main__':
 with job():parity()
