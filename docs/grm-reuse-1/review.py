"""Post-submission numeric examiner. No use of the candidate evaluator or policy for labels."""
from common import *
def path(tag,c):return D/tag/(c+'.npz')
def ids(label):return js(X/'roster.json')['ids'][label]
# Independent enumeration. A names a pair, T a three-input expression, Q two disjoint pairs,
# C a T with a fresh column, L a T joined to an A.
A=[(i,j,k)for i in range(8)for j in range(i+1,8)for k in range(5)]
T=[(i,j,k)for i in range(140)for j in range(8)if j not in A[i][:2]for k in range(5)]
Q=[(i,j,k)for i in range(140)for j in range(i+1,140)if len(set(A[i][:2]+A[j][:2]))==4 for k in range(5)]
C=[(i,j,k)for i,(h,b,m) in enumerate(T)for j in range(8) if len(set(A[h][:2]+(b,j)))==4 for k in range(5)]
L=[(i,j)for i,(h,b,m) in enumerate(T)for j in range(140)if len(set(A[h][:2]+A[j][:2]+(b,)))==5]
assert (len(A),len(T),len(Q),len(C),len(L))==(140,4200,26250,105000,210000)
def shape(k,n):return L[n//5]+(n%5,)if k=='L'else {'A':A,'T':T,'Q':Q,'C':C}[k][n]
def calc(u,v,op):
 if op==0:return u+v
 if op==1:return u*v
 if op==2:return np.where(u<=v,u,v)
 if op==3:return np.where(u>v,u-v,0)
 assert op==4
 return np.where(v>u,v-u,0)
def evaluate(x,k,n):
 i,j,op=shape(k,n)
 a=x[i]if k=='A'else evaluate(x,'A' if k in ('T','Q')else 'T',i)
 b=evaluate(x,'A',j)if k in ('Q','L')else x[j]
 return calc(a,b,op)
def canonical(k,n):
 i,j,op=shape(k,n)
 a=('x',i)if k=='A'else canonical('A' if k in ('T','Q')else 'T',i)
 b=canonical('A',j)if k in ('Q','L')else ('x',j)
 if op==4:return (3,b,a)
 if op==3:return (3,a,b)
 h=[]
 for s in (a,b):h.extend(s[1:]if s[0]==op else [s])
 return tuple([op]+sorted(h,key=str))
@lru_cache(None)
def layers(k):
 return np.array({'T':T,'Q':Q,'A':A,'C':C}[k],dtype='i4')[::5,:2].T.copy()
def expand(x,y,k):
 i,j=layers(k);a=x[i];b=y[j]
 return np.stack([calc(a,b,m)for m in range(5)],1).reshape(-1,x.shape[1])
def candidates(x,y,chain):
 z=expand(x,x,'A')
 if chain:z=expand(z,x,'T')
 k='C' if chain else 'T';i,j=layers(k)
 first=z[i,0];b=x[j,0]
 possible=np.stack([calc(first,b,m)==y[0]for m in range(5)],axis=1).ravel()
 pool=np.flatnonzero(possible)
 for start,end in ((1,4),(4,24),(24,56)):
  hits=[]
  for m in range(5):
   loc=pool[pool%5==m];pairs=loc//5
   ok=np.all(calc(z[i[pairs],start:end],x[j[pairs],start:end],m)==y[start:end],axis=1)
   hits.append(loc[ok])
  pool=np.sort(np.concatenate(hits))
  if end==24:fit=len(pool)
 return fit,pool
def check_lesson(x,y,net,hidden,nested=False):
 prefix='big_' if nested else '';bank=C if nested else T;freq=Counter();pairs=defaultdict(set);counts=Counter()
 for l,(a,b,h)in enumerate(zip(x,y,hidden,strict=True)):
  assert np.array_equal(evaluate(a,'C'if nested else 'T',h),b)
  fit,pool=candidates(a,b,nested);assert h in pool
  begin,end=net[prefix+'offset'][l:l+2]
  assert net[prefix+'fit'][l]==fit and np.array_equal(net[prefix+'verified'][begin:end],pool)
  sub={bank[ix][0] for ix in pool}
  if len(sub)==1:
   goal=sub.pop();freq[goal]+=1
   if len(pool)==1:pairs[goal].add(bank[pool[0]][1:])
  else:goal=-1
  assert goal==net[prefix+'vote'][l]
  counts.update(dict(n=1,unique=int(goal>=0),ambiguous=int(goal<0),multiple=int(len(pool)>1),fit=fit,survive=len(pool),counterexamples=fit-len(pool)))
 return freq,pairs,counts
def course(c,label):
 p=load(path('public',c));v=load(path('private',c));b=label=='deep';core=set(v['hidden'])
 assert len(core)==10 and Counter(T[g][0]for g in v['teach'])==Counter({h:20 for h in core})
 assert len(set(v['teach']))==200
 outputs=[]
 for panel in (['strong']if b else ['strong','weak']):
  net=load(path('models/'+panel,c));ix=slice(None)if panel=='strong'else p['weak']==1
  freq,_,counts=check_lesson(p['lx'][ix],p['ly'][ix],net,v['teach'][ix])
  if panel=='weak':assert Counter(T[g][0] for g in v['teach'][ix])==Counter({h:2 for h in core})
  assert {h:i for h,i in enumerate(net['frequency'])if i}==freq
  r=np.random.default_rng(int(p['nonce'][0]))
  for _ in range(sum(freq.values())):r.choice(139,12,replace=False)
  lib=[i for i in sorted(r.permutation(140),key=lambda k:-freq[k]) if freq[i]][:10]
  assert np.array_equal(net['lib'],lib)
  info=set(lib)
  outputs.append(dict(env=c,panel='B-first'if b else panel,**counts,active=len(info),target=len(core),correct=len(info&core),false=len(info-core)))
 if b:
  bank=set(v['inside']);assert len(bank)==12
  assert Counter(C[g][0]for g in v['chainid'])==Counter({**{h:5 for h in bank},**{h:1 for h in v['decoy']}})
  for h in bank:
   keys=[C[g][1:]for g in v['chainid']if C[g][0]==h]
   assert len(set(a for a,b in keys))==len(set(b for a,b in keys))==5
  f,ctx,counts=check_lesson(p['mx'],p['my'],net,v['chainid'],True)
  pred={h for h,votes in f.items()if votes>=2 and len(ctx[h])>=2}
  assert set(net['real'])==pred
  def size(h):return (A[T[h][0]][2],T[h][2],T[h][0]in info)
  assert len(set(net['random']))==len(pred)and Counter(map(size,net['random']))==Counter(map(size,pred))
  outputs.append(dict(env=c,panel='B-nested',**counts,active=len(pred),target=12,correct=len(bank&pred),false=len(pred-bank),random_overlap=len(set(net['random'])&bank)))
  # Numerical independence check on a second, disjoint set of 768 synthetic rows.
  probe=np.random.default_rng(972835).integers(10,size=(8,768),dtype='i4')
  teach={(k,i) for k,col in [('T','teach'),('C','chainid')] for i in v[col]}
  published={canonical(k,i) for k,i in teach};fingers={evaluate(probe,k,i).tobytes()for k,i in teach}
  first={evaluate(probe,'T',i).tobytes()for i in v['teach']}
  assert not any(evaluate(probe,'T',h).tobytes()in first for h in bank)
  for idx,src,kind in zip(v['gold'],v['source'],v['kind']):
   a,j,o=shape('L',idx)
   assert src in bank and T[a][:2]==T[src][:2]and bool(kind)==(src==a)
   assert canonical('L',idx)not in published and evaluate(probe,'L',idx).tobytes()not in fingers
 return outputs
def audit(label,first,step):
 codecheck('submitted');t=time.monotonic()
 rows=[];h=ids(label)[first::step];tag=f'audit-{label}-{first}'
 for j,c in enumerate(h):
  dest=D/'review'/(c+'.gz')
  if not dest.exists():put(dest,course(c,label))
  rows.extend(unpack(dest))
  if j==0 or (j+1)%8==0 or j+1==len(h):progress(tag,j+1,len(h),t,'review.py '+label)
 table(tag,rows)
if __name__=='__main__':
 label=sys.argv[1]
 with job('knowledge-'+'-'.join(sys.argv[1:])):audit(label,*map(int,sys.argv[2:]))
