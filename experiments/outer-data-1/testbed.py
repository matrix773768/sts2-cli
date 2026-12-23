"""Engineering and failure-isolation battery. All perturbations are copies or private fixtures."""
from blocks import *
from reader import Dataset
from copy import deepcopy
import od1_replay as replay,second,reserve,views
def expect(fn):
 try:fn()
 except (AssertionError,ValueError,KeyError,OSError,EOFError,RuntimeError):return True
 raise AssertionError('negative control accepted')
def smoke(ds):
 import numpy as np
 rng=random.Random(742)
 keys=[ds.sample(rng)for _ in range(64)]
 x,y,m=ds.supervised(keys)
 assert np.isfinite(y).all()and np.isfinite(m).all()and y.shape==m.shape==(64,3)
 for capacity in [500000,2000000,8000000]:
  alt=ds.tensors(keys,capacity)
  for v,r in zip(alt,x,strict=True):assert np.array_equal(v,r)and np.isfinite(r).all()
 replay.frozen();torch=replay.torch
 with torch.inference_mode():
  result=replay.net(*[torch.from_numpy(a)for a in x[:-1]]).sigmoid()
  assert tuple(result.shape)==(64,)and torch.isfinite(result).all()and not result.requires_grad
 return dict(digest=sig([sha(b.tobytes())for b in x]+[sha(y.tobytes()),sha(m.tobytes())]),mask=m.sum(axis=0),rows=64,read=ds.hash,old_forward=sha(result.numpy().tobytes()))
def reject_tests(ds):
 from od_ids import canon
 from reader import sample
 bad={}
 old=canon(ds.record(0)['seed']);seen={old['seed'],old['low32']}
 bad['alias']=reserve.reject(seen,dict(seed=old['low32'],low32=1))and reserve.reject(seen,dict(seed=2,low32=old['seed']))
 items=load(ds.data['blocks'][0])['records']
 bad['duplicate']=expect(lambda:ensure('pilot',[items[0]]*2,0))
 bad['out_of_order']=expect(lambda:ensure('pilot',items[::-1],0))
 bad['stale']=expect(lambda:resolve(dict(bind(U/'identity.json'),hash='0'*64)))
 bad['quota']=expect(lambda:slots(32767,2))
 assert slots(32767,1)==0 and slots(32765,1)==2
 q=U/'engineering/powercut';p=q/'cut.gz.partial'
 record=raw(dict(count=64,id=ds.hash));b=gzip.compress(record,mtime=0)
 put(p,b[:-8])
 bad['truncated']=expect(lambda:gzip.decompress(p.read_bytes()))
 assert not list(q.glob('*.gz'))
 seq=Chain('pilot')
 bad['recovery']=seq.n==64 and seq.keys==ds.data['worlds'] and seq.tip==ds.data['blocks'][0]['hash']
 bad['writer_exclusive']=expect(lambda:writer().__enter__())
 bad['empty_side']=all(sample([4],[],random.Random(i))==4 and sample([],[6],random.Random(i))==6 for i in range(100))
 i=next(i for i in range(len(ds))if ds.record(i)['y']==[1,1,1])
 a=read(U/ds.record(i)['ref'][2]);w=a['world'];y=replay.observe(a,True)
 v,l,m=map(lambda k:deepcopy(ds._read(i,k)),['inputs','labels','index'])
 verify=lambda:second.rebuild(a,v,l,m,y)
 verify()
 a['proof']['actual']=False;bad['counterfeit_full']=expect(verify);a['proof']['actual']=True
 hits=[j for j,(t,k,n)in enumerate(l['index'])if k=='card'and j not in l['selected']]
 j=hits[0];s=v['states'][j];old=s['boss'];s['boss']=w['od_entries'][1]['boss'];bad['future_map']=expect(verify);s['boss']=old
 s['phase']='MapChoice';bad['next_screen']=expect(verify);s['phase']='AfterCardChoice'
 s['seed']=1;bad['forbidden_input']=expect(verify);del s['seed']
 lab=l['supervision'];backup=lab[j];lab[j]=[l['y'],[1,1,1]];bad['alternative']=expect(verify);lab[j]=backup
 h=next(j for j,(t,k,n)in enumerate(l['index'])if k=='pre'and t>=w['act2_milestones']['boss1']['step'])
 assert lab[h][1]==[0,1,1]and v['states'][h]['act']==1
 lab[h][1][0]=1;bad['transition']=expect(verify);lab[h][1][0]=0
 t,k,c=l['index'][j];r=next(r for r in w['rows']if r['step']==t)
 w2=deepcopy(a)
 for f in w2['world']['rows']:
  if f['step']>t:f['ov_pre']['hp']=-1;f['pre']['hp']=-1
 w2['world']['od_entries'][-1]['boss']='FUTURE'
 y2=deepcopy(y);y2['changes'][-1][1][1]='FUTURE'
 view=views.build(w2,dict(y,changes=y['changes']))[0]
 bad['future_invariance']=view['states'][j]==s and views.visible(y2['changes'],t)==views.visible(y['changes'],t)
 rr=next(f for f in w2['world']['rows']if f['step']==t)
 n=len(r['menu']);rr['menu'].reverse();rr['opts'].reverse();rr['action']=n-1-rr['action']
 vx,lx,_=views.build(w2,y)
 bad['permute']=vx['states'][lx['index'].index([t,'card',n-1-c])]==s
 z=next(j for j in plan('development')if j['status']=='ActionLimit')
 cap=read(V/z['ref'][2]);u=replay.observe(cap);v1,l1,m1=orjson.loads(raw(views.build(cap,u)))
 second.rebuild(cap,v1,l1,m1,u)
 assert None in l1['y']and all(x==[[None]*3,[0]*3]for x in l1['supervision'])
 l1['y']=[p or 0 for p in l1['y']]
 bad['censored_as_death']=expect(lambda:second.rebuild(cap,v1,l1,m1,u))
 assert all(bad.values()),bad
 return bad
