"""Cold replay after panel closure. Select positions by ordinal before reading any results."""
from pobase import *
import deepstrata as strata,deepcase,deepdev as dev,deepnative as nd,deepwork as core,deepplan as planner,deepfixture as fixture
import polab,poentry,pocold,deepread,gc
def same(a,b):
 b=orjson.loads(polab.encode(b)) # JSON wire representation of live tuples and integer object keys
 x,y=pocold.core(a),pocold.core(b)
 assert x==y,pocold.field_diff(x,y)
 def records(z):return fixture.clean(z['world']['por'].get('decisions',[]))
 d,e=records(a),records(b)
 assert d==e,pocold.field_diff(d,e)
 return sig([x,d])
def task(job):
 gc.disable()
 tag,i=job;z=read(Q/'effective.json');p=polab.base;key=p/'rows'/f'{tag}-{i}.json'
 if key.exists():return read(key)
 check(2e9)
 raw=Q/'runs'/tag;rec=read(raw/'index'/f'{i}.gz')
 h=[];arms={}
 if rec['status']=='ok':
  if tag.startswith('supply'):
   donor=rec['donor'];a=core.grab(raw,rec['arms'][donor]['artifact'])
   replay=polab.full(rec['seed'],dev.cfg(donor));h.append(same(a,replay))
   assert core.select(rec['role'],i,replay)==rec['ticket']
  elif tag in ('root','more'):
   r,a,b=strata.globalSupplier(i+(384 if tag=='more' else 0))
   data=core.grab(raw,rec['arms']['matrix']['artifact'])
   after=poentry.battle(b,dict(PARENT,inspect=True))
   h.append(same(data['a'],after))
   x,m=planner.offline(after,rec['k'],b)
   x=orjson.loads(polab.encode(x))
   assert fixture.clean(x)==fixture.clean(data['x']),pocold.field_diff(fixture.clean(data['x']),fixture.clean(x))
   h.append(fixture.digest(x))
  elif tag=='fight':
   r,a,b=deepcase.supplier('fight',i)
   for name in reversed(core.ARMS):
    if rec['arms'][name]['status']!='ok':continue
    x=core.grab(raw,rec['arms'][name]['artifact']);cfg=z['arms'][name]
    after=poentry.battle(b,cfg);deepread.one(after,cfg,len(b['prefix']),True)
    h.append(same(x,after))
  else:
   isrisk=tag=='risk'
   if isrisk:
    o=rec['episode'];r,a,b=deepcase.supplier('fight',o['i'])
    prev=Q/'runs/fight'
    u=read(prev/'index'/f"{o['i']}.gz");at=o['step']
    w=core.grab(prev,u['arms'][o['arm']]['artifact'])['world']
   else:
    r,a,b=strata.globalSupplier(i)
    name,anc,u=strata.readroot(i);prev=Q/'runs'/name;at=u['at']
    w=core.grab(prev,u['arms']['matrix']['artifact'])['a']['world']
   for row in rec['arms'].values():
    if row['k']!=0 or row['status']!='ok':continue
    item=core.grab(raw,row['artifact'])
    after,_=core.trial(b,w['tape'][:at],row['path'],0,at,w['depth']['obs'][at],row['key'])
    h.append(same(item['a'],after))
 v=dict(i=i,tag=tag,hashes=h,arms=arms)
 put(key,v);return v
def run(label='cold',mode='both'):
 z=read(Q/'effective.json');m=len(read(Q/'risk-list.gz'))
 cases=[];n=z['N']
 for tag in strata.order()['sequence']:
  count=read(Q/'runs'/tag/'done.json')['total']
  indices=sorted(set(j for j in [0,1,2,3,7,11,20,41,64,count//4,count//2,count*3//4,count-2,count-1]if 0<=j<count))
  cases.extend([[tag,k]for k in indices])
 put(Q/'cold-plan.json',cases)
 for kind in ('actual','keyed'):
  if mode not in ('both',kind):continue
  todo=[v for v in cases if (v[0]in ('value','risk'))==(kind=='keyed')]
  dest=Q/'cold'/(label+kind)
  if not(dest/'done.json').exists():dev.loop(label+kind,'d1',todo,task,7,kind=='keyed','cold',2e9)
  digest=[read(dest/'rows'/f'{k}-{j}.json')for k,j in todo];assert len(digest)==len(todo)
  put(Q/'cold'/f'{kind}-replay.json',digest)
  print(now(),kind,len(digest),sum(len(t['hashes'])for t in digest))
