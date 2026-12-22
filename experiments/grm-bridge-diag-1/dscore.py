"""One frozen denominator. Average within each world before any cross-model contrast."""
from db import *
from dridge import loss
PRIMARY=[('X','X+H0_8'),('X+O_8','X+S_8')]
EXTRA=[('X+S_8','X+H0_8'),('X+H0_8','X+Hplus_14'),('X+R_8','X+S_8'),('X+Sstar_8','X+T_8'),('X+O_8','X+F_8'),('X+F_8','X+R_8'),('X','X+S_8'),('X','X+T_8'),('X','X+O_96'),('parent-X','parent-M'),('parent-M','early-M'),('parent-X','early-X'),('X+Sstar_96','X+T_96'),('X','X+Hplus_14'),('X','X+O_8'),('X','X+S_96')]
def ci(v):
 v=np.asarray(v,float);v=v[np.isfinite(v)]
 if not len(v):return dict(n=0)
 k=np.random.default_rng(12222026);sample=v[k.integers(0,len(v),size=(10000,len(v)))].mean(1)
 a,b,c,d=np.quantile(sample,[.0125,.025,.975,.9875])
 return dict(n=len(v),improvement=v.mean(),low95=b,high95=c,low975=a,high975=d)
def avg(x,axis=None):
 n=np.isfinite(x).sum(axis=axis);return np.nansum(x,axis=axis)/np.where(n,n,np.nan)
def predrows(k):
 out={}
 for b in lock('predictions')['batches']:
  if b['k']!=k:continue
  a=unbind(b['ref'])
  for t,j in enumerate(a['slots']):
   assert j not in out
   out[j]={name:{q:v[t]for q,v in z.items()}for name,z in a['arms'].items()}
 return out
def get(k,v):
 raw0=[a for a in v if a['k']==k and a['labels']]
 z=predrows(k);assert set(z)=={r['i']for r in raw0}and len(set(r['seed']for r in raw0))==len(raw0)
 return raw0,{m:{h:np.asarray([z[r['i']][m][h]for r in raw0])for h in a}for m,a in z[raw0[0]['i']].items()}
def pairtable(dct,tag,extra=()):
 w=[]
 for a,b in [*PRIMARY,*EXTRA,*extra]:
  if a in dct and b in dct:w.append(dict(endpoint=tag,reference=a,alternative=b,primary=int(tag=='net' and (a,b)in PRIMARY),**ci(dct[a]-dct[b])))
 return w
def menu(v):
 raw0,pr=get('menu',v);n=len(raw0);y=np.full((n,4,4),np.nan);death=y.copy()
 fields=[];kinds=[];hp=[];en=[];base=np.array([x['base']for x in raw0])
 for i,r in enumerate(raw0):
  for g,k,name,out in r['labels']:
   if out:y[i,k,int(name)],death[i,k,int(name)]=out
  ts=r['targets'][0];kinds.append([t['room']for t in ts]);hp.append([t['hp']for t in ts]);en.append([t['enc']for t in ts])
 good=np.isfinite(y).all(2);full=good.all(1);legal=np.isfinite(y[:,:,:3]-y[:,:,3:])
 strata={'complete4':np.broadcast_to(full[:,None],good.shape)}
 for vec in [np.array(kinds),np.array(hp)]:
  for k in np.unique(vec):strata[k]=vec==k
 x=np.arange(n)[:,None];j=np.arange(4)[None,:]
 real=lambda pick:avg(np.where(good,y[x,j,pick[:,None]],np.nan),1)
 legacy=real(base);skip=real(np.full(n,3))
 scores=[];sens=[];allm={};fixed={'L':legacy,'skip':skip};deploy={'L':legacy,'skip':skip};paironly={};chosen={};primary=[]
 for m,r in pr.items():
  p=r['net'];assert p.shape==y.shape and np.isfinite(p).all()
  a=p-y;diff=abs(a[:,:,:3]-a[:,:,3:]);sel=loss(p,y);allm[m]=sel
  est=p[:,:,:3]-p[:,:,3:];truth=y[:,:,:3]-y[:,:,3:]
  paironly[m]=avg(avg(diff,2),1)
  fixed[m]=real(r['pick']);chosen[m]=p.argmin(2)
  deploy[m]=avg(np.where(good,y[x,j,chosen[m]],np.nan),1)
  scores.append(dict(model=m,n=int(np.isfinite(sel).sum()),mae=avg(sel),all4=avg(sel[full]),allPairs=avg(paironly[m]),flatPairs=avg(diff),absolute=avg(avg(np.where(good,abs(a).mean(2),np.nan),1)),fixedNet=avg(fixed[m]),relativeL=avg(legacy-fixed[m]),switch=(r['pick']!=base).mean(),skip=(r['pick']==3).mean(),givenNet=avg(deploy[m]),sign=avg(avg(avg(np.where((truth!=0)&good[:,:,None],(est*truth>0)*1.,np.nan),2),1)),deltaRms=np.sqrt(avg(est**2)),deathBrier=avg((r['death']-death)**2)if 'death'in r else None))
  for s,ix in strata.items():
   b=avg(np.where(ix&good,np.mean(diff,2),np.nan),1)
   sens.append(dict(model=m,stratum=s,n=np.isfinite(b).sum(),completeKeys=(ix&good).sum(),mae=avg(b)))
  if m in ('X','X+H0_8','X+O_8','X+S_8','X+T_8','X+Sstar_8','X+Hplus_14','X+R_8','X+F_8','X+O_96','parent-X','parent-M','parent-Phi'):
   for i,r0 in enumerate(raw0):
    for b in range(4):
     primary.append([r0['seed'],r0['i'],b,m,y[i,b].tolist(),p[i,b].tolist(),int(r['pick'][i]),int(base[i]),kinds[i][b],hp[i][b],en[i][b]])
 for i,r in enumerate(raw0):
  fields.append(dict(seed=r['seed'],index=r['i'],keys=good[i].sum(),pairs=legal[i].sum(),L=legacy[i],skip=skip[i],**{m:float(q[i])if np.isfinite(q[i])else None for m,q in allm.items()}))
 pairs=pairtable(allm,'net')+pairtable(paironly,'legal')+pairtable({k:np.where(full,v,np.nan)for k,v in allm.items()},'four')
 for tag,q in [('fixed',fixed),('conditioned',deploy)]:pairs.extend(pairtable(q,tag,[('L',k)for k in allm]))
 zero=loss(np.zeros_like(y),y);pairs.append(dict(endpoint='net',reference='zeroDelta',alternative='X',primary=0,**ci(zero-allm['X'])))
 noise=[]
 for a0 in [np.array(kinds),np.array(hp)]:
  for s in np.unique(a0):
   pick=(a0==s)&good
   noise.append(dict(stratum=s,n=pick.any(1).sum(),keys=pick.sum(),zeroMAE=avg(avg(np.where(pick,abs(y[:,:,:3]-y[:,:,3:]).mean(2),np.nan),1))))
 tab('noise',noise);tab('independent',scores);tab('sensitivity',sens);tab('world_errors',fields)
 put(X/'menu-evidence.gz',primary,8)
 # Split-key consistency is a mixture of resource/enemy heterogeneity and battle noise.
 t=y[:,:,:3]-y[:,:,3:];first=avg(np.where(good[:,:2,None],t[:,:2],np.nan),1);last=avg(np.where(good[:,2:,None],t[:,2:],np.nan),1)
 ok=np.isfinite(first+last)
 return dict(eligible=n,complete=int(good.any(1).sum()),four=int(full.sum()),keys=int(good.sum()),legal=int(legal.sum()),zeroMAE=avg(zero),splitRoomCorrelation=np.corrcoef(first[ok],last[ok])[0,1],Lnet=avg(legacy),skipNet=avg(skip)),pairs
