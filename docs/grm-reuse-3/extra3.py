"""Descriptive contrasts only. No choice between variants based on held-out data."""
from base import *
import selectstats as st
def target():
 z=get_np('main.npz');r=st.rates(z)
 b=st.draw(len(z['env']));out=[]
 for k,x in r.items():
  for g,ix in st.split(z).items():
   for left,right in [('F','E'),('F','D'),('D','E')]:
    stats=st.summary(x[:,:,:,ARMS.index(left)],x[:,:,:,ARMS.index(right)],ix,b)
    out.append(dict(k=k,layer=g,contrast=left+'-'+right,**stats))
 table('exploratory',out)
def generic():
 z=get_np('analysis24.npz');f=z['family'];n=len(f)
 groups={'all':np.ones(n,bool),'seen':f<3,**{str(i):f==i for i in range(5)},'3_clean':(f==3)&z['clean'],'4_clean':(f==4)&z['clean']}
 rows=[]
 for g,mask in groups.items():
  if not mask.any():continue
  means={a:z['brier'][i::2][:,mask].mean(0)for i,a in enumerate('FG')}
  means.update({a+'-freq':z['frequency'][i::2][:,mask].mean(0)for i,a in enumerate('FG')})
  means['constant']=z['constant'][mask]
  trials=[('G','F'),('G','G-freq'),('F','F-freq'),('G','constant'),('F','constant')]
  u=np.stack([means[l]-means[r]for l,r in trials],1);blocks=[]
  # Resample entire generated tasks conditional on the fixed training identities. Hold family counts fixed.
  generator=rng('descriptive-only','R24',g)
  for j in range(50):
   s=np.zeros((200,len(trials)))
   for k in np.unique(f[mask]):
    a=u[f[mask]==k]
    s+=a[generator.integers(len(a),size=(200,len(a)))].sum(1)
   blocks.append(s/len(u))
  lo,hi=np.percentile(np.concatenate(blocks),[2.5,97.5],axis=0)
  for j,(left,right)in enumerate(trials):
   rows.append(dict(group=g,lhs=left,rhs=right,tasks=len(u),avg=means[left].mean(),base=means[right].mean(),delta=u[:,j].mean(),low=lo[j],high=hi[j]))
 table('analysis-contrasts',rows)
if __name__=='__main__':
 with job('description'):
  codecheck('submission');target();generic()
