"""Reconstruct targets and group alignment without using dataset/trainer helpers."""
from brbase import *
def run():
 proof=read(U/'attest/fit.gz')
 menus=read(U/'attest/fit-labels.gz');grow=read(U/'attest/fitGrowth-labels.gz')
 d=U/'tensors/fit-network.npz'
 with np.load(d,allow_pickle=False)as f:
  x,y,aux,cond,z,s=[f[n]for n in ('x','y','a','c','g','seeds')]
 assert (x.shape,y.shape)==((2560,4,1866),(2560,4));assert not np.isfinite(y[2048:]).any()
 for i,(a,b)in enumerate(zip(proof,menus,strict=True)):
  assert a['world']==s[i]==b['seed']
  np.testing.assert_equal(y[i],np.array(a['y'],dtype='f'))
  assert len(b['labels'])==16
  for g,j,name,label in b['labels']:
   assert g==0
   np.testing.assert_equal(aux[i,j,int(name)],np.array(label if label else [np.nan,np.nan],dtype='f'))
 assert len(grow)==512 and not np.isfinite(z[:2048]).any()
 rr=read(U/'design/fitGrowth.gz')
 for i,r in enumerate(grow):
  assert s[i+2048]==r['seed']==rr[i]['seed']
  o=defaultdict(list)
  for g,j,k,u in r['labels']:o[k].append(-u[0])
  v=np.array(o['Ah'])-o['Sh'];d0=np.array(o['A0'])-o['S0']
  target=np.full((4,2),np.nan)
  target[rr[i]['take']]=np.mean(v-d0),np.mean(v)
  np.testing.assert_equal(z[i+2048],target)
 assert len(set(s))==2048 and set(s[2048:])<=set(s[:2048])
 manifest=dict(tensor=bind(d),finite=int(np.isfinite(x).sum()),y=int(np.isfinite(y).sum()),fights=int(np.isfinite(aux[...,0]).sum()),growth=int(np.isfinite(z[...,0]).sum()))
 put(X/'matrix.json',manifest);print(manifest)
if __name__=='__main__':
 with job():run()
