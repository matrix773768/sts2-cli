"""New native worker, original identity. Reverse-order replays. Exclude clocks only."""
from pobase import *
import polab as lab,poentry,pocold,poread,series,multiprocessing as mp,gc
def normalize(a):
 z=pocold.core(a)
 m=dict(a['world']['por'].get('light',{}))
 if m:
  m['stats']=[v for j,v in enumerate(m['stats'])if j not in (10,11)]
  if m.get('cert'):m['cert']=m['cert'][:-1]
 z['light']=m
 return z
def test(args):
 tag,i,k,limit=args
 path=Q/'runs'/tag
 row=next(r for r in series.get(tag,i) if r['arm']==k)
 src=read(resolve(row['artifact'],path));cfg=src['cfg']
 origin=read(Q/'plans'/f'{tag}.json')['origin']
 dual=bool(origin)
 parent=series.source(origin,i,row['donor']) if dual else None
 hits=[]
 for idx in list(reversed(range(len(src['entries']))))[:limit]:
  old=src['entries'][idx]
  assert old['verified']
  fresh=poentry.battle(poentry.encounter(parent,idx),cfg) if dual else lab.full(row['seed'],cfg)
  buf=lab.encode(fresh);a=orjson.loads(buf)
  proof=poread.one(a,cfg,a.get('offset',0),dual)
  x,y=normalize(old),normalize(a)
  f=lab.base/'replays'/tag/f'{i}-{k}-{idx}.gz';put(f,buf)
  assert x==y,(tag,i,k,idx,pocold.field_diff(x,y))
  hits.append([tag,i,k,idx,bind(f,lab.base),row['artifact']['hash'],sig(x),proof['roots']])
 return hits
def run(tag,amount,limit,*names):
 tasks=[];build=None
 for name in names:
  j=read(Q/'plans'/f'{name}.json')
  build=build or j['build'];assert build==j['build']
  for i in j['ids'][:int(amount)]:
   for z in series.get(name,i):tasks.append((name,i,z['arm'],int(limit)))
 path=Q/'repeat'/tag
 lab.prepare(path,build,tasks)
 with ProcessPoolExecutor(min(7,len(tasks)),initializer=lab.boot,initargs=(path,mp.Value('i',0)))as pool:
  out=sum(pool.map(test,reversed(tasks)),[])
 put(path/'verified.json',out)
 print(now(),len(out),sum(r[-1]for r in out),sig(out))