def growth(v):
 raw0,pr=get('growth',v);t=np.array([x['take']for x in raw0]);n=len(t);idx=np.arange(n)
 data=[];evidence=[];rows=[];pair=[];q=[]
 for r in raw0:
  a={(g,j,b):-v[0]for g,j,b,v in r['labels']if v is not None}
  def d(g,j,b):return a[g,j,'A'+b]-a[g,j,'S'+b]
  x0=[[d(g,j,'0'),d(g,j,'h'),d(g,j,'r')]for g in range(4)for j in range(2)]
  a0,b0,c0=np.array(x0).T;data.append([np.mean(b0-a0),np.mean(c0-a0),np.mean(b0)])
  evidence.append([r['seed'],r['i'],r['take'],r['distinct'],x0]);q.append(np.mean((b0-a0).reshape(4,2),0))
 y=np.array(data)
 for j,tag in enumerate(['growth','opportunity','endpoint']):
  z={};z['zero']=abs(y[:,j])
  for name,r in pr.items():
   if tag not in r:continue
   p=r[tag][idx,t];a=y[:,j];z[name]=abs(p-a)
   rows.append(dict(model=name,target=tag,n=n,mae=z[name].mean(),zero=abs(a).mean(),r=np.corrcoef(a,p)[0,1]if p.std()>1e-10 and a.std()>0 else None,sign=np.mean(p[a!=0]*a[a!=0]>0),mean=a.mean(),estimate=p.mean()))
  pair+=pairtable(z,tag,[('zero',k)for k in z if k!='zero'])
 for i,r in enumerate(raw0):evidence[i].append({m:{h:float(r0[h][i,t[i]])for h in ('growth','opportunity','endpoint') if h in r0}for m,r0 in pr.items()})
 put(X/'growth-evidence.gz',evidence,8);tab('growth',rows)
 return dict(n=n,suffix=Counter(str(x['distinct'])for x in raw0),splitKeyR=np.corrcoef(np.array(q).T)[0,1],zeroGrowth=abs(y[:,0]).mean(),zeroOpportunity=abs(y[:,1]).mean()),pair
def main():
 lock('holdout');a=lock('measured');assert a['pred']==fh(X/'predictions.json')
 v=unbind(a['data']);m,p1=menu(v);g,p2=growth(v);tab('paired_scores',p1+p2)
 tag('scores',dict(menu=m,growth=g,main=p1[:2],measured=fh(X/'measured.json')))
 print(lock('scores'))
if __name__=='__main__':
 with job():main()
