"""Development ancestors are POR-2 AD only. No confirmation-list lookup here."""
from pobase import *
import deepnative as nd,deepplan as plan,deepread as reader,poentry,polab,oldcheck,pocold
import gc,multiprocessing as mp,brotli,statistics
def cfg(arm,M=4,K=2,k0=1,lim=2):
 if arm=='L':return dict(mode=0)
 if arm in ('Off','P'):return PARENT.copy()
 if arm=='P3':return dict(PARENT,por3=True,detail2=False)
 if arm.startswith('W'):return dict(PARENT,cap=int(arm[1:]))
 assert arm in ('Carry','Fresh','Top')
 return dict(PARENT,live=arm,limit=lim,K=K,K0=k0,J=32,M=M)
def compact(path,z):
 return put(path,brotli.compress(polab.encode(z),quality=3,lgwin=20))
def unpack(f):return orjson.loads(brotli.decompress(f.read_bytes()))
def ids(i):
 x=next(r['items']for r in read(PQ/'runs/AF/rows'/f'{i}.gz')if r['arm']=='Safe')
 # Public coverage without filtering on actions chosen or eventual HP.
 kinds=[('Boss',1),('Weak',1),('Elite',1),('Ordinary',2),(None,2),(None,1),('Boss',2),(None,1)]
 room,act=kinds[i%8]
 if i%4==1:room=None
 js=[j for j,f in enumerate(x)if (room is None or f['room']==room)and f['act']==act]
 if not js:js=list(range(len(x)))
 return random.Random(1993+i).choice(js)
def donor(i):return oldcheck.donor2(i)
def order(arr,i):
 n=len(arr);k=i%n
 z=arr[k:]+arr[:k];return z[::-1]if (i//n)%2 else z
def met(a,cfg,offset=0,fight=False):
 counts=reader.one(a,cfg,offset,fight);w=a['world'];h=w['por'];d=h.get('decisions',[])
 paid=[r for r in d if 'decision'in r]
 return dict(roots=len(w['search_log']),cpu=a['cpu']/1e9,policy=a['policy_ns']/1e9,wall=a.get('wall',a['result']['wall_s']),
    transfers=counts['actions'],quotes=counts['submitted'],outside=h['counts'][1],actor=h['counts'][0],
    calls=h['cHead'],fights=len(w['settled']),depth=len(paid),charged=sum(r['calls'].get('launched',0)for r in paid),
    changed=sum(x['index']!=x['parent']for x in paid),bind=sum(x['carry']!=None for x in paid),delay=sum(x['seconds']for x in paid))
def task(job):
 gc.disable()
 i,stage,arms,pars=job;start=clock();p=polab.base;f=p/'index'/f'{i}.gz'
 if f.is_file():return read(f)
 a=donor(i);j=random.Random(140111+i).randrange(len(a['world']['settled']))if stage=='cal'else ids(i);b=poentry.encounter(a,j);s=a['seed']
 d=dict(i=i,j=j,seed=s,rooms=b['room'],enc=b['enc'],arms={})
 for name in order(arms,i):
  check(1e9)
  c=cfg(name,*pars)
  if stage in ('full','off'):
   v=polab.full(s,c);cost=met(v,c);cost.update(service=v['service_s'])
  elif stage in ('fight','offfight','cal'):
   v=poentry.battle(b,c);cost=met(v,c,len(b['prefix']),True)
  else:raise ValueError(stage)
  if stage=='cal'and name=='Carry':
   import deepcert
   cost['proof']=deepcert.audit_live(v,b)
  path=p/'traces'/f'{i}-{name}.br'
  if not path.exists():compact(path,v)
  d['arms'][name]=dict(cost,artifact=bind(path,p))
  if name in ('P','P3','Off')and stage=='offfight':
   x=pocold.core(v)
   for t in x['search']:t.pop('elapsed3',None)
   assert x==pocold.core(prev('AF',i,'Safe',j)),pocold.field_diff(x,pocold.core(prev('AF',i,'Safe',j)))
 d['sec']=clock()-start;put(f,d)
 return d
def loop(tag,build,jobs,fn,workers=7,proof=False,root='dev',reserve=2e9):
 p=Q/root/tag;check(reserve)
 spec=orjson.loads(polab.encode([jobs,workers,fn.__name__,proof]))
 if not p.exists():polab.prepare(p,build,spec)
 else:
  assert not(p/'done.json').exists() and spec==read(p/'start.json')['desc'] and read(p/'build.json')['binary']==polab.engine(build)
 start=clock();n=0;size=0
 with ProcessPoolExecutor(workers,initializer=nd.startup,initargs=(p,mp.Value('i',0),proof))as pool:
  for t in pool.map(fn,jobs):
   n+=1;size+=sum(a.get('artifact',{}).get('size',0)for a in t.get('arms',{}).values())
   check(reserve);progress('isolated '+root,stage=tag,done=n,total=len(jobs),seconds=clock()-start,bytes=size)
 end=dict(seconds=clock()-start,total=n,size=size,at=now(),processes=workers,host=health())
 put(p/'done.json',end);print(tag,end)
def run(tag,build,stage,count,workers,*args):
 arms=args[0].split(',');pars=list(map(int,args[1:]))
 loop(tag,build,[[i,stage,arms,pars]for i in range(int(count))],task,int(workers))
