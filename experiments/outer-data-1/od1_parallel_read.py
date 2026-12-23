"""Outside the writer. Only a separate QA receipt may be created under the project."""
from foundation import *
import reader
def probe(name):
 def tip():return {k:v['head']for k,v in read(U/'progress.json')['roles'].items()}
 def digest():
  ds=reader.Dataset(name)
  rng=random.Random(742)
  keys=[ds.sample(rng)for _ in range(64)]
  clock=time.time();x,y,m=ds.supervised(keys)
  return dict(t=now(),snapshot=ds.hash,ms=(time.time()-clock)*1000,rows=len(ds),head=tip(),digest=sig([sha(b.tobytes())for b in x]+[sha(y.tobytes()),sha(m.tobytes())]))
 before=digest()
 if name=='pilot':assert read(U/'engineering/pilot.json')['loader']['digest']==before['digest']
 t=time.time()
 while tip()==before['head']and time.time()-t<480:
  if read(U/'progress.json')['state']!='active':break
  time.sleep(5)
 after=digest()
 assert after['head']!=before['head']and all(before[k]==after[k]for k in ('digest','snapshot','rows'))
 print('read-only',name,before['t'],after['t'],before['ms'],after['ms'],after['digest'])
 put(X/'live'/f'{name}-{time.time_ns()}.json',dict(name=name,before=before,after=after))
if __name__=='__main__':probe(sys.argv[1])
