"""Bounded FULL runs. Blocks are ordered, seed tickets include every arm and unresolved attempt."""
from pobase import *
import polab as lab
from porows import summary,aggregate
from concurrent.futures import wait,FIRST_COMPLETED
import multiprocessing as mp,gc
def register(tag,build,role,start,n,models,workers=8,trace=0,**kw):
 assert tag.isalnum() and not (Q/'runs'/tag).exists()
 assert role in ('dev','qual','confirmCombat','confirmWorld','repeat')
 assert fh(X/'roster.gz')==read(Q/'allocation.json')['digest']
 if role not in ('dev','qual'):
  f=read(Q/'freeze'/f'{tag}.json')
  assert f['build']==build and f['role']==role and f['models']==models and f['n']==n and f['start']==start
 a=[x['seed']for x in read(X/'roster.gz')['worlds'][role][start:start+n]]
 assert len(a)==len(set(a))==n and not paused() and 1<=workers<=10
 order=[sorted(models,key=lambda k:sig(['POR1',s,k,tag]))for s in a]
 spec=dict(tag=tag,role=role,start=start,seeds=a,arms=models,order=order,workers=workers,trace=trace,
   build=build,at=now(),identity=fh(Q/'identity.json'),allocation=fh(Q/'allocation.json'),**kw)
 put(Q/'plans'/f'{tag}.json',spec)
 return spec
def root(tag):return Q/'runs'/tag
def store(path,tag,task,arm,a,stats):
 p=path/'raw'/arm/(str(task)+'.gz')
 assert 'por'in a['world']
 t=clock()
 evidence=dict(research=tag,arm=arm,code=stats['code'],config=stats['cfg'],payload=a)
 put(p,lab.encode(evidence),level=1)
 return dict(stats,artifact=bind(p,path),store=clock()-t)
def work(job):
 tag,i,seed,order,trace,arms,code=job
 start=clock();path=lab.base;z=[]
 if paused():return []
 for k in order:
  c=dict(arms[k],trace=trace)
  ticket=path/'rows'/k/(str(seed)+'.json')
  if (path/'unissued.json').is_file():
   skip=read(path/'unissued.json')['tickets']
   key=ticket.relative_to(path).as_posix()
   if key in skip:
    assert fh(ticket)==skip[key] and not read(ticket)['ok']
    ticket=path/'redispatch'/key
  if ticket.exists():
   r=read(ticket)
   assert r['code']==code and r['cfg']==c and r['seed']==seed
   if r['ok']:resolve(r['artifact'],path)
   z.append(r);continue
  if paused():return z
  check(1e9,420)
  tick=clock()
  try:
   a=lab.full(seed,c);cost=clock()-tick
  except Exception:
   p=lab.ww.lab.bridge.work/'stderr'
   err=p.read_bytes()[-22000:]if p.exists()else b''
   info=dict(id=i,arm=k,seed=seed,reason=traceback.format_exc(),stderr=err.decode('utf8','replace'),when=now(),code=code,cfg=c,ok=False)
   put(ticket,info);z.append(info)
   if lab.detach(info['reason']):continue
   raise
  st=summary(a)
  assert st['seed']==seed
  r=store(path,tag,seed,k,a,dict(id=i,arm=k,ok=True,code=code,cfg=c,full=cost,begin=tick,slot=lab.slot,**st))
  del a;gc.collect(0)
  r['done']=clock();put(ticket,r);z.append(r)
 return z
def batch(spec,path,ordinals,boot,worker):
 n=spec['workers'];slots=mp.Value('i',0);queue=iter(ordinals);pending={};stats={};start=clock()
 tag=spec['tag'];roles=spec['arms'];code=read(path/'build.json')['binary']['sha256'];errors=0
 with ProcessPoolExecutor(n,initializer=boot,initargs=(path,slots,min(6,n)))as pool:
  more=True;nextpulse=0
  while more or pending:
   if paused()or left()<spec.get('reserve',1100):more=False
   while more and len(pending)<n+min(3,n):
    i=next(queue,None)
    if i is None:more=False;break
    s=spec['seeds'][i]
    pending[pool.submit(worker,(tag,i,s,spec['order'][i],i<spec['trace'],roles,code))]=i
   if not pending:break
   done,_=wait(pending,timeout=4,return_when=FIRST_COMPLETED)
   for f in done:
    i=pending.pop(f);rows=f.result()
    stats[i]=rows;errors+=sum(not r['ok']for r in rows)
    if len(rows)!=len(roles):more=False
    if errors>max(3,len(stats)*.025):more=False
   if clock()>=nextpulse or not pending:
    progress('native FULL',tag=tag,total=len(ordinals),complete=len(stats),live=len(pending),errors=errors,wall=round(clock()-start,2),safety=health())
    nextpulse=clock()+8
 return stats
def run(tag,*args):
 spec=read(Q/'plans'/f'{tag}.json')
 assert spec['identity']==fh(Q/'identity.json')and spec['allocation']==fh(Q/'allocation.json')
 check(spec.get('disk',3e9))
 path=root(tag);ordinals=list(range(len(spec['seeds'])))
 assert not (path/'done.json').exists()
 if path.exists():
  assert args==('resume',)and read(path/'start.json')['desc']==spec
  assert lab.engine(spec['build'])==read(path/'build.json')['binary']
 else:lab.prepare(path,spec['build'],spec)
 t=clock()
 stats=batch(spec,path,ordinals,lab.boot,work)
 finish(path,spec,stats,t,ordinals)
def finish(path,spec,stats,t,ordinals):
 duration=clock()-t
 keys=sorted(spec['arms'])
 reached={i for i,r in stats.items()if len(r)==len(keys)}
 ok=len(reached)==len(ordinals)
 rows=[r for i in sorted(stats)for r in stats[i]]
 h=put(path/('data.gz'if ok else f'partial-{time.time_ns()}.gz'),rows)
 info=dict(tag=spec['tag'],fullRoster=ok,seconds=duration,tickets=len(rows),hash=h,failures=sum(not r['ok']for r in rows),complete=len(reached),at=now())
 print(info)
 if ok:
  put(path/'done.json',info)
  progress('complete',**info)
 else:
  progress('incomplete',**info)
  raise RuntimeError(('stopped',info))
