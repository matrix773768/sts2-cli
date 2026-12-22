"""Blind dev decisions. No validation inputs here."""
from fit import *
GRID=list(itertools.product(range(1,6),repeat=3))
def run():
 codecheck('plan')
 all_models={n:read_forests(n)for n in SIZES}
 labels=[];policies=[]
 for w in GRID:policies.append(strategy('W',w,{}));labels.append('W'+''.join(map(str,w)))
 for m in BASE[:3]:policies.append(strategy(m,UNIT,{}));labels.append(m)
 for n,pack0 in all_models.items():
  for method in MAINS[4:]:
   policies.append(strategy(method,UNIT,pack0));labels.append(method+'-'+str(n))
 t=time.monotonic();ids=names('dev')
 for j,c in enumerate(ids):
  path=file('dev-run',c)
  if not block(path):
   net=load(file('models/strong',c));pub=load(file('public',c))
   fixed=ties(pub);cls=classify(net['lib'])
   first=np.zeros((len(labels),len(pub['x'])),dtype='i4');sel=np.full_like(first,-1)
   for h,(x,y) in enumerate(zip(pub['x'],pub['y'])):
    ctx,_=static(x,y,net,fixed,cls)
    out=buffer(32)
    for i,m in enumerate(policies):
     loc=act(ctx,m,out,32)
     assert loc>=0
     first[i,h]=loc
     if loc:sel[i,h]=out[0][loc-1]
   save(path,dict(first=first,sel=sel,labels=np.array(labels),id=pub['id']))
  if j%4==0 or j==len(ids)-1:progress('dev-run',j+1,len(ids),t,'develop.py')
if __name__=='__main__':
 with job('dev-run'):run()
