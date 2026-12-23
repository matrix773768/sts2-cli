"""Read-only consumption. See DATA.md. Only features() and tensors() produce model inputs."""
from foundation import *
from copy import deepcopy
def sample(general,chosen,rng):
 assert general or chosen
 return rng.choice(chosen if chosen and (not general or rng.randrange(2))else general)
@lru_cache(8)
def _open(path,h,size):
 return load(dict(path=path,hash=h,size=size))
def cached(ref):
 return _open(ref['path'],ref['hash'],ref['size'])
class Dataset:
 def __init__(self,name):
  path=Path(name)
  if not path.is_absolute():path=U/'snapshots'/(str(name)+'.gz')
  assert path0(path).parent==U/'snapshots'
  self.hash=fh(path);self.data=read(path)
  assert self.data['schema']=='OD1-index/v1'
  assert self.data['identity']==fh(U/'identity.json')
  assert len(set(tuple(r)for r in self.data['worlds']))==len(self)
 def __len__(self):return len(self.data['worlds'])
 def record(self,i):
  j,t=self.data['worlds'][i];ref=self.data['blocks'][j];b=cached(ref)
  rec=b['records'][t]
  assert rec['ok']and b['role']in self.data['roles']
  return rec
 def audit(self,i):
  r=self.record(i)
  return deepcopy(dict(record=r,detail=cached(r['part']['files']['index'])))
 def _read(self,i,key):return cached(self.record(i)['part']['files'][key])
 def sample(self,rng):
  i=rng.randrange(len(self));l=self._read(i,'labels')
  return i,sample(l['common'],l['selected'],rng)
 def rows(self,i):return range(len(self._read(i,'labels')['index']))
 def target(self,key):
  i,r=key
  y,m=self._read(i,'labels')['supervision'][r]
  return tuple(y),tuple(m)
 def row_id(self,key):
  i,r=key
  return self.record(i)['part']['files']['inputs']['hash'],r
 def features(self,key):
  i,r=key;v=self._read(i,'inputs')
  s=dict(v['states'][r])
  s['deck']=[v['cards'][j]for j in s['deck']]
  s['nodes']=v['maps'][s.pop('map')]
  return deepcopy(s)
 def tensors(self,keys,capacity=120000):
  # Capacity never changes facts, targets, or sampling. Encode only addressed entities/maps.
  assert capacity in (120000,500000,2000000,8000000)
  from ActOne.features import Family,batch,tok
  import numpy as np
  states=[];aux=[]
  for key in keys:
   s=self.features(key)
   aux.append([s['act'],tok('region/'+s['region']),s['ascension'],int(s['boss_visible'])])
   f=Family(s['deck'],[s.pop('nodes')]);s.update(deck=list(range(len(s['deck']))),map=0)
   states.append((f,f.state(s)));f.finish()
  return (*batch(states),np.asarray(aux,dtype=np.int32))
 def supervised(self,keys,capacity=120000):
  import numpy as np
  ys,masks=zip(*(self.target(k)for k in keys))
  assert all(all(v is not None for v in y)and any(m)for y,m in zip(ys,masks))
  return self.tensors(keys,capacity),np.asarray(ys,np.float32),np.asarray(masks,np.float32)
 def hands(self,i):
  import od1_replay as replay
  r=self.record(i);ref=r['ref'];file=(V if r['source']=='BV8'else U)/ref[2]
  assert fh(file)==ref[3]
  return replay.observe(read(file),True)['hands']
def example(name='pilot',n='16'):
 ds=Dataset(name);rng=random.Random(1234);rows=[ds.sample(rng)for _ in range(int(n))]
 features,y,masks=ds.supervised(rows)
 print(name,len(ds),ds.hash,[x.shape for x in features],y.shape,masks.sum(axis=0))
if __name__=='__main__':example(*sys.argv[1:])
