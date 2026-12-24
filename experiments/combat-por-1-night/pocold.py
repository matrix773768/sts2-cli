"""Reverse registry replay in fresh processes. Compare native, C, quotes and proofs.
Only work timers and explicitly diagnostic telemetry are allowed to differ.
"""
from pobase import *
import polab as lab,poentry,poread,multiprocessing as mp
from porows import semantic,slim
def core(x):
 a=dict(x);a.setdefault('model_requests',None);a.setdefault('inputs',None)
 sem=semantic(a)
 p=a['world'].get('por',{})
 proof=sem['proof']
 if 'extra'in proof:proof['extra']=slim(proof['extra'],['cpu','seconds'])
 sem.update(research=a.get('research_policy'),network=a.get('network'),variant=a.get('variant'),
    offset=a.get('offset'),verified=a['verified'],verification=a['verification'])
 if p:
  extra=[]
  for e in p.get('additional',[]):
   data=slim(e,['price_sec'])
   data['samples']=[[slim(t,['native_profile'])for t in rows]for rows in data['samples']]
   extra.append(data)
  sem.update(paid=[v[:2]for v in p['paid']],total=p['counts'],quote=extra,
     public=p['public'],cHeads=p.get('cHead',{}),pack=slim(p.get('pack',{}),['batch_seconds']),
     anchors=[slim(y,['cost'])for y in p.get('anchors',[])],
     policyRoots=[[z[0],z[2][:2],*z[3:]]for z in p['roots']])
 return sem
def field_diff(a,b):
 if a==b:return ''
 if type(a)!=type(b):return f'{type(a)} != {type(b)}'
 if isinstance(a,dict):
  if set(a)!=set(b):return 'keys '+str(set(a)^set(b))
  return next(str(k)+'/'+field_diff(v,b[k])for k,v in a.items()if v!=b[k])
 if isinstance(a,list):
  if len(a)!=len(b):return f'length {len(a)}/{len(b)}'
  return next(str(i)+'/'+field_diff(v,b[i])for i,v in enumerate(a)if v!=b[i])
 return str(a)[:159]+' vs '+str(b)[:159]
def test(data):
 import poeval
 row,tag,spec,limit=data
 check(1e9,410)
 path=Q/'runs'/tag
 src=read(resolve(row['artifact'],path))
 assert src['config']==row['cfg']and src['code']==row['code']and src['arm']==row['arm']
 s=row['seed'];arm=row['arm'];cfg=row['cfg']
 dual='duels'in src
 if dual:
  parent=poeval.source(spec['origin'],spec.get('parent','L'),s)
  assert parent and parent['verified']
  ordered=list(reversed(range(len(src['duels']))))
  jobs=[(j,src['duels'][j])for j in ordered if src['duels'][j]['verified']][:limit]
 else:jobs=[(None,src['payload'])]
 receipts=[]
 for j,w in jobs:
  if dual:
   n=row['cases'][j];obj=poentry.battle(poentry.encounter(parent,n),cfg)
  else:obj=lab.full(s,cfg)
  buf=lab.encode(obj);actual=orjson.loads(buf)
  c=poread.one(actual,cfg,actual.get('offset',0),dual)
  old,new=core(w),core(actual)
  key=lab.base/'replay'/tag/arm/(f'{s}-{j}.gz')
  put(key,buf,level=1)
  assert new==old,(tag,arm,s,j,field_diff(old,new))
  receipts.append(dict(seed=s,tag=tag,arm=arm,idx=j,port=row['artifact']['hash'],digest=sig(new),
              proof=bind(key,lab.base),combat=c['combat'],roots=c['roots'],passed=c['submitted']))
 return receipts
def run(label,n,limit,*tags):
 assert label.isalnum()
 n=int(n);limit=int(limit)
 assert 1<=n<=32 and 1<=limit<=25
 data=[];build=None
 for t in reversed(tags):
  src=Q/'runs'/t
  spec=read(Q/'plans'/f'{t}.json')
  if not build:build=spec['build']
  assert spec['build']==build and fh(src/'data.gz')==read(src/'done.json')['hash']==read(Q/'review'/t/'done.json')['link']
  rows=read(src/'data.gz')
  for row in rows[::-1]:
   if row['id']<n and row['ok']:data.append((row,t,spec,limit))
 path=Q/'cold'/label
 lab.prepare(path,build,dict(tasks=tags,first=n,maxBattles=limit,order='reverse',jobs=len(data)))
 slots=mp.Value('i',0);records=[]
 progress('cold',tag=label,jobs=len(data))
 with ProcessPoolExecutor(min(5,len(data)),initializer=lab.boot,initargs=(path,slots))as pool:
  for r in pool.map(test,data):records.extend(r)
 assert records
 put(path/'done.json',dict(rows=records,script=fh(HERE/'pocold.py'),at=now()))
 print(label,now(),len(records),Counter(x['arm']for x in records),sum(x['passed']for x in records))
