"""Mask tests, publication parity, real known tops, conditional independence and truncation."""
from pobase import *
import deepdev as d,deepplan as p,deepnative as n,deepjudge as j,deepcert as cert,deepread as dr
import poentry,polab,pocold,gc
def clean(x):
 if isinstance(x,list):return [clean(z)for z in x]
 if isinstance(x,dict):return {k:clean(v)for k,v in x.items()if k not in ('seconds','elapsed','leaf_s','generation_ns','prefix','host_s','wall')}
 return x
def digest(x):return sig(clean(x))
def fixture():
 def nonleak(table):
  seen={}
  for key,a in table:assert seen.setdefault(key,a)==a
  return sum(k==a for k,(_,a)in enumerate(table))/2
 assert nonleak([('same',0),('same',0)])==.5 and nonleak([('A',0),('B',1)])==1
 try:nonleak([('same',0),('same',1)])
 except AssertionError:pass
 else:raise AssertionError('clairvoyant')
 b=dict(parent=0,wins=[0],order=[0,1],must=[0],base=None,mode='ref',hard=False,
    pool=[dict(id=0,kind='menu',path=[0],prior=4,win=4,ix=0),dict(id=1,kind='menu',path=[1],prior=8,ix=1,win=None)])
 c=lambda f:j.run(b,[],[0,1],[0],f,'Race',1,4)['j']
 assert c(lambda a,k,d:4 if a==0 else (0 if k==2 else 9))==1
 assert c(lambda a,k,d:4)==0
 def broken(a,k,d):
  if k==3 and a:raise p.Unfinished('limit')
  return 5+a
 try:c(broken)
 except p.Unfinished:pass
 else:raise AssertionError('partial estimate')
 assert j.decide(b,{0:4},[])[0]==0
 seq=[['top','cost',1],['alive',3]];pool=[dict(path=[1,0],id=7)]
 assert p.rebind([('x',seq,[1,0])],'x',seq,pool)==(7,'bound')
 assert p.rebind([('x',seq,[1,0])],'x',[['top','cost',2],seq[1]],pool)[0]is None
 assert p.rebind([('x',seq,[1,0])],'x',seq,[])[0]is None
 assert p.rebind([('x',seq,[1,0])],'y',seq,pool)[0]is None
 # Probability sanity for an enumerated public example, not assigned to native histories.
 rng=random.Random(1749);fn=lambda x:int(x[0]=='a')
 samples=[];shared=[];other=[]
 for k in range(4096):
  x=rng.sample('abc',3);y=rng.sample('abc',3);samples.append(fn(x))
  shared.append(fn(x)-2*fn(x));other.append(fn(x)-2*fn(y))
 import statistics
 assert abs(sum(samples)/len(samples)-1/3)<.035
 return dict(pre=.5,post=1,negative='rejected',mass=1,exact=1/3,mean=statistics.mean(samples),
     varShared=statistics.variance(shared),varIndependent=statistics.variance(other),K=len(samples),risk=True,rebind=True)
def parity():
 gc.disable();out=[]
 def normalize(p):
  v=d.unpack(p);x=pocold.core(v);x.pop('research',None)
  for t in x['search']:t.pop('elapsed3',None)
  return x
 for i in range(2):
  row=[]
  for tag,name in [('old3n','Off'),('old3n','P3'),('n0','P')]:
   x=normalize(Q/'dev'/tag/'traces'/f'{i}-{name}.br')
   if row:assert first==x,pocold.field_diff(first,x)
   else:first=x
   row.append(sig(x));del x
  out.append(row)
 return out
def check(args):
 gc.disable()
 i,j,step=args;b=poentry.encounter(d.donor(i),j)
 path=polab.base
 z=[]
 for alt in [False,True]:
  cfg=dict(PARENT,inspect=True,alternate=alt)
  a=poentry.battle(b,cfg);dr.one(a,cfg,len(b['prefix']),True)
  z.append(a)
 u,v=map(pocold.core,z);assert u==v,pocold.field_diff(u,v)
 a=z[0];w=a['world'];tape=w['tape'][:step];obs=w['depth']['obs'][step]
 x=next(k for k,t in enumerate(w['search_log'])if t['step']==step)
 action=n.path(w['search_log'][x],w)
 out=[]
 for alt,key in [(False,38551),(True,38551),(False,78830)]:
  num=n.coord('probe',i,j,step)
  q=n.one_cell(b,tape,action,key,num,2,32,alt);q['shift']=len(b['prefix'])
  proof,ends=n.check_cell(q,tape+action,step,num,obs,2)
  out.append(dict(root=sig(q['depth']['root']),receipt=digest(proof),events=len(ends),key=key,raw=alt,
       first=action,states=[sig(r)for r in q['depth']['obs']]))
  if i in [44,52,60]:
   assert len(obs[0]['top'])==1
   if len(q['depth']['obs'])>1:
    hand=q['depth']['obs'][1][0]['hand'];out[-1]['pinned']=[obs[0]['top'][0]['kind'],[c['kind']for c in hand]]
 assert len({e['root']for e in out})==1 and out[0]['receipt']==out[1]['receipt']
 d.compact(path/'traces'/f'{i}-{j}-{step}.br',dict(a=a,out=out))
 return dict(i=i,j=j,step=step,cold=sig(u),obs=p.recipe(w['search_log'][x],obs),cells=out)
def masks(i):
 gc.disable()
 t=Q/'dev/pool';index=read(t/'index'/f'{i}.gz')
 y=d.unpack(resolve(index['arms']['root']['artifact'],t))
 x=y['x'];k=y['k'];a=y['a'];b=poentry.encounter(d.donor(i),index['j']);n.primed()
 book=x['book'];opts=a['world']['search_log'][k]['options'];out=[]
 table={(r['j'],r['h']):r['score']for r in x['rows']}
 if x['stop']:return dict(i=i,error=x['stop'])
 for label in ('Race','Top','Small','Sync'):
  if label not in x['rankings']:continue
  r=x['rankings'][label];paid=r['paid'];visible={tuple(key):table[tuple(key)]for key in paid};audit=[]
  def score(jj,h,depth):
   assert paid[len(audit)]==[jj,h];audit.append([jj,h])
   return visible[jj,h][depth-1]
  y1=j.run(book,opts,r['order'],r['must'],score,r['mode'],r['k0'],r['k'])
  assert y1==r
  out.append([label,len(visible),sig(audit)])
 # Native no-reuse purchase path for the first exact condition and alternate hidden order.
 for entry in x['rows']:
  if entry['status']=='Certified':continue
  jj,h=entry['j'],entry['h']
  w=a['world'];at=x['step'];m=p.Matrix(b,w['tape'][:at],w['depth']['obs'][:at+1],opts,book,alternate=True)
  fresh=m.cell(jj,h)
  assert clean(fresh)==clean(entry),pocold.field_diff(clean(fresh),clean(entry))
  break
 return dict(i=i,masks=out,native=True)
def run(tag,build):
 import multiprocessing as mp
 path=Q/'fixtures'/tag
 rows=[[44,11,11],[52,9,6],[60,12,22],[1,10,25],[0,4,0],[1,10,0]]
 polab.prepare(path,build,rows)
 f=fixture()
 with ProcessPoolExecutor(4,initializer=n.startup,initargs=(path,mp.Value('i',0)))as pool:
  q=list(pool.map(check,rows))
  put(path/'observations.json',q)
  r=list(pool.map(masks,range(32)))
  put(path/'masks.json',r)
 y=parity()
 put(path/'done.json',dict(parity=y,synthetic=f,probes=len(q),masked=len(r)))
 print(now(),len(q),len(r))
