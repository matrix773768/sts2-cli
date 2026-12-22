"""Second verifier after submissions. Evaluates the union of actually charged candidates.
The optional opportunity diagnostic checks each locked queue prefix separately and never goes to a solver."""
from review import *
AA=('N','H','R','W')+tuple(m+str(j)for j in range(5)for m in ('S','A','M'))
BB=('one','true','random','mask')
def parallel(k,z,z3,items):
 if k=='Q':left,right,op=np.asarray(QAU)[items].T;u,w=z[left],z[right]
 else:
  left,right=LAU[items//5].T;op=items%5;u,w=z3[left],z[right]
 r=np.empty_like(u)
 for j in range(5):
  h=op==j
  if h.any():r[h]=calc(u[h],w[h],j)
 return r
QAU=np.array(Q,dtype='i4');LAU=np.array(L,dtype='i4')
def recompute(x,y,k,ids0):
 z=expand(x,x,'A')
 deep=expand(z,x,'T')if k=='L'else None
 est=parallel(k,z,deep,ids0)
 diff=est-y
 equal=(diff==0).sum(1)
 return equal==24,np.column_stack((equal/24.,(abs(diff)/(est+y+1)).mean(1),(diff>0).sum(1)/24.))
def ceiling(x,y,qs,vx,vy):
 # Candidate through position 512 in a single queue, no other calls. Post-score diagnostic.
 group=qs.ravel();live=group[group>=0]
 ok,_=recompute(x,y,'Q',live)
 matrix=np.zeros_like(qs,bool);matrix[qs>=0]=ok
 ranks=np.where(matrix.any(1),matrix.argmax(1)+1,0)
 works=[int(r>0 and np.array_equal(evaluate(vx,'Q',int(q[r-1])),vy))for r,q in zip(ranks,qs)]
 return [*ranks,*works]
def check(c,label,panel):
 deep=label=='deep';arms=BB if deep else AA
 k='L'if deep else 'Q'
 p=load(path('public',c));v=load(path('private',c));net=load(path('models/'+panel,c))
 u=path('submission/'+panel,c)
 assert fh(u)==js(X/'submitted.json')['hashes'][c+'@'+panel]
 z=load(u);seen=0;shift=0;cost=0
 assert np.array_equal(v['id'],p['id']) and np.array_equal(z['id'],v['id'])
 if not deep:
  count=np.isin(QAU[:,0],net['lib']).astype(int)+np.isin(QAU[:,1],net['lib'])
  assert np.bincount(v['kind']).tolist()==[48,48,48]
 answers=[];cap=[]
 for ix,(key,gold,layer)in enumerate(zip(v['id'],v['gold'],v['kind'])):
  x,y=p['x'][ix],p['y'][ix];vx,vy=v['vx'][ix],v['vy'][ix]
  assert np.array_equal(evaluate(x,k,gold),y) and np.array_equal(evaluate(vx,k,gold),vy)
  if not deep:
   assert sum(h in v['hidden']for h in Q[gold][:2])==layer
   q=z['queue'][ix]
   assert np.all((q>=0).sum(1)==np.minimum(512,np.bincount(count,minlength=3)))
   for j in range(3):
    a=q[j][q[j]>=0]
    assert np.all(count[a]==j)and len(a)==len(set(a))
   cap.append(ceiling(x,y,q,vx,vy))
  codes=z['ids'][ix];n=z['rank'][ix]
  assert (n>=0).all()and (n<=512).all()
  active=np.arange(512)[None,:]<np.where(n>0,n,512)[:,None]
  assert (codes[~active]==-1).all()and np.all(codes[active]>=0) and np.all(codes[active]<(1050000 if deep else 26250))
  unique,back=np.unique(codes[active],return_inverse=True)
  ok,res=recompute(x,y,k,unique)
  expected=np.zeros_like(active);expected[np.nonzero(n)[0],n[n!=0]-1]=True
  assert np.array_equal(expected[active],ok[back])
  assert np.max(abs(z['feedback'][ix][active]-res[back]))<1e-7
  assert not z['feedback'][ix][~active].any()
  cost+=active.sum()
  if not deep:
   lane=z['lane'][ix]
   assert np.array_equal(lane[active],count[codes[active]])and (lane[~active]==-1).all()
   for h in range(3):
    row,col=np.nonzero(lane==h)
    # Within-queue rank is the occurrence number, irrespective of earlier interleaving.
    offset=np.cumsum(lane==h,axis=1)[row,col]-1
    assert np.array_equal(codes[row,col],q[h,offset])
   seq=q[::-1].T.ravel();seq=seq[seq>=0];limit=n[2]or 512
   assert np.array_equal(seq[:limit],codes[2,:limit])
   seq=q[::-1].ravel();seq=seq[seq>=0];limit=n[1]or 512
   assert np.array_equal(seq[:limit],codes[1,:limit])
  else:
   assert np.array_equal(codes[0],codes[-1])
   assert all(np.unique(a[a>=0]).size==(a>=0).sum() for a in codes)
  for j,arm in enumerate(arms):
   rank=int(n[j]);candidate=int(codes[j,rank-1]) if rank else -1
   result=int(rank>0 and np.array_equal(evaluate(vx,k,candidate),vy))
   actual=-1;cross=False
   if rank:
    if not deep:
     actual=sum(h in v['hidden']for h in Q[candidate][:2])
     cross=actual!=layer
    else:actual=int(L[candidate//5][0]in net['real'])
   answers.append([rank,candidate,result,layer,int(candidate==gold),actual])
   seen+=int(result and candidate!=gold);shift+=int(result and cross)
 return dict(proof=np.array(answers,'i4').reshape(len(z['id']),len(arms),6),ceilings=np.array(cap,'i4'),counts=np.array([len(answers),cost,seen,shift],'i8'))
def audit(label,panel):
 codecheck('submitted')
 t=time.monotonic();tag='verify-'+label+'-'+panel
 cases=ids(label);receipt={}
 for i,c in enumerate(cases):
  f=path('proof/'+panel,c)
  if not block(f):save(f,check(c,label,panel))
  receipt[c]=fh(f)
  if i==0 or (i+1)%8==0:progress(tag,i+1,len(cases),t,'audit_answers.py '+label+' '+panel)
 put(tag+'.json',dict(check=fh(X/'audit_answers.py'),hashes=receipt))
if __name__=='__main__':
 with job('proof-'+'-'.join(sys.argv[1:])):audit(*sys.argv[1:])
