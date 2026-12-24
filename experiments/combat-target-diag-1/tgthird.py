"""Transfer only: verified prior REPLAY-2/3/4 worlds. Never generate a new third act."""
from pobase import *
import polab,poentry,tgtrial as tr,tgpairs,tgpanel,tgread,tgmetrics as m,historical,gc,multiprocessing as mp
def gather():
 from od_ids import canon
 check();srcs=read(X/'third-list.json')['matches'];out=[];seen=set()
 blocked={n[k]for n in read(X/'roster.gz')['worlds']['confirm']for k in ['seed','low32']}
 for u in srcs:
  f=resolve(u['receipt'],A);enc=u['enc'];s=u['seed']
  assert not {s,canon(s)['low32']}&blocked
  count=0
  files=[f]+sorted([p for p in f.parent.glob('*.receipt.json')if p!=f],key=lambda p:sig([ZIPHASH,p.name]))
  for j,p in enumerate(files[:130]):
   a=read(p);assert a['seed']==s
   fight=next((ix for ix,x in enumerate(a['battles'])if x[2]==enc),None)
   if fight==None or not a.get('file'):continue
   ref=a['file'];h=A/ref['path']
   if not h.exists()or fh(h)!=ref['sha256']:continue
   record=read(h);w=record['world']
   # Some historical receipts only list the branch suffix. Re-index by encounter + floor in the full physical tape.
   floor=a['battles'][fight][1]
   js=[n for n,c in enumerate(w['settled'])if c['enc']==enc and c['floor']==floor]
   if len(js)!=1 or not record['verified']:continue
   fight=js[0];z=poentry.encounter(record,fight)
   assert z['seed']==s and z['act']==3 and z['enc']==enc and record['verified']
   assert all(w['tape'][o]==kk for o,kk,_ in z['expected']['actions'])
   state=z['public']
   deck=sig([state['deck'],state['relics']])
   key=(s,enc,deck)
   if key in seen:continue
   seen.add(key);count+=1
   out.append(dict(seed=s,enc=enc,act=3,j=fight,path=ref['path'],sha=ref['sha256'],receipt=bind(p,A),
     public=sig(state),deck=deck,n=len(state['deck']),start=z['entry'],entry=z['hash'],at=len(z['prefix'])))
   if count>=4:break
  print(s,enc,count,j,flush=True)
 put(X/'third-builds.json',out);print(now(),len(out))
def get(i):
 x=read(X/'third-builds.json')[i];f=A/x['path'];assert fh(f)==x['sha']
 return read(f)
def entry(i,j,tag):
 assert tag=='R3'
 b=poentry.encounter(get(i),j)
 assert b['hash']==read(X/'third-builds.json')[i]['entry'] and b['act']==3
 return b
def init(p,slots):
 polab.boot(p,slots);tr.entry=entry
 install_transfer()
def install_transfer():
 lab=polab.live.nv.LAB
 normal=lab.score_lane
 def transfer(message,arm,use_hard):
  act=message.get('act');tier=message['room']
  if act!=3:return normal(message,arm,use_hard)
  assert arm=='B2-NBC' and use_hard and tier in ('Elite','Boss') and lab.treatment and lab.version==polab.live.W,(arm,use_hard,tier,lab.treatment,lab.version,polab.live.W)
  # The two-act treatment switch has no ACT3 definition. Match poextra's ACT3 Hard lane;
  # do not misstate the act in the native receipt or enable Act2-specific H/F or B interventions.
  name=polab.live.W
  lab.active_queries[f'{act}/{tier}']+=1
  lab.lane_features[f'{act}/{tier}']+=1
  lab.calls[f'{name}/{act}/{tier}/det']+=1
  lab.calls[f'{name}/{act}/{tier}/inner']+=len(message.get('chance_samples',[]))
  return lab.lanes[name]
 lab.score_lane=transfer
