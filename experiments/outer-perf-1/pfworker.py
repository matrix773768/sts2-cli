"""Process-local adapters. The archive, model decisions and native protocol are immutable."""
from pfbase import *
from pfhost import affinity
from concurrent.futures import wait,FIRST_COMPLETED
import multiprocessing as mp
ROLE='pilot'
def attach(root):
 # Bind just the output role, leaving the original pinned tape reader executable in OD1.
 import collector,blocks,views,second,contract,od1_replay
 assert Path(contract.__file__).resolve()==D/'handoff/contract.py'
 assert od1_replay.U==U and Q in path0(root).parents
 for m in (collector,blocks,views,second):
  m.U=root;m.put=put;m.paused=paused;m.safe=safe
  m.bind=partial(bind,root=root);m.load=partial(load,root=root);m.resolve=partial(resolve,root=root)
 return collector,blocks,views,second
def receipt(o):
 w=o['world'];res=o['result']
 return dict(search=w['search_log'],future=w['future_history'],profile=w['profile1'],
  b=res['b_receipts'],c=res['c_receipts'],host=res['host'],fallback=w['act2_fallbacks'],
  attempted=w['act2_attempted_action'],terminal=w['terminal_inventory'],reached=w['reached'],
  metrics={k:res[k]for k in ['search_steps','b_roots','c_queries','b_overrides','c_overrides','actor_fallback','outside_fallbacks']})
def setup(root,c,kind,epoch,slots):
 global col,bl,vi,se,box,worker,stats,config
 box=root;config=c;t=clock();stats={}
 with slots.get_lock():
  i=slots.value;slots.value+=1
 assert 0<=i<c[kind]
 h=mask(c,i)if kind=='r'else 65535
 before=affinity();m=affinity(m=h if h!=65535 else None)
 assert m==h and before==65535
 worker=dict(epoch=epoch,slot=i,kind=kind,pid=os.getpid(),before=before,mask=m,begin=t)
 ev=box/'slots'/f'{epoch}-{kind}{i}'
 orig=subprocess.Popen.__init__
 def checked(proc,*a,**kw):
  orig(proc,*a,**kw)
  ac=affinity(proc._handle)
  if ac!=h and h!=65535:ac=affinity(proc._handle,h)
  assert ac==h
  arg=proc.args[0]if isinstance(proc.args,(tuple,list))else proc.args
  put(ev/f'{proc.pid}-{time.time_ns()}.json',dict(pid=proc.pid,ppid=os.getpid(),exe=str(arg),actual=ac,t=clock()))
 subprocess.Popen.__init__=checked
 col,bl,vi,se=attach(box)
 if kind=='r':
  col.boot()
  import prefix8
  if c['profile']=='shadow':
   import pfshadow
   pfshadow.inject(col.ww,box)
  orig_full=prefix8.run_full
  def capture(engine,live,s):
   t=clock();a=orig_full(engine,live,s);end=clock()
   stats.update(full=end-t,cpu=a['cpu']*1e-9,model=a['policy_ns']*1e-9,outer=a['od_ns']*1e-9,
    service=a['service_s'],actual=a['proof']['actual_s'],outside=a['proof']['outside_s'],B=a['proof']['b_proof_s'],C=a['proof']['c_proof_s'])
   extra=receipt(a)
   stats['search']=sum(v['generation_ns']for v in extra['search'])*1e-9
   stats['roots']=len(extra['search']);stats['steps']=a['world']['steps']
   stats['fights']=len(a['world']['ov_fights'])
   # PERF-only sidecar preserves even timing fields. OD1 output remains byte-format compatible.
   extras=box/'receipts'/f'{s}.gz'
   if not extras.exists():put(extras,orjson.dumps(extra,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY),level=1)
   else:
    from pfsem import receipt_core
    assert receipt_core(read(extras))==receipt_core(extra)
   stats['receipts']=clock()-end
   return a
  prefix8.run_full=capture
  orig_save=col.ww.save
  def save(p,x):
   t=clock();y=orig_save(p,x);stats['save']=clock()-t
   return y
  col.ww.save=save
  if c['profile']=='heavy':
   old=gzip.compress
   def compress(*a,**k):
    beg=clock();out=old(*a,**k);stats['compress']=stats.get('compress',0)+clock()-beg;return out
   gzip.compress=compress
 elif kind=='q':col.boot_proof()
 put(ev/'worker.json',dict(**worker,end=clock(),actual=affinity()))
def stage(kind,seed,ref,part,queued):
 t=clock();cpu=time.process_time();stats.clear()
 assert worker['kind']==kind and worker['mask']==affinity()
 if kind=='r':
  p=col.rawpath(ROLE,seed);exists=p.exists()or col.ticket(ROLE,seed).exists()
  out=col.collect((ROLE,seed))
  if exists:stats['restored']=1
 elif kind=='q':out=col.proof(ref,False)
 elif kind=='v':out=vi.make(ref,False)
 elif kind=='z':out=se.audit(ref,False,part)
 else:raise ValueError(kind)
 return out,dict(kind=kind,seed=seed,slot=worker['slot'],pid=os.getpid(),epoch=worker['epoch'],sent=queued,begin=t,end=clock(),pyCpu=time.process_time()-cpu,**stats)

class Pools:
 def __init__(self,base,c,epoch):
  self.base=base;self.c=c;self.epoch=epoch
 def __enter__(self):
  self.stack=contextlib.ExitStack();self.pools={};self.pending={}
  for k in 'rqvz':
   n=self.c[k];ids=mp.Value('i',0)
   self.pools[k]=self.stack.enter_context(ProcessPoolExecutor(n,initializer=setup,initargs=(self.base,self.c,k,self.epoch,ids)))
   setattr(self,'ids'+k,ids)
  return self
 def __exit__(self,*a):self.stack.close()
 def submit(self,k,s,d):
  f=self.pools[k].submit(stage,k,s,d.get('r'),d.get('v'),clock())
  self.pending[f]=k,s
 def done(self):
  if not self.pending:return
  done,_=wait(self.pending,timeout=1,return_when=FIRST_COMPLETED)
  for f in done:
   key=self.pending.pop(f)
   x,t=f.result()
   t['recv']=clock()
   yield key[0],key[1],x,t
