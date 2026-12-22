"""Adversarial call-boundary tests. Only engineering pilots enter this module."""
from dispatcher import *
from fit import read_forests
from solve import process,compare
from unittest import TestCase
def test():
 t=time.monotonic()
 a=TestCase();c=names('pA')[0];z=load(file('public',c))
 net=load(file('models/strong',c));fixed=ties(z);l=classify(net['lib'])
 small={k:v[:4]if k!='nonce'else v for k,v in z.items()if k in ('id','x','y','nonce')}
 model=read_forests(24);policies=[strategy(m,[2,1,4],model) for m in MAINS]
 start=process(small,net,policies,False)
 order=[1,3,2,0];back=np.argsort(order)
 altered={k:v[order]if k!='nonce'else v for k,v in small.items()};altered['id']=np.array([201,11,0,87])
 altered.update(gold=np.array([99999]*4),kind=np.arange(4),vx=np.zeros((4,8,128)))
 rerun=process(altered,net,policies,False)
 for k in ['rank','ids','feedback','lane','queue','length','shadow']:
  assert np.array_equal(start[k],rerun[k][back])
 online_checks=0;first=0
 for i,(x,y)in enumerate(zip(small['x'],small['y'])):
  ctx,_=static(x,y,net,fixed,l)
  for h,q in enumerate(policies):
   r,out=online(ctx,q,32)
   actual=start['rank'][i,h]
   assert (actual if actual<=32 else 0)==r
   for k,v in zip(('ids','feedback','lane'),out):assert np.allclose(start[k][i,h,:32],v,atol=1e-7)
   online_checks+=1
  for j in range(5):
   h=5+j*3
   assert MAINS[h][0]=='A'and start['lane'][i,h,0]==start['lane'][i,h+1,0]
   first+=1
  # Poison next unpaid verifier rows at every queue position beyond prefix.
  for cap in (1,5,11):
   q=policies[5];out=buffer(cap);b=act(ctx,q,out,cap,True)
   mask=np.zeros_like(ctx[2])
   for j in range(3):
    n=int((out[2]==j).sum());mask[j,:n]=ctx[2][j,:n]
   modified=list(ctx);modified[2]=mask
   again=buffer(cap);assert act(modified,q,again,cap,True)==b
   assert all(np.array_equal(u,v)for u,v in zip(out,again))
 for i in (0,1,2,3,4):
  assert [run(7,3,j)for j in range(5)][i]==[10,21,3,4,0][i]
 toy=np.arange(1,9,dtype='i4')[:,None]
 # ((1+2)*3) + (4*5), ((1+2)*3) - (4*5), reverse.
 z0=next(n for n,g in enumerate(trip.tolist()) if g==[0,2,1])
 right=atoms.tolist().index([3,4,1]);u=z0*50+list(joins()[z0*50:z0*50+50,1]).index(right)
 assert [int(vector(toy,5,u*5+k)[0]) for k in range(5)]==[29,180,9,0,11]
 print('replay',online_checks,first)
 # Deliberate leakage attempts against callable ABI and candidate sequence.
 with a.assertRaises(TypeError):act(ctx,policies[0],buffer(32),32,kind=2)
 p=buffer(32);r=act(ctx,policies[2],p,32)
 with a.assertRaises(AssertionError):verify_trace(ctx,r,p[0],p[1],np.full(32,4),32)
 put('guards.json',dict(online=online_checks,matched_first=first,shuffle=True,private_poison=True,tail_grids=12,manual=[29,180,9,0,11],seconds=time.monotonic()-t))
if __name__=='__main__':
 with job('adversarial-checks'):test()
