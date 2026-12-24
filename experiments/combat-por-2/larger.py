"""Scale the frozen fit without retaining the original worlds in Python memory."""
from pobase import *
from model import arrays,fit,quality,SEEDS
import gc,poread,teacher
def init():
 import pohost
 pohost.affinity(m=65535);gc.disable()
def verify_batch(job):
 index,tasks=job
 data=[];total=Counter()
 for name,i,s,arm,stamp in tasks:
  key=Q/'runs'/name
  r,=read(key/'rows'/f'{i}.gz')
  assert r['seed']==s and r['arm']==arm and r['code']==stamp
  blob=read(resolve(r['artifact'],key))
  assert blob['seed']==s and blob['code']==stamp and blob['cfg']['teacher']
  if not r['ok']:
   assert not blob['entries'][0]['verified']
   total['failed']+=1;continue
  a,=blob['entries']
  v=poread.one(a,blob['cfg'])
  assert dict(v)==r['check'] and v['combat']==0
  total.update(v)
  records=teacher.extract(a)
  assert len(records)==r['items'][0]['teach']
  for step,t in records:data.append([name,i,s,arm,step,t])
  del blob,a
 f=access(Q/'teachers'/f'{index}.gz')
 put(f,data)
 return dict(file=bind(f,Q),roots=len(data),counts=total)
def run(tag,target,*names):
 import numpy as np
 reg=read(Q/'roster.gz')['worlds']
 assert tag=='extended'and int(target)==read(X/'increase.json')['trainRoots']
 n=int(target);dest=Q/'fit'/tag
 assert not dest.exists()
 tasks=[];seen=set()
 for name in names:
  p=Q/'plans'/f'{name}.json';spec=read(p);h=fh(p)
  assert spec['role']=='train' and not spec['origin']
  m=len(spec['ids'])
  if name=='T1':
   d=read(X/'dose.json');m=d['shards']
   assert sig([read(Q/'runs/T1/rows'/f'{i}.gz')[0]for i in spec['ids'][:m]])==d['digest']
  for i,s in zip(spec['ids'][:m],spec['seeds'][:m],strict=True):
   assert i not in seen and s==reg['train'][i]['seed']
   seen.add(i);tasks.append((name,i,s,('Safe','I','II')[i%3],h))
 assert [z[1]for z in tasks]==list(range(len(tasks)))
 d=read(X/'increase.json')
 assert list(names)[:3]==d['priorTags']and fh(Q/'fit/main/verified.json')==d['initialVerification']
 series=read(Q/'fit/main/verified.json')
 groups=[(i,tasks[i:i+12])for i in range(d['nextId'],len(tasks),12)]
 with ProcessPoolExecutor(7,initializer=init)as pool:
  for r in pool.map(verify_batch,groups):
   series.append(r)
   if len(series)%6==0:check(2e9);progress('verifyTraining',blocks=len(series),total=len(groups))
 put(dest/'verified.json',series)
 validation=read(Q/'fit/p0/validation.gz')
 assert fh(Q/'fit/p0/validation.gz')==read(Q/'fit/p0/validation.json')['path']['hash']
 assert set(validation['anc']).isdisjoint(z[2]for z in tasks)
 valid=arrays(validation);del validation
 chunks=[];lengths=[];indices=[];per=Counter();by=Counter()
 gc.disable()
 for row in series:
  if len(indices)>=n:break
  block=read(resolve(row['file'],Q))[:n-len(indices)]
  if not block:continue
  b,a=arrays(dict(roots=[t[-1]for t in block]))
  lengths.extend(np.diff(b).tolist());chunks.append(a)
  for name,i,s,arm,step,candidates in block:
   per[str(s)]+=1;by[arm]+=1
   indices.append([name,i,s,arm,step])
 assert len(indices)==n and len({(r[2],r[4])for r in indices})==n
 index=put(dest/'index.gz',indices)
 x=np.concatenate(chunks);del chunks
 train=np.cumsum([0,*lengths],dtype=np.int64),x
 assert indices[:16384]==read(Q/'fit/main/index.gz')
 assert sha(x[:train[0][16384]].tobytes())==read(Q/'fit/main/train.json')['matrix']
 meta=dict(trainRoots=n,ancestors=len(per),origins=by,per=per,examples=len(x),width=24,index=index,matrix=sha(x.tobytes()),trainTags=names,verified=fh(dest/'verified.json'))
 put(dest/'train.json',meta)
 print('verified',len(per),n,len(x),by)
 scores={'H':quality(valid,[0]*24)};fits=[]
 for seed in SEEDS:
  check(1e9);progress('scaledFit',seed=seed)
  f=fit(train,valid,seed);put(dest/f'seed{seed}.json',f);fits.append(f)
  scores[str(seed)]=f['curve'][-1]['dev']
 w=np.rint(np.mean([f['curve'][-1]['weights']for f in fits],axis=0)).astype('int32').tolist()
 scores['L']=quality(valid,w)
 out=dict(weights=w,seeds=SEEDS,source=[fh(dest/'train.json'),fh(Q/'fit/p0/validation.gz')],scores=scores,rule='fixed epoch 10 mean /256 clip 360')
 h=put(dest/'price.json',out)
 assert h==put(X/'price-extended.json',out)
 print(now(),h,scores['H'],scores['L'])
