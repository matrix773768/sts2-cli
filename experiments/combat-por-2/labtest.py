"""Falsification tests. Alter the private search input only. No private fixture in execution."""
from pobase import *
import series,polab,pocold,poread,poentry
def compare(a,detail=True):
 sem=pocold.core(a)
 if sem['research']:
  sem['research']=dict(sem['research'],config={})
 m=a['world']['por'].get('light',{})
 if detail:sem.update(audit=m.get('audit'),routes=m.get('routes'),labels=m.get('labels'))
 return sem
def reject(x,y):
 if x!=y:raise AssertionError(pocold.field_diff(x,y))
def one(v):
 which,k,i=v
 a=series.source('D0',i,series.donor(i,'dev'))
 seed=a['seed']
 b=poentry.encounter(a,0)
 cfg=series.arm(k)
 if which=='full':b=None
 old=None;out=[]
 path=polab.base
 opts=[{},dict(alternate=True),dict(reduce=True)]
 if which=='wide':opts=[{},dict(alternate=True)]
 for j,mode in enumerate(opts):
  c=dict(cfg,trace=True,inspect=True,detail2=True,**mode)
  t=clock()
  w=poentry.battle(b,c)if b else polab.full(seed,c)
  buf=polab.encode(w);a=orjson.loads(buf)
  fq=path/f'{k}-{i}-{j}.gz'
  put(fq,buf)
  chk=poread.one(a,c,a.get('offset',0),bool(b))
  assert not chk['combat']
  x=compare(a);p=a['world']['por']
  metrics=p['light']['stats']
  assert metrics[15]==0,metrics
  dig=sha(polab.encode(x))
  if j==0:
   old=x
   test=dict(x,search='contaminated')
   try:reject(x,test)
   except AssertionError:pass
   else:raise AssertionError('negative control')
  else:reject(old,x)
  nnode=nfirst=0
  for r in p['light']['audit']:
   if r[0] not in (1,3):continue
   stage,prev,diag,order=r
   nnode+=1;nfirst+=stage==1
   assert sorted(v[0]for v in diag)==sorted(set(order))
   assert len(order)==len(set(order))
   for item in diag:
    idx,rank,key,q,line,f,n=item
    if q==-2147483648:assert order[rank]==idx and not line
    elif line:
     assert key==line[0] and len(set(s[0] for s in line))==len(line)
     assert len(line)<=c.get('depth',5)
  out.append(dict(file=bind(fq,path),arm=k,i=i,cfg=c,roots=chk['roots'],stats=metrics,cert=p['light'].get('cert',[]),nodes=nnode,
      first=nfirst,digest=dig,seconds=clock()-t,open=sum(t['stats']['steps']for t in a['world']['search_log'])))
 return out
def run(tag,build,which,ns,keys):
 path=Q/'test'/tag
 tasks=[(which,k,i)for k in keys.split(',')for i in range(int(ns))]
 polab.prepare(path,build,tasks)
 import multiprocessing as mp
 with ProcessPoolExecutor(min(len(tasks),6),initializer=polab.boot,initargs=(path,mp.Value('i',0)))as pool:
  vals=list(pool.map(one,tasks))
 put(path/'done.json',vals)
 print(now(),sum(v[0]['roots']for v in vals),[sum(v[0]['stats'][j]for v in vals)for j in range(24)])
