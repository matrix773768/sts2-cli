"""One balanced dispatch per ancestor. Immutable shards. Retain failures in situ."""
from pobase import *
from prior import WIDE
import teacher
import polab as lab,poentry,poread,porows,pocold,multiprocessing as mp, gc
from concurrent.futures import wait,FIRST_COMPLETED
def arm(k):
 if k=='Official':return dict(mode=0)
 if k in ['W','Safe']:return dict(WIDE)
 if '@'in k:
  label,b=k.split('@')
  return dict(arm(label),cap=int(b))
 if k.endswith('L') or k.endswith('P'):
  return dict(arm(k[:-1]),weights=read(Q/'fit'/('extended'if k.endswith('L')else 'p0')/'price.json')['weights'])
 if k.startswith('II'):
  return dict(WIDE,planner=2,expand=56,depth=5,k=int(k[2:]or 12))
 assert k=='I'
 return dict(WIDE,planner=1,expand=56,depth=5)
def ancestor(role,i):
 return registry()[role][i]['seed']
@lru_cache(None)
def registry():return read(Q/'roster.gz')['worlds']
def donor(i,role):
 return ('W','Official')[int(sig([role,'donation',i//2]),16)%2 ^ (i%2)]
def get(tag,i):
 p=Q/'runs'/tag
 return read(p/'rows'/f'{i}.gz')
def source(tag,i,k):
 p=Q/'runs'/tag
 z=next(j for j in get(tag,i)if j['arm']==k)
 assert z['seed']==ancestor(z['role'],i)
 if not z['ok']:return None
 return read(resolve(z['artifact'],p))['entries'][0]
def note(a):
 z=porows.summary(a);w=a['world'];p=w['por'];d=w['search_log']
 z.update(boss2=int(any(r['boss']==2 for r in w['ov_fights']if 'boss' in r) or any(r['room']=='Boss'and r['entry']['act']==2 for r in w['ov_fights'])),
   direct=sum(not t.get('prefix')for m in d for t in m.get('prefixes',[])if 'event'in t),
   deep=sum(bool(t.get('prefix'))for m in d for t in m.get('prefixes',[])if 'event'in t),
   dCost=sum(r[1][6]for r in p['roots'])*1e-9,
   dupl=sum(m['stats']['duplicates']for m in d),tried=sum(m['stats']['root_tried']for m in d),legal=sum(m['legal']for m in d),
   known=sum(m['stats']['known_draws']for m in d),barriers=sum(m['stats']['chance']for m in d))
 if 'light'in p:z.update(teach=len(teacher.extract(a)),cert=p['light'].get('cert',[]))
 if 'light'in p:z.update(light=p['light']['stats'],route=p['light'].get('route',[]))
 return z
def reader(a,cfg,dual):
 return poread.one(a,cfg,a.get('offset',0),dual)
def job(task):
 i,s,role,ks,configs,src,code=task
 base=lab.base
 f=base/'rows'/f'{i}.gz'
 if f.exists():
  rows=read(f)
  for r in rows:
   if 'artifact'in r:resolve(r['artifact'],base)
   assert r['code']==code and r['seed']==s
  return rows
 if paused():return []
 check(1e9)
 dual=bool(src)
 king=donor(i,role)
 a=source(src,i,king)if dual else None
 cases=[None]
 if dual:
  if not a:cases=[]
  else:
   assert a['verified']and a['verification']=='FULL' and a['seed']==s
   cases=[poentry.encounter(a,j)for j in range(len(a['world']['settled']))]
 if ks==['donor']:ks=[king]
 if ks==['mix']:ks=[('Safe','I','II')[i%3]]
 data={k:[]for k in ks};rows=[]
 for k in ks:
  cfg=configs[k]
  assert k=='Official'or cfg['mode']==2
  path=base/'raw'/f'{i}-{k}.gz'
  if path.exists():
   existing=read(path);assert existing['cfg']==cfg and existing['seed']==s and existing['code']==code
   rows.append(existing['row']|{'artifact':bind(path,base)})
   continue
  t0=clock();sub=[];ev=[];proof=Counter()
  for b in cases:
   t=clock()
   try:z=lab.full(s,cfg) if not dual else poentry.battle(b,cfg)
   except RuntimeError:
    reason=traceback.format_exc()
    if not lab.detach(reason):raise
    z=dict(verified=False,error=reason,seed=s,status='native')
   dt=clock()-t
   if not z['verified']:
    assert z['status'] in ('ActionLimit','native')
    r=dict(ok=False,id=b['idx']if b else -1,status=z['status'],work=dt)
   else:
    r=note(z)
    if dual:
     g,=z['world']['settled']
     first=z['world']['audit_root_public']['board']
     r.update(id=b['idx'],act=b['act'],boss=b['boss'],entry=b['entry'],room=b['room'],enc=b['enc'],
       root=sig(z['world']['audit_root_public']),position=b['hash'],turns=len(g['cs']),
       targets=sum(e['hp']>0 for e in first['enemies']),hp=g['hp'],win=int(g['win']))
    r.update(work=dt,ok=True)
   sub.append(r);ev.append(z)
  rec=dict(seed=s,i=i,role=role,arm=k,donor=king if dual else None,code=code,items=sub,
           ok=bool(sub)and all(x['ok']for x in sub),missing=not cases,elapsed=clock()-t0)
  put(path,lab.encode(dict(entries=ev,cfg=cfg,seed=s,code=code,row=rec)),level=2)
  # Second reader uses serialized input only. Recheck again independently in a separate process.
  obj=read(path)
  for z in obj['entries']:
   if z['verified']:proof.update(reader(z,cfg,dual))
  assert (k=='Official'or proof['combat']==0)
  rows.append(rec|dict(artifact=bind(path,base),check=dict(proof),total=clock()-t0))
  del ev,obj
 put(f,rows)
 if i%16==0:gc.collect()
 return rows
def run(tag,build,role,left,n,nw,keys,origin='-',*opt):
 left=int(left);n=int(n);nw=int(nw)
 ids=list(range(left,left+n));arms=keys.split(',')
 assert tag.isalnum()and len(set(arms))==len(arms)and 1<=nw<=10
 assert role in ('train','dev','confirmCombat','confirmWorld')
 src=''if origin=='-'else origin
 if role.startswith('confirm'):
  lock=read(X/'protocol.json')
  assert fh(X/'protocol.json')==read(Q/'locked.json')['sha256']
  assert [tag,build,role,left,n,nw,keys,origin]in lock['schedule']
  assert [x for x in opt if x!='resume']==lock['extras'].get(tag,[])
  assert fh(Q/'roster.gz')==lock['roster']and fh(Q/'identity.json')==lock['identity']
  assert fh(Q/'fit/extended/price.json')==lock['model']
  assert lab.engine(build)==lock['original'if build=='p10'else 'build']
  for f in ['pobase.py','polab.py','pojob.py','series.py','reader2.py','teacher.py','prior.py','schedule.py']:
   assert fh(HERE/f)==lock['script'][f],f
 configs={k:arm(k)for k in (['Official','W']if keys=='donor'else ['Safe','I','II']if keys=='mix'else arms)}
 if role.startswith('confirm'):
  assert all(v==lock['arms'][k]for k,v in configs.items())
 if 'detail'in opt:
  for c in configs.values():c.update(detail2=True,trace=True)
 if 'teacher'in opt or role=='train':
  for c in configs.values():c.update(teacher=True)
 assert (build=='p10')==any(k in configs for k in ['W','Official'])
 path=Q/'runs'/tag;path0=Q/'plans'/f'{tag}.json'
 seeds=[ancestor(role,i)for i in ids]
 j=dict(tag=tag,build=build,role=role,origin=src,arms=configs,workers=nw,code=fh(HERE/'series.py'),seeds=seeds,ids=ids,binary=lab.engine(build),order='cyclic reversed alternating blocks',roster=fh(Q/'roster.gz'))
 code=put(path0,j)
 if not path.exists():lab.prepare(path,build,dict(hash=code))
 assert read(path/'start.json')['desc']['hash']==code and not (path/'done.json').exists()
 tasks=[]
 for i,s in zip(ids,seeds):
  v=len(arms);ks=arms[i%v:]+arms[:i%v]
  if i//v%2:ks.reverse()
  tasks.append((i,s,role,ks,configs,src,code))
 start=clock()
 seen=0;errors=0;size=0;nf=0;spent=0;opened=0;terms=0;teachers=0
 def status():
  return dict(teach=teachers,tag=tag,ok=seen,n=n,bytes=size,errors=errors,fights=nf,roots=opened,terms=terms,work=spent,seconds=round(clock()-start,3),host=health())
 progress('launch',**status())
 with ProcessPoolExecutor(nw,initializer=lab.boot,initargs=(path,mp.Value('i',0)))as pool:
  active=set();stream=iter(tasks)
  while True:
   while len(active)<nw*2 and not paused():
    task=next(stream,None)
    if task is None:break
    active.add(pool.submit(job,task))
   if not active:break
   ready,active=wait(active,return_when=FIRST_COMPLETED)
   for f in ready:
    rs=f.result()
    if not rs:continue
    for r in rs:
     size+=r['artifact']['size'];spent+=r.get('total',0.)
     for it in r['items']:
      if it['ok']:nf+=it['fights'];opened+=it['roots'];terms+=it['choices'];teachers+=it.get('teach',0)
      else:errors+=1
    seen+=1
    if seen%max(1,min(16,n//20))==0:progress('run',**status())
 if seen!=n:
  progress('pause',**status())
  assert paused()
  raise RuntimeError('dispatch paused with complete ancestor shards')
 out=status();out.pop('host')
 put(path/'done.json',out);progress('done',**status());print(now(),out)
