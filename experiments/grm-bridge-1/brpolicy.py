"""Inference from a sealed bundle. Does not import training data code."""
from brbase import *
from brfeatures import *
from brmath import validate
def project(q):
 import public8 as pub
 d=q['decision'];p=pub.visible(q)
 assert [c['id']for c in d['candidates']]==[0,1,2,3] and d['candidates'][-1]['action'].endswith('None }')
 return dict(pre=p,states=[dict(p,**o['projection'])for o in d['candidates']],seen=q['seen'],progress=pub.progress(p,q['nodes']))
def linear(x,z,key):return x@z[key+'.weight'].T+z[key+'.bias']
def forward(x,z,cond=None):
 a=np.tanh(linear(x,z,'enc.0'));b=np.tanh(linear(a,z,'enc.2'))
 y=linear(b,z,'direct')
 if cond is None:return y
 v=np.broadcast_to(b[:,None],(*cond.shape[:2],4,64))
 c=np.broadcast_to(cond[:,:,None],(*v.shape[:3],DIM))
 return y,linear(np.tanh(linear(np.concatenate([v,c],-1),z,'aux.0')),z,'aux.2')
def probability(q):return 1/(1+np.exp(-q))
class Player:
 def __init__(self,k):
  self.mode=k;file=U/f'models/{k}/index.json';self.identity=fh(file)
  if k=='fit'and (X/'confirm.json').exists():assert self.identity==lock('confirm')['identity']
  m=read(file);self.meta=m
  p=X/f'pressure-{k}.json';assert fh(p)==m['pressure']
  self.table=read(p);self.owner=defaultdict(list)
  self.programs=unbind(m['library'])['network']
  for item in self.programs:
   assert item['id']==sig([VERSION,item['expr']])and validate(item['expr'])[0]==item['nodes']
  for arm in ARMS[1:]:
   for s in m['seeds']:
    p=U/f'models/{k}/{arm}-{s}.npz';assert bind(p)in m['models']
    with np.load(p,allow_pickle=False)as z:
     self.owner[arm].append({l:z[l].astype(float)for l in z.files if '.'in l})
     self.norm=(z['mu'],z['sd']);self.stats=z['stats']
 def encode(self,views,arm,cache=True):
  x,stat=gather(views,self.programs,self.table,arm,cache=cache)
  return mask(normalize(x,self.norm),arm).astype(float),stat
 def eval(self,v,arm):
  start=time.perf_counter_ns();x,t=self.encode([v],arm)
  y=np.stack([forward(x,z)[0]for z in self.owner[arm]])
  assert np.isfinite(y).all()
  p=probability(y[:,:,0]);avg=p.mean(0);act=int(np.argmax(avg))
  return dict(choice=act,scores=avg.tolist(),ensemble=p.tolist(),outputs=y.mean(0).tolist(),features=sha(x.tobytes()),ns=time.perf_counter_ns()-start,calls=t['unique']if t else 0,hits=t['hits']if t else 0)
 def choose(self,q,k):
  if k=='L':return dict(choice=q['decision']['base'],passthrough=True)
  return self.eval(project(q),k)
class Cold(Player):
 def check(self,q,m,k):
  if k=='L':
   assert m['choice']==m['base'] and m['passthrough'];return
  from brpanel import public
  x,_=self.encode([public(q)],k,cache=False);assert sha(x.tobytes())==m['features']
  rows=[]
  for z in self.owner[k]:
   u=x[0,::-1].copy()
   for l in ['enc.0','enc.2','direct']:
    u=np.einsum('nj,ij->ni',u,z[l+'.weight'],optimize=False)+z[l+'.bias']
    if l!='direct':u=np.tanh(u)
   rows.append(u[::-1])
  y=np.stack(rows);s=.5+.5*np.tanh(y[:,:,0]/2)
  np.testing.assert_allclose(m['outputs'],y.mean(0),rtol=0,atol=3e-10)
  np.testing.assert_allclose(m['ensemble'],s,rtol=0,atol=3e-10)
  np.testing.assert_allclose(m['scores'],s.mean(0),rtol=0,atol=3e-10)
  assert m['choice']==int(np.argmax(m['scores']))==int(s.mean(0).argmax())
def cold(k):
 p=Player(k);records=[]
 with np.load(U/f'tensors/{k}-network.npz',allow_pickle=False)as x:
  c=x['c'][:8]
  for a in ARMS[1:]:
   y=mask(normalize(x['x'][:8],p.norm),a).astype(float)
   for z,s in zip(p.owner[a],p.meta['seeds']):
    h,o=forward(y,z,c)
    with np.load(U/f'models/{k}/{a}-{s}.npz',allow_pickle=False)as r:
     err=max(abs(r['sample']-h).max(),abs(r['auxiliary']-o).max())
    assert err<.0001
    records.append(dict(arm=a,seed=s,maxAbs=float(err)))
 tab('cold-'+k,records)
 print(k,p.identity,len(records),max(r['maxAbs']for r in records))
if __name__=='__main__':
 with job():cold(sys.argv[1])
