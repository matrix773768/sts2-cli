"""Training support inference. Takes unlabelled numeric tasks, never a generation stream."""
from syntax import *
import warnings
@lru_cache(None)
def dll():
 p=TMP/'search.dll'
 if (X/'plan.json').exists():assert fh(p)==js(X/'plan.json')['library']
 return ctypes.CDLL(str(p))
def ptr(x):
 assert x.flags.c_contiguous and x.dtype in ('i4','f8'),(x.dtype,x.shape)
 return ctypes.c_void_p(x.ctypes.data)
def narrow(z,x,y,table):
 v=np.empty(len(table)+2,'i4')
 dll().narrow(len(table),ptr(table),ptr(z),ptr(x),ptr(y),ptr(v))
 assert 0<v[1]<=v[0]
 return int(v[0]),v[2:2+v[1]].copy()
def records(lx,ly,nested):
 table=chain() if nested else trip
 offsets=[0];ids=[];counts=[];winners=[];examples=[];single=Counter();contexts=defaultdict(set)
 for x,y in zip(lx,ly,strict=True):
  z=atom_values(x)
  leaf=three_values(z,x) if nested else z
  fit,keep=narrow(leaf,x,y,table)
  counts.append(fit);ids.extend(keep);offsets.append(len(ids))
  group=np.unique(table[keep,0])
  w=int(group[0]) if len(group)==1 else -1
  winners.append(w)
  if w<0:continue
  single[w]+=1
  if nested:
   if len(keep)==1:contexts[w].add(tuple(map(int,table[keep[0],1:])))
  else:examples.append((features(z[:,:24],y[:24]),w))
 return dict(offset=np.array(offsets,'i4'),verified=np.array(ids,'i4'),fit=np.array(counts,'i4'),vote=np.array(winners,'i4')),examples,single,contexts
def local_fit(lx,ly,key):
 from sklearn.neural_network import MLPClassifier
 from sklearn.exceptions import ConvergenceWarning
 tic=time.perf_counter()
 net,data,freq,_=records(lx,ly,False)
 spent=time.perf_counter()-tic
 r=np.random.default_rng(key)
 train=[]
 for z,pos in data:
  neg=r.choice(np.delete(np.arange(140),pos),12,replace=False)
  train.append(z[np.r_[pos,neg]])
 lib=np.array([v for v in sorted(r.permutation(140),key=lambda k:-freq[k])if freq[v]>0][:10],'i4')
 net.update(lib=lib,frequency=np.array([freq[i]for i in range(140)],'i4'))
 if not data:
  # No identifiable examples. No zero-vote padding. All fragment scores tie.
  assert not len(lib)
  for j,(p,q)in enumerate(((15,24),(24,12),(12,1))):net[f'w{j}']=np.zeros((p,q));net[f'b{j}']=np.zeros(q)
  net['loss']=np.empty(0)
 else:
  labels=np.tile([1]+[0]*12,len(train));samples=np.concatenate(train)
  model=MLPClassifier(hidden_layer_sizes=(24,12),random_state=key,max_iter=35,batch_size=128,learning_rate_init=.004,n_iter_no_change=50)
  with warnings.catch_warnings():
   warnings.simplefilter('ignore',ConvergenceWarning);warnings.simplefilter('ignore',UserWarning)
   model.fit(samples,labels)
  assert model.n_iter_==35
  for j in range(3):
   net[f'w{j}']=model.coefs_[j]
   net[f'b{j}']=model.intercepts_[j]
  net['loss']=np.array(model.loss_curve_)
  assert np.allclose(prob(samples,net),model.predict_proba(samples)[:,1],atol=1e-12,rtol=0)
 return net,[spent,time.perf_counter()-tic-spent]
def nested_fit(mx,my,net,key):
 start=time.perf_counter()
 z,_,freq,ctx=records(mx,my,True)
 real=sorted(k for k,ct in freq.items()if ct>=2 and len(ctx[k])>=2)
 seen=set(net['lib']);random_bank=[];r=rng(key,'control')
 def group(i):return int(atoms[trip[i,0],2]),int(trip[i,2]),int(trip[i,0]in seen)
 pool=defaultdict(list)
 for v in r.permutation(len(trip)):pool[group(v)].append(v)
 for i in real:random_bank.append(pool[group(i)].pop())
 assert len(real)==len(set(random_bank))
 net.update({'big_'+k:v for k,v in z.items()})
 net.update(real=np.asarray(real,'i4'),random=np.asarray(random_bank,'i4'),votes=np.array([freq[i]for i in range(4200)],'i4'),contexts=np.array([len(ctx[i])for i in range(4200)],'i4'))
 return time.perf_counter()-start
def learn(p,weak):
 idx=p['weak'].astype(bool) if weak else slice(None)
 k=int(p['nonce'][0])
 net,times=local_fit(p['lx'][idx],p['ly'][idx],k)
 if 'mx'in p:times.append(nested_fit(p['mx'],p['my'],net,k))
 return net,times
def panels(label):return ('strong','weak') if label in ('test','pA')else ('strong',)
def shelf(label):
 if label in ('test','deep'):codecheck('freeze')
 reg=codecheck('issued-'+label)
 t=time.monotonic();ids=names(label)
 for i,c in enumerate(ids):
  src=file('public',c);assert fh(src)==reg['hashes'][c][0]
  p=load(src)
  for panel in panels(label):
   dest=file('models/'+panel,c)
   if not block(dest):
    net,seconds=learn(p,panel=='weak')
    save(dest,net,seconds=seconds,source=fh(src),student=fh(X/'student.py'))
  if (i+1)%6==0 or i in (0,len(ids)-1):progress('teach-'+label,i+1,len(ids),t,'student.py '+label)
if __name__=='__main__':
 for label in sys.argv[1:]:
  with job('teach-'+label):shelf(label)
