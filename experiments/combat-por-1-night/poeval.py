"""Paired encounter trials, all reached predeclared entries. One record per original seed."""
from pobase import *
import porun,polab as lab,poentry
from porows import summary
import gc
def source(tag,arm,seed):
 path=porun.root(tag)
 row=read(path/'rows'/arm/f'{seed}.json')
 if not row['ok']:return None
 d=read(resolve(row['artifact'],path))
 assert d['arm']==arm and d['research']==tag and d['payload']['world']['world']==seed
 return d['payload']
def battle_row(x,b):
 w=x['world'];f,=w['settled'];p=w['por'];u=summary(x)
 u.update(id=b['idx'],encounter=b['enc'],floor=b['floor'],act=b['act'],room=b['room'],entry=b['entry'],hp=f['hp'],win=int(f['win']),net=f['entry']-f['hp'],
    root=sig(w['audit_root_public']),position=b['hash'],turns=len(f['cs']),first=w['tape'][0],invalid=x['result']['invalid'],nontrivial=sum(l['legal']>1 for l in w['search_log']))
 return u
def work(job):
 tag,i,s,order,trace,arms,code=job;path=lab.base
 spec=read(Q/'plans'/f'{tag}.json');key=path/'rows'/f'{s}.gz'
 if key.exists():
  rows=read(key)
  for r in rows:
   if 'artifact'in r:resolve(r['artifact'],path)
   else:assert r['reason']=='missing donor'
  return rows
 if paused():return []
 check(1e9,420)
 t=clock();a=source(spec['origin'],spec.get('parent','L'),s)
 if not a:
  lost=[dict(id=i,seed=s,arm=k,ok=False,code=code,cfg=dict(arms[k],trace=trace),duels=[],reason='missing donor')for k in order]
  put(key,lost);return lost
 w=a['world']
 donor=spec.get('parent','L')
 sourceSpec=read(Q/'plans'/(spec['origin']+'.json'))
 assert a['verified'] and a['verification']=='FULL'and w['por']['mode']==sourceSpec['arms'][donor]['mode']
 if donor in arms:assert arms[donor]==sourceSpec['arms'][donor]
 cases=[poentry.encounter(a,j)for j in range(len(w['settled']))]
 if spec.get('sample')=='strata':
  by={}
  for c in cases:
   r=c['room']if c['room'] in ('Boss','Elite')else 'other'
   by.setdefault((c['act'],r),[]).append(c)
  cases=[min(v,key=lambda e:sig(['strata-por',e['hash']]))for v in by.values()]
 elif spec.get('sample')=='hard':cases=[c for c in cases if c['room']in ('Boss','Elite')]
 packs={k:[]for k in order};details={k:[]for k in order};timing={k:0. for k in order}
 for b in cases:
  if paused():return []
  if left()<500:return []
  check(1e9,420)
  ref=None
  for k in sorted(order,key=lambda k:sig(['POR-duel',tag,s,b['idx'],k])):
   c=dict(arms[k],trace=trace)
   start=clock()
   try:x=poentry.battle(b,c)
   except BaseException:
    p=lab.ww.lab.bridge.work/'stderr'
    msg=traceback.format_exc()
    put(path/'faults'/f'{s}-{b["idx"]}-{k}-{time.time_ns()}.json',dict(message=msg,step=b['idx'],seed=s,arm=k,native=p.read_bytes()[-13000:].decode('utf8','replace')if p.exists()else ''))
    if not lab.detach(msg):raise
    x=dict(seed=s,verified=False,status='NativeFailure',verification='unresolved',reason=msg[-1000:])
   timing[k]+=clock()-start
   if x['verified']:
    if k==donor:poentry.parity(a,b['idx'],x)
    r=battle_row(x,b);r['ok']=True
    if ref is None:ref=r['root']
    assert ref==r['root']
   else:r=dict(ok=False,seed=s,id=b['idx'],status=x['status'])
   details[k].append(r)
   packs[k].append(x)
  gc.collect(0)
 rows=[]
 for k in order:
  c=dict(arms[k],trace=trace);z=details[k]
  stats=dict(id=i,arm=k,ok=all(r['ok']for r in z),seed=s,code=code,cfg=c,slot=lab.slot,duels=z,full=timing[k],begin=t,cases=[b['idx']for b in cases])
  p=path/'raw'/k/f'{s}.gz'
  if p.exists():
   old=read(p)
   assert old['arm']==k and old['research']==tag and old['code']==code and old['config']==c
   from porows import semantic
   for u,v in zip(old['duels'],packs[k],strict=True):assert semantic(u)==semantic(v)
   stats=old['timing']
  else:
   pack=dict(research=tag,arm=k,code=code,config=c,timing=stats,duels=packs[k])
   put(p,lab.encode(pack),level=1)
  rows.append(dict(stats,artifact=bind(p,path),done=clock()))
 put(key,rows)
 return rows
def run(tag,*args):
 spec=read(Q/'plans'/f'{tag}.json')
 assert spec['identity']==fh(Q/'identity.json')and spec['allocation']==fh(Q/'allocation.json')
 check(spec.get('disk',3e9))
 path=porun.root(tag);ordinals=list(range(len(spec['seeds'])))
 assert not (path/'done.json').exists()
 if path.exists():
  assert args==('resume',)and read(path/'start.json')['desc']==spec
  assert lab.engine(spec['build'])==read(path/'build.json')['binary']
 else:lab.prepare(path,spec['build'],spec)
 t=clock()
 stats=porun.batch(spec,path,ordinals,lab.boot,work)
 porun.finish(path,spec,stats,t,ordinals)
