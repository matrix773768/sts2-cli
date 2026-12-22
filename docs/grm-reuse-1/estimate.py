"""Environment-clustered estimators frozen before entry to formal environments."""
from contest import *
AUX=('R','S','W','M','N','H')
WEIGHTS=((1/3,1/3,1/3),(.80,.15,.05),(.2,.6,.2),(.05,.15,.80))
def units(m):
 return ('S','A','M') if m=='test' else MULTI
def index(m,label):
 if label=='deep':return [MULTI.index(m)]
 return [MAINS.index(m)]*5 if m in BASE else [MAINS.index(m+str(i))for i in range(5)]
def matrix(label,version):
 axes=MULTI if label=='deep'else MAINS
 vectors=[]
 for e in names(label):
  a=results(e,version);n=len(a)//len(axes)
  assert all(t['m']==axes[i%len(axes)]and t['case']==a[i-i%len(axes)]['case'] and t['layer']==a[i-i%len(axes)]['layer']for i,t in enumerate(a))
  assert len({row['case']for row in a})==n
  b=np.asarray([[t[k] for k in ('first','ok','layer','form','failure')]for t in a],dtype='i4').reshape(n,len(axes),5)
  rank_order=np.argsort(-b[:,0,2],kind='stable')
  if label=='test':assert np.bincount(b[:,0,2]).tolist()==[48]*3
  else:assert np.bincount(b[:,0,2]).tolist()==[32,96]
  vectors.append(b[rank_order])
 return np.stack(vectors)
def success(x,k):return (x[...,0]>0)&(x[...,0]<=k)&(x[...,1]==1)
def interval(d,draw):
 samples=d[draw].mean(1);left,right=np.quantile(samples,[.025,.975])
 delete=(sum(d)-d)/(len(d)-1)
 return dict(pp=d.mean()*100,low=left*100,high=right*100,min_drop=delete.min()*100,max_drop=delete.max()*100,positive=int((d>0).sum()),flat=int((d==0).sum()),negative=int((d<0).sum()))
def effects(a,b,label,draw,key):
 # a and b shape [env, problem, identity]
 d=a.astype(int)-b
 counts=dict(n=a.size,first=a.sum(),second=b.sum(),gain=(a&~b).sum(),loss=(~a&b).sum(),unresolved=0)
 per=d.mean(2).mean(1)
 return dict(**key,**counts,**interval(per,draw),worst=per.mean()*100,best=per.mean()*100)
def main():
 codecheck('freeze')
 assert js('scored.json')['technical']==0 and not Path('unblind.json').exists()
 comps=[];rates=[];reweighted=[];layers=[];env=[];artifacts={};effect_by_seed=[]
 for label,version,tag in [('test','strong','standard'),('test','weak','weak'),('deep','strong','B')]:
  x=matrix(label,version);a_line=label=='test';n=len(x)
  draw=np.random.default_rng(820242).integers(n,size=(10000,n))
  artifacts[tag]=save_np(X/(tag+'.npz'),data=x)
  arms=('N','H','R','W','S','A','M')if a_line else MULTI
  cases=(2,1,0)if a_line else (1,0)
  for k in K:
   hits=success(x,k)
   for m in arms:
    indices=index(m,label);ix=indices if len(set(indices))>1 else indices[:1]
    out=hits[:,:,ix];t=x[:,:,ix];found=(t[...,0]>0)&(t[...,0]<=k)
    for name in ('all',)+cases:
     mask=np.ones_like(out)if name=='all'else (t[...,2]==name)
     s=out[mask];cost=np.where(found,t[...,0],k)[mask]
     rates.append(dict(panel=tag,k=k,arm=m,layer=name,n=s.size,hit=s.sum(),rate=s.mean(),calls=cost.sum(),mean=cost.mean(),false_match=(found&~out&mask).sum(),miss=(~found&mask).sum(),alternate=(out&mask&(t[...,3]==0)).sum(),invalid=t[...,4][mask].sum()))
    if k==32:
     for i,c in enumerate(names(label)):
      env.append(dict(panel=tag,env=c,arm=m,n=out[i].size,hit=out[i].sum(),rate=out[i].mean()))
    if a_line and k==32:
     by=out.reshape(n,3,48,-1).mean((2,3))
     for w in WEIGHTS:reweighted.append(dict(panel=tag,arm=m,w2=w[0],w1=w[1],w0=w[2],rate=np.mean(by@w)))
   for alt in AUX if a_line else ('one','random','mask'):
    target='A'if a_line else 'true'
    a=hits[:,:,index(target,label)];b=hits[:,:,index(alt,label)]
    d=dict(panel=tag,k=k,arm=target,relative=alt)
    comps.append(effects(a,b,label,draw,d))
    if k!=32:continue
    for layer in cases:
     scope=x[:,:,0,2]==layer
     shape=(n,-1,a.shape[2])
     layers.append(effects(a[scope].reshape(shape),b[scope].reshape(shape),label,draw,dict(**d,layer=layer)))
    for j in range(a.shape[2]):
     effect_by_seed.append(effects(a[:,:,j:j+1],b[:,:,j:j+1],label,draw,dict(**d,identity=SEEDS[j] if a_line else 'single')))
 for name,data in [('effects',comps),('rates',rates),('mixture',reweighted),('paired-layers',layers),('by-environment',env),('paired-seeds',effect_by_seed)]:
  artifacts[name]=table(name,data)
 core=[v for v in comps if v['k']==32]
 put('unblind.json',dict(at=now(),hashes=artifacts,scored=fh('scored.json'),contrasts=core))
 for row in core:print(row['panel'],row['relative'],round(row['pp'],4),round(row['low'],4),round(row['high'],4),row['gain'],row['loss'])
if __name__=='__main__':
 with job('unblind'):main()
