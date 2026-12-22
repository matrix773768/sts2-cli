"""Separate dev-only validation. Shared capacity choice locked without test access."""
from develop import *
def choose():
 assert not any(file('public',k).exists()for side in ('test','deep') for k in names(side))
 scores=[];seen=[];start=time.monotonic()
 for j,c in enumerate(names('dev')):
  a=load(file('dev-run',c));v=load(file('private',c))
  assert np.array_equal(a['id'],v['id'])
  if j==0:
   labels=a['labels'].tolist();total=np.zeros(len(labels),int)
  assert a['labels'].tolist()==labels
  b=np.zeros(a['sel'].shape,bool)
  for i,s in enumerate(a['sel'].T):
   unique,index=np.unique(s,return_inverse=True)
   valid=[idx>=0 and np.array_equal(vector(v['vx'][i],4,idx),v['vy'][i])for idx in unique]
   b[:,i]=np.array(valid)[index]
  total+=b.sum(1)
  for label,row,ranks in zip(labels,b,a['first']):
   seen.append(dict(env=c,model=label,n=len(row),hit=row.sum(),compatible=(ranks>0).sum(),calls=np.where(ranks,ranks,32).sum()))
  if j%8==0 or j==23:progress('dev-score',j+1,24,start,'select_dev.py')
 data=dict(zip(labels,total.tolist()))
 opt=min(GRID,key=lambda w:(-data['W'+''.join(map(str,w))],sum(w),w[::-1]))
 curves=[]
 for n in SIZES:
  for m in ('S','A','M'):
   counts=[data[f'{m}{i}-{n}']for i in range(5)]
   curves.append(dict(trees=n,arm=m,n=2304*5,success=sum(counts),rate=sum(counts)/(2304*5),perseed=' '.join(map(str,counts))))
 best=min(SIZES,key=lambda n:(-sum(t['success'] for t in curves if t['arm']in ('A','S')and t['trees']==n),n))
 summary=dict(at=now(),grid_012=opt,trees=best,dev=data,trace=table('development',seen),curves=table('learning',curves),train=fh(X/'tables/coverage.csv'))
 signed('selection',dict(**summary,files=filegroup('develop.py select_dev.py plan.json')))
 print(opt,best,[(a,data[a])for a in ('R','N','H','W'+''.join(map(str,opt)))],[(v['arm'],v['trees'],round(v['rate'],5))for v in curves])
if __name__=='__main__':
 with job('dev-validation'):choose()
