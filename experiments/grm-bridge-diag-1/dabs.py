"""Exploratory split of absolute level, menu contrast error and equal-loss contributions."""
from db import *
from dscore import get,avg,ci,PRIMARY,EXTRA
def main():
 data=unbind(lock('measured')['data']);v,pr=get('menu',data)
 n=len(v);truth=np.full((n,4,4),np.nan)
 for i,r in enumerate(v):
  for g,j,k,a in r['labels']:
   if a:truth[i,j,int(k)]=a[0]
 d=truth[:,:,:3]-truth[:,:,3:];good=np.isfinite(truth).all(2)
 def avg0(a):return avg(np.where(good,a,np.nan),1)
 def metric(r):
  e=r['net']-truth;mae=abs(e[:,:,:3]-e[:,:,3:])
  return dict(absolute=avg0(abs(e).mean(-1)),level=avg0(abs(e.mean(-1))),ties=avg0(np.where(d==0,mae,0.).mean(-1)),unequal=avg0(np.where(d!=0,mae,0.).mean(-1)),squared=avg0((mae**2).mean(-1)))
 pairs=[]
 for x,y in [*PRIMARY,*EXTRA]:
  a=metric(pr[x]);b=metric(pr[y])
  for k in a:pairs.append(dict(metric=k,reference=x,alternative=y,**ci(a[k]-b[k])))
 tab('absolute-paired',pairs)
 for r in pairs[:10]:print(r['reference'],r['alternative'],r['metric'],*[round(r[k],4)for k in ['improvement','low95','high95']])
if __name__=='__main__':
 with job():main()
