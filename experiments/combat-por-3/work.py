"""Measured, interleaved blocks. Each transaction publishes one ancestor and one arm.
No cross-arm search inputs. All full-world receipts stay in private storage."""
from spec import *
import poentry,polab,poread
from concurrent.futures import wait,FIRST_COMPLETED
def proc(folder,slots):
 gc.disable()
 polab.boot(folder,slots)
def donor(i):
 return ('L','P')[(int(sig(['POR3-donor',ZIPHASH,i//2]),16)&1)^(i%2)]
def campaign(tag,build,names,n,base='dev',start=0,chunk=16,workers=8):
 ids=list(range(start,start+n))
 natural=base in ('root','fight')
 held=base in ('root','fight','Droot','Dfight')
 if held:
  lock=read(Q/'protocol.json')
  assert fh(Q/'protocol.json')==fh(X/'protocol.json')
  assert lock['n'if base.endswith('root')else 'm']==n and not start and lock['binary']==fh(Q/'build'/build/'por.exe')
  assert lock['sequence'][tag]==[base,names,chunk] and workers==lock['workers']
  for k,h in lock['code'].items():assert fh(HERE/k)==h,k
  assert fh(Q/'roster.gz')==lock['roster']
  world=read(Q/'roster.gz')['worlds'][base.removeprefix('D')]
  seeds=[world[i]['seed']for i in ids]
 else:
  assert not (Q/'protocol.json').exists()
  seeds=[read(PQ/'runs/AD/rows'/f'{i}.gz')[0]['seed']for i in ids]
 cfgs={k:config(k)for k in names if k!='source'}
 if natural:cfgs={k:config(k)for k in ['L','P']}
 if base in ('root','Droot'):
  cfgs={k:dict(v,trace=True)for k,v in cfgs.items()}
 groups=[]
 for j in range(0,len(ids),chunk):
  block=j//chunk;start0=block%len(names)
  order=names[start0:]+names[:start0]
  if block//len(names)%2:order=order[::-1]
  for k in order:groups.append([k,ids[j:j+chunk]])
 return dict(tag=tag,build=build,bin=fh(Q/'build'/build/'por.exe'),base=base,ids=ids,seeds=seeds,names=names,
    cfgs=cfgs,block=chunk,workers=workers,groups=groups,head=HEAD,protocol=fh(Q/'protocol.json') if held else None)
def pathof(p,i,k):
 return p/'private'/f'{i}-{k}.br'
def pathix(p,i,k):
 return p/'row'/f'{i}-{k}.json'
def get(p,i,k):
 ix=read(pathix(p,i,k))
 assert ix['i']==i and ix['arm']==k
 return unpack(pathof(p,i,k),ix['digest'])
def retrieve(base,i):
 if base=='dev':
  arm=read(PQ/'runs/AD/rows'/f'{i}.gz')[0]['arm']
  return heritage(i),arm
 assert base in ('Droot','Dfight')
 record=get(Q/'runs'/base,i,'source')
 return record['data'][0],record['role']
def work(v):
 i,s,key,base,configs,h=v
 if base!='dev':
  # Between transactions only. Charge pauses to wall time and Windows Job.
  work.turn=getattr(work,'turn',0)+1
  if work.turn%8==0:gc.collect()
 p=polab.base;out=pathix(p,i,key);f=pathof(p,i,key)
 if out.exists():
  r=read(out);assert r['plan']==h and fh(f)==r['digest'];return r
 if paused():return
 check()
 if f.exists(): # Finish an atomic transaction after a safe pause.
  d=unpack(f);assert d['i']==i and d['plan']==h and d['seed']==s and d['arm']==key
  r=d['row']|dict(digest=fh(f),size=f.stat().st_size,raw=None,compress=None,recovered=True);put(out,r);return r
 start=clock();natural=base in ('root','fight')
 role=('P'if base=='root'else donor(i))if natural else None
 c=configs[role if natural else key]
 todo=[];sample=None
 if natural:todo=[(None,c)]
 else:
  a,role=retrieve(base,i)
  assert a['seed']==s
  if a['verified']:
   if base=='Droot':
    j,cut,k,domain=rootsel(a)
    b,force=openroot(a,j,cut);sample=[j,cut,k,domain,len(a['world']['search_log'])]
    todo=[(b,dict(c,tx_force=force))]
   else:todo=[(poentry.encounter(a,j),c)for j in range(len(a['world']['settled']))]
 restore=clock()-start
 entries=[];n=0;ct=Counter();pack=[];warm=clock()
 for b,cfg in todo:
  check()
  try:q=polab.full(s,cfg) if natural else poentry.battle(b,cfg)
  except RuntimeError:
   reason=traceback.format_exc()
   if not polab.detach(reason):raise
   q=dict(verified=False,status='native',seed=s,exception=reason,offset=len(b['prefix'])if b else 0)
  entries.append(q)
  if q['verified']:
   w=q['world'];m=w['settled']
   assert q['verification']=='FULL'and w['world']==s
   if cfg['mode']==2:assert w['por']['counts'][0]==0
   if not natural:
    assert w['audit_root_public']['board']['hp']==b['entry'] and m[0]['entry']==b['entry']
    if sample:assert w['search_log'][0]['step']==sample[1]
   n+=len(m)
   ct.update(ok=1,roots=len(w['search_log']),steps=w['steps'],cpu=q['cpu'],open=q['result']['search_steps'])
   pack.append([q['status'],sig(w['tape']),m[-1]['hp']if m else None,sum(t['potions']for t in m),len(w['search_log']),q['cpu']])
  else:
   assert q['status'] in ('native','ActionLimit')
   ct['bad']+=1;pack.append([q['status']])
 measured=clock()-warm
 summary=dict(i=i,seed=s,plan=h,arm=key,role=role,base=base,sample=sample,counts=ct,units=len(entries),fights=n,restore=restore,
    compute=measured,observer=sig(pack),pid=os.getpid(),slot=polab.slot)
 obj=dict(i=i,seed=s,plan=h,arm=key,role=role,data=entries,configs=[arg for _,arg in todo],row=summary)
 tick=clock()
 dig,size,rawsize=dump(f,obj)
 r=summary|dict(digest=dig,size=size,raw=rawsize,compress=clock()-tick)
 put(out,r);return r
def run(tag,build,base,size,keys,chunk='16',workers='8',start='0',*args):
 gc.disable();check()
 assert tag.isalnum()
 tagplan=campaign(tag,build,keys.split('+'),int(size),base,int(start),int(chunk),int(workers))
 p=Q/'runs'/tag;spec=p/'plan.json'
 if not p.exists():
  polab.prepare(p,build,dict(phase=tag));put(spec,tagplan)
 assert read(spec)==tagplan and not(p/'done.json').exists()
 h=fh(spec);phase=clock();w=int(workers)
 seed=dict(zip(tagplan['ids'],tagplan['seeds']));rows=[];batches=[];warmup=None
 counter=mp.Value('i',0)
 # All blocks see the same worker pool. Count cold overhead separately.
 with ProcessPoolExecutor(w,initializer=proc,initargs=(p,counter))as pool:
  list(pool.map(warm,[0]*w))
  warmup=clock()-phase
  for g,(k,arr)in enumerate(tagplan['groups']):
   ready=p/'blocks'/f'{g}.json'
   if ready.exists():
    b=read(ready);assert b['plan']==h
    rows.extend(read(pathix(p,i,k))for i in arr);batches.append(b);continue
   if paused():return
   check();startblock=clock();n=0;group=[]
   todo=[(i,seed[i],k,base,tagplan['cfgs'],h)for i in arr]
   pending={pool.submit(work,v):v[0]for v in todo}
   while pending:
    done,_=wait(pending,timeout=6,return_when=FIRST_COMPLETED)
    for job in done:
     i=pending.pop(job);r=job.result()
     if not r:continue
     group.append(r);n+=1
    progress('run',tag=tag,block=g+1,blocks=len(tagplan['groups']),arm=k,done=len(rows)+n,total=len(tagplan['ids'])*len(tagplan['names']),elapsed=round(clock()-phase,1))
   if paused():return
   assert len(group)==len(arr)
   b=dict(plan=h,block=g,arm=k,n=n,ids=arr,units=sum(v['units']for v in group),fights=sum(v['fights']for v in group),
     duration=clock()-startblock,bytes=sum(v['size']for v in group),cpu=sum(v['counts'].get('cpu',0)for v in group)*1e-9,
     restored=sum(v['restore']for v in group),packing=sum(v['compress']or 0 for v in group),at=now(),free=health()['free'])
   put(ready,b);batches.append(b);rows.extend(group)
   if g%8==0:print(tag,g+1,len(tagplan['groups']),round(b['duration'],2),now(),flush=True)
 total=dict(plan=h,tag=tag,transactions=len(rows),bytes=sum(v['size']for v in rows),units=sum(v['units']for v in rows),fights=sum(v['fights']for v in rows),
   workers=w,blocks=len(batches),seconds=clock()-phase,cold=warmup,warm=sum(v['duration']for v in batches),at=now(),bad=sum(v['counts'].get('bad',0)for v in rows))
 put(p/'done.json',total);print(total)
def warm(x):time.sleep(.16);return os.getpid()