def run():
 check_identity()
 ds=Dataset('pilot')
 detail=reject_tests(ds);test=smoke(ds)
 formal=read(U/'engineering/formal.json');assert len(formal)==8 and [r['seed']for r in formal]==[ds.record(i)['seed']for i in reversed(range(8))]
 s=Counter();n=Counter();a=Counter()
 for i in range(len(ds)):
  r=ds.record(i);m=ds.audit(i)['detail']
  s.update({k:v for k,v in r['audit'].items()if type(v)==int})
  n.update(m['counts']);a.update(m['gap'])
  s['rawBytes']+=r['ref'][4];s['compressedViews']+=sum(f['size']for f in r['part']['files'].values())
 assert s['taken']and s['projections']>s['taken']and s['menus']>s['taken']
 seconds=sum(read(U/f'engineering/part{i}.gz')['elapsed']for i in (0,32))
 rate=64/(seconds+load(ds.data['blocks'][0])['wall'])
 info=dict(negative=detail,loader=test,pilotTotals=s,phase=n,knownMissing=a,formal=bind(U/'engineering/formal.json'),coldSeconds=seconds,coldRate=rate,estimateBytes=math.ceil((s['rawBytes']+s['compressedViews'])/64*TARGET),state=safe())
 put(U/'engineering/pilot.json',info)
 print('pilot passed',len(detail),s,rate,now())
 files=['identity.json','identity.sha256','streams.json','historical.json','build.json','observer.json','snapshots/pilot.gz','engineering/pilot.json','engineering/formal.json','engineering/part0.gz','engineering/part32.gz']+['queue/'+x+'.gz'for x in ['legacy','development','rejected']]
 files+=[read(U/'streams.json')['rule']['path']]
 code={f.name:fh(f)for f in [*HERE.glob('*.py'),HERE/'tape.rs']}
 code.update({'handoff/'+p.name:fh(p)for p in H.iterdir()if p.is_file()})
 z=dict(identity=fh(U/'identity.json'),inputs={f:fh(U/f)for f in files},code=code,
        workers='fresh 10+2+2+2; reuse 4+3+3; 128 initial; gather all before publish',
        views='Public state at pre t, post t+1, AfterCardChoice at t+1/4. Boss from od_visible(). Inputs, events and metadata are separate objects.')
 put(U/'release.sha256',put(U/'release.json',z)+'  release.json\n')
 check_identity()
