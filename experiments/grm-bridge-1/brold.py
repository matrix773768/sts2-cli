"""BV8 source-chain, four-action and supervision audit before new allocation."""
from brbase import *
@lru_cache(None)
def inventory():
 assert fh(V/'inventory.json.gz')==read(V/'closed.json')['inventory']
 return read(V/'inventory.json.gz')['files']
def old(path):
 p=V/path;data=p.read_bytes();assert inventory()[path]==[len(data),sha(data)],path
 return orjson.loads(gzip.decompress(data) if path.endswith('.gz')else data)
def query(a,t):
 import public8
 w=a['world']
 r=next(x for x in w['rows']if x['step']==t)
 v=next(x for x in a['query']if x['step']==t)
 q=public8.query(w,r,v);assert sig(q)==v['hash']
 return q
def check(a,s,t=None,i=None):
 from od_models import qualify
 w=a['world'];assert a['seed']==s==w['world'] and a['verified']and a['verification']=='FULL'and not a['model']
 assert a['proof']['actual']and a['proof']['outside']and a['arm']=='L'
 for k in 'bc':
  c=a['proof']['counts'];assert c.get(k+'_submitted',0)==c.get(k+'_passed',0)
 assert a['status']in ('Death','Boss2Clear','ActionLimit')
 for m in a['model_requests']:
  if m['kind']=='card'and m['step']!=t:assert m['choice']==m['base']
 if t is not None:
  q=query(a,t);assert qualify(q)=='candidate'
  D=q['decision'];assert [c['id']for c in D['candidates']]==list(range(4))
  assert a['forced']==(None if i==D['base']else [t,i,sig(q)])
  r=next(r for r in w['rows']if r['step']==t)
  assert r['action']==w['tape'][t]==i
  assert all(r['ov_post'][k]==v for k,v in D['candidates'][i]['projection'].items())
  return q
def receipt(ref,r):
 s,arm,path,h,size=ref[:5]
 assert inventory()[path]==[size,h]and s==r['seed']and arm==r['arm']=='L'and h==r['hash']and path==r['path']
 assert r['verification']==('FULL'if r['status']!='ActionLimit'else 'FULL-prefix')
def group(i):
 p=U/'audit'/f'{i:05d}.gz'
 if p.exists():return read(p)
 import bv,public8
 K=f'{i:05d}.gz'
 docs=[old(f'blocks/training/{j:05d}.gz')for j in [i,i+64]]
 d=old('blocks/branch-training/'+K);verified=old('branch-verified/training/'+K)
 plan=old('branch/training/'+K)
 assert d['identity']==sig(plan['tasks'])and plan['roots']==[z['root']for z in verified]
 rc={}
 for block in docs+[d]:
  for v,r in zip(block['refs'],block['receipts'],strict=True):
   receipt(v,r);rc[v[2]]=(v,r)
 pool=[];results=[]
 for block in docs:
  for v in block['refs']:
   pool.append(dict(seed=v[0],source=v[3],block=i,path=v[2],size=v[4]))
 for z in verified:
  r=z['root'];s=r['seed'];t=r['step'];ends=[];labels=[]
  for ix,m in enumerate(z['ends']):
   name=m['file'];v,rec=rc[name];a=old(name)
   assert m['status']==a['status']==rec['status']and a['signature']==m['signature']==rec['signature']
   q=check(a,s,t,ix)
   assert q['decision']['base']==r['action']and sig(q)==r['query']and sig(a['world']['tape'][:t])==r['prefix']
   if ix==r['action']:assert v[3]==r['source']
   labels.append(None if m['status']=='ActionLimit'else int(m['status']=='Boss2Clear'))
   ends.append(v[:5])
  results.append(dict(seed=s,step=t,block=i,base=r['action'],query=r['query'],prefix=r['prefix'],act=q['public']['act'],refs=ends,eligible=i>=3584,mask=[int(x is not None)for x in labels]))
 put(p,dict(pool=pool,roots=results))
 return read(p)
def audit():
 a=old('reservation.json')['roles'];train=a['training'][:11776]
 assert len(set(train))==len(train)
 for k,v in a.items():
  if k!='training':assert not set(train).intersection(v),k
 with ProcessPoolExecutor(3)as pp:
  t=time.monotonic();zs=[]
  for j,b in enumerate(pp.map(group,range(0,11776,128)),1):
   zs.append(b)
   if j%10==0 or j==92:update('audit',j,92,t)
 roots=[r for z in zs for r in z['roots']];pool=[r for z in zs for r in z['pool']]
 assert [v['seed']for v in pool]==train
 d=ROOT/'bv-diag-1/main/public/training'
 excluded={int(x.name.split('-')[0])for x in d.glob('*.gz')};assert excluded<=set(train[:3584])
 assert len({r['seed']for r in roots})==len(roots)==1104
 tab('history',[{k:v for k,v in r.items()if k!='refs'}for r in roots])
 print(len(pool),len(excluded),len(roots),sum(r['eligible']for r in roots),now())
 put(U/'old.gz',dict(pool=pool,roots=roots))
 tag('history',dict(old=bind(U/'old.gz'),donorPublished=len(excluded),quarantine=3584,usable=sum(r['eligible']for r in roots),blocks=len(zs),other='11776+ outside closed learning window',learn=fh(EXP/'outer-bv-8/results/learning-lock.json')))
if __name__=='__main__':
 with job():audit()
