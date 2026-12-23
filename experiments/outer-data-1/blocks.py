"""Transactional world admission, chained block index, snapshots that never move."""
from foundation import *
from collector import ids
from control import paused
from views import Evidence
from contract import slots
@lru_cache(None)
def plan(role):
 if role=='pilot':
  return [dict(seed=r[0],ref=r,proof=q) for i in (0,32)for a in [read(U/f'engineering/part{i}.gz')]for r,q in zip(a['refs'],a['checks'],strict=True)]
 if role=='training':return [dict(seed=s)for s in ids('training')]
 assert role in ('development','legacy')
 return [dict(r,seed=r['ref'][0])for r in load(read(U/'historical.json')['roles'][role])]
def identity(role):
 v=dict(role=role,source=sig(plan(role)),streams=fh(U/'streams.json'),identity=fh(U/'identity.json'),queue=fh(U/'historical.json'),observer=fh(U/'observer.json'),release=fh(U/'release.json')if role!='pilot'else None)
 return sig(v)
def check_identity():
 verify_pins()
 z=read(U/'observer.json');resolve(z['binary']);assert z['source']==fh(HERE/'tape.rs')and z['parent']==fh(V/'build.json')
 s=read(U/'streams.json');assert s['identity']==fh(U/'identity.json')and read(U/'historical.json')['admission']==fh(U/'streams.json')
 resolve(s['rule']);resolve(s['pool'])
 assert fh(U/'build.json')==fh(V/'build.json')
 if (U/'release.json').exists():
  for f,h in read(U/'release.json')['inputs'].items():assert fh(U/f)==h
def record(role,job,r,q,v,z):
 old=role in ['development','legacy']
 assert q['seed']==job['seed']==r[0] and q['arm']==r[1]=='L'and q['hash']==r[3]and q['path']==r[2]
 assert r[2]==(('training'if old else role)+f'/{r[0]}-L.gz')or (not old and r[2]==f'unresolved/{role}/{r[0]}.json')
 p=(V if old else U)/r[2]
 assert p.stat().st_size==r[4]and fh(p)==r[3]
 if old:
  assert job['ref']==r and job['status']==q['status']
  assert sig({k:v for k,v in q.items()if k!='reader_cpu'})==job['original'],('old receipt mismatch',r[0])
 status=q['status'];valid=status in ('Death','Boss2Clear')
 assert q['verification']=={'Death':'FULL','Boss2Clear':'FULL','ActionLimit':'FULL-prefix','NativeFailure':'unresolved'}[status]
 if status=='NativeFailure':
  assert not old and v is None and z is None
  y=[None]*3
 else:
  y=z['y'];assert z['battles']==q['battles']
  assert all((None if q['metrics'][k]=='?'else q['metrics'][k])==u for k,u in zip(('clear1','reach2','clear2'),y)),(r[0],y,q['metrics'])
  assert valid==all(k is not None for k in y)
 return dict(seed=r[0],source='BV8'if old else role,ref=r,read=q,part=v,audit=z,y=y,status=status,ok=valid)
def verify_files(d):
 r=d['ref'];p=(V if d['source']=='BV8'else U)/r[2]
 assert p.stat().st_size==r[4]and fh(p)==r[3]
 if d['part']:
  for f in d['part']['files'].values():resolve(f)
 else:
  from collector import issue
  assert r==issue(d['source'],d['seed'])
def ensure(role,items,offset):
 seeds=[a['seed']for a in items]
 assert len(seeds)==len(set(seeds)) and seeds==[r['seed']for r in plan(role)[offset:offset+len(items)]]
 assert all(x['seed']==x['ref'][0]and x['read']['hash']==x['ref'][3]and x['ok']==(x['status']in ('Death','Boss2Clear'))for x in items)
