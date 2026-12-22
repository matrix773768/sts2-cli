"""Posthoc semantic accounting. No generator import. Function keys never enter representation or ranking."""
from base import *
def binary(a,b,k):
 r=np.empty_like(a)
 for i in range(5):
  m=k==i
  if m.any():
   x,y=a[m],b[m]
   if i==0:r[m]=x+y
   elif i==1:r[m]=x*y
   elif i==2:r[m]=np.minimum(x,y)
   elif i==3:r[m]=(x-y).clip(min=0)
   else:r[m]=(y-x).clip(min=0)
 return r
def evalfn(f,x):
 assert f.shape[1]==9 and x.shape[-1]==8
 a,b,c,d=[x[np.arange(len(f)),:,col].astype('i4')for col in f[:,1:5].T]
 k=f[:,0];op,r,s,t=f[:,5:].T;h=binary(a,b,op);out=h.copy()
 for z in range(1,5):
  j=k==z
  if not j.any():continue
  if z==1:out[j]=binary(binary(h[j],c[j],r[j]),d[j],s[j])
  if z==2:out[j]=np.where(d[j]>=t[j,None],h[j],t[j,None]+c[j])
  if z==3:out[j]=binary(h[j],binary(c[j],d[j],r[j]),s[j])
  if z==4:out[j]=a[j]//(b[j]+1)+c[j]
 return out
def canonical(row):
 k,a,b,c,d,u,v,w,t=row
 x,y,z,h=[('v',int(r))for r in (a,b,c,d)]
 def merge(op,l,r):
  if op>=3:return ('d',l,r)if op==3 else ('d',r,l)
  name='amp'[op];items=[]
  for e in (l,r):
   if e[0]==name:items.extend(e[1:])
   else:items.append(e)
  return (name,*sorted(items))
 if k==4:return ('floorplus',x,y,z)
 ab=merge(u,x,y)
 if k==0:return ab
 if k==1:return merge(w,merge(v,ab,z),h)
 if k==2:return ('if',h,int(t),ab,z)
 if k==3:return merge(w,ab,merge(v,z,h))
 raise ValueError
@lru_cache(None)
def renamed(k,repeat,u,v,w,t):
 return min(canonical((k,a,b,c,a if repeat else d,u,v,w,t))for a,b,c,d in itertools.permutations(range(4)))
def reduce_rows(f):
 a=f.astype('i8');fam=a[:,0]
 a[fam==0,3:5]=0;a[fam==4,4:8]=0
 a[np.isin(fam,[0,2]),6:8]=0
 a[fam!=2,8]=0
 return a
def code(f):return np.ravel_multi_index(reduce_rows(f).T,(5,8,8,8,8,5,5,5,9))
@lru_cache(None)
def challenge():
 return rng('audit','function-overlap').integers(0,10,(256,8),dtype='i4')
def tokens(f):
 formal=[];anonymous=[];fp=[]
 for r in reduce_rows(f).tolist():
  k,a,b,c,d,u,v,w,t=r
  formal.append(canonical(r))
  anonymous.append(renamed(k,k==1 and a==d,u,v,w,t))
 for i in range(0,len(f),1024):
  sl=f[i:i+1024]
  a=evalfn(sl,np.broadcast_to(challenge(),(len(sl),256,8)))
  fp.extend(hashlib.sha256(row.tobytes()).digest()for row in a)
 return formal,anonymous,fp
def degeneracy(f):
 n=len(f);x=np.broadcast_to(challenge(),(n,256,8));y=evalfn(f,x)
 constant=(y.max(1)==y.min(1))
 listed=np.zeros((n,8),bool);index=np.arange(n)
 for k,seen in enumerate([np.ones(n,bool),np.ones(n,bool),f[:,0]!=0,np.isin(f[:,0],[1,2,3])]):
  listed[index[seen],f[seen,k+1]]=True
 changed=np.empty_like(listed)
 for j in range(8):
  x1=x.copy();x1[:,:,j]=(x1[:,:,j]+1+index[:,None]%9)%10
  changed[:,j]=(evalfn(f,x1)!=y).any(1)
 assert not (changed&~listed).any()
 return constant,(listed&~changed).any(1),listed,changed
