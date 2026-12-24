"""Per-entrance all-arm cyclic native execution. No ungated fallback or new natural acquisition."""
from pobase import *
import polab,poentry,poread,pocold,historical,oldcheck,tgsupply,tgmetrics as metrics
import multiprocessing as mp,gc,statistics
def policy(key,detail=False,**extra):
 name,_,lim=key.partition('@');cap=int(lim or '192')
 cfg=dict(PARENT,target=True,cap=cap,detail_target=detail)
 if name!='P':
  cfg['changes']=0 if name=='F' else 1
  if name=='S':cfg['split']=True
  elif name.startswith('T'):cfg['fixed']=int(name[1:])
  elif name=='W1':cfg['wide']=True
  else:assert name in ('F','F1')
 return dict(cfg,**extra)
def sem(x,parent=False):
 import copy
 d=pocold.core(x)
 if parent:
  d=copy.deepcopy(d);d['world'].pop('tg',None)
  for z in d['search']:
   z.pop('target',None);z.pop('order',None)
 else:d['tg']=x['world']['tg']
 return d
def source(i,tag):
 if tag=='OD':return tgsupply.acquire(i)
 if tag=='R3':
  d=read(X/'third-list.json')['matches'][i];f=A/d['path']
  assert fh(f)==d['sha'];return read(f)
 return oldcheck.donor2(i)
def entry(i,j,tag='AF'):return poentry.encounter(source(i,tag),j)
def one(b,cfg):
 a=poentry.battle(b,cfg)
 if not a['verified']:return a,{}
 calls=poread.one(a,cfg,len(b['prefix']),True)
 w=a['world']
 assert not calls['combat'] and not w['por']['counts'][0]
 assert w['steps']==len(w['tg'])
 return a,calls
def checkold(b,cfg,x,i,j):
 a=prev('AF',i,'Safe',j)
 assert x['world']['tape']==a['world']['tape']
 u,v=sem(x,True),sem(a,True)
 assert u==v,pocold.field_diff(u,v)
def quick(ix):
 i,j=ix;b=entry(i,j);res=[]
 for arm in ['P','F','F1','S','T0']:
  cfg=policy(arm,True)
  x,c=one(b,cfg);w=x['world']
  put(polab.base/f'{i}-{j}-{arm}.gz',polab.encode(x),level=1)
  assert x['verified']
  metrics.auditsteps(w,cfg)
  if arm=='P':checkold(b,cfg,x,i,j)
  if arm in ('P','F1'):
   z,_=one(b,dict(cfg,alternate=True))
   assert sem(z)==sem(x),pocold.field_diff(sem(z),sem(x))
  res.append([arm,w['steps'],c['roots'],w['settled'][0]['hp'],sum(t['target']['count'][2]for t in w['search_log'])])
 return [ix,res]
def plans_dev(start,stop):
 pairs=[]
 for i in range(start,stop):
  row=read(PQ/'runs/AF/rows'/f'{i}.gz')[0]
  parts=[j for j,a in enumerate(row['items'])if a['targets']>1]
  if parts:pairs.append([i,parts])
 return pairs
def schedule(i,j,arms):
 n=len(arms);rot=(i+j)%n
 z=arms[rot:]+arms[:rot]
 return z if ((i+j)//n)%2==0 else z[::-1]
def task(v):
 slot,i,jset,source_id,arms,detail=v
 gc.disable();check(2e9)
 p=polab.base;f=p/'index'/f'{i}.gz'
 if f.exists():return read(f)
 a=source(i,source_id);ans=[]
 for j in jset:
  b=poentry.encounter(a,j);s=b['seed']
  for arm in schedule(slot,j,arms):
   path=p/'raw'/str(i)/f'{j}-{arm}.gz';cfg=policy(arm,detail)
   if path.exists():
    record=read(path);assert record['cfg']==cfg and record['seed']==s and record['j']==j
   else:
    try:
     x,c=one(b,cfg)
    except RuntimeError:
     note=traceback.format_exc()
     if not polab.detach(note):raise
     x=dict(status='native',verified=False,exception=note);c={}
    record=dict(i=i,j=j,seed=s,cfg=cfg,record=x,count=c,origin=source_id,offset=len(b['prefix']),entry=sig([s,b['prefix']]))
    put(path,polab.encode(record),level=1)
   z=record['record']
   ans.append([i,j,arm,s,z['status'],bind(path,p)])
  check(2e9)
 put(f,ans)
 return ans
def run(tag,build='f1',workers='7'):
 gc.disable();check()
 w=int(workers);path=Q/'trials'/tag;source_id='AF';detail=True
 if tag.startswith('test'):
  ids=[(0,4),(1,12),(20,4),(65,13),(8,0)]
  polab.prepare(path,build,ids)
  with ProcessPoolExecutor(min(4,w),initializer=polab.boot,initargs=(path,mp.Value('i',0)))as pool:
   z=list(pool.map(quick,ids))
  put(path/'done.json',z)
  return print(now(),z)
 if tag=='pilot':arms=['P','F','F1','P@384'];ids=plans_dev(0,32)
 elif tag=='assign':arms=['F1','S','T0','T1','T2','T3'];ids=plans_dev(0,32)
 elif tag=='extra':arms=['P','F','F1','P@384'];ids=plans_dev(32,96)
 elif tag=='mechanisms':
  arms=['P','F','F1','P@384'];ids=[]
  for i in range(160):
   items=read(PQ/'runs/AF/rows'/f'{i}.gz')[0]['items']
   js=[j for j,t in enumerate(items) if (t['enc']=='PHROG_PARASITE_ELITE' or i>=96 and t['enc'].startswith(('DECIMILLIPEDE','PHANTASMAL_GARDENERS','KAISER_CRAB')))]
   if js:ids.append([i,js])
 elif tag=='cost':arms=['P','F1@160','F1@224','F@160','F@224'];ids=plans_dev(0,16);detail=False
 elif tag=='timing':arms=['P','F','F1'];ids=plans_dev(0,32);detail=False
 elif tag=='confirm':
  lock=read(X/'protocol.json');assert fh(X/'protocol.json')==fh(Q/'protocol.json')
  assert fh(resolve(read(Q/'build'/build/'meta.json')['binary'],A))==lock['build']
  for k,h in lock['scripts'].items():assert fh(HERE/k)==h,k
  source_id='OD';ids=lock['ids'];arms=lock['arms'];detail=False
  assert w==lock['workers']and not (path/'done.json').exists()
 else:raise ValueError(tag)
 v=[[idx,i,js,source_id,arms,detail]for idx,(i,js)in enumerate(ids)]
 if not path.exists():polab.prepare(path,build,v)
 else:assert read(path/'start.json')['desc']==v and read(path/'build.json')['binary']==polab.engine(build)
 start=clock();n=0;count=Counter();size=0
 with ProcessPoolExecutor(w,initializer=polab.boot,initargs=(path,mp.Value('i',0)))as pool:
  for idx,rows in enumerate(pool.map(task,v)):
   n+=len(rows);size+=sum(r[-1]['size']for r in rows)
   for t in rows:count[t[4]]+=1
   if idx%4==3 or idx+1==len(ids):
    check(2e9);progress('native paired',tag=tag,anc=idx+1,total=len(ids),n=n,secs=clock()-start,bytes=size)
 summary=dict(arms=arms,n=n,anc=len(ids),status=count,seconds=clock()-start,bytes=size,at=now())
 print(summary)
 put(path/'done.json',summary)