def task(v):
 i,j,roles=v;gc.disable();b=entry(i,j,'R3')
 p=polab.base;idx=p/'index'/f'{i}.gz'
 if idx.exists():return read(idx)
 # Restore the authentic public root; do not depend on matching any hidden future.
 q=historical.playback(b['seed'],b['prefix']+[b['expected']['actions'][0][1]],len(b['prefix']))['trace'][0]
 assert len(q['b']['enemies'])>=2 and q['b']['hp']==b['entry']
 put(p/'root'/f'{i}.gz',q)
 out=[]
 for k in roles:
  check()
  dest=p/'raw'/str(i)/f'{j}-{k}.gz';cfg=tr.policy(k,True)
  if not dest.exists():
   a,c=tr.one(b,cfg)
   assert a['verified']
   r=dict(i=i,j=j,origin='R3',seed=b['seed'],entry=b['hash'],cfg=cfg,record=a,count=c,offset=len(b['prefix']))
   put(dest,polab.encode(r),level=1)
  z=read(dest);assert z['cfg']==cfg and z['entry']==b['hash']
  info=tgread.row(i,j,k,z)
  w=z['record']['world'];r=w['tg'][0];assert all(q[t]==r[t]for t in ('b','ids','menu','mask'))
  if k=='P':assert w['ov_fights'][0]['entry']==b['public']
  out.append([i,j,k,b['seed'],info['status'],bind(dest,p)])
 put(idx,out)
 return out
def run(tag='third',workers='4'):
 y=read(X/'third-builds.json')
 if tag=='local':return local(int(workers))
 p=Q/'trials'/tag
 ids=list(range(len(y)))
 if tag.startswith('try'):
  ids=[next(i for i,x in enumerate(y)if x['enc']==k)for k in ['KNIGHTS_ELITE','QUEEN_BOSS']]
 v=[]
 for i in ids:
  t=y[i];a=['P','P@384','F','F1']
  if t['enc']=='KNIGHTS_ELITE':a+=['T0','T1','T2']
  if tag.startswith('try'):a=['P']
  v.append([i,t['j'],a])
 desc=[[i,i,[j],'R3',a,True]for i,j,a in v]
 if not p.exists():polab.prepare(p,'f2',desc)
 else:assert read(p/'start.json')['desc']==desc
 total=[]
 with ProcessPoolExecutor(int(workers),initializer=init,initargs=(p,mp.Value('i',0)))as pool:
  for n,rows in enumerate(pool.map(task,v),1):
   total+=rows;progress('historical third transfer',n=n,total=len(v),tag=tag)
 put(p/'done.json',total);print(now(),len(v),len(total),Counter(r[4]for r in total))
 if tag=='third':tgpanel.run(tag,'3')
def local(w):
 jobs=[];v=read(X/'third-builds.json');reserve=48
 nominations=read(Q/'panel/third/options.gz')
 for i,d in enumerate(v):
  boss=d['enc']=='QUEEN_BOSS'
  use=[x for x in nominations if x['i']==i and ((boss and x['timing']and x['goal']in x['torch'])or(not boss and 'other'in x['proposed']))]
  if not use:continue
  use.sort(key=lambda u:(not u['same'],u['at']))
  chosen=[]
  for x in use:
   if any(u['turn']==x['turn']for u in chosen):continue
   chosen.append(x);a=read(tgpanel.getfile('third',i,x['j'],'P'))['record']['world']
   jobs.append([len(jobs),x,a['tape'][:x['at']],[-1],'third'])
   if len(chosen)>=(2 if boss else 3):break
 assert len(jobs)<=reserve
 p=Q/'paired/third'
 if not p.exists():polab.prepare(p,'f2',dict(domain='third',cert='',digest=sig(jobs)))
 put(p/'cases.gz',jobs)
 rows=[]
 if jobs:
  with ProcessPoolExecutor(w,initializer=init,initargs=(p,mp.Value('i',0)))as pool:
   for n,t in enumerate(pool.map(tgpairs.sample,jobs),1):
    rows+=t;progress('third timing and first slots',n=n,total=len(jobs))
 put(p/'results.gz',rows);print(now(),len(jobs),len(rows))
if __name__=='__main__':gather()
