"""Independent reconstruction of sampled pretraining labels. No imports from the neural code or the reference generator."""
from lineage3 import *
def verify_section(y,z):
 n,m=y.shape
 # Integer row and column identity never serve as a feature. Hidden edges use -1.
 assert np.array_equal(z['parent']<0,z['col']<0)
 x=z['x'];i,j=np.where(z['parent']>=0);p=z['parent'][i,j];c=z['col'][i,j]
 assert np.all(p<m)and np.all(j!=p)
 assert np.all(x[i,j,c]!=x[i,p,c])and np.all((x[i,j]!=x[i,p]).sum(1)==1)
def check_sample(tag,j,a,k):
 z=load(path(f'samples/{tag}/{j}/{a}',k))
 private=load(path(f'lineage/{tag}/{j}/{a}',k))
 f=private['formula'];n=len(f);assert (f[:,0]<3).all()
 q=len(z['lengths']);b=n//q;assert b==256
 count=0;points=0;cursor=0;marked=0;records=0
 # 16 rows of tasks in every generated minibatch, all lengths, families and monitoring periods.
 for i,m0 in enumerate(z['lengths']):
  m=int(m0);take=np.arange(0,b,16)+i%16;idx=i*b+take;g=f[idx]
  h=cursor+np.arange(m)+take[:,None]*m;cursor+=m*b
  x=z['x'][h];y=z['y'][h].astype('i4');assert np.array_equal(evalfn(g,x),y)
  verify_section(y,{v:z[v][h]for v in ['x','parent','col']})
  assert np.sum((z['parent'][cursor-m*b:cursor].reshape(b,m)>=0).any(1))<=b//2
  marked+=int((z['parent'][h]>=0).any(1).sum())
  syntax=np.zeros((len(g),8))
  for v,t in enumerate(g):
   for w in t[1:3 if t[0]==0 else 5]:syntax[v,w]=1
   assert z['pair'][idx[v],t[1],t[2],0]==1
  assert np.array_equal(z['active'][idx],syntax)
  bg=z['bg'][idx];columns=z['which'][idx];values=z['new'][idx]
  answers=[]
  for mask in range(4):
   p=bg.copy()
   for j0 in range(2):
    if (1<<j0)&mask:np.put_along_axis(p,columns[:,:,j0:j0+1],values[:,:,j0:j0+1],2)
   answers.append(evalfn(g,p))
  s,t,u,v=answers
  assert np.array_equal(z['change'][idx],np.stack([t-s,u-s,v+s-u-t],2))
  p,r,c=z['links'][idx].transpose(2,0,1)
  assert (0<=p).all()and (p<m).all()and (0<=r).all()and (r<m).all()
  jj=np.arange(len(g))[:,None];xx=x[jj,p].copy();yy=x[jj,r].copy()
  va=np.take_along_axis(xx,c[:,:,None],2);vb=np.take_along_axis(yy,c[:,:,None],2)
  np.put_along_axis(xx,c[:,:,None],vb,2);np.put_along_axis(yy,c[:,:,None],va,2)
  sa=evalfn(g,xx);sb=evalfn(g,yy)
  truth=np.stack([va[:,:,0]!=vb[:,:,0],abs(sa-y[jj,r]),abs(sb-y[jj,p]),sa-y[jj,p],sb-y[jj,r]],2)
  assert np.array_equal(truth,z['cmp'][idx])
  count+=len(g);points+=m*len(g);records+=int(truth[:,:,0].sum())
 assert cursor==len(z['x'])
 return dict(stage=k+1,j=j,arm=a,selected=count,total=n,observation_rows=points,marked=marked,interventions=count*8,compare_valid=records)
def run(tag,j):
 data=[]
 for i in range(8):
  for a in 'FG':data.append(check_sample(tag,j,a,i))
 table('labels-'+tag+str(j),data)
 print(now(),tag,j,sum(v['selected']for v in data))
if __name__=='__main__':
 with job('label-audit-'+'-'.join(sys.argv[1:])):
  for h in sys.argv[2:]:run(sys.argv[1],int(h))
