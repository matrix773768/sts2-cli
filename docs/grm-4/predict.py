from learn import *
from play import *
def path(k):return OUT/'formal'/f'{k:03d}'
def compact(rows):
 data=[];index=[]
 for z in rows:
  if z not in data:data.append(z)
  index.append(data.index(z))
 return [index,data]
def row(obs,j):return obs[1][obs[0][j]]
def freeze_catalog(model):
 ks=sorted(model.best)
 return savearr(OUT/'train/cache.npz',keys=np.array([[*k[0],*k[1:]]for k in ks]),best=np.array([model.best[k]for k in ks]),probs=np.array([np.pad(model.prob[k],((0,0),(0,20-model.prob[k].shape[1])))for k in ks]),grammar=np.array(sorted(model.vectors)),enc=np.array([model.vectors[g]for g in sorted(model.vectors)]))
def infer():
 p=read('plan.json')
 assert all(fh(k)==h for k,h in p['inputs'].items())
 model=Frozen()
 times=[];bounds=[]
 for k,(g,c) in enumerate(groups()):
  q=path(k)
  t0=time.perf_counter()
  pairs,_=panel(g,c)
  model.prepare(itertools.chain.from_iterable(pairs))
  warm=time.perf_counter()-t0
  t=time.perf_counter()
  main=[compact(committee(pair,model.apis))for pair in pairs]
  full=time.perf_counter()-t
  t=time.perf_counter()
  route=[compact(committee(pair,model.apis,'route'))for pair in pairs]if k<32 else []
  rt=time.perf_counter()-t
  for i,a in enumerate(model.apis):
   bounds.append(dict(group=k,seed=SEEDS[i],index=37,**bounded(pairs[37],a)))
  times.append(dict(group=k,family=g,actor=c,sec=full,route_sec=rt if route else None,warm=warm,hz=3584/full,hash=put(q/'pred.gz',main),route_hash=put(q/'route.gz',route),**guard()))
  if k%8==0:print(now(),k,c,round(3584/full),flush=True)
 tab('infer',times);tab('bounds',bounds)
 put('prediction-lock.json',dict(cache=freeze_catalog(model),vector_count=len(model.vectors),query_count=len(model.best),file=fh('predict.py'),timings=fh('tables/infer.csv'),lock=fh('train-freeze.json'),at=now()))
if __name__=='__main__':
 with job('predict'):infer()
