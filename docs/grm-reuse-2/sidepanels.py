"""Held-out subpanels: paid observation and cumulative teaching. No test-derived update."""
from solve import *
STEPS=(0,1,2,4,8,12)
@contextlib.contextmanager
def labels(c):
 with subprocess.Popen([sys.executable,'-B','-X','utf8',str(X/'oracle.py'),c],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)as worker:
  def ask(i,h,j):
   print(i,h,j,file=worker.stdin,flush=True)
   return int(worker.stdout.readline())
  try:yield ask
  finally:
   if worker.poll()is None:print('END',file=worker.stdin,flush=True)
   assert worker.wait(timeout=15)==0
def follow(i,h,observe,order,left,predict,policy):
 result=[];labels0=[];taken=[];left=left.copy();available=order.tolist()
 for k in range(13):
  valid=np.flatnonzero(left)
  result.append((valid[0]if len(valid)else -1,len(valid)))
  if k==12:break
  if policy and len(valid)>1:
   # Ordered ties, including identical predictions.
   m=predict[valid][:,available]
   scores=(m[:,None,:]==m[None,:,:]).sum((0,1))
   loc=int(scores.argmin())
  else:loc=0
  j=available.pop(loc);value=observe(i,h,j)
  left&=predict[:,j]==value
  labels0.append(value);taken.append(j)
 return result,labels0,taken
def active(c,tree,reverse):
 a,net=access(c);key=ties(a);mem=memory(net)
 n=len(a['id']);z=trace(n,1,32)
 z.update(id=a['id'],out=np.zeros((n,2,13,2),'i4'),revealed=np.zeros((n,2,12),'i4'),choice=np.zeros((n,2,12),'i4'),
  timing=np.zeros((n,4),'f8'),tie=np.zeros((n,32),'i4'),matrix=np.zeros((n,32,36),'i4'))
 orders=np.array([rng(int(a['nonce'][1]),'pool-'+str(i)).permutation(32) for i in range(n)])
 with labels(c)as ask:
  for i in (reversed(range(n))if reverse else range(n)):
   t=time.perf_counter()
   ctx,q,p=build(tree,a['x'][i],a['y'][i],net,mem,key)
   assert act(ctx,4,q,p,z,i,0,True)==0
   t1=time.perf_counter()
   inputs=np.c_[a['x'][i],a['pool'][i]]
   ids=z['ids'][i,0];assert len(set(ids))==32
   m=np.stack([vector(inputs,5,id0)for id0 in ids])
   left=(m[:,:4]==a['y'][i]).all(1)
   z['matrix'][i]=m;z['tie'][i]=orders[i];t2=time.perf_counter()
   z['timing'][i,:2]=[t1-t,t2-t1]
   for h in range(2):
    t3=time.perf_counter()
    report=follow(i,h,ask,orders[i],left,m[:,4:],h==1)
    for k,v in zip(('out','revealed','choice'),report):z[k][i,h]=v
    z['timing'][i,h+2]=time.perf_counter()-t3
 return z
def stream(c,tree,reverse):
 a,start=access(c);key=ties(a);n=len(a['id']);z=trace(n,2,128)
 z.update(id=a['id'],timing=np.zeros((n,2,2),'f8'))
 for stage in range(n//32):
  extra=load(path('transition/'+str(stage),c))if stage else {}
  nets=[start,start|extra]
  memories=[memory(v)for v in nets]
  for loc in (reversed(range(32))if reverse else range(32)):
   i=stage*32+loc
   for j in range(2):
    t=time.perf_counter()
    ctx,q,p=build(tree,a['x'][i],a['y'][i],nets[j],memories[j],key)
    t1=time.perf_counter();r=act(ctx,4,q,p,z,i,j)
    assert 0<=r<=128
    z['timing'][i,j]=[t1-t,time.perf_counter()-t1]
 assert np.array_equal(z['ids'][:32,0],z['ids'][:32,1])
 return z
def run(label,i,step,mode):
 pilot=mode.startswith('p')
 if not pilot:codecheck('delivered')
 tree=(weights('pilot',dict(D=12,E=12),1)if pilot else locked(1))['E0']
 group=([names('pilot')[2]+'-a' if label=='active'else names('pilot')[3]]if pilot else names(label))[i::step]
 cold='cold'in mode;tick=time.monotonic()
 for j,c in enumerate(group):
  path0=path('pred/'+label,c)
  if not pilot:
   bound=js('delivered.json');assert bound['bound'][c]==[fh(pp(c)),fh(path('model',c))]
   if label=='stream':assert bound['added'][c]==[fh(path('transition/'+str(h),c)) for h in range(1,13)]
   if cold:assert js('submission.json')[label][c]==fh(path0)
  if cold or not block(path0):
   z=(active if label=='active'else stream)(c,tree,cold)
   if cold:equivalent(load(path0),z)
   else:save(path0,z,model=fh(path('model',c)))
  progress(label+'-'+mode+str(i),j+1,len(group),tick,'aux.py '+' '.join(sys.argv[1:]))
if __name__=='__main__':
 with job('small-'+'-'.join(sys.argv[1:])):run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
