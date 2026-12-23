"""Order-preserving, bounded PERF-only driver with an independent issue chain."""
from pfbase import *
from pfhost import topology
from pfworker import attach,Pools,ROLE
from collections import deque

def code():
 return {p:fh(HERE/p)for p in ['pfbase.py','pfhost.py','pfworker.py','pfrun.py','pfjob.py']}
def lock_arm(tag,panel,params,**kw):
 return newplan(tag,panel,params,code=code(),**kw)
def batch(a):
 return [a[i:i+128]for i in range(0,len(a),128)]
def chain_check(p,x):assert read(p)==x,p
class Chain:
 def __init__(self,tag):
  root=run_path(tag);self.box=root;self.tag=tag
  a=self.a=read(root/'start.json');self.cfg=check_cfg(a['config'])
  assert a['tag']==tag and a['keys']==plans()[a['panel']]and sig(a['keys'])==a['sequence']and a['digest']==sig(self.cfg)
  assert a['code']==code() and a['identity']==fh(Q/'identity.json')and fh(U/'build.json')==fh(root/'build.json')
  assert len(set(a['keys']))==len(a['keys'])and not(root/'done.json').exists()
  self.col,self.bl,_,_=attach(root)
  self.first=self.head=self.previous=fh(root/'start.json')
  self.chunks=batch(a['keys']);self.blocks=[];self.open={};self.worlds=[];self.skipped=[];self.issued=0
  for i,p in enumerate(sorted((root/'issue').glob('*.json'))):
   assert self.admit(i,True)==p
   f=root/'blocks'/f'{i:03d}.gz'
   if f.exists():
    assert len(self.blocks)==i
    self.commit(i,f)
  assert len(self.blocks)==len(list((root/'blocks').glob('*.gz'))) and len(self.open)<=self.cfg['buffer']
  if self.blocks:
   for d in load(self.blocks[-1],root)['records']:
    self.bl.verify_files(d)
    if d['part']:resolve(d['evidence'],root)
 def admit(self,i,old=False):
  assert i==self.issued
  keys=self.chunks[i]
  p=self.box/'issue'/f'{i:03d}.json'
  v=dict(root=self.first,prior=self.previous,index=i,offset=128*i,seeds=keys)
  t=clock()
  if not old:
   assert not p.exists()
   assert all(not self.col.rawpath(ROLE,s).exists()and not self.col.ticket(ROLE,s).exists()and not(self.box/'receipts'/f'{s}.gz').exists() for s in keys)
   put(p,dict(**v,t=t))
  else:t=read(p)['t']
  chain_check(p,dict(**v,t=t))
  self.open[i]=dict(index=i,ids=keys,issue=fh(p),start=t,old=old)
  self.previous=fh(p);self.issued+=1
  return p
 def commit(self,i,p):
  x=read(p);b=self.open[i]
  assert x['root']==self.first and x['parent']==self.head and x['issue']==b['issue']and x['index']==i==len(self.blocks)
  assert b['ids']==[d['seed']for d in x['records']]
  for j,d in enumerate(x['records']):
   assert d['ok']==(d['status']in ('Death','Boss2Clear'))
   if d['ok']:self.worlds.append([i,j])
   else:self.skipped.append([i,j,d['seed'],d['status']])
  block=bind(p,self.box);self.blocks.append(block);self.head=block['hash']
  snap=self.box/'snapshots'/f'{i:03d}.gz'
  view=dict(schema='OD1-index/v1',identity=self.first,roles=[ROLE],blocks=self.blocks,worlds=self.worlds,name='engineering-'+self.tag)
  if not snap.exists():put(snap,view)
  chain_check(snap,view)
  assert load(read(snap)['blocks'][-1],self.box)==x
  del self.open[i]
 def publish(self,i,values,times):
  b=self.open[i];t=clock()
  rows=[]
  for s in b['ids']:
   d=self.bl.record(ROLE,dict(seed=s),**values[s])
   self.bl.verify_files(d)
   if d['part']:d['evidence']=bind(self.box/'receipts'/f'{s}.gz',self.box)
   d['time']=times[s];rows.append(d)
  verify()
  assert self.a['code']==code()and fh(U/'build.json')==fh(self.box/'build.json')
  assert fh(self.box/'issue'/f'{i:03d}.json')==b['issue']
  item=dict(root=self.first,parent=self.head,index=i,issue=b['issue'],records=rows,health=health(),start=b['start'],verify=clock()-t)
  p=self.box/'blocks'/f'{i:03d}.gz'
  put(p,item);self.commit(i,p);end=clock()
  info=dict(tag=self.tag,i=i,from_issue=b['start'],publish=t,readback=end,ok=sum(d['ok']for d in rows),size=sum(d['ref'][4]+(d.get('evidence')or{}).get('size',0)+sum(v['size']for v in (d['part']or{}).get('files',{}).values())for d in rows),hash=self.head)
  put(self.box/'delivered'/f'{i:03d}.json',info)
  put(Q/'progress.json',dict(**info,n=len(self.worlds),at=now()),replace=True)
  print(now(),self.tag,i,len(self.worlds),round(end-b['start'],3),'publish',round(end-t,3),flush=True)
