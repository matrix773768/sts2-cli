"""Cross-environment conditional match models. No layer, generator key, teacher formulas or validation rows."""
from dispatcher import *
SIZES=(24,48,72)
def collect(label,start=0,step=1):
 ids=names(label)[start::step];st=time.monotonic()
 for i,c in enumerate(ids):
  f=file('exposure',c)
  if not block(f):
   net=load(file('models/strong',c));p=load(file('public',c))
   fixed=ties(p);group=classify(net['lib'])
   samples=[];elapsed=[]
   for x,y in zip(p['x'],p['y'],strict=True):
    ctx,cost=static(x,y,net,fixed,group)
    tick=time.perf_counter();points,loc,trace=expose(ctx)
    cost.append(time.perf_counter()-tick)
    samples.append((points.astype('f4'),loc,trace.astype('f4'),ctx[2]))
    elapsed.append(cost)
   data=[np.concatenate(v) if j<2 else np.stack(v)for j,v in enumerate(zip(*samples))]
   off=np.cumsum([0]+[len(x[0])for x in samples]).astype('i4')
   save(f,dict(zip(('feat','record','residual','queues'),data),offsets=off,times=np.array(elapsed)),input=fh(file('public',c)))
  if i%6==0 or i+1==len(ids):progress(f'expose-{label}-{start}',i+1,len(ids),st,'fit.py expose '+label)
def gather(label):
 xx=[];yy=[];data=[];info=[]
 for c in names(label):
  z=load(file('exposure',c));x=z['feat'];loc=z['record'];offs=z['offsets']
  assert x.shape==(len(loc),56)
  assert not np.any(x[x[:,46]==0,47:])
  f=np.arange(len(loc));sel=(loc[:,1]<12)|(rng(c,'thin').random(len(f))<1/12)
  xx.append(x[sel]);yy.append(loc[sel,2])
  for h in range(3):
   ids=loc[:,0]==h
   info.append(dict(case=c,lane=h,blocks=int(ids.sum()),paid=int(np.minimum(5,(loc[ids,3]-1)%5+1).sum()),max=int(loc[ids,3].max()),positive=int(loc[ids,2].sum()),sampled=int((sel&ids).sum()),unique=len(offs)-1))
  data.append(len(yy[-1]))
 return np.concatenate(xx),np.concatenate(yy),np.array(data),info
def pack(model,count):
 starts=[];trees=[];off=0
 for obj in model._predictors[:count]:
  tree=obj[0].nodes
  assert not tree['is_categorical'].any()
  starts.append(off)
  trees.append(np.column_stack((np.where(tree['is_leaf'],-1,tree['feature_idx'].astype('i4')),tree['num_threshold'],off+tree['left'],off+tree['right'],tree['value'])))
  off+=len(tree)
 return np.r_[starts,np.concatenate(trees).ravel()].astype('f8')
def train(x,y,ns,arm,j,iterations):
 from sklearn.ensemble import HistGradientBoostingClassifier
 tic=time.perf_counter()
 s=SEEDS[j];r=rng(s,'worlds')
 chosen=r.integers(len(ns),size=len(ns))
 counts=np.bincount(chosen,minlength=len(ns))
 # Equal cluster weights before bagging, same bag and thinning for A and S.
 weights=np.repeat(counts*ns.mean()/ns,ns)
 data=x.copy()
 mask=rng(s,'feedback-drop').random(len(x))<.20
 if arm=='S':data[:,46:]=0
 else:data[mask,46:]=0
 model=HistGradientBoostingClassifier(max_iter=iterations,max_leaf_nodes=15,learning_rate=.095,l2_regularization=1.5,min_samples_leaf=80,early_stopping=False,random_state=s)
 model.fit(data,y,sample_weight=weights)
 elapsed=time.perf_counter()-tic
 out=dict(counts=counts,dropped=np.array([len(data)if arm=='S'else int(mask.sum())]),bias=model._baseline_prediction.ravel())
 curves=[]
 for n,p in enumerate(model.staged_predict_proba(data[:800]),1):
  if n%8==0:
   prob1=p[:,1].clip(1e-12,1-1e-12);v=y[:800]
   curves.append([n,float(-(v*np.log(prob1)+(1-v)*np.log1p(-prob1)).mean())])
  if n in SIZES or n==iterations:
   tree=pack(model,n)
   for i in range(15):
    v=score(data[i].astype(float),tree,n)+out['bias'][0]
    assert abs(p[i,1]-1/(1+math.exp(-v)))<1.e-8,(i,v,p[i,1])
   out['forest'+str(n)]=tree
 out['loss']=np.array(curves)
 return out,elapsed
def fit(start=0,step=1):
 codecheck('plan')
 x,y,counts,info=gather('train');print('exposures',x.shape,y.sum(),np.bincount(y))
 if not start:table('coverage',info)
 t=time.monotonic()
 kinds=[(a,i)for i in range(5)for a in ('S','A')][start::step]
 for num,(a,i)in enumerate(kinds,1):
  path=file('schedulers',a+str(i))
  if not block(path):
   z,dt=train(x,y,counts,a,i,max(SIZES));save(path,z,seconds=dt,arm=a,index=i,n=len(y),positive=int(y.sum()))
  progress('fit-'+str(start),num,len(kinds),t,f'fit.py fit {start} {step}')
def read_forests(n,count=5):
 return {m:(load(file('schedulers',m))['forest'+str(n)],n)for j in range(count)for m in ('A'+str(j),'S'+str(j))}
if __name__=='__main__':
 cmd=sys.argv[1];args=sys.argv[2:]
 with job('learning-'+'-'.join(sys.argv[1:])):
  if cmd=='expose':collect(args[0],*map(int,args[1:]))
  else:fit(*map(int,args))
