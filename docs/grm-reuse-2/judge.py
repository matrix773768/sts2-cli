"""Original post-lock scoring using the recursive grammar. No teacher information during prediction."""
from syntax import *
def compatible(p,v,z):
 n,m=z['rank'].shape
 table=np.full((n,m,5),-1,'i4')
 for i in range(n):
  memo={};check=lambda x,j:vector(x,5,j)
  assert np.array_equal(check(p['x'][i],v['gold'][i]),p['y'][i])
  assert np.array_equal(check(v['vx'][i],v['gold'][i]),v['vy'][i])
  for j,r in enumerate(z['rank'][i]):
   if r>0:
    assert r<=128
    choice=int(z['ids'][i,j,r-1])
    if choice not in memo:
     assert 0<=choice<1050000 and np.array_equal(check(p['x'][i],choice),p['y'][i])
     memo[choice]=int((check(v['vx'][i],choice)==v['vy'][i]).sum())
    table[i,j]=[r,choice,memo[choice],int(choice==v['gold'][i]),0]
   else:table[i,j]=[0,-1,0,0,int(r<0)]
 return dict(table=table)
def active_score(p,v,z):
 exact=np.zeros((len(p['id']),32),'i4');form=np.zeros_like(exact)
 for i,questions in enumerate(z['ids'][:,0]):
  for j,choice in enumerate(questions):
   exact[i,j]=int((vector(v['vx'][i],5,choice)==v['vy'][i]).sum())
   form[i,j]=int(choice==v['gold'][i])
 return dict(exact=exact,form=form)
def score(tag,start,step):
 seal=codecheck('submission');d=codecheck('delivered')
 t=time.monotonic();cases=names(tag)[start::step]
 for j,c in enumerate(cases):
  f=path('scores/'+tag,c);source=path('pred/'+tag,c)
  assert fh(source)==seal[tag][c]and fh(path('private',c))==d['private'][c]
  if not block(f):
   z=load(source);v=load(path('private',c));p=load(pp(c))
   assert np.array_equal(z['id'],v['id'])and np.array_equal(p['id'],v['id'])
   answer=(active_score if tag=='active'else compatible)(p,v,z)
   if tag=='main':
    assert np.bincount(v['layer']).tolist()==[64]*4 and np.bincount(v['sub']).tolist()==[64,32,32,32,32,64]
    answer['arms']=z['arms']
   for k in ('id','layer','sub','origin','gold','parent','stage','late'):answer[k]=v[k]
   save(f,answer,input=fh(source),private=d['private'][c])
  if j%4==0 or j+1==len(cases):progress('judge-'+tag+str(start),j+1,len(cases),t,'judge.py '+' '.join(sys.argv[1:]))
if __name__=='__main__':
 with job('judge-'+'-'.join(sys.argv[1:])):score(sys.argv[1],*map(int,sys.argv[2:]))