def counts(j,arm):
 from settings import BATCH
 p=codecheck('plan');n=p['npre'];out=[];freq=np.zeros(3,'i8');h=[]
 for k in range(8):
  f=path(f'lineage/pretrain/{j}/{arm}',k);pub=path(f'samples/pretrain/{j}/{arm}',k)
  assert block(pub)['private']==fh(f)
  u=load(f);b=load(pub);v=u['formula'];nrows=b['x'].shape[0]
  assert len(v)==n//8 and v[:,0].min()>=0 and v[:,0].max()<=2
  assert nrows==b['lengths'].sum()*BATCH and np.bincount(v[:,0]).tolist()==block(pub)['counts']
  y=b['change'][...,:2]
  freq+=np.bincount((np.sign(y)+1).ravel(),minlength=3)
  out.append(v)
  h.append(dict(j=j,arm=arm,part=k,task=fh(f),data=fh(pub),count=len(v),observed=nrows,train_sig=sha(u['mode'].tobytes()+b['lengths'].tobytes())))
 return np.concatenate(out),freq,h
def make_inventory():
 # Only pretraining files, not evaluation tasks.
 cfg=codecheck('plan');t=time.monotonic();funcs=[];freq=[];books=[];keys=[];tags=[]
 for j in range(cfg['ns']):
  for a in 'FG':
   v,p,h=counts(j,a);freq.append(p);books+=h;keys.append(code(v));funcs.append(v);tags.append(a+str(j))
   progress('training-data-audit',len(tags),2*cfg['ns'],t)
 mat=np.stack(keys);combined=np.concatenate(funcs)
 uq,ix,back=np.unique(mat.ravel(),return_index=True,return_inverse=True)
 v=combined[ix];ordered=back.reshape(mat.shape)
 tokens0=tokens(v)
 joint={}
 for name,values in zip(('named','normalized','numeric'),tokens0):
  mapping={};idx=np.array([mapping.setdefault(k,len(mapping))for k in values],dtype='i4')
  joint[name]=idx
 seen=[];n=cfg['npre']
 for j,m in enumerate(tags):
  for group in ('all',0,1,2):
   ids=ordered[j];ids=ids if group=='all'else ids[v[ids,0]==group]
   seen.append(dict(model=m,seed=SEEDS[j//2],family=group,presentations=len(ids),distinct_syntax=len(np.unique(ids)),
    named=len(np.unique(joint['named'][ids])),renamed=len(np.unique(joint['normalized'][ids])),fingerprints=len(np.unique(joint['numeric'][ids]))))
  if j%2:
   assert all(books[8*j+u]['train_sig']==books[8*(j-1)+u]['train_sig']for u in range(8))
 table('family-train',seen);table('data-books',books)
 table('training-frequency',[dict(model=m,negative=u,zero=w,positive=z,total=u+w+z)for m,(u,w,z)in zip(tags,freq)])
 save(path('lineage','universe'),dict(models=np.array(tags),formula=v,membership=ordered.astype('i4'),keys=uq,freq=np.stack(freq),**joint))
 print(now(),len(uq),{k:len(np.unique(u))for k,u in joint.items()},time.monotonic()-t)
def overlap():
 assert codecheck('submission');gate=codecheck('analysis-gate')
 file=path('generic-private','analysis');assert gate['private']==fh(file)
 f=load(file)['formula'];s=load(path('lineage','universe'))
 new=tokens(f);old=tokens(s['formula'])
 constant,deg,listed,changed=degeneracy(f)
 mask=np.empty((len(s['models']),len(f),3),'?');rows=[]
 for i,name in enumerate(['named','renamed','numeric']):
  mapping=dict(zip(old[i],s['named'if i==0 else 'normalized'if i==1 else 'numeric']))
  key=np.array([mapping.get(q,-1)for q in new[i]])
  training=s['named'if i==0 else 'normalized'if i==1 else 'numeric']
  for j,seen in enumerate(s['membership']):mask[j,:,i]=np.isin(key,training[seen])
 for j,group in enumerate([*s['models'],'union']):
  v=mask[j] if group!='union'else mask.any(0)
  for k in range(5):
   g=f[:,0]==k
   rows.append(dict(model=group,family=k,n=g.sum(),constant=constant[g].sum(),degenerate=deg[g].sum(),
    equal=v[g,0].sum(),renamed=v[g,1].sum(),numeric=v[g,2].sum(),any_overlap=v[g].any(1).sum(),clean=(g&~v.any(1)&~deg).sum()))
 table('overlap',rows)
 save(path('analysis-audit','overlap'),dict(mask=mask,constant=constant,degenerate=deg,listed=listed,changed=changed))
 print(rows[-2:])
if __name__=='__main__':
 with job('lineage-'+sys.argv[1]):(make_inventory if sys.argv[1]=='pre'else overlap)()
