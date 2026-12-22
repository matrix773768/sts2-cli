"""Cold, independent ordering and queue dispatch checks on an a priori first pair per environment."""
from solve import *
def run():
 codecheck('submitted');models=controllers()
 from scipy.special import expit
 t=time.monotonic();out=[]
 for label,panel in [('test','strong'),('test','weak'),('deep','strong')]:
  deep=label=='deep';cases=names(label)
  for i,c in enumerate(cases):
   z=load(answer(c,panel));pub,net=public(c,panel,label)
   count=0;expanded=0
   if not deep:fixed=ties(pub);cls=classify(net['lib'])
   else:tie=deep_ties(pub)
   for j in [0,1]:
    x,y=pub['x'][j],pub['y'][j]
    if deep:
     ctx,_=deep_static(x,y,net)
     for h,m in enumerate(MULTI):
      a=deep_rank(*ctx[3:],net,m,tie,True)
      r=int(z['rank'][j,h])or 512
      assert np.array_equal(a[:r],z['ids'][j,h,:r])
      expanded+=210000
      count+=1
    else:
     ctx,_=static(x,y,net,fixed,cls)
     f=features(ctx[0],y)
     for h in range(2):f=(f@net['w'+str(h)]+net['b'+str(h)]).clip(0)
     vals=expit((f@net['w2']+net['b2'])[:,0])
     inv=np.argsort(fixed)
     order=np.lexsort((inv,-(vals[quad[:,0]]+vals[quad[:,1]])))
     for h in range(3):
      q=order[cls[order]==h][:512]
      assert np.array_equal(z['queue'][j,h,:len(q)],q)
     expanded+=len(order)
     for h,arm in enumerate(MAINS):
      cap=512 if arm in BASE or (j==0 and h in (4,5,6))else 32
      r,a=online(ctx,models[h],cap)
      b=int(z['rank'][j,h])
      assert (b if b<=cap else 0)==r
      assert np.array_equal(a[0],z['ids'][j,h,:cap])
      assert np.array_equal(a[2],z['lane'][j,h,:cap])
      assert np.allclose(a[1],z['feedback'][j,h,:cap],atol=1e-7,rtol=0)
      count+=1
   out.append(dict(env=c,label=label,panel=panel,first=2,checks=count,sort_units=expanded))
   if (i+1)%8==0:progress('rank-'+label+'-'+panel,i+1,len(cases),t,'second_rank.py')
 table('rank-audit',out)
if __name__=='__main__':
 with job('online-reference'):run()