def play(c,pool,stop,mode):
 top=c.cfg['r'];values={};times={};queue=deque();loaded=set()
 fault=False;last=0;pause_at=c.a.get('pause_at')if mode=='start'else None
 def pulse():
  nonlocal last
  put(Q/'pulse.json',dict(tag=c.tag,at=now(),epoch=pool.epoch,blocks=len(c.blocks),open=list(c.open),issued=c.issued,counts={k:sum(k in v for v in values.values())for k in 'rqvz'},pending=Counter(k for k,s in pool.pending.values()),ram=health()['ram'],fault=fault),replace=True)
  last=clock()
 while True:
  if not healthy(health(),reserve=2*128*4_000_000)and not paused():pause('guard')
  if not fault and not paused():
   # A second block may only enter when a generation slot would otherwise idle.
   if not queue and c.issued<stop and len(c.open)<c.cfg['buffer']and all(i in loaded for i in c.open):
    c.admit(c.issued)
   for i,b in c.open.items():
    if i not in loaded:
     for s in b['ids']:
      values[s]={};times[s]={};queue.append(s)
     loaded.add(i)
   available=top-sum(k=='r'for k,s in pool.pending.values())
   for _ in range(min(available,len(queue))):
    s=queue.popleft();pool.submit('r',s,values[s])
  if not pool.pending:break
  for k,s,x,t in pool.done():
   d=values[s];times[s][k]=t
   if k=='r'and x is None:
    fault=True;continue
   d[k]=x
   if k=='r':
    if x[2].endswith('.json')and not t.get('restored'):fault=True
    for g in 'qv':pool.submit(g,s,d)
   if k=='v':pool.submit('z',s,d)
  if pause_at and sum('r'in d for d in values.values())>=pause_at and not paused():pause('injected safe dock')
  while not fault and c.open:
   i=min(c.open);ids=c.open[i]['ids']
   if not all(len(values.get(s,{}))==4 for s in ids):break
   c.publish(i,values,times)
   for s in ids:del values[s];del times[s]
  if clock()-last>=8:pulse()
 pulse()
 return fault
def run(tag,mode='start'):
 assert mode in ('start','resume')
 t=clock();z=safe();topology();base=run_path(tag)
 assert (mode=='resume')==(base/'launch.json').exists()
 if mode=='start':put(base/'launch.json',dict(at=now(),t=t,state=z))
 verify()
 c=Chain(tag)
 assert not paused()
 faults=0;times=[]
 while len(c.blocks)<len(c.chunks)and not paused():
  i=len(c.blocks);end=min(i+c.cfg['cycle'],len(c.chunks));ep=str(time.time_ns())
  beg=clock()
  with Pools(base,c.cfg,ep) as pool:
   failed=play(c,pool,end,mode)
  tail=clock()
  times.append(dict(epoch=ep,first=i,stop=len(c.blocks),begin=beg,drain=tail,failed=failed))
  put(base/'epochs'/(ep+'.json'),times[-1])
  if failed:
   faults+=1;assert faults<=3
   event('fault',tag=tag,epoch=ep)
  if not failed and not paused():assert len(c.blocks)==end
 if paused():
  put(base/'pause'/f'{time.time_ns()}.json',dict(head=c.head,n=len(c.blocks),open=list(c.open),at=now(),epochs=times))
  print(now(),'paused',tag);return
 assert len(c.worlds)+len(c.skipped)==len(c.a['keys'])and not c.open
 last=clock()
 verify()
 for b in c.blocks:resolve(b,base)
 put(base/'done.json',dict(qualified=len(c.worlds),unresolved=c.skipped,head=c.head,issued=len(c.a['keys']),finish=last,verify=clock(),at=now(),resources=health()))
 print(now(),tag,'delivered',len(c.worlds),round(last-t,3),flush=True)
if __name__=='__main__':
 assert sys.argv[1]=='lock'
 with writer():
  verify()
  for spec in sys.argv[2:]:
   tag,panel,opts=spec.split(':')
   print('locked',tag,panel,lock_arm(tag,panel,cfg(**dict((k,int(v)if k!='profile'else v)for p in opts.split(',')if p for k,v in [p.split('=')])))['config'])