class Chain:
 def __init__(self,role):
  self.role=role;self.base=identity(role);self.tip=self.base;self.blocks=[];self.keys=[];self.n=0;self.invalid=[]
  for p in sorted((U/'blocks'/role).glob('*.gz')):
   assert p==self.path()
   z=read(p)
   assert z['parent']==self.tip and z['root']==self.base and z['role']==role and z['offset']==self.n
   assert z['release']==self.issue_digest(len(z['records']))
   self.append(p,z['records'])
  if self.blocks:
   for d in load(self.blocks[-1])['records']:verify_files(d)
  p=U/'issued'/role
  assert len(list(p.glob('*.json')))in [len(self.blocks),len(self.blocks)+1]
 def path(self):return U/'blocks'/self.role/f'{self.n:06d}.gz'
 def issue_digest(self,n,new=False):
  p=U/'issued'/self.role/f'{self.n:06d}.json'
  j=plan(self.role)[self.n:self.n+n];assert n==len(j)and 1<=n<=BATCH
  v=dict(parent=self.tip,offset=self.n,seeds=[x['seed']for x in j],root=self.base)
  if new:put(p,v)
  assert read(p)==v
  return fh(p)
 def append(self,p,items):
  ensure(self.role,items,self.n)
  for i,x in enumerate(items):
   if x['ok']:self.keys.append([len(self.blocks),i])
   else:self.invalid.append([self.n+i,x['seed'],x['status'],x['y']])
  self.n+=len(items);self.blocks.append(bind(p));self.tip=self.blocks[-1]['hash']
 def publish(self,items,issue,start,wall):
  check_identity()
  assert self.issue_digest(len(items))==issue
  ensure(self.role,items,self.n)
  path=self.path();assert not path.exists()
  z=dict(role=self.role,root=self.base,parent=self.tip,offset=self.n,release=issue,records=items,wall=wall,start=start,at=now(),resources=safe())
  put(path,z)
  self.append(path,items)
  event('block',role=self.role,block=self.blocks[-1],count=self.n,qualified=len(self.keys))
 def summary(self):return dict(n=self.n,qualified=len(self.keys),unresolved=len(self.invalid),head=self.tip,blocks=len(self.blocks))
def snapshot(name,chains,keys):
 if (U/'snapshots'/(name+'.gz')).exists():return
 blocks=[];roles=[];shifts={}
 for c in chains:
  roles.append(c.role);shifts[c.role]=len(blocks);blocks.extend(c.blocks)
 worlds=[[shifts[c.role]+k[0],k[1]]for c,k in keys]
 assert len(worlds)==len(set(tuple(x)for x in worlds))and worlds
 n=min(len(worlds),1)
 path=U/'snapshots'/(name+'.gz')
 put(path,dict(schema='OD1-index/v1',identity=fh(U/'identity.json'),name=name,roles=roles,blocks=blocks,worlds=worlds))
 event('snapshot',file=bind(path),worlds=len(worlds))
def split(c,name):snapshot(name,[c],[(c,x)for x in c.keys])
def weave(old,new):
 out=[];i=j=0
 for t in range(1,TARGET+1):
  if (t*len(old.keys)+TARGET//2)//TARGET>i:
   out.append((old,old.keys[i]));i+=1
  elif j<len(new.keys):
   out.append((new,new.keys[j]));j+=1
  else:break
 return out
def export(chains):
 dev,old,new=chains
 for c in chains:
  if c.n==len(plan(c.role))and c.keys:split(c,c.role)
 n=len(old.keys)+len(new.keys)
 assert n<=TARGET
 if old.n==len(plan(old.role)):
  joint=weave(old,new)
  for k in CUTS:
   if k<=len(joint):snapshot('n'+str(k),[old,new],joint[:k])
  if n==TARGET:split(new,'fresh')
 for k in CUTS[:-1]:
  if n>=k:
   snapshot('interim'+str(k),[old,new],([(old,r)for r in old.keys]+[(new,r)for r in new.keys])[:k])
def summary(chains,state):
 n=sum(len(c.keys)for c in chains[1:])
 z=dict(at=now(),state=state,target=TARGET,qualified=n,remaining=TARGET-n,roles={c.role:c.summary()for c in chains},snapshots=sorted(p.stem for p in (U/'snapshots').glob('*.gz')),resources=health())
 put(U/'progress.json',z,replace=True)
 print(now(),state,[(c.role,c.n,len(c.keys))for c in chains],flush=True)
