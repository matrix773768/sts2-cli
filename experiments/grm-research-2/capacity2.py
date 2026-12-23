"""Pre-outcome sizing of the next discovery cohort. No terminal outcome is consulted here."""
from base2 import *
def choose():
 h=guard();scale={}
 for name in ['stable','card']:
  v=[x for x in log('progress')if x['task']==name]
  assert v[-1]['i']==v[-1]['n']and v[-1]['block']==31
  blocks=[read(p)for p in sorted((U/'accepted'/name).glob('*.gz'))];assert len(blocks)==32 and sum(len(b['tasks'])for b in blocks)==4096
  scale[name]=[n*64/sum(x['seconds']+x['extra']for x in blocks[-n:])for n in (32,8)]
 rate=min(min(x)for x in scale.values())
 # About twice number of starts for copies/rare plus overhead.
 # Budget with 2.34 times the volume, preserving >55% for confirmation and wrap-up.
 allowance=max(0,min(11100,.43*(left()-2400)))
 doses=[n for n in [2048,3072,4096,5120,6144]if 2.34*n/rate<=allowance]
 if not doses:raise RuntimeError('rescope')
 n=max(doses)
 tag('capacity',dict(at=now(),available=left(),bounds=scale,rate=rate,limit=allowance,n=n))
 print(n,rate,allowance)
 return n
if __name__=='__main__':
 from opportunities2 import run
 with job():
  n=lock('capacity')['n']if (X/'capacity.json').exists()else choose()
  run(n)
