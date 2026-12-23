"""Native, replay, feature, second reader pools. One pending block, sorted publication."""
from blocks import *
from collector import boot,collect,boot_proof,proof,ticket
import views,second
from concurrent.futures import wait,FIRST_COMPLETED
class Workers:
 def __init__(self,role):
  self.role=role;self.old=role in ('legacy','development')
 def __enter__(self):
  self.stack=contextlib.ExitStack()
  def spawn(n,init=None):return self.stack.enter_context(ProcessPoolExecutor(n,initializer=init))
  if self.role=='training':self.gen=spawn(10,boot)
  if self.role!='pilot':self.replay=spawn(4 if self.old else 2,boot_proof)
  self.features=spawn(3 if self.old else 2)
  self.second=spawn(3 if self.old else 2)
  return self
 def __exit__(self,*a):self.stack.close()
 def materialize(self,jobs):
  n=len(jobs);values=[{} for _ in jobs];pending={};backlog=iter(range(n));beg=time.monotonic();pulse=0;fault=False
  def dispatch(i):
   if i is not None and not paused():pending[self.gen.submit(collect,(self.role,jobs[i]['seed']))]=i,'r'
  def process(i,r):
   if self.role=='pilot':values[i]['q']=jobs[i]['proof']
   else:pending[self.replay.submit(proof,r,self.old)]=i,'q'
   values[i]['r']=r
   pending[self.features.submit(views.make,r,self.old)]=i,'v'
  if self.role=='training':
   known={i for i,j in enumerate(jobs)if ticket(self.role,j['seed']).exists()}
   for _ in range(min(10,n)):dispatch(next(backlog,None))
  else:
   for i,j in enumerate(jobs):process(i,j['ref'])
  while pending:
   done,_=wait(pending,timeout=6,return_when=FIRST_COMPLETED)
   for f in done:
    i,k=pending.pop(f);v=values[i];x=f.result()
    if k=='r':
     if x is None:fault=True;continue
     if x[2].endswith('.json')and i not in known and not fault:fault=True
     if not fault:dispatch(next(backlog,None))
     process(i,x)
    else:
     v[k]=x
     if k=='v':pending[self.second.submit(second.audit,v['r'],self.old,x)]=i,'z'
   if time.monotonic()-pulse>12 or not pending:
    pulse=time.monotonic()
    counts={t:sum(t in v for v in values)for t in 'rqvz'}
    put(U/'pulse.json',dict(at=now(),role=self.role,first=jobs[0]['seed'],n=n,seconds=pulse-beg,counts=counts,paused=paused(),health=health()),replace=True)
  if not all(len(v)==4 for v in values):
   assert fault or paused()
   return None
  return [record(self.role,j,**v)for j,v in zip(jobs,values,strict=True)]
def block(c,n,w):
 if paused():return False
 safe();jobs=plan(c.role)[c.n:c.n+n];issue=c.issue_digest(n,True)
 start=now();t=time.monotonic()
 rows=w.materialize(jobs)
 if not rows:return False
 c.publish(rows,issue,start,time.monotonic()-t)
 return True
def engineer():
 check_identity();c=Chain('pilot')
 if not c.n:
  with Workers('pilot')as w:assert block(c,64,w)
 assert c.n==64
 split(c,'pilot')
 print('engineering',c.summary(),now())
def check_stream():
 import reserve
 pool,files=reserve.manual();r=read(U/'streams.json')
 assert files==r['inputs']and len(pool)==r['before']
 reserve.verify(load(r['pool']),pool);assert len(pool)==r['after']
def run(action='go'):
 if action=='pilot':return engineer()
 assert action in ['go','resume']
 check_identity();assert (U/'release.json').exists();check_stream()
 chains=[Chain(k)for k in ['development','legacy','training']]
 dev,old,new=chains
 export(chains);summary(chains,'active')
 def allowed(c):
  take=len(plan(c.role))-c.n
  return min(take,BATCH if c==dev else slots(len(old.keys)+len(new.keys),0))
 for c in chains:
  recycle=0
  while allowed(c)and not paused():
   with Workers(c.role)as w:
    for _ in range(16):
     n=allowed(c)
     if not n or paused():break
     if not block(c,n,w):
      if not paused():
       recycle+=1;assert recycle<=32
       event('drain',role=c.role,start=c.n,reason='native failure')
      break
     export(chains);summary(chains,'active')
   check_identity()
  if paused():return summary(chains,'paused')
 assert len(old.keys)+len(new.keys)==TARGET
 export(chains);summary(chains,'target-reached')
