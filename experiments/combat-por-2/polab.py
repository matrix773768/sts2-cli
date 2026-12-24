"""Isolated policy host. Formal loading and verification are reused, run ids are research only."""
from pobase import *
from pohost import affinity
import multiprocessing as mp,gc
def engine(build):
 if build=='frozen':return read(U/'build.json')['binary']
 h=read((P1Q if build in ('p10','faultTrace')else Q)/'build'/build/'meta.json')
 f=resolve(h['binary'],A)
 return dict(path=f.relative_to(A).as_posix(),bytes=f.stat().st_size,sha256=fh(f))
def prepare(path,build,desc):
 assert not path.exists()
 b=read(U/'build.json');b['binary']=engine(build)
 put(path/'build.json',b);put(path/'start.json',dict(at=now(),build=build,scope='POR-research',desc=desc))
def boot(path,slots=None,p=6):
 global ww,live,proc_events,pc,base,slot
 if slots is not None:
  with slots.get_lock():slot=slots.value;slots.value+=1
 else:slot=0
 am=affinity(m=255 if slot<p else 65535)
 check(1e9)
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
  count.clear()
  ret=old(job,*args,**kw)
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
def smoke(args):
 j,seed,cfg=args
 t=clock();a=full(seed,cfg);dt=clock()-t
 w=a['world'];por=w.get('por',{})
 f=base/f'{j}.gz';put(f,encode(a),level=1)
 return dict(seed=seed,full=dt,mode=cfg.get('mode'),count=por.get('counts'),cpu=a['cpu']*1e-9,policy=a['policy_ns']*1e-9,
   status=a['status'],fights=len(w['ov_fights']),roots=len(w['search_log']),tape=sig(w['tape']),size=f.stat().st_size,hash=fh(f))
def run(tag,build,modes='012',n='1',workers='1'):
 assert tag.isalnum()
 path=Q/'smoke'/tag;seeds=[x['seed']for x in read(ZD/'roster.gz')['worlds']['trace']][:int(n)]
 args=[(f'{s}-{k}',s,{} if k=='x' else dict(mode=2,variant=2,dose=2,trace=True)if k=='D'else dict(mode=2,variant=2,dose=2,trace=True,pack=True,compare=k=='S')if k in ('P','S')else dict(mode=2,variant=2,trace=True,dose=2,pack=True,identity=True,cap=192 if k=='A' else 96,anchor=2 if k=='A'else 0) if k in ('A','Z')else dict(mode=int(k),trace=True))for s in seeds for k in modes]
 prepare(path,build,args)
 progress('smoke',tag=tag,jobs=len(args))
 ix=mp.Value('i',0);rows=[]
 with ProcessPoolExecutor(int(workers),initializer=boot,initargs=(path,ix))as pool:
  for r in pool.map(smoke,args):print(r,flush=True);rows.append(r)
 put(path/'done.json',rows)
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
