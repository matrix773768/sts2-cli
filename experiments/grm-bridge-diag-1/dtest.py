"""No source-world input. Synthetic masks, net sign, skip, census and scoring path."""
from db import *
import dscore as s
from dridge import loss
def test():
 # Equal roots: four valid keys contribute 2, one valid key contributes 4.
 n=3;y=np.zeros((n,4,4));y[1,1:,1]=np.nan;y[2,:,3]=np.nan;pred=np.zeros_like(y);pred[0,:,:3]=2;pred[1,:,:3]=4
 np.testing.assert_equal(loss(pred,y),[2,4,np.nan]);assert np.nanmean(loss(pred,y))==3
 assert s.ci([0,0])['low975']==0
 arms=['X','X+O_8','X+H0_8','X+S_8']
 def get(k,v):
  raw0=[];out={}
  for i in range(n):
   if k=='menu':
    labels=[[0,j,str(l),[0,0]if np.isfinite(y[i,j,l])else None]for j in range(4)for l in range(4)]
    t=[[dict(hp='actual'if j%2==0 else 'full',room=['ordinary','boss'][j//2],enc='fixture')for j in range(4)]]
   else:
    labels=[[g,j,l,[m,0]]for g in range(4)for j in range(2)for l,m in zip(['A0','S0','Ah','Sh','Ar','Sr'],[8,9,2,7,4,5])];t=[]
   raw0.append(dict(i=i,seed=i,labels=labels,base=2,targets=t,take=0,distinct=4))
  for a in arms:
   out[a]=dict(net=pred if a=='X' else np.zeros_like(pred),pick=np.zeros(n,int),growth=np.zeros((n,4)),opportunity=np.zeros((n,4)))
  return raw0,out
 fields={};s.get=get;s.put=lambda *a:None;s.tab=lambda k,rs:fields.update({k:rs})
 with np.errstate(all='ignore'):
  m,p=s.menu([]);g,q=s.growth([])
 assert p[0]['n']==2 and p[0]['improvement']==3 and p[1]['improvement']==0
 assert g['zeroGrowth']==4 and g['zeroOpportunity']==0
 assert m['four']==1 and m['keys']==5 and m['eligible']==3
 print('PASS scoring fixtures')
if __name__=='__main__':test()
