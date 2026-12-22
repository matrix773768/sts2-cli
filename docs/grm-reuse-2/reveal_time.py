"""Descriptive timing only. Reuse the sealed answers to the original queries. No new label."""
from aux import follow
from common import *
def replay():
 sign=codecheck('submission');rows=[]
 for c in names('active'):
  path0=path('pred/active',c);assert sign['active'][c]==fh(path0)
  z=load(path0);p=load(path('public',c))
  for i in range(len(p['id'])):
   mat=z['matrix'][i];live=(mat[:,:4]==p['y'][i]).all(1)
   for h in ([1,0]if i%2 else [0,1]):
    seen=[]
    def getrow(a,b,j):
     assert (a,b,j)==(i,h,z['choice'][i,h,len(seen)])
     seen.append(j)
     return int(z['revealed'][i,h,len(seen)-1])
    t=time.perf_counter_ns()
    out=follow(i,h,getrow,z['tie'][i],live,mat[:,4:],h)
    d=time.perf_counter_ns()-t
    for k,v in zip(('out','revealed','choice'),out):assert np.array_equal(v,z[k][i,h])
    rows.append(dict(env=c,question=i,policy=h,ns=d))
 table('active-compute',rows)
 for h in (0,1):print(h,sum(x['ns']for x in rows if x['policy']==h)/1.e9)
if __name__=='__main__':
 with job('reveal-cost'):replay()
