"""Parent forensic runs. Original modes only. Never part of the five-arm comparison."""
from pobase import *
import polab,poentry,pocold,poread
WIDE=dict(cap=192,challenge=2,dose=2,guard=True,identity=True,mode=2,pack=True,trace=False,variant=6)
def donor(s):
 p=P1Q/'runs/Donor1'
 z=read(p/'rows/L'/f'{s}.json')
 return read(resolve(z['artifact'],p))['payload']
def one(job):
 s=job['s'];arm=job['k'];cfg=dict(job['cfg'],watch=True)
 raw=P1Q/'runs'/job['tag']
 assert read(raw/'build.json')['binary']==polab.engine('p10')
 try:
  if job['ix']is None:polab.full(s,cfg)
  else:
   z=donor(s);q=poentry.encounter(z,job['ix'])
   poentry.battle(q,cfg)
 except RuntimeError:
  err=traceback.format_exc()
  assert polab.detach(err)
 else:raise AssertionError('failure did not reproduce')
 root=polab.base;f,=(root/'faults').glob(f'c-*-{s}-*.json')
 x=read(f)
 earlier=list((raw/'faults').glob(f'c-*-{s}-*.json'))
 if earlier:
  o=read(earlier[0])
  for k in ('tape','step','entry','actual','wanted','reached','ended','before'):assert o[k]==x[k]
 else:assert x['wanted']['terminal']and not x['ended']
 old=next(u for u in read(P1D/'incidents.json') if u['seed']==s)
 yy=read(resolve(old['new'],P1Q/'incidents'))
 for item in [x,yy]:del item['last']['generation_ns']
 assert yy==x,pocold.field_diff(x,yy)
 y=x['snapshots'];assert y[-1][0]+1==x['step']
 evidence=[]
 for step,b,i,u,queue,goal in y[-10:]:
  evidence.append(dict(step=step,turn=b['round'],action=u['action'],card=u['card'],hand=[a['kind']for a in b['hand']],
         top=[a['kind']for a in b['top']],queue=queue,
         hive=max([v for e in b['enemies']for k,v in e['powers']if k=='PersonalHive']+[0])))
 a=x['wanted'];b=x['reached']
 return dict(seed=s,tag=job['tag'],arm=arm,idx=job['ix'],enc=x['room'],steps=x['step'],expected_terminal=bool(a['terminal']),
    unchanged=bool(earlier),old=bind(earlier[0],raw)if earlier else None,new=bind(f,root),
    diff=sorted(k for k,v in a.items()if b.get(k)!=v)if b else ['no settlement'if a['terminal']else 'no C'],
    latest=evidence)

def cold(r):
 path=P1Q/'runs/Natural0Wide'
 seed=r['seed']
 assert dict(r['cfg'],trace=False)==WIDE
 a=polab.full(seed,r['cfg'])
 buf=polab.encode(a);a=orjson.loads(buf)
 put(polab.base/f'{seed}.gz',buf)
 check=poread.one(a,r['cfg'],0,False)
 old=read(resolve(r['artifact'],path))['payload']
 x,y=pocold.core(old),pocold.core(a)
 assert x==y,pocold.field_diff(x,y)
 return [seed,sig(x),check['roots'],a['world']['por']['counts'][0]]
def run(tag):
 jobs=read(P1Q/'incidents/start.json')['desc']
 samples=read(P1Q/'runs/Natural0Wide/data.gz')[:3]
 for label,build,fun,items in [('cold','p10',cold,samples),('fault','faultTrace',one,jobs)]:
  if tag!='a'and label=='cold':
   assert len(read(Q/'prior/a/cold/done.json'))==3
   continue
  path=Q/'prior'/tag/label
  polab.prepare(path,build,items)
  with ProcessPoolExecutor(1,initializer=polab.boot,initargs=(path,))as pool:
   facts=list(pool.map(fun,items))
  put(path/'done.json',facts)
  print(label,len(facts),sig(facts),now())
