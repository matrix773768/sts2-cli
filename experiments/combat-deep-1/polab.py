"""Isolated policy host. Formal loading and verification are reused, run ids are research only."""
from pobase import *
from pohost import affinity
import multiprocessing as mp,gc
def engine(build):
 if build=='frozen':return read(U/'build.json')['binary']
 h=read((P1Q if build in ('p10','faultTrace')else PQ if build=='l2'else P3Q if build=='a2'else Q)/'build'/build/'meta.json')
 f=resolve(h['binary'],A)
 return dict(path=f.relative_to(A).as_posix(),bytes=f.stat().st_size,sha256=fh(f))
def prepare(path,build,desc):
 assert not path.exists()
 b=read(U/'build.json');b['binary']=engine(build)
 put(path/'build.json',b);put(path/'start.json',dict(at=now(),build=build,scope='DEEP-research',desc=desc))
def boot(path,slots=None,p=6):
 global ww,live,proc_events,pc,base,slot
 if slots is not None:
  with slots.get_lock():slot=slots.value;slots.value+=1
 else:slot=0
 am=affinity(m=255 if slot<p else 65535)
 check()
 (path/"faults").mkdir(exist_ok=True);os.environ["POR_FAULTS"]=str(path/"faults")
 import bv,world as ww,prefix8
 ww.U=prefix8.U=path;ww.safe=safe
 proc_events=[]
 expected=read(path/'build.json')['binary'];exe=A/expected['path']
 assert fh(exe)==expected['sha256']
 # bind and record actual executable handle, no external processes changed
 orig=subprocess.Popen.__init__
 def begin(proc,*a,**kw):
  orig(proc,*a,**kw)
  actual=affinity(proc._handle)
  if actual!=am:actual=affinity(proc._handle,am)
  cmd=proc.args[0]if isinstance(proc.args,(tuple,list))else proc.args
  proc_events.append([proc.pid,str(cmd),actual,os.getpid(),slot])
 subprocess.Popen.__init__=begin
 # The historical DEPLOY-1 loader hard-coded 105 GB. Limit the authorized
 # 70.25/70 decimal GB gate to this worker and isolated namespace.
 def resource_gate(y):
  assert __debug__ and y==path and Q in y.parents and (y/'start.json').is_file() and not (y/'closed.json').exists()
  check()
 import od_live
 od_live.check=resource_gate
 ww.start();live=ww.live;base=path
 pc={}
 import popack
 count=popack.monitor(live)
 old=ww.lab.bridge.run
 def call(job,*args,**kw):
  if pc:
   job=dict(job,por=pc)
   # native22 uses natural offset for both B and C in a full exchange.
   if job.get('por_entry'):
    q=job.pop('outer_query')
    assert q['tp8_natural'] and job['task']=='A' and not job.get('prefix')
    job['prefix']=q['prefix']
    if pc.get('tx_force') is not None:job['audit_force']=pc['tx_force']
    if pc.get('tx_key') is not None:
     assert pc['tx_force'] and 0<=pc['tx_at']<len(pc['tx_force'])
     job.update(resalt_at=pc['tx_at'],resalt_key=pc['tx_key'])
  guided=pc.get('dose',0)
  if guided:
   import poextra
   host,args=poextra.attach(live,job,pc,args)
  if pc.get('pack'):
   bins=popack.Batches(live,pc);args=bins.wrap(*args)
  if pc.get('anchor'):
   import poanchor
   advisor=poanchor.Feedback(live)
   args=advisor.wrap(*args)
  session=None
  if pc.get('inspect'):job.update(deep_inspect=True)
  if pc.get('live'):
   import deepnative
   args,session=deepnative.install(live,old,job,pc,host,args)
  count.clear()
  ret=old(job,*args,**kw)
  if session:ret[0]['por']['decisions']=session.finish(ret[0])
  if pc:
   ret[0]['por']['cHead']=dict(count)
   if pc.get('anchor'):ret[0]['por']['anchors']=advisor.records
   if pc.get('pack'):ret[0]['por']['pack']=dict(bins.stats)
  if guided:
   assert host.offer is None
   ret[0]['por']['additional']=host.records
  if not getattr(call,'checked',False):
   put(path/'processes'/f'{slot}-{os.getpid()}-{time.time_ns()}-live.json',proc_events)
   assert any(Path(x[1]).resolve()==exe for x in proc_events),(proc_events,exe)
   call.checked=True
  return ret
 ww.lab.bridge.run=call
 evidence=path/'processes'/f'{slot}-{os.getpid()}-{time.time_ns()}.json'
 put(evidence,proc_events)
def full(seed,cfg):
 global pc
 pc=cfg
 import prefix8
 w=ww;w.arm='L';w.forced=None;w.planner.begin()
 if cfg.get('identity'):
  import poidentity
  a=poidentity.research(live,seed,cfg)
 else:a=prefix8.run_full(w.engine,live,seed)
 t=a['world']
 assert a['verification']=='FULL' and t['world']==seed and a['verified']
 assert bool(cfg)==('por' in t),(cfg,t.keys())
 if cfg.get('dose',0):
  import poextra
  tick=live.arena.cpu()
  a['proof']['extra']=poextra.certify(live,t,[])
  a['proof']['extra']['cpu']=live.arena.cpu()-tick
  a['cpu']+=a['proof']['extra']['cpu']
 if cfg:
  assert t['por']['mode']==cfg['mode'] and len(t['por']['roots'])==len(t['search_log'])
  if cfg['mode']==2:assert t['por']['counts'][0]==0
 return a
def encode(v):return orjson.dumps(v,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def detach(reason):
 """After the failed collector has EXITED, release that handle only.
    Retain stderr and ticket. The next independent job uses its own seed."""
 bridge=ww.lab.bridge;proc=bridge.proc
 if proc is None or proc.poll() is None or proc.returncode==0:return False
 if 'planned C missing'not in reason and 'left == right'not in reason and 'collect.rs:'not in reason and not any((base/'faults').glob(f'c-{proc.pid}-*.json')):return False
 put(base/'faults'/f'exited-{proc.pid}-{time.time_ns()}.json',dict(pid=proc.pid,rc=proc.returncode,at=now(),why=reason[-1200:]))
 for pipe in [proc.stdin,proc.stdout]:
  if pipe is not None:
   try:pipe.close()
   except OSError:pass
 bridge.proc=None
 return True
