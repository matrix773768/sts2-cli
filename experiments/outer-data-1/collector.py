"""Isolated formal L pool and parity against OuterRoute. Never learn or override a choice."""
from foundation import *
from control import paused
def ids(role):
 assert role in ['training','pilot']
 r=load(read(U/'streams.json')['pool'])
 return [x['seed'] for x in r['worlds'][role]]
def boot():
 global ww,dead
 import bv,world as ww,prefix8
 temps();ww.U=prefix8.U=U;ww.safe=safe;dead=False
 ww.start()
def rawpath(phase,s):return U/phase/f'{s}-L.gz'
def ticket(phase,s):return U/'unresolved'/phase/f'{s}.json'
def panic(b):
 return b'panicked at src'in b and (b'collect.rs:990:21'in b and b'left == right'in b or b'collect.rs:990:50'in b and b'planned C missing'in b)
def issue(phase,s):
 p=ticket(phase,s);z=read(p)
 assert z['id']==s and z['phase']==phase and not rawpath(phase,s).exists()
 assert z['backend']==read(U/'build.json')['binary']['sha256']and panic(resolve(z['stderr']).read_bytes())
 return [s,'L',p.relative_to(U).as_posix(),fh(p),p.stat().st_size,0,0,0]
def collect(j):
 global dead
 phase,s=j
 if ticket(phase,s).exists():return issue(*j)
 if dead or paused():return None
 try:return ww.one([phase,s,'L',None])
 except Exception:
  p=ww.lab.bridge.work/'stderr'
  if not p.exists()or not panic(p.read_bytes())or rawpath(phase,s).exists():raise
  q=ticket(*j);b=p.read_bytes()
  put(q.with_suffix('.log'),b);dead=True
  put(q,dict(status='NativeFailure',id=s,phase=phase,at=now(),stderr=bind(q.with_suffix('.log')),
       backend=read(U/'build.json')['binary']['sha256'],site='990:21'if b'990:21'in b else'990:50',trace=traceback.format_exc()))
  return issue(*j)
def missing(r):
 assert r==issue(*[read(U/r[2])[k]for k in ['phase','id']])
 return dict(seed=r[0],arm='L',path=r[2],hash=r[3],status='NativeFailure',verification='unresolved',
     metrics=dict(clear1='?',reach1='?',reach2='?',clear2='?'),entries=[],battles=0,counts={},calls={},reader_cpu=0,signature=None)
def boot_proof():
 global rw
 import bv,read_world as rw
 temps();rw.U=U;rw.start()
def proof(ref,old=False):
 rw.U=V if old else U
 return missing(ref) if ref[2].endswith('.json')else rw.read_one(ref)
def parity(s):
 import bv
 from OuterRoute import Official
 with Official()as session:w,r=session.actual(s,trace=True)
 a=read(rawpath('pilot',s))
 assert r['verified'] and r['signature']==a['signature'] and r['verification']==a['verification']=='FULL'
 assert r['model_requests']==[x for x in a['model_requests']if x['kind']!='card']
 fields=['ov_fights','ov_end','tape','rows','od_entries','act2_milestones','maps','settled','cards','hash','steps','world','status']
 for k in fields:assert w[k]==a['world'][k],(s,k)
 assert r['proof']['counts']==a['proof']['counts'] and r['proof']['boundary']==a['proof']['boundary']
 return dict(seed=s,sig=a['signature'],formal='OuterRoute.Official.actual(trace=True)',fields={k:sig(w[k])for k in fields},p2=sig(r['model_requests']),status=r['status'],battles=len(w['ov_fights']),steps=w['steps'],counts=r['proof']['counts'])
def replay_seeds(refs):
 selected=[r[0] for r in refs if r[2].endswith('.gz')and read(U/r[2])['status']!='ActionLimit'][:8]
 assert len(selected)==8
 with ProcessPoolExecutor(3)as p:return list(p.map(parity,reversed(selected)))
