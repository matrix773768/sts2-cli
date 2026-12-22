"""Pair utility from dense PAID training probes. Only public observations. All labels are 24-row consistency."""
from search import *
NODES=(32,64,96)
def expose(c):
 f=path('exposure',c)
 if block(f):return
 p=load(pp(c));w=load(path('model',c));key=ties(p);mem=memory(w)
 times=[];records=[];counts=[];seq=[]
 for x,y in zip(p['x'],p['y'],strict=True):
  v=static(w,mem,key,x,y,7)
  t=time.perf_counter_ns();frame,(_,_,ids)=describe(v,3);end=time.perf_counter_ns()
  labels,paid=training(v)
  assert len(ids)==len(labels)
  times.append([*v['costs'],end-t,time.perf_counter_ns()-end]);counts.append(paid)
  records.append((frame,ids,labels));seq.append(v['n'])
 data=dict(zip(('feature','index','hit'),map(np.concatenate,zip(*records))))
 data.update(calls=np.array(counts),cost=np.array(times),sizes=np.stack(seq),id=p['id'])
 save(f,data,input=fh(pp(c)),model=fh(path('model',c)))
def collect(label,i,step):
 l=names(label)[:2]if label=='pilot'else names(label)
 cases=l[i::step];t=time.monotonic()
 for j,c in enumerate(cases):
  expose(c)
  if j%3==0 or j+1==len(cases):progress('expose-'+label+str(i),j+1,len(cases),t,'learn.py '+' '.join(sys.argv[1:]))
def pack(model,count):
 starts=[];trees=[];off=0
 for obj in model._predictors[:count]:
  tree=obj[0].nodes
  assert not tree['is_categorical'].any()
  starts.append(off)
  trees.append(np.column_stack((np.where(tree['is_leaf'],-1,tree['feature_idx'].astype('i4')),tree['num_threshold'],off+tree['left'],off+tree['right'],tree['value'])))
  off+=len(tree)
 return np.r_[float(model._baseline_prediction.ravel()[0]),starts,np.concatenate(trees).ravel()].astype('f8')

def build_data(label,arm):
 rows=[];info=[];n=[]
 for c in names(label)[:2 if label=='pilot'else None]:
  a=load(path('exposure',c))
  x=a['feature'];y=a['hit'].max(1);allowed=x[:,0]<(2 if arm=='D'else 3)
  take=allowed&((y>0)|(rng(c,'samples').random(len(y))<.15))
  if arm=='D':x[:,60:]=0
  rows.append((x[take],y[take]));n.append(take.sum())
  info.append(dict(arm=arm,env=c,questions=len(a['id']),samples=take.sum(),positive=y[take].sum(),raw=allowed.sum(),paid=a['calls'].sum(),new=allowed.sum()*5-a['calls'].sum()if arm=='E'else 0))
 return (*map(np.concatenate,zip(*rows)),np.array(n),info)
def fit(label,arm,start=0,step=1):
 from sklearn.ensemble import HistGradientBoostingClassifier
 x,y,n,info=build_data(label,arm)
 if start==0:table('coverage-'+label+'-'+arm,info)
 print(arm,x.shape,y.sum())
 t=time.monotonic();models=list(range(1 if label=='pilot'else 7))[start::step]
 for num,j in enumerate(models):
  f=path('trees/'+label,arm+str(j))
  if not block(f):
   tic=time.perf_counter();cpu=time.process_time()
   s=SEEDS[j];counts=np.bincount(rng(s,'sample-worlds').integers(len(n),size=len(n)),minlength=len(n))
   wt=np.repeat(counts*n.mean()/n,n);limits=(12,)if label=='pilot'else NODES
   model=HistGradientBoostingClassifier(max_iter=max(limits),max_leaf_nodes=9 if label=='pilot'else 23,min_samples_leaf=12 if label=='pilot'else 90,learning_rate=.088,l2_regularization=1.0,early_stopping=False,random_state=s)
   model.fit(x,y,sample_weight=wt)
   data=dict(worlds=counts)
   for size,p in enumerate(model.staged_predict_proba(x[:250]),1):
    if size not in limits:continue
    u=pack(model,size);assert np.allclose(bids(x[:250],(u,size)),p[:,1],rtol=0,atol=1.e-10)
    data['tree'+str(size)]=u
   save(f,data,seconds=[time.perf_counter()-tic,time.process_time()-cpu],features=len(x),positive=int(y.sum()),seed=s)
  progress('fit-'+label+arm+str(start),num+1,len(models),t,'learn.py '+' '.join(sys.argv[1:]))
def weights(label,sizes,ns):
 output={}
 for j in range(ns):
  for method in 'DE':
   f=path('trees/'+label,method+str(j))
   z=load(f);keep=sizes[method]
   output[method+str(j)]=(z['tree'+str(keep)],keep)
 return output
if __name__=='__main__':
 args=sys.argv[1:]
 if 'pilot'not in args:codecheck('plan')
 with job('learning-'+'-'.join(args)):
  if args[0]=='expose':collect(args[1],*map(int,args[2:]))
  else:fit(args[1],args[2],*map(int,args[3:]))
