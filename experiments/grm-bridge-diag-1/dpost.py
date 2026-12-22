"""Exploratory post-score checks. No refit, threshold search or new outcomes."""
from db import *
from dscore import get,avg,ci
def summarize():
 data=unbind(lock('measured')['data']);src,pr=get('menu',data);n=len(src)
 y=np.full((n,4,4),np.nan);dead=y.copy()
 for i,r in enumerate(src):
  for g,j,b,v in r['labels']:
   if v is not None:y[i,j,int(b)],dead[i,j,int(b)]=v
 t=y[:,:,:3]-y[:,:,3:];valid=np.isfinite(y).all(2)
 wt=np.broadcast_to((1/valid.sum(1))[:,None,None]/(n*3),t.shape)*valid[:,:,None]
 assert abs(wt.sum()-1)<1e-10
 m=wt>0;zero=t==0;death=(dead[:,:,:3]==1)&(dead[:,:,3:]==1);survive=(dead[:,:,:3]==0)&(dead[:,:,3:]==0)
 rows=[];ps=[];cases=[];w=wt[m];u=t[m]
 def total(a):return np.sum(np.where(m,a,0.)*wt)
 def mean(a):return (a*w).sum()
 def root(a):return avg(np.where(valid,a.mean(2),np.nan),1)
 for name,z in pr.items():
  p=z['net'];d=p[:,:,:3]-p[:,:,3:];v=d[m];e=abs(t-d)-abs(t)
  b=d[m];x=root(e);sq=root((d-t)**2-t**2)
  out=ci(-x);r=ci(-sq)
  rows.append(dict(model=name,tiesCost=total(zero*e),deadTies=total(death*e),nonzeroCost=total((~zero)*e),totalCost=total(e),zeroMAE=mean(abs(u)),direction=mean((u*v>0)*1.)/mean((u!=0)*1.),truthMean=mean(u),predMean=mean(v),predAbs=mean(abs(v)),r=np.corrcoef(u,v)[0,1],mse=mean((v-u)**2),zeroMSE=mean(u*u),maeGain=out['improvement'],maeLow=out['low95'],maeHigh=out['high95'],mseGain=r['improvement'],mseLow=r['low95'],mseHigh=r['high95']))
  if name in ['X','X+H0_8','X+O_8','X+S_8','X+T_8','X+Hplus_14','early-X','parent-M','parent-X']:
   for k,mask in [('doubleDeath',death),('bothAlive',survive),('deathFlip',~(death|survive)),('ties',zero),('nonzero',~zero),('absGE5',abs(t)>=5)]:
    group=m&mask;ps.append(dict(model=name,subset=k,n=group.sum(),weighted=wt[group].sum(),trueAbs=total(t.__abs__()*group)/wt[group].sum(),mae=total(abs(t-d)*group)/wt[group].sum(),excess=total(e*group)))
   for k,sel in [('lost',np.argmax(x)),('gain',np.argmin(x))]:
    cases.append(dict(model=name,kind=k,seed=src[sel]['seed'],slot=src[sel]['i'],predicted=raw(d[sel]).decode(),actual=raw(t[sel]).decode(),extra=float(x[sel])))
 tab('error-decomposition',rows);tab('error-slices',ps);tab('examples',cases)
 print({k:float(total(a))for k,a in [('ties',zero),('bothDie',death),('survive',survive),('anyGain',t<0)]})
 for r in rows:
  if r['model']in ['X','X+S_8','X+H0_8','X+O_8','X+T_8']:print(r['model'],[round(float(r[k]),4)for k in list(r)[1:]])
if __name__=='__main__':
 with job():summarize()
