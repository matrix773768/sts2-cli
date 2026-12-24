"""Post-reveal, within-menu split of the two pre-existing Wide conditional samples.
No decisions, reseeding, new battles, policy edits or use of actual endings as supervision.
This measures transfer of a one-sample ranking to the other C quote, not two-sample strength.
"""
from pobase import *
from statistics import fmean
import numpy as np
from poresults import write_csv
def extract(p,ref,full):
 data=(p/ref['path']).read_bytes()
 assert len(data)==ref['size'] and sha(data)==ref['hash']
 mark=b'"additional":';stop=b']},"profile1":';v=None
 with gzip.GzipFile(fileobj=io.BytesIO(data))as z:
  b=b''
  while True:
   part=z.read(384*1024)
   if not part:break
   b+=part
   head=b.find(mark)
   if head<0:
    if b'"profile1":'in b:break
    continue
   i=b.find(stop,head)
   if i>=0:
    v=orjson.loads(b[head+len(mark):i+1]);break
 if v is None or full:
  orig=orjson.loads(gzip.decompress(data))['payload']['world']['por'].get('additional',[])
  assert v is None or orig==v
  v=orig
 return v
def menu(u):
 ref='option'in u
 assert u['margin']==1 and len(u['keys'])==len(set(u['keys']))==2
 x=[];n=0
 for j,(scores,estimate)in enumerate(zip(u['samples'],u['values'],strict=True)):
  if ref and j==0:
   assert not scores and estimate is not None
   x.append([estimate]*2);continue
  assert [r['key']for r in scores]==u['keys']
  n+=sum(not r['verified']for r in scores)
  if not all(s['verified']for s in scores):
   assert estimate is None;continue
  values=[s['quote']for s in scores];assert fmean(values)==estimate
  x.append(values)
 if n:return dict(missing=n)
 assert len(x)==len(u['actions']) and len(x)>1
 y=u['values'];ix=max(range(len(x)),key=y.__getitem__)
 actual=ix if y[ix]-y[0]>1 else 0
 assert u['actions'][actual]==u['chosen']
 picked=[];gain=[];held=[]
 for f in range(2):
  k=max(range(len(x)),key=lambda j:x[j][f])
  if x[k][f]-x[0][f]<=1:k=0
  picked.append(k)
  gain.append(x[k][f]-x[0][f]);held.append(x[k][1-f]-x[0][1-f])
 changed=sum(k!=0 for k in picked)
 return dict(missing=0,n=1,decisions=2,options=len(x),deployed=int(actual!=0),
   both=int(picked[0]==picked[1]),anyChange=int(changed>0),agreeChange=int(picked[0]==picked[1]!=0),switch=changed,
   train=sum(gain),other=sum(held),favorable=sum(v>0 for v in held),adverse=sum(v<0 for v in held),
   above=sum(v>1 for v in held),tied=sum(v==0 for v in held)-(2-changed))
def one(task):
 t,r=task
 v=extract(Q/'runs'/t,r['artifact'],r['id']<2)
 rows=defaultdict(Counter);history=set()
 for i,u in enumerate(v):
  label='contest'if 'option'in u else 'free'
  section='A2Hard'if u['act']==2 and u['room']in ('Elite','Boss')else 'other'
  c=menu(u)
  groups=['all',section]
  if u['act']==2 and u['room']=='Boss':groups.append('A2Boss')
  if label not in history:groups.append('first of type')
  if not i:groups.append('first overall')
  history.add(label)
  for g in groups:
   z=rows[label,g];z.update(c);z['offered']+=1
   z['changed']+=int(u['chosen']!=u['actions'][0])
 return r['seed'],dict(rows)
def make_tasks(n):
 for i in range(8):
  t='Natural'+str(i)+'Wide';p=Q/'runs'/t/'data.gz'
  assert fh(p)==read(Q/'review'/t/'done.json')['link']
  for r in read(p):
   if r['id']<n and r['ok']:yield t,r
def summarize(records):
 agg=defaultdict(list)
 for s,d in sorted(records):
  for key,v in d.items():agg[key].append(v)
 stats=[]
 for (mode,group),vals in sorted(agg.items()):
  z=Counter()
  for v in vals:z.update(v)
  assert z['switch']==z['adverse']+z['favorable']+z['tied']
  d=max(z['switch'],1);trials=max(1,z['decisions'])
  stat=dict(mode=mode,group=group,worlds=len(vals),offered=z['offered'],rejected=z['missing'],completed=z['n'],
    deployedChanges=z['changed'],pairsBothAgree=z['both'],atLeastOneSwitch=z['anyChange'],sameSwitch=z['agreeChange'],
    faced=trials,switch=z['switch'],favorable=z['favorable'],aboveOne=z['above'],ties=z['tied'],adverse=z['adverse'],
    chosenMean=z['train']/d,otherMean=z['other']/d,heldPerOffer=z['other']/trials)
  if len(vals)>100:
   a=np.array([[v['switch'],v['other']]for v in vals],float)
   rng=np.random.default_rng(924);ratios=[]
   for _ in range(40):
    q=a[rng.integers(0,len(a),size=(50,len(a)))].sum(1)
    ratios.extend(r[1]/r[0]for r in q if r[0])
   if ratios:stat['lo'],stat['hi']=map(float,np.quantile(ratios,[.025,.975]))
  stats.append(stat)
 return stats
def run(n=768):
 t0=clock();recs=[]
 with ThreadPoolExecutor(3)as pool:
  for result in pool.map(one,make_tasks(n)):
   recs.append(result)
   if len(recs)%512==0:
    if not ARC:safe();assert left()>700
    print(now(),len(recs),round(clock()-t0),flush=True)
 stats=summarize(recs)
 if n==768:
  assert len(recs)==len({s for s,d in recs})==6143
  sec=next(x for x in read(X/'secondary.json')['events']if x['arm']=='Wide')
  for z in stats:
   if z['group']=='all':
    assert z['offered']==sec[z['mode']+'_n'] and z['deployedChanges']==sec[z['mode']+'_changed']
  assert sum(z['rejected']for z in stats if z['group']=='all')==sec['d_ConditionalPublicMismatch']
  write_csv('conditional-split',stats)
 print(now(),round(clock()-t0),[z for z in stats if z['group']=='all'])
if __name__=='__main__':run(*map(int,sys.argv[1:]))
