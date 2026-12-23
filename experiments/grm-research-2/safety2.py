"""Preserve original planner only. A witnessed native planning assertion creates an explicit tombstone."""
from base2 import *
def ticket(j):
 phase,s,k,force=j
 return U/'technical'/phase/f'{s}-{k}.json'
def ispanic(b):
 return b'panicked at src' in b and ((b'collect.rs:990:21' in b and b'left == right' in b)or (b'collect.rs:990:50' in b and b'planned C missing'in b))
def mark(j,b):
 assert ispanic(b)
 w,s,k,forced=j
 p=ticket(j);q=p.with_suffix('.log')
 put(q,b)
 put(p,dict(task=j,sha=fh(q),status='NativeFailure',bin=read(U/'build.json')['binary']['sha256'],site='collect.rs:990:21' if b'990:21'in b else 'collect.rs:990:50',entomancer=b'Entomancer'in b))
def missing(j):
 p=ticket(j);z=read(p);log=p.with_suffix('.log')
 assert z['task']==list(j)and z['sha']==fh(log)and ispanic(log.read_bytes())and z['bin']==read(U/'build.json')['binary']['sha256']
 assert not (U/j[0]/f'{j[1]}-{j[2]}.gz').exists()
 return [j[1],j[2],rel(p),fh(p),p.stat().st_size,0.,0,0]
def absent(r):
 p=U/r[2];z=read(p)
 assert r==missing(z['task'])
 return dict(seed=r[0],arm=r[1],path=r[2],hash=r[3],status='NativeFailure',verification='unresolved',signature=None,
  metrics=dict(reach1='?',reach2='?',clear1='?',clear2='?'),entries=[],counts={},calls={},reader_cpu=0,battles=0,cards=[],post=[],changed=[],alias=False)
def check(j,ww,f,*args):
 global dead
 if ticket(j).exists():return missing(j)
 if globals().get('dead'):raise RuntimeError('native reader requires fresh process')
 try:return f(*args)
 except RuntimeError as e:
  log=ww.lab.bridge.work/'stderr'
  if not log.exists()or not ispanic(log.read_bytes()):raise
  mark(j,log.read_bytes());dead=True
  raise RuntimeError('documented native failure, recycle entire pool') from e
def recycle(call,*args):
 for i in range(25):
  count=len(list((U/'technical').rglob('*.json')))
  try:return call(*args)
  except Exception:
   if len(list((U/'technical').rglob('*.json')))<=count:raise
   guard()
   put(U/'incidents'/('drain-'+str(time.time_ns())+'.json'),dict(at=now(),reason=traceback.format_exc()[-3000:]))
   print('restarting remaining original identities',i,now())
 raise RuntimeError('repeat failure limit')
def first():
 j=['race/stable',2021133029,'R',None];b=(U/'repro.log').read_bytes()
 assert b'Entomancer'in b and read(sorted((U/'incidents').glob('2021133029-*.json'))[0])['args']==j
 mark(j,b);print(missing(j))
if __name__=='__main__':
 with job():first()
