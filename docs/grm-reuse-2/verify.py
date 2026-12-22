"""Second implementation for all held-out numeric calls. No search, generator, trained model, or original judge imports."""
from reference import *
def independent(v,p,z,tag):
 arms=z['arms'].tolist()if tag=='main'else ['C0','C1']
 n=len(z['id']);m=len(arms)
 answer=np.zeros((n,m,5),'i4');counts=np.zeros((n,m,4),'i4')
 assert np.array_equal(z['id'],p['id']) and np.array_equal(z['id'],v['id'])
 for i,(gold,r)in enumerate(zip(v['gold'],z['rank'])):
  assert np.array_equal(evaluate(p['x'][i],'L',gold),p['y'][i])
  u=evaluate(v['vx'][i],'L',gold);assert np.array_equal(u,v['vy'][i])
  assert (r>=0).all()and (r<=128).all()
  code=z['ids'][i];step=np.arange(128)[None,:]
  valid=step<np.where(r>0,r,128)[:,None]
  assert np.all(code[~valid]==-1)and np.all(z['route'][i][~valid]==-1)
  active=code[valid];distinct,inverse=np.unique(active,return_inverse=True)
  assert distinct.min()>=0 and distinct.max()<1050000
  values=matrix(p['x'][i],distinct)
  hit=(values==p['y'][i]).all(1)
  assert np.array_equal(hit[inverse],(step==r[:,None]-1)[valid])
  ordered=np.sort(code,axis=1)
  assert not np.any((ordered[:,1:]==ordered[:,:-1])&(ordered[:,1:]>=0))
  candidates=code[np.arange(m),np.maximum(0,r-1)].copy();candidates[r==0]=-1
  matches=np.zeros(m,'i4')
  for item in np.unique(candidates[r>0]):
   matches[candidates==item]=int((evaluate(v['vx'][i],'L',item)==u).sum())
  answer[i]=np.stack([r,candidates,matches,candidates==gold,r<0],1)
  for k in K:
   paid=np.minimum(k,np.where(r>0,r,128))
   selected=step<paid[:,None]
   assert not np.any(selected&~valid)
   first=(r>0)&(r<=k)
   assert np.array_equal(first,np.logical_or.reduceat(hit[inverse] & (np.broadcast_to(step,code.shape)[valid]<k),np.r_[0,np.cumsum(valid.sum(1))[:-1]]))
   if k==128:
    for j in range(4):counts[i,:,j]=(selected&(z['route'][i]==j)).sum(1)
    assert (counts[i].sum(1)==paid).all()
 return answer,counts
def check_active(c,p,v,z,a):
 oracle=load(path('oracle',c));n=len(p['id']);checked=0
 for i in range(n):
  x=np.concatenate([p['x'][i],p['pool'][i]],axis=1)
  raw=evaluate(x,'L',v['gold'][i]);assert np.array_equal(raw[:4],p['y'][i])and np.array_equal(raw[4:],oracle['results'][i])
  ids=z['ids'][i,0];preds=full(x,ids)
  assert len(set(ids))==32 and np.array_equal(z['matrix'][i],preds)
  y=evaluate(v['vx'][i],'L',v['gold'][i]);assert np.array_equal(y,v['vy'][i])
  assert np.array_equal((full(v['vx'][i],ids)==y).sum(1),a['exact'][i])
  assert np.array_equal(ids==v['gold'][i],a['form'][i])
  for h in range(2):
   seen=set();remain=[j for j,b in enumerate(preds)if np.array_equal(b[:4],raw[:4])]
   for t in range(13):
    assert list(z['out'][i,h,t])==[remain[0]if remain else -1,len(remain)]
    if t==12:break
    order=[j for j in z['tie'][i].tolist()if j not in seen]
    def count(j):return sum(a*a for a in Counter(preds[remain,j+4]).values())
    which=min(order,key=count)if h else order[0]
    assert which==z['choice'][i,h,t] and z['revealed'][i,h,t]==raw[4+which]
    seen.add(which);remain=[k for k in remain if preds[k,4+which]==raw[4+which]]
    checked+=1
 return checked
def verify(tag,first=0,stride=1):
 frozen=codecheck('submission');d=codecheck('delivered');start=time.monotonic();proof={}
 cases=ids(tag)[first::stride]
 for i,c in enumerate(cases):
  src=path('pred/'+tag,c);a=path('scores/'+tag,c)
  assert frozen[tag][c]==fh(src)and block(a)['input']==fh(src)
  assert fh(path('private',c))==d['private'][c]
  f=path('proof/'+tag,c)
  if not block(f):
   p=load(path('public',c));v=load(path('private',c));z=load(src);y=load(a)
   assert all(np.array_equal(v[k],y[k])for k in ('id','layer','sub','origin','gold','parent','stage','late'))
   if tag=='active':
    n=check_active(c,p,v,z,y);save(f,dict(checked=np.array(n)),audit=fh(a))
   else:
    ans,cost=independent(v,p,z,tag)
    assert np.array_equal(ans,y['table'])
    if tag=='main':assert np.array_equal(z['arms'],y['arms'])
    save(f,dict(count=cost,answer=ans),audit=fh(a))
  proof[c]=fh(f)
  if i%4==0 or i+1==len(cases):progress('verify-'+tag+str(first),i+1,len(cases),start,'verify.py '+' '.join(sys.argv[1:]))
 put('verified-'+tag+str(first)+'.json',dict(proof=proof,code=fh('verify.py')))
if __name__=='__main__':
 with job('verify-'+'-'.join(sys.argv[1:])):verify(sys.argv[1],*map(int,sys.argv[2:]))
