"""Training support inference. Takes unlabelled numeric tasks, never a generation stream."""
from syntax import *
import warnings
@lru_cache(None)
def dll():
 p=OLD/'native/search.dll'
 assert fh(p)==js(P/'plan.json')['library']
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

def evidence(rec):
 freq=Counter();ctx=defaultdict(set);possible_count=np.zeros(4200,'i4')
 for j,v in enumerate(rec['vote']):
  a,b=rec['offset'][j:j+2];raw=rec['verified'][a:b]
  possible_count[np.unique(raw//25)]+=1
  if v<0:continue
  freq[v]+=1
  if b==a+1:ctx[v].add(int(raw[0]%25))
 votes=np.zeros(4200,'i4');contexts=votes.copy()
 for k in freq:votes[k]=freq[k];contexts[k]=len(ctx[k])
 return dict(votes=votes,contexts=contexts,plausible=possible_count,real=np.flatnonzero(contexts>=2).astype('i4'))
def update(prev,x,y):
 # One stable task key can have competing reports. Retain only the intersection
 # for that task. Empty intersection quarantines the task, not the whole motif.
 claim=prev.get('claim',{}).copy();quarantine=set(prev.get('quarantine',set()));issues=[]
 for i,(a,b)in enumerate(zip(x,y)):
  key=sha(a.tobytes())
  if key in claim and claim[key]!=sha(b.tobytes()):
   quarantine.add(key);issues.append(i)
  claim[key]=sha(b.tobytes())
 return dict(claim=claim,quarantine=quarantine),issues
def trace(t,n=0):
 x=np.concatenate([t['mx'],t['ax'][:16*n]])if n else t['mx']
 y=np.concatenate([t['my'],t['ay'][:16*n]])if n else t['my']
 mem,issues=update({},x,y);good=[i for i,a in enumerate(x)if sha(a.tobytes())not in mem['quarantine']]
 return np.array(good),issues
def prior(record):
 h=evidence(record)
 z=h['plausible'];a=h['votes'];b=h['contexts']
 # All consistent proposed triples are allowed. Contexts, recurrence and
 # identifiable assignments are separate evidence strengths.
 key=np.where(b>=2,9.,np.where(z>=2,5.,np.where(a>0,1.,0.)))+.12*z+.15*a+.17*b
 ids=np.flatnonzero(z)
 pairs=np.array([(s,u,k)for s in ids for k,items in enumerate(possible(int(s)))for u in items],dtype='i4').reshape(-1,3)
 best=np.full(4200,-1,'i4');edit=np.zeros(4200,'i4');cnt=np.zeros((4200,4),'i4')
 if len(pairs):
  src,dst,kind=pairs.T
  np.add.at(cnt,(dst,kind-1),1)
  # Single operation, one replacement, then several replacements, confidence first.
  bonus=np.array([0,2.4,2.4,1.45,0.])[kind]
  order=np.lexsort((src,kind,-(key[src]+bonus)))
  yes=np.unique(dst[order],return_index=True)[1]
  u=order[yes];best[dst[u]]=src[u];edit[dst[u]]=kind[u]
 h.update(confidence=key,owner=best,operation=edit,multiplicity=cnt,edges=np.array(len(pairs)))
 return h
def teach(c,stages):
 p=path('support',c);t=load(p);start=time.perf_counter();dest=path('model',c)
 if not block(dest):
  net,cost=local_fit(t['lx'],t['ly'],int(t['local']))
  tick=time.perf_counter();d=records(t['mx'],t['my'],True)[0];h=prior(d)
  net.update({'big_'+k:v for k,v in d.items()})
  net.update(h)
  assert not trace(t)[1]
  save(dest,net,seconds=[*cost,time.perf_counter()-tick],support=fh(p))
 if stages:
  orig=load(dest);rec={k[4:]:v for k,v in orig.items()if k.startswith('big_')}
  for j in range(1,stages+1):
   f=path('transition/'+str(j),c)
   if not block(f):
    tic=time.perf_counter();good,issues=trace(t,j)
    sl=slice(16*(j-1),16*j)
    add=records(t['ax'][sl],t['ay'][sl],True)[0]
    if issues:
     x=np.concatenate([t['mx'],t['ax'][:16*j]])[good]
     y=np.concatenate([t['my'],t['ay'][:16*j]])[good]
     rec=records(x,y,True)[0]
    else:
     for k,v in add.items():rec[k]=np.r_[rec[k],v[1:]+rec[k][-1]if k=='offset'else v]
    data=prior(rec);data.update({'big_'+k:v for k,v in rec.items()})
    save(f,data,seconds=time.perf_counter()-tic,issues=issues,old=fh(dest),support=fh(p))
   else:rec={k[4:]:v for k,v in load(f).items()if k.startswith('big_')}
 return time.perf_counter()-start
def group(label,start=0,step=1):
 if label!='pilot':codecheck('plan')
 if label in ['main','active','stream']:codecheck('freeze')
 items=names(label)[start::step]
 if label=='pilot'and start==0:items.append(names('pilot')[2]+'-a')
 t=time.monotonic()
 for i,c in enumerate(items):
  teach(c,12 if label=='stream'else 2 if c==names('pilot')[-1]else 0)
  if i%4==0 or i+1==len(items):progress('teach-'+label+str(start),i+1,len(items),t,'teach.py '+' '.join(sys.argv[1:]))
if __name__=='__main__':
 with job('teach-'+'-'.join(sys.argv[1:])):group(sys.argv[1],*map(int,sys.argv[2:]))
