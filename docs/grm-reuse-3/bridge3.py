"""Descriptive, post-seal bridge from role scores to admission, and cost accounting. No model choice."""
from base import *
parent()
from reference import A,T,L,evaluate
def labels(gold):
 b=len(gold);used=np.zeros((b,8));out=np.zeros((b,8,8,3))
 for i,x in enumerate(gold):
  triple,right=L[x//5];left,t,_=T[triple]
  used[i,t]=1
  for v in (left,right):
   a,c,op=A[v];used[i,a]=used[i,c]=1
   out[i,a,c,0]=out[i,c,a,0]=1
   out[i,a,c,1]={3:1,4:0}.get(op,.5);out[i,c,a,1]=1-out[i,a,c,1]
  a,c,_=A[left];out[i,[a,c],t,2]=1
 return used,out
def audit_targets():
 ids=set();stats=[];masks=[]
 for tag in ('train','dev','main'):
  for c in names(tag):
   d=load(path('private',c));p=load(path('public',c));n=len(p['id'])
   assert not ids.intersection(set(d['id']))and np.array_equal(p['id'],d['id'])
   ids.update(d['id'])
   a,b=labels(d['gold'])
   assert (a.sum(1)==5).all()
   group=set(d['parent'][d['layer']<3])
   for h in group:
    mask=d['parent']==h
    assert sorted(d['layer'][mask])==[0,1,2]and len(set(d['origin'][mask]))==1
   if tag=='train':
    v=load(path('training_labels',c))
    assert np.array_equal(v['active'],a)and np.array_equal(v['pair'],b)
    for i,g in enumerate(d['gold']):assert np.array_equal(evaluate(p['x'][i],'L',g),p['y'][i])
   else:assert not path('training_labels',c).exists()
   stats.append(dict(tag=tag,env=c,questions=n,triplets=len(group),unfamiliar=(d['layer']==3).sum(),exposures=n*16 if tag=='train'else 0))
   if tag!='main':continue
   z=load(path('roles/main',c));t=load(path('trace/main',c))
   upper=np.triu_indices(8,1)
   for h,k in enumerate(z['labels']):
    dose,s,m=k.split('/');assert dose=='1024'
    j=int(s);ix=4*j+ARMS.index(m)
    act=z['active'][h].astype('f8');pair=z['pair'][h].astype('f8')
    scores=((pair[:,:, :,0]+pair[:,:, :,0].transpose(0,2,1))*.5)[:,upper[0],upper[1]]
    truth=b[:,upper[0],upper[1],0]
    pick=lambda x,y,r:np.take_along_axis(y,np.argsort(-x,kind='stable')[:,:r],1).sum(1)
    ht=pick(act,a,5);pt=pick(scores,truth,2);quality=1/(1+np.exp(-act))
    for g in ('MV','IMVU',*LAYERS):
     take=np.isin(d['layer'],[LAYERS.index(i)for i in g])
     mean=lambda x:x[take].mean()
     masks.append(dict(env=c,arm=m,seed=SEEDS[j],layer=g,n=take.sum(),active_brier=mean((quality-a)**2),recall5=mean(ht/5),top5=mean(ht==5),
       recall2=mean(pt/2),both=mean(pt==2),joint=mean((pt==2)&(ht==5)),admission=mean(t['admitted'][:,ix]),rate=mean(t['valid'][:,ix])))
 table('roles-exam',masks);table('target-book',stats)
def paid():
 # All 128 prefixes already paid, no new solver calls. Compare common attainable expected totals.
 z=get_np(X/'main.npz')
 a=z['data'];assert not a[...,3].any()
 rows=[];summary=[]
 for group in ['MV','IMVU']:
  ix=np.isin(z['layer'],[LAYERS.index(q)for q in group]);y=a[ix]
  for k in range(1,129):
   for j,name in enumerate(ARMS):
    r=y[:,:,j,0];held=y[:,:,j,1];ok=(r>0)&(r<=k)&(held==128);paid=np.where((r>0)&(r<=k),r,k)
    rows.append(dict(layer=group,arm=name,k=k,n=r.size,win=ok.sum(),paid=paid.sum(),rate=ok.mean(),mean=paid.mean()))
  for ref in K:
   cap=min(u['paid']for u in rows if u['layer']==group and u['k']==ref)
   for name in ARMS:
    a0=max((u for u in rows if u['layer']==group and u['arm']==name and u['paid']<=cap),key=lambda u:u['k'])
    summary.append(dict(reference=ref,cap=cap,**a0))
 table('checks-frontier',rows);table('matched-checks',summary)
if __name__=='__main__':
 with job('bridge'):
  codecheck('submission');audit_targets();paid();print(now())
